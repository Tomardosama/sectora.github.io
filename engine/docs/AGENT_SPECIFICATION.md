# Agent Specification v0.1

La especificación es el contrato entre el intake, el builder, el validador y el runtime.

Campos iniciales:
- `name`: nombre legible.
- `description`: propósito del agente.
- `goal`: resultado que debe producir.
- `inputs`: datos requeridos.
- `tools`: herramientas autorizadas.
- `autonomy_level`: assisted, supervised o bounded_autonomous.
- `approval_required`: si requiere aprobación humana antes de acciones.
- `success_criteria`: condiciones verificables de éxito.

Reglas iniciales:
1. Rechazar campos desconocidos.
2. Exigir nombre, descripción y objetivo.
3. No habilitar herramientas por defecto.
4. No permitir autonomía sin herramientas explícitamente declaradas.
5. La validación de este esquema no equivale a una revisión de seguridad completa.
