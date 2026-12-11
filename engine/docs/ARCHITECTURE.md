# Arquitectura inicial

## Principio
Agent Factory no debe ejecutar código arbitrario generado por un modelo. El MVP compone agentes a partir de componentes y herramientas aprobados. La generación de código, si se incorpora más adelante, requiere pruebas, revisión y controles de despliegue.

## Capas previstas
- Experience: aplicación web, intake conversacional/audio, catálogo y panel.
- Intelligence: análisis del problema, diseño de especificación y validación.
- Builder: composición de componentes reutilizables.
- Runtime: ejecución aislada, límites, aprobaciones y registro.
- Platform: organizaciones, usuarios, permisos, persistencia, facturación y observabilidad.

## Separación de conceptos
- Agent Definition: plantilla o definición reutilizable.
- Agent Instance: configuración perteneciente a una organización.
- Agent Execution: una ejecución concreta de una instancia.

## Autonomía
- L1 Assisted: propone, no ejecuta acciones externas.
- L2 Supervised: solicita aprobación antes de ejecutar acciones sensibles.
- L3 Bounded autonomous: ejecuta únicamente herramientas y operaciones autorizadas.

Los permisos deben validarse en el backend, no depender solamente de instrucciones del prompt.

## Estado actual
Solo se implementó una API de salud y una validación estructural inicial. No hay runtime, base de datos, autenticación ni integración con modelos todavía.
