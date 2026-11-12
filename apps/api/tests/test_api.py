import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    # Each test gets an isolated in-memory database; local user data is untouched.
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False
    )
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


def valid_payload():
    return {
        "name": "Document Manager",
        "description": "Organiza documentos de una empresa.",
        "goal": "Clasificar y recuperar documentos con trazabilidad.",
        "inputs": [{"name": "document", "description": "Archivo recibido"}],
        "tools": [],
        "autonomy_level": "supervised",
        "approval_required": True,
        "success_criteria": ["Clasificación devuelta al usuario"],
    }


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_intake_draft_returns_safe_editable_specification(client, monkeypatch):
    from app import main

    monkeypatch.setattr(main, "generate_agent_draft", lambda need: __import__(
        "app.ai_service", fromlist=["generate_local_draft"]
    ).generate_local_draft(need))
    response = client.post(
        "/api/v1/intake/draft",
        json={"business_need": "Quiero organizar documentos y archivos de clientes."},
    )
    assert response.status_code == 200
    draft = response.json()
    assert draft["name"] == "Gestor de documentos"
    assert draft["inputs"][0]["name"] == "documentos"
    assert draft["tools"] == []
    assert draft["autonomy_level"] == "supervised"
    assert draft["approval_required"] is True
    assert draft["draft_method"] == "local_rules_preview"
    assert draft["clarifying_questions"]


def test_local_draft_for_invoices_does_not_require_api_key():
    from app.ai_service import generate_local_draft

    draft = generate_local_draft(
        "Quiero recibir facturas por correo, identificar proveedor e importe y organizarlas por mes."
    )
    assert draft["name"] == "Gestor de facturas"
    assert draft["draft_method"] == "local_rules_preview"
    assert draft["tools"] == []
    assert draft["approval_required"] is True


def test_intake_rejects_too_short_request(client):
    response = client.post("/api/v1/intake/draft", json={"business_need": "Ayuda"})
    assert response.status_code == 422


def test_valid_agent_specification(client):
    response = client.post(
        "/api/v1/agent-specifications/validate", json=valid_payload()
    )
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_autonomous_requires_explicit_tool(client):
    payload = valid_payload()
    payload.update(
        {
            "autonomy_level": "bounded_autonomous",
            "approval_required": False,
            "tools": [],
        }
    )
    response = client.post("/api/v1/agent-specifications/validate", json=payload)
    assert response.status_code == 422


def test_create_and_list_agent_specifications(client):
    create_response = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["id"] > 0
    assert created["name"] == "Document Manager"

    list_response = client.get("/api/v1/agent-specifications")
    assert list_response.status_code == 200
    assert len(list_response.json()["items"]) == 1
    assert list_response.json()["items"][0]["id"] == created["id"]


