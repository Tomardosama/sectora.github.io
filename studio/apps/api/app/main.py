import hmac
import json
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, engine, get_db
from .models import CampaignActivity, CampaignDraft
from .schemas import (
    CampaignActivityRead,
    CampaignDraftCreate,
    CampaignDraftRead,
    CampaignDraftUpdate,
    DashboardSummary,
    ReviewDecision,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Sectora Studio API",
    version="0.2.0",
    description="API de planificación, revisión y seguimiento de campañas inmobiliarias.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-Review-Token"],
)


def serialize_draft(row: CampaignDraft) -> CampaignDraftRead:
    data = {key: value for key, value in row.__dict__.items() if not key.startswith("_")}
    data["zones"] = json.loads(row.zones)
    return CampaignDraftRead.model_validate(data)


def log_activity(
    db: Session,
    campaign_id: int,
    event_type: str,
    message: str,
    actor: str = "system",
) -> None:
    db.add(
        CampaignActivity(
            campaign_id=campaign_id,
            event_type=event_type,
            message=message,
            actor=actor,
        )
    )


def get_campaign_or_404(db: Session, campaign_id: int) -> CampaignDraft:
    row = db.get(CampaignDraft, campaign_id)
    if row is None:
        raise HTTPException(status_code=404, detail="No encontramos esa campaña.")
    return row


def require_review_token(
    token: Annotated[str | None, Header(alias="X-Review-Token")] = None,
) -> str:
    expected = settings.review_action_token
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Las decisiones de revisión están deshabilitadas hasta configurar REVIEW_ACTION_TOKEN.",
        )
    if token is None or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Credencial de revisión no válida.")
    return "reviewer"


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database_status = "connected"
    except Exception:
        database_status = "unavailable"
        raise HTTPException(status_code=503, detail="La base de datos no está disponible.")
    return {
        "status": "ok",
        "service": "inmopilot-api",
        "database": database_status,
        "environment": settings.app_env,
    }


@app.get("/api/meta/status")
def meta_status():
    return {
        "connected": False,
        "mode": "not_implemented",
        "message": "Integración Meta desactivada. No se publican anuncios.",
    }


@app.get("/api/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db)):
    rows = db.execute(
        select(CampaignDraft.status, func.count(CampaignDraft.id), func.coalesce(func.sum(CampaignDraft.budget_cop), 0))
        .group_by(CampaignDraft.status)
    ).all()
    counts = {status_name: (count, float(budget)) for status_name, count, budget in rows}
    return DashboardSummary(
        total_campaigns=sum(item[0] for item in counts.values()),
        draft_campaigns=counts.get("draft", (0, 0))[0],
        pending_review=counts.get("pending_review", (0, 0))[0],
        approved_campaigns=counts.get("approved", (0, 0))[0],
        changes_requested=counts.get("changes_requested", (0, 0))[0],
        planned_budget_cop=sum(item[1] for item in counts.values()),
    )


@app.get("/api/campaigns", response_model=list[CampaignDraftRead])
def list_campaigns(
    db: Session = Depends(get_db),
    campaign_status: str | None = Query(default=None, alias="status", max_length=30),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = select(CampaignDraft).order_by(CampaignDraft.id.desc())
    if campaign_status:
        query = query.where(CampaignDraft.status == campaign_status)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(CampaignDraft.name.ilike(term), CampaignDraft.headline.ilike(term)))
    rows = db.scalars(query.offset(offset).limit(limit)).all()
    return [serialize_draft(row) for row in rows]


@app.get("/api/campaigns/{campaign_id}", response_model=CampaignDraftRead)
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    return serialize_draft(get_campaign_or_404(db, campaign_id))


@app.post(
    "/api/campaigns/drafts",
    response_model=CampaignDraftRead,
    status_code=status.HTTP_201_CREATED,
)
def create_draft(payload: CampaignDraftCreate, db: Session = Depends(get_db)):
    row = CampaignDraft(
        name=payload.name,
        objective=payload.objective,
        campaign_type=payload.campaign_type,
        budget_cop=payload.budget_cop,
        duration_days=payload.duration_days,
        whatsapp_number=payload.whatsapp_number,
        zones=json.dumps(payload.zones, ensure_ascii=False),
        property_context=payload.property_context,
        primary_text=payload.primary_text,
        headline=payload.headline,
        status="draft",
    )
    db.add(row)
    db.flush()
    log_activity(db, row.id, "created", "Borrador creado.")
    db.commit()
    db.refresh(row)
    return serialize_draft(row)


@app.patch("/api/campaigns/{campaign_id}", response_model=CampaignDraftRead)
def update_draft(campaign_id: int, payload: CampaignDraftUpdate, db: Session = Depends(get_db)):
    row = get_campaign_or_404(db, campaign_id)
    if row.status not in ("draft", "changes_requested"):
        raise HTTPException(status_code=409, detail="Solo se pueden editar borradores o campañas devueltas.")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=422, detail="No se recibieron cambios.")
    if "zones" in changes and changes["zones"] is not None:
        changes["zones"] = json.dumps(changes["zones"], ensure_ascii=False)
    for key, value in changes.items():
        setattr(row, key, value)
    row.status = "draft"
    log_activity(db, row.id, "updated", "Se actualizaron los datos del borrador.")
    db.commit()
    db.refresh(row)
    return serialize_draft(row)


