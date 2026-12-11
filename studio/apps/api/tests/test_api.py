import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import engine_client
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models import CampaignDraft
from app.security import login_limiter

PASSWORD = "clave-segura-123"


@pytest.fixture()
def session_factory():
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=test_engine)
    yield sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture()
def client(session_factory, monkeypatch):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(settings, "allow_signup", False)
    login_limiter.clear()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register(client, email="duena@restrepo.co", org="Inmobiliaria Restrepo"):
    response = client.post(
        "/api/auth/register",
        json={"organization_name": org, "name": "Dueña", "email": email, "password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth(session):
    return {"Authorization": "Bearer " + session["token"]}


def add_member(client, owner_headers, email, role):
    response = client.post(
        "/api/organization/members",
        json={"name": role.title(), "email": email, "role": role, "password": PASSWORD},
        headers=owner_headers,
    )
    assert response.status_code == 201, response.text
    login = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return auth(login.json())


def data():
    return {
        "name": "Apartamento Envigado",
        "campaign_type": "property_sale",
        "budget_cop": 250000,
        "duration_days": 7,
        "whatsapp_number": "+573001234567",
        "zones": ["Envigado", "Sabaneta"],
        "property_context": "Apartamento de dos habitaciones.",
        "primary_text": "Conoce esta oportunidad inmobiliaria. Escríbenos por WhatsApp para recibir información y coordinar una visita.",
        "headline": "Conoce esta propiedad",
    }


# ---------------------------------------------------------------- sistema


def test_health_and_meta_stay_public(client):
    assert client.get("/health").json()["database"] == "connected"
    assert client.get("/api/meta/status").json()["connected"] is False
    assert client.get("/api/system/meta-publication").json()["enabled"] is False


def test_campaign_endpoints_require_login(client):
    assert client.get("/api/campaigns").status_code == 401
    assert client.post("/api/campaigns/drafts", json=data()).status_code == 401
    assert client.get("/api/dashboard/summary", headers={"Authorization": "Bearer inventado"}).status_code == 401


# ---------------------------------------------------------------- registro y sesión


def test_first_signup_bootstraps_and_then_closes(client):
    assert client.get("/api/auth/config").json() == {"signup_open": True, "bootstrap_required": True}
    session = register(client)
    assert session["organization"]["role"] == "owner"
    assert client.get("/api/auth/config").json()["signup_open"] is False
    blocked = client.post(
        "/api/auth/register",
        json={"organization_name": "Otra", "name": "Otro", "email": "otro@x.co", "password": PASSWORD},
    )
    assert blocked.status_code == 403


def test_password_is_hashed_and_wrong_password_rejected(client, session_factory):
    register(client)
    from app.models import User

    with session_factory() as db:
        stored = db.query(User).one().password_hash
    assert PASSWORD not in stored and stored.startswith("scrypt$")
    assert client.post("/api/auth/login", json={"email": "duena@restrepo.co", "password": "mala-clave"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nadie@x.co", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "DUENA@restrepo.co", "password": PASSWORD}).status_code == 200


def test_login_is_rate_limited_after_five_failures(client):
    register(client)
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": "duena@restrepo.co", "password": "mala"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "duena@restrepo.co", "password": PASSWORD}).status_code == 429


def test_logout_revokes_the_token(client):
    headers = auth(register(client))
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_short_password_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"organization_name": "Org", "name": "Ana", "email": "ana@x.co", "password": "corta"},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------- aislamiento entre organizaciones


def test_organizations_cannot_see_each_other(client, monkeypatch):
    monkeypatch.setattr(settings, "allow_signup", True)
    restrepo = auth(register(client))
    otra = auth(register(client, email="dueno@otra.co", org="Otra Inmobiliaria"))
    draft = client.post("/api/campaigns/drafts", json=data(), headers=restrepo).json()

    assert client.get("/api/campaigns", headers=otra).json() == []
    assert client.get(f"/api/campaigns/{draft['id']}", headers=otra).status_code == 404
    assert client.patch(f"/api/campaigns/{draft['id']}", json={"name": "Robada"}, headers=otra).status_code == 404
    assert client.post(f"/api/campaigns/{draft['id']}/request-review", headers=otra).status_code == 404
    assert client.get(f"/api/campaigns/{draft['id']}/activities", headers=otra).status_code == 404
    assert client.get("/api/activities", headers=otra).json() == []
    assert client.get("/api/dashboard/summary", headers=otra).json()["total_campaigns"] == 0
    assert client.get("/api/dashboard/summary", headers=restrepo).json()["total_campaigns"] == 1


def test_member_cannot_switch_to_foreign_organization(client, monkeypatch):
    monkeypatch.setattr(settings, "allow_signup", True)
    restrepo = auth(register(client))
    otra_session = register(client, email="dueno@otra.co", org="Otra Inmobiliaria")
    headers = {**restrepo, "X-Organization-Id": str(otra_session["organization"]["id"])}
    assert client.get("/api/campaigns", headers=headers).status_code == 403


def test_first_account_adopts_drafts_created_before_login(client, session_factory):
    with session_factory() as db:
        payload = data()
        payload["zones"] = json.dumps(payload["zones"])
        db.add(CampaignDraft(objective="whatsapp_conversations", status="draft", **payload))
        db.commit()
    headers = auth(register(client))
    drafts = client.get("/api/campaigns", headers=headers).json()
    assert [draft["name"] for draft in drafts] == ["Apartamento Envigado"]


# ---------------------------------------------------------------- roles y revisión


def test_review_workflow_by_roles_never_publishes(client):
    owner = auth(register(client))
    editor = add_member(client, owner, "editor@restrepo.co", "editor")
    reviewer = add_member(client, owner, "revisor@restrepo.co", "reviewer")

    assert client.post("/api/campaigns/drafts", json=data(), headers=reviewer).status_code == 403
    draft = client.post("/api/campaigns/drafts", json=data(), headers=editor).json()
    assert client.post(f"/api/campaigns/{draft['id']}/request-review", headers=editor).json()["status"] == "pending_review"

    assert client.post(f"/api/campaigns/{draft['id']}/review", json={"decision": "approve"}, headers=editor).status_code == 403
    approved = client.post(
        f"/api/campaigns/{draft['id']}/review", json={"decision": "approve", "note": "Datos verificados"}, headers=reviewer
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["published"] is False
    events = client.get(f"/api/campaigns/{draft['id']}/activities", headers=owner).json()
    assert events[0]["actor"] == "revisor@restrepo.co"


def test_only_managers_add_members_and_owner_cannot_be_removed(client):
    owner_session = register(client)
    owner = auth(owner_session)
    editor = add_member(client, owner, "editor@restrepo.co", "editor")
    assert client.post(
        "/api/organization/members",
        json={"name": "Intruso", "email": "x@y.co", "role": "admin", "password": PASSWORD},
        headers=editor,
    ).status_code == 403
    assert client.delete(f"/api/organization/members/{owner_session['user']['id']}", headers=owner).status_code == 409
    members = client.get("/api/organization/members", headers=editor).json()
    assert {member["role"] for member in members} == {"owner", "editor"}


def test_campaign_can_be_updated_before_review(client):
    headers = auth(register(client))
    draft = client.post("/api/campaigns/drafts", json=data(), headers=headers).json()
    updated = client.patch(
        f"/api/campaigns/{draft['id']}", json={"name": "Apartamento actualizado", "zones": ["Envigado"]}, headers=headers
    )
    assert updated.status_code == 200
    assert updated.json()["zones"] == ["Envigado"]


def test_dashboard_search_and_validation(client):
    headers = auth(register(client))
    client.post("/api/campaigns/drafts", json=data(), headers=headers)
    assert client.get("/api/dashboard/summary", headers=headers).json()["draft_campaigns"] == 1
    assert len(client.get("/api/campaigns?search=Envigado", headers=headers).json()) == 1
    assert client.get("/api/campaigns/9999", headers=headers).status_code == 404
    payload = data()
    payload["budget_cop"] = 0
    assert client.post("/api/campaigns/drafts", json=payload, headers=headers).status_code == 422


# ---------------------------------------------------------------- agentes


def fake_engine(calls):
    def call(agent_id, brief):
        calls.append((agent_id, brief))
        if agent_id == "ficha_propiedad":
            output = {
                "headline": "Propiedad en venta en Envigado",
                "primary_text": "Te presentamos esta propiedad en venta en Envigado.\n\n• 82 m²",
                "missing_information": ["precio"],
            }
        elif agent_id == "guion_video":
            output = {
                "hook": "¿Buscas tu próximo hogar en Envigado?",
                "scenes": [
                    {"start_s": 0, "end_s": 3, "visual": "Fachada", "voiceover": "¿Buscas tu próximo hogar?"},
                    {"start_s": 3, "end_s": 30, "visual": "Recorrido", "voiceover": "82 m² con balcón."},
                ],
                "call_to_action": "Escríbenos por WhatsApp.",
                "missing_information": [],
            }
        else:
            output = {"reply": "¡Hola! ¿Coordinamos una visita?", "needs_human": True, "missing_information": ["mascotas"]}
        return {"agent_id": agent_id, "method": "local_template", "output": output}

    return call


def generate_payload(agent="ficha_propiedad"):
    payload = {key: value for key, value in data().items() if key not in ("primary_text", "headline")}
    payload["agent"] = agent
    return payload


def test_generate_listing_creates_draft_pending_human_review(client, monkeypatch):
    calls = []
    monkeypatch.setattr(engine_client, "call_engine", fake_engine(calls))
    headers = auth(register(client))
    response = client.post("/api/campaigns/generate", json=generate_payload(), headers=headers)
    assert response.status_code == 201, response.text
    draft = response.json()
    assert draft["status"] == "draft"
    assert draft["source"] == "agent:ficha_propiedad"
    assert draft["headline"] == "Propiedad en venta en Envigado"
    assert draft["agent_output"]["method"] == "local_template"
    assert calls[0][1]["organization_name"] == "Inmobiliaria Restrepo"
    events = client.get(f"/api/campaigns/{draft['id']}/activities", headers=headers).json()
    assert {event["event_type"] for event in events} == {"generated", "missing_information"}
    assert any("no se publicó" in event["message"] for event in events)


def test_generate_video_script_formats_scenes(client, monkeypatch):
    monkeypatch.setattr(engine_client, "call_engine", fake_engine([]))
    headers = auth(register(client))
    draft = client.post("/api/campaigns/generate", json=generate_payload("guion_video"), headers=headers).json()
    assert draft["headline"].startswith("¿Buscas tu próximo hogar")
    assert "0–3 s" in draft["primary_text"]


def test_reviewer_cannot_generate(client, monkeypatch):
    monkeypatch.setattr(engine_client, "call_engine", fake_engine([]))
    owner = auth(register(client))
    reviewer = add_member(client, owner, "revisor@restrepo.co", "reviewer")
    assert client.post("/api/campaigns/generate", json=generate_payload(), headers=reviewer).status_code == 403


def test_engine_down_returns_clear_error(client, monkeypatch):
    monkeypatch.setattr(settings, "engine_url", "http://127.0.0.1:9")
    monkeypatch.setattr(settings, "engine_timeout_seconds", 2.0)
    headers = auth(register(client))
    response = client.post("/api/campaigns/generate", json=generate_payload(), headers=headers)
    assert response.status_code == 503
    assert "motor de agentes" in response.json()["detail"]


def test_inquiry_reply_is_suggested_but_not_stored(client, monkeypatch):
    calls = []
    monkeypatch.setattr(engine_client, "call_engine", fake_engine(calls))
    headers = auth(register(client))
    draft = client.post("/api/campaigns/drafts", json=data(), headers=headers).json()
    response = client.post(
        "/api/inquiries/suggest-reply",
        json={"inquiry": "¿Aceptan mascotas?", "campaign_id": draft["id"]},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["suggestion"]["needs_human"] is True
    assert calls[0][1]["property_context"] == "Apartamento de dos habitaciones."
    events = client.get(f"/api/campaigns/{draft['id']}/activities", headers=headers).json()
    assert [event["event_type"] for event in events] == ["created"]
