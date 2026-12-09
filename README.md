# InmoPilot

**Marketing operations para inmobiliarias.** Planifica campañas, ordena borradores, valida información y convierte conversaciones en oportunidades comerciales.

Primera implementación: Inmobiliaria Restrepo (Colombia).

## Aplicación web

La interfaz está construida con Next.js, React, TypeScript, HTML semántico y CSS responsive. Puede exportarse como sitio estático para GitHub Pages.

- Marca del producto: **InmoPilot**.
- Conversión prioritaria: conversaciones por WhatsApp.
- Presupuestos en COP, definidos por campaña.
- Aprobación humana obligatoria antes de cualquier activación.
- Guía de onboarding de cinco pasos, opcional y saltable.
- En modo GitHub Pages, los borradores de demostración se guardan en el navegador del usuario.

## Publicar en GitHub Pages

El workflow `.github/workflows/pages.yml` compila la interfaz y publica el contenido estático de `apps/web/out`.

1. En el repositorio, abre **Settings → Pages**.
2. En **Build and deployment**, selecciona **Deploy from a branch / GitHub Actions** (según la opción que muestre GitHub).
3. Si GitHub solicita configurar Pages, autoriza el workflow.
4. En **Actions**, revisa el flujo **Deploy InmoPilot to GitHub Pages**.
5. Cuando finalice correctamente, abre la URL que muestra el deployment.

La URL esperada para este repositorio es `https://tomardosama.github.io/AutoMarketing/`.

> Nota de disponibilidad: GitHub Pages para repositorios privados depende del plan de GitHub. Si la cuenta no tiene Pages habilitado para repositorios privados, habrá que hacer público el repositorio o usar otro hosting estático. No cambies la visibilidad sin revisar antes qué información contiene el repositorio.

## Arquitectura

- `apps/web`: aplicación Next.js exportable como sitio estático.
- `apps/api`: API FastAPI para persistencia compartida y futura integración.
- `docs`: estrategia, arquitectura, preparación de Meta y roadmap.

**Importante:** GitHub Pages solo aloja archivos estáticos. No ejecuta FastAPI ni SQLite. En Pages, la interfaz funciona en modo de vista previa y conserva los borradores en el almacenamiento local del navegador. Para colaboración entre usuarios, autenticación, CRM e integración con Meta, la API deberá desplegarse en un servicio backend independiente y configurarse mediante `NEXT_PUBLIC_API_URL`.

## Seguridad y estado de Meta

La integración con Meta permanece desactivada. No hay publicación automática ni gasto publicitario. No incluyas tokens, claves ni contraseñas en el repositorio o en el navegador.

Consulta `docs/GETTING_STARTED.md`, `docs/ARCHITECTURE.md` y `docs/META_READINESS.md` para ampliar la información.
