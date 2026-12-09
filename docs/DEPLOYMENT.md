# Despliegue: API y base de datos

## Arquitectura elegida

- Frontend: hosting estático o Next.js hosting.
- Backend: servicio Python ejecutando FastAPI/Uvicorn en un contenedor.
- Base: SQLite en un volumen persistente montado en el mismo host que ejecuta FastAPI.

## Requisitos para un despliegue con SQLite

1. Un único servicio/instancia de API.
2. Volumen persistente montado en una ruta estable.
3. `DATABASE_URL` apuntando al archivo dentro del volumen.
4. Copias de seguridad periódicas y pruebas de restauración.
5. HTTPS, CORS restringido y secretos configurados en el proveedor.
6. No usar almacenamiento efímero ni un filesystem de red compartido para el archivo SQLite.

El repositorio incluye `apps/api/Dockerfile` y `compose.yaml` para desarrollo local. La configuración del proveedor de producción se decidirá después de implementar autenticación y aislamiento multi-tenant. No se ha creado ningún servicio remoto ni se ha desplegado la API.

## Por qué no desplegamos aún

La API actual no autentica usuarios ni separa datos por inmobiliaria. Publicarla ahora permitiría que cualquier persona con acceso a la URL consultara o modificara campañas. El control provisional de revisión no es autenticación de clientes. La seguridad debe preceder a la exposición pública.

## Evolución recomendada

Para el primer piloto cerrado, una instancia FastAPI + volumen SQLite persistente puede ser suficiente si el acceso está protegido y el volumen reside junto al proceso de API. Para operación multi-cliente, mayor concurrencia, múltiples réplicas y recuperación administrada, migrar a PostgreSQL administrado antes de abrir el SaaS al público.
