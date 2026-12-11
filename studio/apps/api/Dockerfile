# Contexto de build: la carpeta studio/ (ver compose.yaml y deploy/compose.yaml).

# 1) Web: export estático de Next.js que llama a la API en el mismo origen.
FROM node:22-slim AS web
WORKDIR /web
COPY apps/web/package.json ./
RUN npm install --no-audit --no-fund
COPY apps/web/ ./
ENV NEXT_PUBLIC_API_URL=/ \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# 2) API: FastAPI sirve la API y la web compilada.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    WEB_DIST_DIR=/srv/inmopilot/web \
    FORWARDED_ALLOW_IPS=*

WORKDIR /srv/inmopilot
COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY apps/api/app ./app
COPY --from=web /web/out ./web
RUN useradd --create-home --uid 10001 inmopilot \
    && mkdir -p /var/lib/inmopilot \
    && chown -R inmopilot:inmopilot /srv/inmopilot /var/lib/inmopilot

USER inmopilot
EXPOSE 8000
# --proxy-headers: detrás del proxy HTTPS, la IP real llega en X-Forwarded-For (límite de intentos y registro de accesos).
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
