# Sectora Studio — arquitectura técnica

## Componentes

- **Frontend:** Next.js, React, TypeScript, HTML semántico y CSS responsive.
- **API:** FastAPI (Python), validación con Pydantic y documentación OpenAPI.
- **Persistencia:** SQLAlchemy 2.x con SQLite en desarrollo y etapa inicial.
- **Contenedores:** Docker para ejecutar el backend con un volumen persistente.

## Flujo de datos

El navegador envía solicitudes HTTP/JSON a FastAPI. FastAPI valida los datos, aplica las reglas de negocio y consulta SQLAlchemy. El motor SQL accede a SQLite en el mismo host del backend. El navegador nunca accede directamente al archivo de base de datos.

## Modelo de datos

### Identidad y acceso
- `organizations`: cada inmobiliaria cliente (nombre, país, moneda).
- `users`: personas con correo único y contraseña guardada con scrypt (sal aleatoria por usuario; nunca en texto plano).
- `memberships`: relación usuario ↔ organización con un rol: `owner`, `admin`, `editor` o `reviewer`.
- `auth_sessions`: sesiones con vencimiento (`SESSION_TTL_HOURS`, 72 h por defecto). Solo se guarda el SHA-256 del token; cerrar sesión la revoca.
- `access_logs`: registro de accesos (registro, login correcto, fallido, bloqueado y cierre de sesión).

### Campañas
- `campaign_drafts`: campañas con organización, autor, origen (`manual` o `agent:<id>`), salida completa del agente, objetivo, tipo, presupuesto, duración, WhatsApp, zonas, contexto, texto, titular y estado.
- `campaign_activities`: historial por campaña (creación, generación por agente, datos faltantes, edición, solicitud y decisión de revisión), con quién lo hizo.

## Acceso y permisos

- Toda ruta de datos exige `Authorization: Bearer <token>` y filtra por la organización activa. Una campaña de otra organización responde 404, igual que una inexistente.
- `X-Organization-Id` elige la organización activa cuando una persona pertenece a varias; si no se envía, se usa la primera.
- El primer registro crea la organización dueña y adopta los borradores creados antes del login. Después el registro queda cerrado salvo `ALLOW_SIGNUP=true`; el resto del equipo lo agrega un `owner` o `admin`.
- Login: 5 intentos fallidos por correo e IP bloquean 15 minutos. Los errores no revelan si el correo existe.

| Acción | owner | admin | editor | reviewer |
|---|:-:|:-:|:-:|:-:|
| Ver campañas y actividad | ✓ | ✓ | ✓ | ✓ |
| Crear, generar con agentes y editar borradores | ✓ | ✓ | ✓ | |
| Aprobar o devolver campañas | ✓ | ✓ | | ✓ |
| Agregar o quitar personas del equipo | ✓ | ✓ | | |

## Motor de agentes

`POST /api/campaigns/generate` envía un brief al motor (`engine/`, `ENGINE_URL`) y guarda la respuesta como borrador en estado `draft`, con un evento `generated` y, si faltan datos, un evento `missing_information`. `POST /api/inquiries/suggest-reply` devuelve una respuesta sugerida a una consulta y **no la guarda**, porque puede contener datos personales del interesado. Si el motor define `ENGINE_API_KEY`, Studio envía la misma clave en `X-Engine-Key`.

Los agentes nunca publican ni envían mensajes: toda salida pasa por revisión humana.

## Estados del flujo

- `draft`: borrador editable.
- `pending_review`: espera revisión humana.
- `approved`: aprobada por una persona; no significa publicada.
- `changes_requested`: requiere cambios y puede editarse nuevamente.

No existe endpoint de publicación. La integración Meta permanece desactivada.

## Decisiones de persistencia

- La URL de base de datos se configura mediante `DATABASE_URL`. La base es privada: nunca se sube al repositorio.
- Al iniciar, la API crea las tablas nuevas y agrega a `campaign_drafts` las columnas que falten (`upgrade_schema`), sin borrar datos.
- En SQLite se habilitan claves foráneas y timeout de bloqueo.
- En contenedor, el archivo debe residir en un volumen persistente. No guardar la base en el filesystem efímero del contenedor.
- SQLite serializa escrituras. Si el producto pasa a múltiples equipos activos, varias instancias o escritura concurrente alta, migrar a PostgreSQL.

## Seguridad y límites actuales

- El token de sesión vive en el navegador (`localStorage`). Antes de abrir el producto a clientes externos conviene pasar a cookies `HttpOnly` con protección CSRF.
- El límite de intentos de login vive en memoria: se reinicia con la API y no se comparte entre instancias.
- No hay recuperación de contraseña por correo todavía; un `owner` o `admin` puede volver a agregar a la persona.
- CORS debe restringirse a los dominios reales. Los secretos de Meta y de IA solo viven en el backend como variables secretas, nunca en el navegador o repositorio.

## Próxima evolución

1. Cookies `HttpOnly` + CSRF y recuperación de contraseña.
2. Migraciones versionadas con Alembic.
3. PostgreSQL administrado antes de alta concurrencia o despliegue horizontal.
4. Leads, etapas del embudo y reportes (etapa 3 del roadmap).
5. Integración Meta en modo lectura y luego publicación con aprobación explícita.
