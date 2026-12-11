FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /srv/inmopilot
COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt
COPY apps/api/app ./app
RUN useradd --create-home --uid 10001 inmopilot \
    && mkdir -p /var/lib/inmopilot \
    && chown -R inmopilot:inmopilot /srv/inmopilot /var/lib/inmopilot

USER inmopilot
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
