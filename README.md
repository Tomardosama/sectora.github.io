# AutoMarketing

Plataforma de operaciones de marketing para inmobiliarias: planificacion, borradores de campanas, validacion, aprobacion humana y seguimiento. Primera vertical: Inmobiliaria Restrepo (Colombia).

> Estado inicial: MVP de planificacion y borradores. La integracion con Meta permanece desactivada hasta configurar credenciales y permisos. No existe ninguna ruta de publicacion automatica.

## Principios
- WhatsApp como conversion principal.
- Presupuestos expresados en COP y definidos por campana.
- Aprobacion humana obligatoria antes de cualquier activacion.
- Secretos solo en variables de entorno; nunca en Git ni en el chat.
- Campanas de vivienda sujetas a revision de politicas y categoria especial aplicable.

## Estructura
- `apps/api`: API FastAPI, validacion y pruebas.
- `apps/web`: panel Next.js en espanol.
- `docs`: arquitectura, puesta en marcha, seguridad y roadmap.

Consulta `docs/GETTING_STARTED.md` para ejecutar localmente.