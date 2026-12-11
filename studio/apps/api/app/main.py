import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import engine_client, mailer
from .auth import (
    MANAGE_ROLES,
    AuthContext,
    get_auth_context,
    require_editor,
    require_manager,
    require_reviewer,
)
from .config import settings
from .database import Base, engine, get_db, upgrade_schema
from .models import (
    AccessLog,
    AuthSession,
    CampaignActivity,
    CampaignDraft,
    Membership,
    Organization,
    PasswordResetToken,
    User,
)
from .schemas import (
    CampaignActivityRead,
    CampaignDraftCreate,
    CampaignDraftRead,
    CampaignDraftUpdate,
    DashboardSummary,
    GenerateDraftRequest,
    InquiryReplyRequest,
    LoginRequest,
    MeRead,
    MemberCreate,
    MemberRead,
    OrganizationRead,
    PasswordChange,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    ResetLinkRead,
    ReviewDecision,
    SessionRead,
    UserRead,
)
from .security import (
    DUMMY_PASSWORD_HASH,
    csrf_for,
    hash_password,
    hash_token,
    login_limiter,
    new_session_token,
    verify_password,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    upgrade_schema(engine)
    yield


app = FastAPI(
    title="Sectora Studio API",
    version="0.3.0",
    description="Planificación, generación asistida y revisión humana de campañas inmobiliarias, por organización.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Organization-Id", "X-CSRF-Token"],
)

AGENT_LABELS = {
    "ficha_propiedad": "Ficha de propiedad",
    "guion_video": "Guion de video de 30 segundos",
    "respuesta_consulta": "Respuesta a consultas",
}


# ---------------------------------------------------------------- utilidades


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def serialize_draft(row: CampaignDraft) -> CampaignDraftRead:
    data = {key: value for key, value in row.__dict__.items() if not key.startswith("_")}
    data["zones"] = json.loads(row.zones)
    data["agent_output"] = json.loads(row.agent_output) if row.agent_output else None
    data["source"] = row.source or "manual"
    return CampaignDraftRead.model_validate(data)


def log_activity(db: Session, campaign_id: int, event_type: str, message: str, actor: str = "system") -> None:
    db.add(CampaignActivity(campaign_id=campaign_id, event_type=event_type, message=message[:500], actor=actor[:80]))


def get_campaign_or_404(db: Session, campaign_id: int, context: AuthContext) -> CampaignDraft:
    row = db.get(CampaignDraft, campaign_id)
    # Una campaña de otra organización responde igual que una inexistente: no revela que existe.
    if row is None or row.organization_id != context.organization.id:
        raise HTTPException(status_code=404, detail="No encontramos esa campaña.")
    return row


def organization_read(organization: Organization, role: str) -> OrganizationRead:
    return OrganizationRead(
        id=organization.id, name=organization.name, country=organization.country,
        currency=organization.currency, role=role,
    )


def user_organizations(db: Session, user: User) -> list[OrganizationRead]:
    rows = db.execute(
        select(Organization, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user.id)
        .order_by(Membership.id)
    ).all()
    return [organization_read(organization, role) for organization, role in rows]


def start_session(db: Session, user: User) -> tuple[str, AuthSession]:
    token = new_session_token()
    session_row = AuthSession(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.session_ttl_hours),
    )
    db.add(session_row)
    return token, session_row


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.cookie_name, path="/", secure=settings.cookie_secure, httponly=True, samesite="lax")


def session_response(db: Session, user: User, token: str, session_row: AuthSession, response: Response) -> SessionRead:
    set_session_cookie(response, token)
    organizations = user_organizations(db, user)
    return SessionRead(
        csrf_token=csrf_for(token),
        expires_at=session_row.expires_at,
        user=UserRead(id=user.id, name=user.name, email=user.email),
        organization=organizations[0],
        organizations=organizations,
    )


# ---------------------------------------------------------------- sistema


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="La base de datos no está disponible.")
    return {"status": "ok", "service": "inmopilot-api", "database": "connected", "environment": settings.app_env}


@app.get("/api/meta/status")
def meta_status():
    return {"connected": False, "mode": "not_implemented", "message": "Integración Meta desactivada. No se publican anuncios."}


@app.get("/api/system/meta-publication")
def meta_publication_status():
    return {
        "enabled": False,
        "reason": "La integración y publicación en Meta están desactivadas en esta versión.",
        "human_approval_required": True,
    }


