# Sectora Studio — arquitectura técnica

## Componentes

- **Frontend:** Next.js, React, TypeScript, HTML semántico y CSS responsive.
- **API:** FastAPI (Python), validación con Pydantic y documentación OpenAPI.
- **Persistencia:** SQLAlchemy 2.x con SQLite en desarrollo y etapa inicial.
- **Contenedores:** Docker para ejecutar el backend con un volumen persistente.

## Flujo de datos

El navegador envía solicitudes HTTP/JSON a FastAPI. FastAPI valida los datos, aplica las reglas de negocio y consulta SQLAlchemy. El motor SQL accede a SQLite en el mismo host del backend. El navegador nunca accede directamente al archivo de base de datos.

## Modelo inicial

### campaign_drafts
Campañas con objetivo, tipo, presupuesto, duración, WhatsApp, zonas, contexto, texto, titular y estado.

### campaign_activities
Historial de eventos por campaña: creación, edición, solicitud de revisión y decisión de revisión. Los eventos se asocian mediante una clave foránea y se eliminan en cascada si se elimina una campaña.

## Estados del flujo

- `draft`: borrador editable.
- `pending_review`: espera revisión humana.
- `approved`: aprobada por una persona; no significa publicada.
- `changes_requested`: requiere cambios y puede editarse nuevamente.

No existe endpoint de publicación. La integración Meta permanece desactivada.

## Decisiones de persistencia

- La URL de base de datos se configura mediante `DATABASE_URL`.
- En SQLite se habilitan claves foráneas y timeout de bloqueo.
- En contenedor, el archivo debe residir en un volumen persistente. No guardar la base en el filesystem efímero del contenedor.
- No montar un archivo SQLite compartido entre varias máquinas ni escalar múltiples instancias de API contra el mismo archivo.
- SQLite serializa escrituras. Si el producto pasa a múltiples equipos activos, varias instancias o escritura concurrente alta, migrar a PostgreSQL.

## Seguridad y límites actuales

Esta etapa no implementa autenticación de usuarios, aislamiento multi-tenant ni autorización por organización. Por eso no se debe exponer públicamente ni almacenar datos reales de clientes hasta incorporar identidad, permisos y auditoría de acceso.

Las decisiones de revisión están deshabilitadas si no se configura `REVIEW_ACTION_TOKEN`. Este token es un control provisional de entorno, no sustituye un sistema de usuarios y roles. No compartirlo en el frontend ni guardarlo en Git.

CORS debe restringirse a los dominios reales. Los secretos de Meta solo vivirán en el backend como variables secretas, nunca en el navegador o repositorio.

## Próxima evolución

1. Autenticación con sesiones seguras o tokens de corta duración.
2. Organizaciones, membresías y roles (owner, admin, editor, reviewer).
3. Aislamiento de registros por organización.
4. Migraciones versionadas con Alembic.
5. PostgreSQL antes de alta concurrencia o despliegue horizontal.
6. Integración Meta en modo lectura y luego publicación con aprobación explícita.
