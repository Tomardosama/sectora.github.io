# Sectora

**Contenido B2B con inteligencia artificial: estrategia, velocidad y criterio humano.**

Sectora produce el contenido que una marca necesita (artículos, video corto, carruseles, newsletters y más) con agentes de IA que hacen el trabajo pesado y una persona que revisa todo antes de publicarlo. Su primer vertical con producto propio son las inmobiliarias, a través de Sectora Studio.

Este repositorio reúne todo lo que hace funcionar ese servicio.

## Estructura

| Carpeta | Qué es | Origen |
|---|---|---|
| [`site/`](site/) | Sitio web público: servicios, proceso, formatos y contacto por WhatsApp. HTML estático sobre la plantilla Spectral (HTML5 UP). Incluye un CRM liviano en el navegador. Ver [`site/README.md`](site/README.md). | Sitio de Sectora en GitHub (30/11) |
| [`studio/`](studio/) | **Sectora Studio**: portal donde se planifican campañas, se revisan borradores y el cliente aprueba antes de publicar. FastAPI + Next.js. | Repo `AutoMarketing` (InmoPilot), con historial completo |
| [`engine/`](engine/) | **Motor de agentes**: define agentes con especificaciones estructuradas, niveles de autonomía (L1–L3), catálogo de herramientas autorizadas y simulación segura (dry-run). FastAPI + Next.js. | Repo `agent-factory`, con historial completo |
| [`brand/`](brand/) | Logo final, propuestas de logo y piezas para redes. | Sectora |
| `_archivo/` | Versiones anteriores del sitio, zips y exportaciones de contactos. **Solo local: está en `.gitignore` y nunca se sube.** | Sectora |

## Cómo encajan

```
 Cliente ──► site/ (servicios, demo, contacto por WhatsApp)
                  │
                  ▼
          studio/  Sectora Studio
          campañas · borradores · revisión humana · aprobación
                  ▲
                  │ borradores generados
          engine/  agentes de contenido (fichas, guiones, respuestas a consultas…)
```

- `engine/` produce borradores; **nunca publica solo**. Toda salida pasa por la revisión de `studio/`.
- `studio/` es el sistema de registro: qué se pidió, quién lo aprobó y qué se publicó.
- `site/` vende el servicio y lleva al contacto por WhatsApp.

## Datos privados

Las bases de datos (`*.db`, `studio/apps/api/data/`), los `.env` y `_archivo/` (que incluye contactos) **quedan solo en la máquina local**. Están en `.gitignore` y no deben subirse nunca. En producción, la conexión a la base se configura por variable de entorno (`DATABASE_URL`).

## Ejecutar localmente

Cada aplicación conserva sus propias instrucciones:

- Sitio: abrir [`site/index.html`](site/index.html) en el navegador.
- Studio: [`studio/README.md`](studio/README.md) y [`studio/docs/GETTING_STARTED.md`](studio/docs/GETTING_STARTED.md)
- Engine: [`engine/README.md`](engine/README.md)

Resumen (PowerShell, desde la raíz del repo):

```powershell
# Studio API (puerto 8000)
cd studio/apps/api
py -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///./data/inmopilot.db"
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Engine API (puerto 8001, para no chocar con Studio)
cd engine
py -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install -r apps/api/requirements-dev.txt
cd apps/api; python -m uvicorn app.main:app --reload --port 8001
```

## CI y publicación

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml): tests de Studio API, build de Studio web y tests de Engine API.
- [`.github/workflows/pages.yml`](.github/workflows/pages.yml): publica `site/` en la raíz de GitHub Pages y la demo estática de Studio en `/studio/`.
- **Requisito:** en GitHub, *Settings → Pages → Source* debe estar en **GitHub Actions**. Si queda en "Deploy from a branch", al unir esta estructura a `main` el sitio deja de verse, porque ya no está en la raíz.

## Estado

- Studio tiene login con cookie `HttpOnly` + CSRF, organizaciones, roles (dueño, admin, edición, revisión), datos separados por organización, recuperación de contraseña y PostgreSQL. Para desplegarlo en un servidor con HTTPS: [`deploy/README.md`](deploy/README.md).
- Engine expone 3 agentes de contenido (ficha de propiedad, guion de video y respuesta a consultas). Studio los usa para crear borradores; nada se publica ni se envía sin revisión humana. `AI_PROVIDER=local` usa plantillas sin IA; `AI_PROVIDER=openai` usa el modelo de `OPENAI_MODEL`.
- Engine no ejecuta acciones externas.
