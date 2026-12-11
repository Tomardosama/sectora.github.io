# Sectora

**Agentes de IA para el marketing de inmobiliarias, con revisión humana.**

Sectora crea el contenido de una inmobiliaria (fichas de propiedad, guiones de video corto y publicaciones) y atiende a sus interesados. Un equipo de agentes de IA hace el trabajo pesado y una persona lo revisa antes de que salga.

Este repositorio reúne todo lo que hace funcionar ese servicio.

## Estructura

| Carpeta | Qué es | Origen |
|---|---|---|
| [`site/`](site/) | Landing pública con servicio, ejemplos, precios y CRM liviano en el navegador. HTML estático. | Sitio `latest/` de Sectora |
| [`studio/`](studio/) | **Sectora Studio**: portal donde se planifican campañas, se revisan borradores y el cliente aprueba antes de publicar. FastAPI + Next.js. | Repo `AutoMarketing` (InmoPilot), con historial completo |
| [`engine/`](engine/) | **Motor de agentes**: define agentes con especificaciones estructuradas, niveles de autonomía (L1–L3), catálogo de herramientas autorizadas y simulación segura (dry-run). FastAPI + Next.js. | Repo `agent-factory`, con historial completo |
| [`brand/`](brand/) | Logo final, propuestas de logo y piezas para redes. | Sectora |
| `_archivo/` | Versiones anteriores del sitio, zips y exportaciones de contactos. **Solo local: está en `.gitignore` y nunca se sube.** | Sectora |

## Cómo encajan

```
 Inmobiliaria ──► site/ (diagnóstico gratis, piloto, planes)
                       │
                       ▼
               studio/  Sectora Studio
               campañas · borradores · revisión humana · aprobación
                       ▲
                       │ borradores generados
               engine/  agentes: fichas · guiones de video · respuestas a consultas
```

- `engine/` produce borradores; **nunca publica solo**. Toda salida pasa por la revisión de `studio/`.
- `studio/` es el sistema de registro: qué se pidió, quién lo aprobó y qué se publicó.
- `site/` vende el servicio y lleva al diagnóstico gratis por WhatsApp.

## Ejecutar localmente

Cada aplicación conserva sus propias instrucciones:

- Studio: [`studio/README.md`](studio/README.md) y [`studio/docs/GETTING_STARTED.md`](studio/docs/GETTING_STARTED.md)
- Engine: [`engine/README.md`](engine/README.md)
- Sitio: abrir [`site/index.html`](site/index.html) en el navegador.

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

## Estado

- Studio y Engine son MVP técnicos. **Studio todavía no tiene login ni aislamiento por cliente**: no cargar datos reales de clientes hasta completar la etapa 2 de [`studio/docs/ROADMAP.md`](studio/docs/ROADMAP.md).
- Engine no ejecuta acciones externas: solo especificaciones y simulaciones.