@app.get("/api/reviews/config")
def review_configuration():
    return {"enabled": True, "human_approval_required": True, "reviewer_roles": ["owner", "admin", "reviewer"]}


# ---------------------------------------------------------------- acceso


@app.get("/api/auth/config")
def auth_config(db: Session = Depends(get_db)):
    has_users = db.scalar(select(func.count(User.id))) > 0
    return {"signup_open": settings.allow_signup or not has_users, "bootstrap_required": not has_users}


@app.post("/api/auth/register", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    user_count = db.scalar(select(func.count(User.id)))
    if user_count and not settings.allow_signup:
        raise HTTPException(status_code=403, detail="El registro está cerrado. Pide a un administrador que te invite.")
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="Ya existe una cuenta con ese correo. Inicia sesión.")

    organization = Organization(name=payload.organization_name.strip(), country=payload.country.strip(), currency=payload.currency.upper())
    user = User(email=payload.email, name=payload.name.strip(), password_hash=hash_password(payload.password))
    db.add_all([organization, user])
    db.flush()
    db.add(Membership(user_id=user.id, organization_id=organization.id, role="owner"))
    if not user_count:
        # Primera cuenta del sistema: adopta los borradores creados antes de que existiera el login.
        db.execute(
            update(CampaignDraft).where(CampaignDraft.organization_id.is_(None)).values(organization_id=organization.id)
        )
    token, session_row = start_session(db, user)
    db.add(AccessLog(email=user.email, event="register", ip=client_ip(request)))
    db.commit()
    return session_response(db, user, token, session_row, response)


@app.post("/api/auth/login", response_model=SessionRead)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = client_ip(request)
    if login_limiter.is_blocked(payload.email, ip):
        db.add(AccessLog(email=payload.email[:254], event="login_blocked", ip=ip))
        db.commit()
        raise HTTPException(status_code=429, detail="Demasiados intentos. Espera 15 minutos y vuelve a intentar.")

    user = db.scalar(select(User).where(User.email == payload.email))
    valid = verify_password(payload.password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if not user or not valid or not user.is_active or not user_organizations(db, user):
        login_limiter.record_failure(payload.email, ip)
        db.add(AccessLog(email=payload.email[:254], event="login_failed", ip=ip))
        db.commit()
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos.")

    login_limiter.reset(payload.email, ip)
    token, session_row = start_session(db, user)
    db.add(AccessLog(email=user.email, event="login_ok", ip=ip))
    db.commit()
    return session_response(db, user, token, session_row, response)


@app.post("/api/auth/logout")
def logout(
    request: Request, response: Response,
    context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db),
):
    session_row = db.get(AuthSession, context.session.id)
    session_row.revoked = True
    db.add(AccessLog(email=context.user.email, event="logout", ip=client_ip(request)))
    db.commit()
    clear_session_cookie(response)
    return {"ok": True}


@app.get("/api/auth/me", response_model=MeRead)
def me(context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return MeRead(
        csrf_token=context.csrf_token,
        user=UserRead(id=context.user.id, name=context.user.name, email=context.user.email),
        organization=organization_read(context.organization, context.role),
        organizations=user_organizations(db, context.user),
    )


def revoke_sessions(db: Session, user_id: int, keep_session_id: int | None = None) -> None:
    query = update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked.is_(False))
    if keep_session_id is not None:
        query = query.where(AuthSession.id != keep_session_id)
    db.execute(query.values(revoked=True))


def create_reset_link(db: Session, user: User) -> tuple[str, PasswordResetToken]:
    # Un enlace nuevo invalida los anteriores de la misma persona.
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used.is_(False))
        .values(used=True)
    )
    token = new_session_token()
    row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_ttl_minutes),
    )
    db.add(row)
    # El token va en el fragmento (#): el navegador no lo envía a servidores ni en el Referer.
    return f"{settings.public_app_url.rstrip('/')}/#reset={token}", row


