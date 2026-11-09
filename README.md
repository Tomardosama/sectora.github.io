# Agent Factory

Fundación técnica inicial del MVP B2B de Agent Factory.

## Estado
Esta es una base de proyecto (scaffold), no un producto terminado. Incluye:
- API inicial en Python + FastAPI.
- Esquema estructurado `Agent Specification`.
- Validación básica de especificaciones.
- Interfaz web inicial en Next.js.
- Pruebas automatizadas para la API.
- Variables de entorno de ejemplo y documentación.

## Requisitos
- Python 3.11+
- Node.js 20+
- npm
- Git

## Ejecutar el backend

Desde la carpeta raíz:

```bash
cd apps/api
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000  
Documentación interactiva: http://127.0.0.1:8000/docs

## Configurar el proveedor de IA

El intake utiliza OpenAI Responses API con salida estructurada validada por Pydantic.

1. Copiá `apps/api/.env.example` como `apps/api/.env`.
2. Completá `OPENAI_API_KEY` con tu clave de API y `OPENAI_MODEL` con un modelo habilitado para tu proyecto.
3. Instalá las dependencias del backend con `python -m pip install -r apps/api/requirements.txt`.
4. Reiniciá Uvicorn.

La clave real debe permanecer en `.env`, que está excluido de Git. No la pegues en el código, en el frontend ni en GitHub. La generación con IA no se ejecuta si falta la configuración: la API devuelve un error explícito. El modelo propone una especificación; las herramientas quedan vacías y la autonomía permanece supervisada hasta que exista un sistema de permisos implementado en backend.

## Ejecutar el frontend

En otra terminal:

```bash
cd apps/web
npm install
npm run dev
```

Web: http://localhost:3000

## Ejecutar pruebas

Con el entorno virtual del backend activado:

```bash
cd apps/api
pip install -r requirements-dev.txt
pytest
```

## Próximo alcance
1. Persistencia PostgreSQL y migraciones.
2. Organizaciones, usuarios y aislamiento multi-tenant.
3. Intake conversacional y generación asistida de Agent Specifications.
4. Registro de herramientas y permisos en backend.
5. Runtime con aprobaciones, límites y auditoría.

No agregues claves reales al repositorio. Copiá `.env.example` a `.env` y mantené `.env` fuera de Git.
