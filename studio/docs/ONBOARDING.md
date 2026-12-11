# Onboarding de Sectora Studio

La interfaz incluye una guía inicial de cinco pasos. Se abre la primera vez que el usuario entra, puede saltarse en cualquier momento y puede volver a abrirse desde el icono de ayuda o desde el enlace "Ver guía rápida".

## Recorrido

1. **Tu espacio:** qué es Sectora Studio y para qué sirve.
2. **Objetivo:** venta, arriendo, captación de propietarios o reconocimiento de marca.
3. **Inversión:** presupuesto y duración por campaña. Se aclara que planificar no equivale a cobrar.
4. **Revisión:** calidad de la información, textos y políticas de anuncios de vivienda.
5. **Control:** revisión humana obligatoria y estado actual de la integración Meta.

## Comportamiento

- El progreso se guarda en memoria mientras el recorrido está abierto.
- Al completar o saltar, se guarda una marca en `localStorage` para no interrumpir visitas futuras.
- La guía puede volver a iniciarse manualmente.
- La guía no solicita datos personales ni permisos publicitarios.
- El texto diferencia explícitamente planificación, revisión y publicación.

## Criterios de UX

- Diálogo accesible con `role="dialog"`, `aria-modal` y título asociado.
- Indicador visual de progreso.
- Acciones Continuar, Volver y Saltar guía.
- Diseño adaptable a móvil y escritorio.
- Respeta `prefers-reduced-motion`.