def test_get_agent_specification(client):
    create_response = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    )
    specification_id = create_response.json()["id"]

    response = client.get(f"/api/v1/agent-specifications/{specification_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Document Manager"


def test_update_agent_specification(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()
    updated_payload = valid_payload()
    updated_payload["name"] = "Gestor de documentos actualizado"
    updated_payload["goal"] = "Clasificar, etiquetar y recuperar documentos."

    response = client.put(
        f"/api/v1/agent-specifications/{created['id']}",
        json=updated_payload,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Gestor de documentos actualizado"
    assert response.json()["goal"] == "Clasificar, etiquetar y recuperar documentos."


def test_duplicate_agent_specification(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/duplicate"
    )
    assert response.status_code == 201
    duplicate = response.json()
    assert duplicate["id"] != created["id"]
    assert duplicate["name"] == "Document Manager (copia 2)"
    assert duplicate["goal"] == created["goal"]

    second_response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/duplicate"
    )
    assert second_response.status_code == 201
    assert second_response.json()["name"] == "Document Manager (copia 3)"


def test_update_missing_agent_specification_returns_404(client):
    response = client.put(
        "/api/v1/agent-specifications/99999", json=valid_payload()
    )
    assert response.status_code == 404


def test_get_missing_agent_specification_returns_404(client):
    response = client.get("/api/v1/agent-specifications/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Agent specification not found."


def test_dry_run_creates_simulation_without_external_actions(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Clasificar las facturas recibidas esta semana."},
    )
    assert response.status_code == 201
    execution = response.json()
    assert execution["agent_specification_id"] == created["id"]
    assert execution["status"] == "simulated"
    assert execution["planned_actions"]
    assert all(action["will_execute"] is False for action in execution["planned_actions"])
    assert execution["result"]["external_actions_executed"] == 0
    assert execution["result"]["approval_required_before_real_execution"] is True


@pytest.mark.parametrize(
    ("task", "expected_action"),
    [
        ("Organizá mis facturas por proveedor y mes", "extract_invoice_fields"),
        ("Encontrá contratos que vencen en 30 días", "inspect_contract_dates"),
        ("Detectá documentos duplicados", "compare_document_candidates"),
        ("Organizá mis documentos por categoría", "classify_documents"),
    ],
)
def test_dry_run_generates_task_specific_local_plan(client, task, expected_action):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()
    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": task},
    )
    assert response.status_code == 201
    execution = response.json()
    action_ids = [action["id"] for action in execution["planned_actions"]]
    assert expected_action in action_ids
    assert execution["result"]["planning_method"] == "local_rules_v1"
    assert execution["result"]["external_actions_executed"] == 0
    assert all(action["will_execute"] is False for action in execution["planned_actions"])


def test_list_agent_executions(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()
    client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Revisar los documentos recibidos."},
    )

    response = client.get(
        f"/api/v1/agent-specifications/{created['id']}/executions"
    )
    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["status"] == "simulated"


def test_dry_run_validates_input_and_agent_existence(client):
    short_input = client.post(
        "/api/v1/agent-specifications/99999/dry-runs",
        json={"input_text": ""},
    )
    assert short_input.status_code == 422

    missing_agent = client.post(
        "/api/v1/agent-specifications/99999/dry-runs",
        json={"input_text": "Procesar los documentos pendientes."},
    )
    assert missing_agent.status_code == 404


def test_dry_run_uses_configured_agent_inputs(client):
    payload = valid_payload()
    payload["inputs"] = [
        {"name": "facturas", "description": "Facturas recibidas"},
        {"name": "proveedores", "description": "Datos de proveedores"},
    ]
    created = client.post("/api/v1/agent-specifications", json=payload).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Organizá las facturas por proveedor."},
    )
    assert response.status_code == 201
    actions = response.json()["planned_actions"]
    input_check = next(action for action in actions if action["id"] == "check_agent_inputs")
    assert "facturas" in input_check["description"]
    assert "proveedores" in input_check["description"]


def test_dry_run_can_combine_multiple_task_types(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Revisá contratos y facturas, detectá duplicados y organizá los documentos."},
    )
    assert response.status_code == 201
    action_ids = [action["id"] for action in response.json()["planned_actions"]]
    assert "inspect_contract_dates" in action_ids
    assert "extract_invoice_fields" in action_ids
    assert "compare_document_candidates" in action_ids
    assert "classify_documents" in action_ids
    assert all(action["will_execute"] is False for action in response.json()["planned_actions"])

def test_dry_run_marks_required_tool_as_not_authorized(client):
    created = client.post(
        "/api/v1/agent-specifications", json=valid_payload()
    ).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Clasificar los documentos recibidos."},
    )
    assert response.status_code == 201
    action = next(
        item for item in response.json()["planned_actions"]
        if item["id"] == "classify_documents"
    )
    assert action["required_tool"] == "documents.read"
    assert action["tool_authorized"] is False
    assert action["execution_status"] == "tool_not_authorized"
    assert action["will_execute"] is False


def test_dry_run_distinguishes_authorized_tool_from_live_integration(client):
    payload = valid_payload()
    payload["tools"] = ["documents.read"]
    created = client.post("/api/v1/agent-specifications", json=payload).json()

    response = client.post(
        f"/api/v1/agent-specifications/{created['id']}/dry-runs",
        json={"input_text": "Clasificar los documentos recibidos."},
    )
    assert response.status_code == 201
    action = next(
        item for item in response.json()["planned_actions"]
        if item["id"] == "classify_documents"
    )
    assert action["tool_authorized"] is True
    assert action["execution_status"] == "authorized_but_not_implemented"
    assert action["will_execute"] is False
    assert response.json()["result"]["external_actions_executed"] == 0

def test_tool_catalog_exposes_only_disabled_read_only_capabilities(client):
    response = client.get("/api/v1/tools")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    tool = payload["items"][0]
    assert tool["id"] == "documents.read"
    assert tool["permission_level"] == "read_only"
    assert tool["implementation_status"] == "not_implemented"
    assert tool["enabled"] is False
    assert "no ejecutan acciones" in payload["notice"]