@app.post("/api/auth/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    limiter_key = "reset:" + payload.email
    if login_limiter.is_blocked(limiter_key, ip):
        raise HTTPException(status_code=429, detail="Demasiados pedidos. Espera 15 minutos y vuelve a intentar.")
    login_limiter.record_failure(limiter_key, ip)  # cuenta cada pedido, exista o no la cuenta
    if not settings.email_enabled:
        return {
            "email_enabled": False,
            "message": "Pide a una persona con rol de administración de tu equipo un enlace para elegir una contraseña nueva.",
        }
    user = db.scalar(select(User).where(User.email == payload.email))
    if user and user.is_active:
        url, row = create_reset_link(db, user)
        db.add(AccessLog(email=user.email, event="password_reset_requested", ip=ip))
        db.commit()
        mailer.send_email(
            user.email,
            "Elige una contraseña nueva para Sectora Studio",
            f"Hola {user.name}:\n\nPara elegir una contraseña nueva, abre este enlace (vence en "
            f"{settings.password_reset_ttl_minutes} minutos y sirve una sola vez):\n\n{url}\n\n"
            "Si no lo pediste, ignora este correo: tu contraseña no cambia.",
        )
    # Misma respuesta exista o no la cuenta, para no revelar qué correos están registrados.
    return {"email_enabled": True, "message": "Si el correo está registrado, te enviamos un enlace para elegir una contraseña nueva."}


@app.post("/api/auth/password-reset/confirm")
def confirm_password_reset(
    payload: PasswordResetConfirm, request: Request, response: Response, db: Session = Depends(get_db)
):
    row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(payload.token)))
    if row is None or row.used or _aware(row.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="El enlace no es válido o ya venció. Pide uno nuevo.")
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="El enlace no es válido o ya venció. Pide uno nuevo.")
    user.password_hash = hash_password(payload.password)
    row.used = True
    revoke_sessions(db, user.id)
    db.add(AccessLog(email=user.email, event="password_reset_done", ip=client_ip(request)))
    db.commit()
    clear_session_cookie(response)
    return {"ok": True, "message": "Listo. Ya puedes iniciar sesión con tu contraseña nueva."}


@app.post("/api/auth/change-password")
def change_password(
    payload: PasswordChange, request: Request,
    context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db),
):
    user = db.get(User, context.user.id)
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="La contraseña actual no es correcta.")
    user.password_hash = hash_password(payload.new_password)
    revoke_sessions(db, user.id, keep_session_id=context.session.id)
    db.add(AccessLog(email=user.email, event="password_changed", ip=client_ip(request)))
    db.commit()
    return {"ok": True, "message": "Contraseña actualizada. Se cerraron tus otras sesiones."}


