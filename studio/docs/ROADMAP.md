# Roadmap de Sectora Studio

## Etapa 1 — Base funcional
- [x] Interfaz (ex InmoPilot) y onboarding opcional.
- [x] API FastAPI y persistencia SQLAlchemy/SQLite.
- [x] CRUD controlado de borradores.
- [x] Estados de revisión separados de publicación.
- [x] Historial de actividad por campaña.
- [x] Resumen de campañas y presupuesto desde la base.
- [x] Dockerfile y volumen local persistente.
- [x] Verificar CI del último commit y build completo.

## Etapa 2 — Identidad y seguridad (bloqueante para piloto externo)
- [x] Login con sesiones que vencen y se revocan al salir.
- [x] Recuperación de contraseña (por correo con SMTP o con enlace generado por un admin) y cambio de contraseña.
- [x] Organizaciones y membresías.
- [x] Roles owner/admin/editor/reviewer.
- [x] Aislamiento de registros por organización en cada consulta.
- [x] Rate limiting de login y registro de accesos.
- [x] Sesión en cookie HttpOnly + token CSRF.
- [x] PostgreSQL y despliegue en un servidor con HTTPS (`deploy/`).
- [x] Tests de autorización y aislamiento.

## Etapa 2b — Agentes de contenido (engine)
- [x] Ficha de propiedad, guion de video de 30 s y respuesta a consultas.
- [x] Studio genera borradores con agentes; siempre pasan por revisión humana.
- [x] Los agentes no inventan datos: marcan lo que falta y frases riesgosas en avisos de vivienda.
- [ ] Medir uso por organización (base para cobrar por plan).

## Etapa 3 — Operación comercial
- [ ] Gestión de leads y etapas del embudo.
- [ ] Registro de conversaciones, calificación y visitas.
- [ ] Reportes de inversión, CPL y calidad comercial.
- [ ] Importación/exportación y backups.

## Etapa 4 — Integraciones
- [ ] Meta en modo lectura con permisos mínimos.
- [ ] Validación de políticas y categoría especial de vivienda.
- [ ] Flujo de aprobación con identidad del responsable.
- [ ] Publicación con confirmación humana y trazabilidad.
- [ ] WhatsApp y CRM.

## Etapa 5 — Escala
- [ ] Migración Alembic.
- [x] PostgreSQL (con CI contra PostgreSQL 16).
- [ ] Colas para tareas lentas y webhooks.
- [ ] Observabilidad, alertas y recuperación ante fallos.
