# Puesta en marcha

Requisitos: Python 3.11+, Node.js 20+, npm.

## API
```powershell
cd apps/api
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Verificar http://127.0.0.1:8000/health y /docs.

## Panel (segunda terminal)
```powershell
cd apps/web
npm install
npm run dev
```
Abrir http://localhost:3000.

La API guarda borradores en SQLite. La integración Meta no está implementada ni publica anuncios. Copiar `.env.example` a `apps/api/.env` solo si se necesitan ajustes; nunca subir secretos.
