# Contexto de build: la carpeta engine/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    AI_PROVIDER=local \
    DATABASE_URL=sqlite:////var/lib/engine/agent_factory.db

WORKDIR /srv/engine
COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY apps/api/app ./app
RUN useradd --create-home --uid 10002 engine \
    && mkdir -p /var/lib/engine \
    && chown -R engine:engine /srv/engine /var/lib/engine

USER engine
EXPOSE 8001
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8001}"]
