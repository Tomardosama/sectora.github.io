import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

from .models import AgentInput

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class AgentDraft(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    goal: str = Field(min_length=1, max_length=1000)
    inputs: list[AgentInput]
    tools: list[str]
    autonomy_level: Literal['assisted', 'supervised', 'bounded_autonomous']
    approval_required: bool
    success_criteria: list[str]
    clarifying_questions: list[str]
    missing_information: list[str]


def generate_agent_draft(business_need: str) -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY no está configurada. Configurá la clave en apps/api/.env.")
    if not model:
        raise RuntimeError("OPENAI_MODEL no está configurado. Indicá un modelo habilitado para tu cuenta.")

    client = OpenAI(api_key=api_key, timeout=30.0, max_retries=1)
    response = client.responses.parse(
        model=model,
        input=[
            {
                "role": "system",
                "content": (
                    "Sos el analista de requisitos de Agent Factory, una plataforma B2B que diseña "
                    "especificaciones de agentes empresariales. Convertí la necesidad en una propuesta "
                    "clara y concreta. No inventes datos del negocio: si falta información, agregala a "
                    "missing_information y formulá preguntas concretas en clarifying_questions. "
                    "No autorices herramientas ni integraciones: tools debe ser siempre una lista vacía. "
                    "Usá autonomy_level='supervised' y approval_required=true siempre. "
                    "Definí entradas y criterios de éxito verificables. Respondé en español."
                ),
            },
            {"role": "user", "content": business_need},
        ],
        text_format=AgentDraft,
    )
    parsed = response.output_parsed
    if parsed is None:
        raise ValueError("El modelo no devolvió una especificación estructurada.")
    result = parsed.model_dump(mode="json")
    # The model may propose a draft, but it cannot grant execution permissions.
    result["tools"] = []
    result["autonomy_level"] = "supervised"
    result["approval_required"] = True
    result["draft_method"] = "openai_structured_output"
    result["notice"] = (
        "Borrador generado con IA. Revisá los datos y las preguntas pendientes antes de aprobarlo. "
        "No se ejecuta ninguna acción."
    )
    return result
