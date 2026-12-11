import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field

from .models import AgentInput

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class AgentDraft(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    goal: str = Field(min_length=1, max_length=1000)
    inputs: list[AgentInput]
    tools: list[str]
    autonomy_level: Literal["assisted", "supervised", "bounded_autonomous"]
    approval_required: bool
    success_criteria: list[str]
    clarifying_questions: list[str]
    missing_information: list[str]


def generate_local_draft(business_need: str) -> dict:
    """Deterministic offline provider for development; it does not call an AI model."""
    cleaned = " ".join(business_need.split())
    lowered = cleaned.lower()

    if any(term in lowered for term in ("factura", "facturas", "proveedor", "importe")):
        name = "Gestor de facturas"
    elif any(term in lowered for term in ("documento", "documentos", "archivo", "archivos", "carpeta")):
        name = "Gestor de documentos"
    elif any(term in lowered for term in ("cliente", "clientes", "consulta", "consultas")):
        name = "Asistente de atención al cliente"
    elif any(term in lowered for term in ("venta", "ventas", "comercial", "prospecto")):
        name = "Asistente comercial"
    else:
        name = "Agente personalizado"

    inputs = []
    if any(term in lowered for term in ("document", "archivo", "pdf", "carpeta", "factura")):
        inputs.append(AgentInput(name="documentos", description="Archivos o documentos proporcionados por el usuario"))
    if any(term in lowered for term in ("cliente", "consulta", "venta", "email", "correo")):
        inputs.append(AgentInput(name="datos_de_solicitud", description="Consulta, datos o mensaje recibido"))
    if not inputs:
        inputs.append(AgentInput(name="solicitud", description="Instrucciones e información proporcionadas por el usuario"))

    missing_information = []
    questions = []
    if not any(term in lowered for term in ("correo", "email", "carpeta", "sistema", "drive", "web")):
        missing_information.append("Canal o sistema donde se realizará el trabajo")
        questions.append("¿En qué sistema o canal debe trabajar el agente?")
    if not any(term in lowered for term in ("aprobar", "autoriz", "supervis", "revis")):
        missing_information.append("Quién revisa o aprueba el resultado")
        questions.append("¿Quién debe revisar o aprobar el trabajo antes de darlo por terminado?")
    if not any(term in lowered for term in ("formato", "informe", "reporte", "planilla", "excel")):
        missing_information.append("Formato esperado del resultado")
        questions.append("¿En qué formato querés recibir el resultado?")

    return {
        "name": name,
        "description": f"Agente diseñado para ayudar con esta necesidad: {cleaned[:430]}",
        "goal": cleaned[:1000],
        "inputs": [item.model_dump(mode="json") for item in inputs],
        "tools": [],
        "autonomy_level": "supervised",
        "approval_required": True,
        "success_criteria": [
            "Cumple el objetivo definido por el usuario",
            "Solicita aprobación antes de ejecutar acciones externas",
            "Informa claramente el resultado y los errores",
        ],
        "clarifying_questions": questions,
        "missing_information": missing_information,
        "draft_method": "local_rules_preview",
        "notice": (
            "Modo local de desarrollo: este borrador se genera mediante reglas, no mediante IA. "
            "No consume API ni ejecuta acciones."
        ),
    }


def generate_openai_draft(business_need: str) -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY no está configurada. Configurá la clave en apps/api/.env.")
    if not model:
        raise RuntimeError("OPENAI_MODEL no está configurado. Indicá un modelo habilitado para tu cuenta.")

    # Import lazily so the local provider remains usable without the OpenAI package.
    from openai import OpenAI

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
    result["tools"] = []
    result["autonomy_level"] = "supervised"
    result["approval_required"] = True
    result["draft_method"] = "openai_structured_output"
    result["notice"] = (
        "Borrador generado con IA. Revisá los datos y las preguntas pendientes antes de aprobarlo. "
        "No se ejecuta ninguna acción."
    )
    return result


def generate_agent_draft(business_need: str) -> dict:
    provider = os.getenv("AI_PROVIDER", "local").strip().lower() or "local"
    if provider == "local":
        return generate_local_draft(business_need)
    if provider == "openai":
        return generate_openai_draft(business_need)
    raise RuntimeError("AI_PROVIDER debe ser 'local' u 'openai'.")
