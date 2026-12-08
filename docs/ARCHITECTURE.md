# Arquitectura

- Web: Next.js App Router + TypeScript.
- API: FastAPI + Pydantic.
- Persistencia MVP: SQLite/SQLAlchemy.
- Integración Meta aislada y desactivada.

Antes de multi-cliente: PostgreSQL, autenticación, roles, auditoría y almacenamiento de activos. Los secretos viven solo en variables de entorno o secret manager. La API actual no crea ni activa anuncios en Meta. Toda futura activación requiere aprobación humana explícita.
