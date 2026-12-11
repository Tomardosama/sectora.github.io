# Sectora Studio — inicio local

## Requisitos

- Python 3.12 o superior.
- Node.js 22 o superior para la interfaz.
- Git.
- Opcional: Docker Desktop y Docker Compose.

## Backend FastAPI

Desde la raíz del repositorio:

```powershell
cd apps/api
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./data/inmopilot.db"
python -m uvicorn app.main:app --reload --port 8000
```

La API estará en `http://localhost:8000`. La documentación interactiva está en `http://localhost:8000/docs` y el esquema OpenAPI en `http://localhost:8000/openapi.json`.

La carpeta `apps/api/data` se crea automáticamente para la base local.

## Frontend

Abre una segunda terminal en la raíz:

```powershell
cd apps/web
npm install
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
npm run dev
```

Abre `http://localhost:3000`. La interfaz consulta la API local; si no se configura la API, se mantiene en modo demostración local del navegador.

## Docker (solo API)

Desde la raíz:

```powershell
docker compose up --build
```

El contenedor expone la API en el puerto 8000 y conserva SQLite en un volumen Docker llamado `inmopilot_data`.

Para detenerlo:

```powershell
docker compose down
```

Para detenerlo y borrar también la base persistida (acción destructiva):

```powershell
docker compose down -v
```

## Pruebas

Desde `apps/api` con el entorno virtual activo:

```powershell
python -m pytest -q
```

## Importante

Studio ya incluye login con cookie `HttpOnly` + CSRF, organizaciones, roles, aislamiento de datos entre inmobiliarias, recuperación de contraseña y soporte de PostgreSQL. Para ponerlo en un servidor con HTTPS, ver [`deploy/README.md`](../../deploy/README.md).

La primera persona que se registra crea la organización dueña. Para generar borradores con agentes, levanta también el engine en el puerto 8001 (ver el README de la raíz).
