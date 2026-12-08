from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def data(): return {"name":"Apartamento Envigado","campaign_type":"property_sale","budget_cop":250000,"duration_days":7,"whatsapp_number":"+573001234567","zones":["Envigado","Sabaneta"],"property_context":"Apartamento de dos habitaciones.","primary_text":"Conoce esta oportunidad inmobiliaria. Escríbenos por WhatsApp para recibir información y coordinar una visita.","headline":"Conoce esta propiedad"}
def test_health(): assert client.get("/health").json()["status"]=="ok"
def test_meta_disabled(): assert client.get("/api/meta/status").json()["connected"] is False
def test_create_and_review():
 r=client.post("/api/campaigns/drafts",json=data()); assert r.status_code==201; draft=r.json(); assert draft["zones"]==["Envigado","Sabaneta"]
 review=client.post(f"/api/campaigns/{draft['id']}/request-review"); assert review.json()["status"]=="pending_review"; assert "no publica" in review.json()["message"]
def test_budget_validation():
 d=data(); d["budget_cop"]=0; assert client.post("/api/campaigns/drafts",json=d).status_code==422
