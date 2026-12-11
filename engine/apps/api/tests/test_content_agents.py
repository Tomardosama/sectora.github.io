import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "local")
    monkeypatch.delenv("ENGINE_API_KEY", raising=False)
    with TestClient(app) as test_client:
        yield test_client


def brief(**overrides):
    data = {
        "campaign_type": "property_sale",
        "zones": ["Envigado"],
        "property_context": "Apartamento de 82 m², 3 habitaciones, balcón con vista. Precio USD 145.000",
        "whatsapp_number": "+573001234567",
    }
    data.update(overrides)
    return {"brief": data}


def test_catalog_lists_three_supervised_agents_without_tools(client):
    items = client.get("/api/v1/content-agents").json()["items"]
    assert {item["id"] for item in items} == {"ficha_propiedad", "guion_video", "respuesta_consulta"}
    for item in items:
        assert item["tools"] == []
        assert item["approval_required"] is True
        assert item["autonomy_level"] in ("assisted", "supervised")


def test_listing_uses_only_given_facts(client):
    response = client.post("/api/v1/content-agents/ficha_propiedad/generate", json=brief())
    assert response.status_code == 200
    body = response.json()
    assert body["method"] == "local_template"
    assert body["approval_required"] is True
    output = body["output"]
    assert output["headline"] == "Propiedad en venta en Envigado"
    assert "82 m²" in output["primary_text"]
    assert "USD 145.000" in output["primary_text"]  # los números no se cortan
    assert "+573001234567" in output["primary_text"]
    assert output["missing_information"] == []
    assert len(output["headline"]) <= 80


def test_listing_reports_missing_data_instead_of_inventing(client):
    output = client.post(
        "/api/v1/content-agents/ficha_propiedad/generate",
        json=brief(property_context="Casa luminosa con jardín"),
    ).json()["output"]
    assert "precio" in output["missing_information"]
    assert "área o metros cuadrados" in output["missing_information"]
    assert "$" not in output["primary_text"]


def test_listing_flags_discriminatory_wording(client):
    output = client.post(
        "/api/v1/content-agents/ficha_propiedad/generate",
        json=brief(property_context="Apartamento de 60 m2, solo para parejas, sin niños"),
    ).json()["output"]
    assert any("discriminatoria" in note for note in output["compliance_notes"])


def test_video_script_covers_thirty_seconds_in_order(client):
    output = client.post("/api/v1/content-agents/guion_video/generate", json=brief()).json()["output"]
    scenes = output["scenes"]
    assert scenes[0]["start_s"] == 0
    assert scenes[-1]["end_s"] == 30
    for previous, current in zip(scenes, scenes[1:]):
        assert previous["end_s"] == current["start_s"]


def test_inquiry_reply_answers_known_price_and_defers_unknown(client):
    output = client.post(
        "/api/v1/content-agents/respuesta_consulta/generate",
        json=brief(inquiry="Hola, ¿cuánto cuesta? ¿Aceptan mascotas?"),
    ).json()["output"]
    assert "145.000" in output["reply"]
    assert output["needs_human"] is True
    assert "mascotas" in output["missing_information"]
    assert "visita" in output["reply"]


def test_inquiry_reply_requires_message(client):
    response = client.post("/api/v1/content-agents/respuesta_consulta/generate", json=brief())
    assert response.status_code == 422


def test_unknown_agent_returns_404(client):
    assert client.post("/api/v1/content-agents/no_existe/generate", json=brief()).status_code == 404


def test_engine_key_is_enforced_when_configured(client, monkeypatch):
    monkeypatch.setenv("ENGINE_API_KEY", "clave-de-prueba")
    url = "/api/v1/content-agents/ficha_propiedad/generate"
    assert client.post(url, json=brief()).status_code == 401
    assert client.post(url, json=brief(), headers={"X-Engine-Key": "otra"}).status_code == 401
    assert client.post(url, json=brief(), headers={"X-Engine-Key": "clave-de-prueba"}).status_code == 200