@app.post("/api/organization/members/{user_id}/reset-link", response_model=ResetLinkRead)
def member_reset_link(
    user_id: int, request: Request,
    context: AuthContext = Depends(require_manager), db: Session = Depends(get_db),
):
    if user_id == context.user.id:
        raise HTTPException(status_code=409, detail="Para tu propia cuenta usa «Cambiar contraseña».")
    membership = db.scalar(
        select(Membership).where(Membership.user_id == user_id, Membership.organization_id == context.organization.id)
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Esa persona no es parte del equipo.")
    if membership.role in MANAGE_ROLES and context.role != "owner":
        raise HTTPException(status_code=403, detail="Solo la persona dueña puede generar enlaces para administradores.")
    user = db.get(User, user_id)
    url, row = create_reset_link(db, user)
    db.add(AccessLog(email=user.email, event="reset_link_created", ip=client_ip(request)))
    db.commit()
    return ResetLinkRead(url=url, expires_at=row.expires_at)


@app.get("/api/organization/members", response_model=list[MemberRead])
def list_members(context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    rows = db.execute(
        select(User, Membership)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == context.organization.id)
        .order_by(Membership.id)
    ).all()
    return [
        MemberRead(user_id=user.id, name=user.name, email=user.email, role=membership.role, created_at=membership.created_at)
        for user, membership in rows
    ]


@app.post("/api/organization/members", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
def add_member(payload: MemberCreate, context: AuthContext = Depends(require_manager), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        user = User(email=payload.email, name=payload.name.strip(), password_hash=hash_password(payload.password))
        db.add(user)
        db.flush()
    membership = Membership(user_id=user.id, organization_id=context.organization.id, role=payload.role)
    db.add(membership)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Esa persona ya es parte del equipo.") from exc
    return MemberRead(user_id=user.id, name=user.name, email=user.email, role=membership.role, created_at=membership.created_at)


@app.delete("/api/organization/members/{user_id}")
def remove_member(user_id: int, context: AuthContext = Depends(require_manager), db: Session = Depends(get_db)):
    membership = db.scalar(
        select(Membership).where(Membership.user_id == user_id, Membership.organization_id == context.organization.id)
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Esa persona no es parte del equipo.")
    if membership.role == "owner":
        raise HTTPException(status_code=409, detail="No se puede quitar a la persona dueña de la organización.")
    db.delete(membership)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- campañas


@app.get("/api/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    rows = db.execute(
        select(CampaignDraft.status, func.count(CampaignDraft.id), func.coalesce(func.sum(CampaignDraft.budget_cop), 0))
        .where(CampaignDraft.organization_id == context.organization.id)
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
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
    campaign_status: str | None = Query(default=None, alias="status", max_length=30),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = (
        select(CampaignDraft)
        .where(CampaignDraft.organization_id == context.organization.id)
        .order_by(CampaignDraft.id.desc())
    )
    if campaign_status:
        query = query.where(CampaignDraft.status == campaign_status)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(CampaignDraft.name.ilike(term), CampaignDraft.headline.ilike(term)))
    rows = db.scalars(query.offset(offset).limit(limit)).all()
    return [serialize_draft(row) for row in rows]


@app.get("/api/campaigns/{campaign_id}", response_model=CampaignDraftRead)
def get_campaign(campaign_id: int, context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    return serialize_draft(get_campaign_or_404(db, campaign_id, context))


@app.post("/api/campaigns/drafts", response_model=CampaignDraftRead, status_code=status.HTTP_201_CREATED)
def create_draft(payload: CampaignDraftCreate, context: AuthContext = Depends(require_editor), db: Session = Depends(get_db)):
    row = CampaignDraft(
        organization_id=context.organization.id,
        created_by_user_id=context.user.id,
        source="manual",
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
    log_activity(db, row.id, "created", "Borrador creado.", actor=context.actor)
    db.commit()
    db.refresh(row)
    return serialize_draft(row)


def script_to_text(output: dict) -> str:
    lines = [f"GUION DE VIDEO (~30 s)", f"Gancho: {output.get('hook', '')}", ""]
    for scene in output.get("scenes", []):
        lines.append(f"{scene['start_s']}–{scene['end_s']} s · {scene['visual']}")
        lines.append(f"   Voz: {scene['voiceover']}")
    lines += ["", f"Cierre: {output.get('call_to_action', '')}"]
    return "\n".join(lines)[:2000]


@app.post("/api/campaigns/generate", response_model=CampaignDraftRead, status_code=status.HTTP_201_CREATED)
def generate_draft(payload: GenerateDraftRequest, context: AuthContext = Depends(require_editor), db: Session = Depends(get_db)):
    brief = {
        "campaign_type": payload.campaign_type,
        "zones": payload.zones,
        "property_context": payload.property_context,
        "whatsapp_number": payload.whatsapp_number,
        "organization_name": context.organization.name,
    }
    result = engine_client.call_engine(payload.agent, brief)
    output = result.get("output") or {}
    if payload.agent == "ficha_propiedad":
        headline = output.get("headline", "")
        primary_text = output.get("primary_text", "")
    else:
        headline = output.get("hook", "")
        primary_text = script_to_text(output)
    headline = (headline or payload.name)[:80]
    if len(headline) < 5 or len(primary_text) < 20:
        raise HTTPException(status_code=502, detail="El motor de agentes devolvió un borrador incompleto.")

    row = CampaignDraft(
        organization_id=context.organization.id,
        created_by_user_id=context.user.id,
        source=f"agent:{payload.agent}",
        agent_output=json.dumps(result, ensure_ascii=False),
        name=payload.name,
        objective="whatsapp_conversations",
        campaign_type=payload.campaign_type,
        budget_cop=payload.budget_cop,
        duration_days=payload.duration_days,
        whatsapp_number=payload.whatsapp_number,
        zones=json.dumps(payload.zones, ensure_ascii=False),
        property_context=payload.property_context,
        primary_text=primary_text,
        headline=headline,
        status="draft",
    )
    db.add(row)
    db.flush()
    method = result.get("method", "desconocido")
    log_activity(
        db, row.id, "generated",
        f"Borrador generado por el agente «{AGENT_LABELS[payload.agent]}» ({method}) a pedido de {context.user.name}. "
        "Requiere revisión humana; no se publicó nada.",
        actor=f"agent:{payload.agent}",
    )
    missing = output.get("missing_information") or []
    if missing:
        log_activity(db, row.id, "missing_information", "Datos a completar antes de aprobar: " + ", ".join(missing), actor=f"agent:{payload.agent}")
    db.commit()
    db.refresh(row)
    return serialize_draft(row)


@app.post("/api/inquiries/suggest-reply")
def suggest_inquiry_reply(payload: InquiryReplyRequest, context: AuthContext = Depends(require_editor), db: Session = Depends(get_db)):
    property_context = payload.property_context
    zones: list[str] = []
    if payload.campaign_id is not None:
        campaign = get_campaign_or_404(db, payload.campaign_id, context)
        property_context = property_context or campaign.property_context
        zones = json.loads(campaign.zones)
    result = engine_client.call_engine(
        "respuesta_consulta",
        {"inquiry": payload.inquiry, "property_context": property_context, "zones": zones,
         "organization_name": context.organization.name},
    )
    # La consulta puede tener datos personales del interesado: no se guarda, solo se devuelve la sugerencia.
    return {
        "suggestion": result.get("output", {}),
        "method": result.get("method"),
        "notice": "Sugerencia para revisar y enviar tú mismo. Sectora Studio no envía mensajes.",
    }


@app.patch("/api/campaigns/{campaign_id}", response_model=CampaignDraftRead)
def update_draft(
    campaign_id: int, payload: CampaignDraftUpdate,
    context: AuthContext = Depends(require_editor), db: Session = Depends(get_db),
):
    row = get_campaign_or_404(db, campaign_id, context)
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
    log_activity(db, row.id, "updated", "Se actualizaron los datos del borrador.", actor=context.actor)
    db.commit()
    db.refresh(row)
    return serialize_draft(row)


@app.post("/api/campaigns/{campaign_id}/request-review")
def request_review(campaign_id: int, context: AuthContext = Depends(require_editor), db: Session = Depends(get_db)):
    row = get_campaign_or_404(db, campaign_id, context)
    if row.status not in ("draft", "changes_requested"):
        raise HTTPException(status_code=409, detail="Esta campaña no puede enviarse a revisión desde su estado actual.")
    row.status = "pending_review"
    log_activity(db, row.id, "review_requested", "Campaña enviada a revisión humana.", actor=context.actor)
    db.commit()
    return {"id": row.id, "status": row.status, "message": "En revisión. Esto no publica anuncios."}


@app.post("/api/campaigns/{campaign_id}/review")
def review_campaign(
    campaign_id: int, decision: ReviewDecision,
    context: AuthContext = Depends(require_reviewer), db: Session = Depends(get_db),
):
    row = get_campaign_or_404(db, campaign_id, context)
    if row.status != "pending_review":
        raise HTTPException(status_code=409, detail="Solo se pueden resolver campañas pendientes de revisión.")
    if decision.decision == "approve":
        row.status = "approved"
        message = f"Campaña aprobada por {context.user.name}. No se ha publicado."
        event_type = "approved"
    else:
        row.status = "changes_requested"
        message = decision.note.strip() or "Se solicitaron cambios antes de aprobar."
        event_type = "changes_requested"
    log_activity(db, row.id, event_type, message, actor=context.actor)
    db.commit()
    return {"id": row.id, "status": row.status, "message": message, "published": False}


@app.get("/api/campaigns/{campaign_id}/activities", response_model=list[CampaignActivityRead])
def campaign_activities(campaign_id: int, context: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)):
    get_campaign_or_404(db, campaign_id, context)
    rows = db.scalars(
        select(CampaignActivity)
        .where(CampaignActivity.campaign_id == campaign_id)
        .order_by(CampaignActivity.id.desc())
        .limit(100)
    ).all()
    return [
        CampaignActivityRead(
            id=row.id, campaign_id=row.campaign_id, event_type=row.event_type,
            message=row.message, actor=row.actor, created_at=row.created_at,
        )
        for row in rows
    ]


@app.get("/api/activities", response_model=list[CampaignActivityRead])
def recent_activities(
    context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
):
    rows = db.execute(
        select(CampaignActivity, CampaignDraft.name)
        .join(CampaignDraft, CampaignDraft.id == CampaignActivity.campaign_id)
        .where(CampaignDraft.organization_id == context.organization.id)
        .order_by(CampaignActivity.id.desc())
        .limit(limit)
    ).all()
    return [
        CampaignActivityRead(
            id=activity.id, campaign_id=activity.campaign_id, event_type=activity.event_type,
            message=activity.message, actor=activity.actor, created_at=activity.created_at,
            campaign_name=campaign_name,
        )
        for activity, campaign_name in rows
    ]


# La web compilada se sirve al final, para que nunca tape una ruta de la API.
if settings.web_dist_dir and Path(settings.web_dist_dir).is_dir():
    app.mount("/", StaticFiles(directory=settings.web_dist_dir, html=True), name="web")