@app.post("/api/campaigns/{campaign_id}/request-review")
def request_review(campaign_id: int, db: Session = Depends(get_db)):
    row = get_campaign_or_404(db, campaign_id)
    if row.status not in ("draft", "changes_requested"):
        raise HTTPException(status_code=409, detail="Esta campaña no puede enviarse a revisión desde su estado actual.")
    row.status = "pending_review"
    log_activity(db, row.id, "review_requested", "Campaña enviada a revisión humana.")
    db.commit()
    return {"id": row.id, "status": row.status, "message": "En revisión. Esto no publica anuncios."}


@app.post("/api/campaigns/{campaign_id}/review")
def review_campaign(
    campaign_id: int,
    decision: ReviewDecision,
    db: Session = Depends(get_db),
    reviewer: str = Depends(require_review_token),
):
    row = get_campaign_or_404(db, campaign_id)
    if row.status != "pending_review":
        raise HTTPException(status_code=409, detail="Solo se pueden resolver campañas pendientes de revisión.")
    if decision.decision == "approve":
        row.status = "approved"
        message = "Campaña aprobada por revisión humana. No se ha publicado."
        event_type = "approved"
    else:
        row.status = "changes_requested"
        message = decision.note.strip() or "Se solicitaron cambios antes de aprobar."
        event_type = "changes_requested"
    log_activity(db, row.id, event_type, message, actor=reviewer)
    db.commit()
    return {"id": row.id, "status": row.status, "message": message, "published": False}


@app.get("/api/campaigns/{campaign_id}/activities", response_model=list[CampaignActivityRead])
def campaign_activities(campaign_id: int, db: Session = Depends(get_db)):
    get_campaign_or_404(db, campaign_id)
    rows = db.scalars(
        select(CampaignActivity)
        .where(CampaignActivity.campaign_id == campaign_id)
        .order_by(CampaignActivity.id.desc())
        .limit(100)
    ).all()
    return [
        CampaignActivityRead(
            id=row.id,
            campaign_id=row.campaign_id,
            event_type=row.event_type,
            message=row.message,
            actor=row.actor,
            created_at=row.created_at,
        )
        for row in rows
    ]


@app.get("/api/activities", response_model=list[CampaignActivityRead])
def recent_activities(
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
):
    rows = db.execute(
        select(CampaignActivity, CampaignDraft.name)
        .join(CampaignDraft, CampaignDraft.id == CampaignActivity.campaign_id)
        .order_by(CampaignActivity.id.desc())
        .limit(limit)
    ).all()
    return [
        CampaignActivityRead(
            id=activity.id,
            campaign_id=activity.campaign_id,
            event_type=activity.event_type,
            message=activity.message,
            actor=activity.actor,
            created_at=activity.created_at,
            campaign_name=campaign_name,
        )
        for activity, campaign_name in rows
    ]


@app.get("/api/reviews/config")
def review_configuration():
    return {"enabled": bool(settings.review_action_token), "human_approval_required": True}


@app.get("/api/system/meta-publication")
def meta_publication_status():
    return {
        "enabled": False,
        "reason": "La integración y publicación en Meta están desactivadas en esta versión.",
        "human_approval_required": True,
    }
