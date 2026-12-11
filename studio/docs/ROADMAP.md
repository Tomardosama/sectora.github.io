# Roadmap de Sectora Studio

## Etapa 1 — Base funcional
- [x] Interfaz (ex InmoPilot) y onboarding opcional.
- [x] API FastAPI y persistencia SQLAlchemy/SQLite.
- [x] CRUD controlado de borradores.
- [x] Estados de revisión separados de publicación.
- [x] Historial de actividad por campaña.
- [x] Resumen de campañas y presupuesto desde la base.
- [x] Dockerfile y volumen local persistente.
- [ ] Verificar CI del último commit y build completo.

## Etapa 2 — Identidad y seguridad (bloqueante para piloto externo)
- [ ] Login y recuperación de cuenta.
- [ ] Organizaciones y membresías.
- [ ] Roles owner/admin/editor/reviewer.
- [ ] Aislamiento de registros por organización en cada consulta.
- [ ] Sesiones seguras, CSRF si aplica, rate limiting y registro de accesos.
- [ ] Tests de autorización y aislamiento.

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
- [ ] PostgreSQL administrado.
- [ ] Colas para tareas lentas y webhooks.
- [ ] Observabilidad, alertas y recuperación ante fallos.
