# Despliegue de Sectora Studio

Todo corre en un servidor con Docker:

- **caddy**: HTTPS automático. Es lo único expuesto a internet (puertos 80 y 443).
- **studio**: la API y la web en el mismo dominio. La sesión viaja en una cookie `HttpOnly`, `Secure` y `SameSite=Lax`.
- **engine**: los agentes de contenido. Solo Studio puede llamarlo, con `ENGINE_API_KEY`.
- **db**: PostgreSQL 16, con sus datos en un volumen de Docker.

## Qué necesitas

1. Un servidor Linux con Docker. Para un piloto alcanza con 1 vCPU y 2 GB de RAM.
2. Un dominio o subdominio (por ejemplo `studio.sectora.com`) con un registro DNS tipo A que apunte a la IP del servidor.
3. Los puertos 80 y 443 abiertos.

## Primer despliegue

```bash
git clone https://github.com/Tomardosama/sectora.github.io.git sectora
cd sectora/deploy
cp .env.example .env
# Completa SECTORA_DOMAIN, POSTGRES_PASSWORD y ENGINE_API_KEY. Para generar claves:
#   openssl rand -hex 24
nano .env
docker compose up -d --build
docker compose ps
```

Abre `https://TU_DOMINIO`. La primera persona que se registra crea la organización dueña. Después, el resto del equipo se suma desde la tarjeta **Equipo**.

## Actualizar

```bash
cd sectora && git pull
cd deploy && docker compose up -d --build
```

Al arrancar, Studio crea las tablas nuevas y agrega las columnas que falten, sin borrar datos.

## Copias de seguridad

```bash
# Copia de la base (guárdala fuera del servidor)
docker compose exec -T db pg_dump -U sectora -d sectora --format=custom > sectora-$(date +%F).dump

# Restaurar una copia
docker compose exec -T db pg_restore -U sectora -d sectora --clean < sectora-AAAA-MM-DD.dump
```

Conviene programar la copia diaria con `cron` y llevarla a otro lugar, como un bucket o tu PC.

## Contraseñas olvidadas

- **Con SMTP configurado** (`SMTP_*` en `.env`): la persona pide un enlace desde la pantalla de login y lo recibe por correo.
- **Sin SMTP:** alguien con rol de administración genera el enlace desde **Equipo → Enlace para nueva contraseña** y lo comparte por un canal privado.

En los dos casos el enlace vence en 60 minutos, sirve una sola vez y cierra las sesiones abiertas de esa persona.

## Datos privados

`deploy/.env` y los volúmenes de Docker contienen datos y claves reales. Nunca se suben al repositorio: `.gitignore` y `.dockerignore` los excluyen.
