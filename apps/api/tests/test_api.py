import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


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


def test_health_and_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_meta_remains_disabled(client):
    assert client.get("/api/meta/status").json()["connected"] is False
    assert client.get("/api/system/meta-publication").json()["enabled"] is False


def test_create_campaign_writes_audit_event(client):
    response = client.post("/api/campaigns/drafts", json=data())
    assert response.status_code == 201
    draft = response.json()
    assert draft["zones"] == ["Envigado", "Sabaneta"]
    events = client.get(f"/api/campaigns/{draft['id']}/activities")
    assert events.status_code == 200
    assert events.json()[0]["event_type"] == "created"


def test_review_workflow_never_publishes(client):
    draft = client.post("/api/campaigns/drafts", json=data()).json()
    review = client.post(f"/api/campaigns/{draft['id']}/request-review")
    assert review.json()["status"] == "pending_review"
    assert "no publica" in review.json()["message"]
    assert client.post(
        f"/api/campaigns/{draft['id']}/review",
        json={"decision": "approve", "note": "Revisado"},
    ).status_code == 503


def test_campaign_can_be_updated_before_review(client):
    draft = client.post("/api/campaigns/drafts", json=data()).json()
    updated = client.patch(
        f"/api/campaigns/{draft['id']}",
        json={"name": "Apartamento actualizado", "zones": ["Envigado"]},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Apartamento actualizado"
    assert updated.json()["zones"] == ["Envigado"]


def test_dashboard_summary_and_search(client):
    client.post("/api/campaigns/drafts", json=data())
    summary = client.get("/api/dashboard/summary").json()
    assert summary["total_campaigns"] == 1
    assert summary["draft_campaigns"] == 1
    search = client.get("/api/campaigns?search=Envigado")
    assert len(search.json()) == 1


def test_campaign_not_found(client):
    assert client.get("/api/campaigns/9999").status_code == 404


def test_budget_validation(client):
    payload = data()
    payload["budget_cop"] = 0
    assert client.post("/api/campaigns/drafts", json=payload).status_code == 422


def test_review_approval_requires_valid_secret_and_never_publishes(client, monkeypatch):
    from app.main import settings

    monkeypatch.setattr(settings, "review_action_token", "test-review-secret")
    draft = client.post("/api/campaigns/drafts", json=data()).json()
    client.post(f"/api/campaigns/{draft['id']}/request-review")
    response = client.post(
        f"/api/campaigns/{draft['id']}/review",
        json={"decision": "approve", "note": "Datos verificados"},
        headers={"X-Review-Token": "test-review-secret"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["published"] is False


def test_review_rejects_wrong_secret(client, monkeypatch):
    from app.main import settings

    monkeypatch.setattr(settings, "review_action_token", "correct-secret")
    draft = client.post("/api/campaigns/drafts", json=data()).json()
    client.post(f"/api/campaigns/{draft['id']}/request-review")
    response = client.post(
        f"/api/campaigns/{draft['id']}/review",
        json={"decision": "approve"},
        headers={"X-Review-Token": "wrong-secret"},
    )
    assert response.status_code == 401
