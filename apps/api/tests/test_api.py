from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_valid_agent_specification():
    payload = {
        "name": "Document Manager",
        "description": "Organiza documentos de una empresa.",
        "goal": "Clasificar y recuperar documentos con trazabilidad.",
        "autonomy_level": "supervised",
        "approval_required": True,
        "tools": [],
        "success_criteria": ["Clasificación devuelta al usuario"],
    }
    response = client.post("/api/v1/agent-specifications/validate", json=payload)
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_autonomous_requires_explicit_tool():
    payload = {
        "name": "Document Manager",
        "description": "Organiza documentos.",
        "goal": "Clasificar documentos.",
        "autonomy_level": "bounded_autonomous",
        "approval_required": False,
        "tools": [],
    }
    response = client.post("/api/v1/agent-specifications/validate", json=payload)
    assert response.status_code == 422
