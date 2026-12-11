"""Cliente del motor de agentes (engine).

Studio nunca publica lo que devuelve el motor: lo guarda como borrador y lo deja
pendiente de revisión humana.
"""

import httpx
from fastapi import HTTPException

from .config import settings


def call_engine(agent_id: str, brief: dict) -> dict:
    url = f"{settings.engine_url.rstrip('/')}/api/v1/content-agents/{agent_id}/generate"
    headers = {"X-Engine-Key": settings.engine_api_key} if settings.engine_api_key else {}
    try:
        response = httpx.post(url, json={"brief": brief}, headers=headers, timeout=settings.engine_timeout_seconds)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="El motor de agentes no está disponible. Inícialo (engine, puerto 8001) y vuelve a intentar.",
        ) from exc
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        raise HTTPException(
            status_code=502,
            detail=f"El motor de agentes respondió con un error: {detail or response.status_code}",
        )
    return response.json()
