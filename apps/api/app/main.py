import json
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .config import settings
from .database import Base, engine, get_db
from .models import CampaignDraft
from .schemas import CampaignDraftCreate, CampaignDraftRead

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AutoMarketing API", version="0.1.0", description="Planificación y validación de campañas inmobiliarias.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

def serialize_draft(row: CampaignDraft) -> CampaignDraftRead:
    data = {key: value for key, value in row.__dict__.items() if not key.startswith("_")}
    data["zones"] = json.loads(row.zones)
    return CampaignDraftRead.model_validate(data)

@app.get("/health")
def health():
    return {"status": "ok", "service": "automarketing-api"}

@app.get("/api/meta/status")
def meta_status():
    return {
        "connected": False,
        "mode": "not_implemented",
        "message": "Integración Meta desactivada. No se publican anuncios.",
    }

@app.get("/api/campaigns", response_model=list[CampaignDraftRead])
def list_campaigns(db: Session = Depends(get_db)):
    rows = db.query(CampaignDraft).order_by(CampaignDraft.id.desc()).limit(100).all()
    return [serialize_draft(row) for row in rows]

@app.post("/api/campaigns/drafts", response_model=CampaignDraftRead, status_code=201)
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
    db.commit()
    db.refresh(row)
    return serialize_draft(row)

@app.post("/api/campaigns/{campaign_id}/request-review")
def request_review(campaign_id: int, db: Session = Depends(get_db)):
    row = db.get(CampaignDraft, campaign_id)
    if not row:
        raise HTTPException(status_code=404, detail="No encontramos ese borrador.")
    if row.status != "draft":
        raise HTTPException(status_code=409, detail="Solo se puede enviar a revisión un borrador.")
    row.status = "pending_review"
    db.commit()
    return {"id": row.id, "status": row.status, "message": "En revisión. Esto no publica anuncios."}
