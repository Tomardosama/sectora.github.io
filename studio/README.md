# Sectora Studio (ex InmoPilot)

**Marketing operations para inmobiliarias.** Planifica campañas, ordena borradores, valida información y convierte conversaciones en oportunidades comerciales.

Primera implementación: Inmobiliaria Restrepo (Colombia).

## Stack

- **Web:** Next.js 15, React 19, TypeScript, HTML5 semántico y CSS3 responsive.
- **API:** FastAPI, Pydantic y SQLAlchemy 2.x.
- **Base de datos:** SQLite en el backend con ruta configurable por `DATABASE_URL`.
- **Contenedores:** Docker y Docker Compose para el backend local.
- **Calidad:** pytest y GitHub Actions.

## Funcionalidad

- Dashboard de campañas y presupuesto.
- Borradores persistidos en base de datos.
- Búsqueda, filtros, edición de borradores y paginación.
- Solicitud de revisión humana y estados explícitos.
- Historial de actividad por campaña.
- Onboarding de cinco pasos, opcional y saltable.
- Meta permanece desactivada; no hay endpoint de publicación.

## Ejecutar localmente

Consulta [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md). Resumen:

```powershell
# Terminal 1 — API desde la raíz
cd apps/api
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./data/inmopilot.db"
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2 — Web desde la raíz
cd apps/web
npm install
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
npm run dev
```

- Web: http://localhost:3000
- API: http://localhost:8000
- Documentación interactiva: http://localhost:8000/docs

También puedes levantar el backend con `docker compose up --build` desde la raíz.

## GitHub Pages

GitHub Pages puede alojar la interfaz estática, pero **no ejecuta FastAPI ni SQLite**. Para usar datos compartidos, la interfaz debe configurarse con `NEXT_PUBLIC_API_URL` apuntando a una API desplegada por separado. En modo Pages sin URL de API, la aplicación funciona como demostración local con datos guardados en el navegador.

## Estado de seguridad

Esta versión es un MVP técnico de desarrollo. Todavía no tiene login, roles ni aislamiento multi-inmobiliaria. **No exponer la API públicamente ni introducir datos reales de clientes** hasta implementar autenticación, autorización y controles de privacidad. El token provisional de revisión no sustituye un sistema de usuarios.

Lee:
- [Arquitectura](docs/ARCHITECTURE.md)
- [Guía de inicio](docs/GETTING_STARTED.md)
- [Despliegue](docs/DEPLOYMENT.md)
- [Onboarding de clientes](docs/ONBOARDING.md)
- [Roadmap](docs/ROADMAP.md)
- [Preparación de Meta](docs/META_READINESS.md)
