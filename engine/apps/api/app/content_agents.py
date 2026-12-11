"""Agentes de contenido inmobiliario de Sectora.

Cada agente produce un borrador estructurado. Ninguno publica ni ejecuta acciones
externas: la salida siempre vuelve a Sectora Studio para revisión humana.

Proveedores:
- local (por defecto): plantillas deterministas que solo usan los datos recibidos.
- openai: salida estructurada con el modelo configurado en OPENAI_MODEL.
"""

import os
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .models import AgentInput, AgentSpecification, AutonomyLevel

CampaignType = Literal["property_sale", "property_rent", "owner_acquisition", "brand"]
AgentId = Literal["ficha_propiedad", "guion_video", "respuesta_consulta"]


# ---------------------------------------------------------------- entradas


class ContentBrief(BaseModel):
    campaign_type: CampaignType = "property_sale"
    zones: list[str] = Field(default_factory=list, max_length=12)
    property_context: str = Field(default="", max_length=1500)
    whatsapp_number: str | None = Field(default=None, max_length=30)
    organization_name: str | None = Field(default=None, max_length=120)
    inquiry: str | None = Field(default=None, max_length=1500)

    @field_validator("zones")
    @classmethod
    def clean_zones(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(zone.strip() for zone in value if zone.strip()))


class GenerateRequest(BaseModel):
    brief: ContentBrief


# ---------------------------------------------------------------- salidas


class ListingOutput(BaseModel):
    headline: str = Field(min_length=5, max_length=80)
    primary_text: str = Field(min_length=20, max_length=2000)
    highlights: list[str] = Field(default_factory=list, max_length=8)
    call_to_action: str = Field(min_length=3, max_length=200)
    missing_information: list[str] = Field(default_factory=list)
    compliance_notes: list[str] = Field(default_factory=list)


class VideoScene(BaseModel):
    start_s: int = Field(ge=0, le=60)
    end_s: int = Field(ge=1, le=60)
    visual: str = Field(min_length=3, max_length=300)
    voiceover: str = Field(min_length=3, max_length=300)


class VideoScriptOutput(BaseModel):
    hook: str = Field(min_length=5, max_length=120)
    scenes: list[VideoScene] = Field(min_length=3, max_length=8)
    call_to_action: str = Field(min_length=3, max_length=200)
    caption: str = Field(min_length=10, max_length=2200)
    missing_information: list[str] = Field(default_factory=list)
    compliance_notes: list[str] = Field(default_factory=list)


class InquiryReplyOutput(BaseModel):
    reply: str = Field(min_length=10, max_length=1000)
    needs_human: bool
    reason: str = Field(default="", max_length=300)
    missing_information: list[str] = Field(default_factory=list)


OUTPUT_MODELS: dict[str, type[BaseModel]] = {
    "ficha_propiedad": ListingOutput,
    "guion_video": VideoScriptOutput,
    "respuesta_consulta": InquiryReplyOutput,
}


# ---------------------------------------------------------------- catálogo

_COMMON_CRITERIA = [
    "Usa solo datos presentes en el brief; no inventa precios, medidas ni condiciones",
    "Lista la información faltante en lugar de suponerla",
    "No publica ni envía nada: la salida requiere aprobación humana",
]

CONTENT_AGENTS: dict[str, AgentSpecification] = {
    "ficha_propiedad": AgentSpecification(
        name="Ficha de propiedad",
        description="Redacta el título y el texto principal de una publicación o anuncio de una propiedad.",
        goal="Convertir los datos comprobados de una propiedad en una ficha clara y atractiva, lista para revisar.",
        inputs=[
            AgentInput(name="property_context", description="Datos comprobados del inmueble"),
            AgentInput(name="zones", description="Zonas o barrios de la propiedad"),
            AgentInput(name="campaign_type", description="Venta, arriendo, captación o marca"),
        ],
        tools=[],
        autonomy_level=AutonomyLevel.supervised,
        approval_required=True,
        success_criteria=_COMMON_CRITERIA + ["Título de 80 caracteres o menos"],
    ),
    "guion_video": AgentSpecification(
        name="Guion de video de 30 segundos",
        description="Escribe el guion de un video corto (Reel, Short o TikTok) para mostrar una propiedad.",
        goal="Estructurar un video vertical de unos 30 segundos con gancho, recorrido y llamado a la acción.",
        inputs=[
            AgentInput(name="property_context", description="Datos comprobados del inmueble"),
            AgentInput(name="zones", description="Zonas o barrios de la propiedad"),
        ],
        tools=[],
        autonomy_level=AutonomyLevel.supervised,
        approval_required=True,
        success_criteria=_COMMON_CRITERIA + ["Escenas consecutivas que suman unos 30 segundos"],
    ),
    "respuesta_consulta": AgentSpecification(
        name="Respuesta a consultas",
        description="Propone una respuesta a la consulta de un interesado, para que una persona la envíe.",
        goal="Responder con datos comprobados, invitar a una visita y derivar a una persona lo que no se sabe.",
        inputs=[
            AgentInput(name="inquiry", description="Mensaje recibido del interesado"),
            AgentInput(name="property_context", description="Datos comprobados del inmueble"),
        ],
        tools=[],
        autonomy_level=AutonomyLevel.assisted,
        approval_required=True,
        success_criteria=_COMMON_CRITERIA + ["Marca needs_human cuando la respuesta depende de datos que no tiene"],
    ),
}


def list_content_agents() -> list[dict]:
    items = []
    for agent_id, spec in CONTENT_AGENTS.items():
        data = spec.model_dump(mode="json")
        data["id"] = agent_id
        data["output_fields"] = list(OUTPUT_MODELS[agent_id].model_fields.keys())
        items.append(data)
    return items


# ---------------------------------------------------------------- reglas compartidas

TYPE_LABELS = {
    "property_sale": ("en venta", "Propiedad en venta"),
    "property_rent": ("en arriendo", "Propiedad en arriendo"),
    "owner_acquisition": ("para captar propietarios", "¿Quieres vender o arrendar tu propiedad?"),
    "brand": ("de nuestra inmobiliaria", "Tu inmobiliaria de confianza"),
}

# Frases que pueden ser discriminatorias en avisos de vivienda; se marcan para revisión humana.
SENSITIVE_PATTERNS = [
    r"\bsolo (para )?(parejas|solteros|solteras|familias|hombres|mujeres|extranjeros|nacionales)\b",
    r"\bno (se aceptan|aceptamos|se admiten) (niñ|niños|bebés|extranjeros|parejas)",
    r"\bsin niños\b",
    r"\bideal para (cristianos|católicos|jóvenes)\b",
    r"\b(religi|raza|étnic|orientación sexual)",
]

FACT_CHECKS = {
    "precio": r"(\$|usd|u\$s|cop|precio|valor|\d{1,3}(\.\d{3}){1,3})",
    "área o metros cuadrados": r"(m²|m2|metros|mts)",
    "cantidad de habitaciones o ambientes": r"(habitaci|dormitori|ambiente|cuarto|alcoba)",
}


def _clean(text: str) -> str:
    return " ".join((text or "").split())


def _facts(context: str) -> list[str]:
    """Divide el contexto en datos cortos, sin agregar nada."""
    # Corta en fin de oración, nunca dentro de un número ("USD 145.000" queda entero).
    parts = re.split(r"\.(?=\s|$)|[;\n]|, (?=[A-ZÁÉÍÓÚÑ0-9])", context or "")
    facts = []
    for part in parts:
        item = _clean(part).strip(" ,-·")
        if len(item) >= 3:
            facts.append(item[0].upper() + item[1:])
    return list(dict.fromkeys(facts))[:8]


def _missing(context: str) -> list[str]:
    lowered = (context or "").lower()
    missing = [label for label, pattern in FACT_CHECKS.items() if not re.search(pattern, lowered)]
    if not _clean(context):
        missing.insert(0, "datos del inmueble")
    return missing


def _compliance(*texts: str) -> list[str]:
    joined = " ".join(texts).lower()
    notes = []
    for pattern in SENSITIVE_PATTERNS:
        if re.search(pattern, joined):
            notes.append(
                "El texto incluye una frase que puede ser discriminatoria en avisos de vivienda; revísala antes de aprobar."
            )
            break
    notes.append("Verifica que cada dato sea exacto antes de aprobar: la ficha no agrega datos propios.")
    return notes


def _zone_text(zones: list[str]) -> str:
    if not zones:
        return ""
    if len(zones) == 1:
        return zones[0]
    return ", ".join(zones[:-1]) + " y " + zones[-1]


def _cta(brief: ContentBrief) -> str:
    if brief.whatsapp_number:
        return f"Escríbenos por WhatsApp al {brief.whatsapp_number} y coordinamos tu visita."
    return "Escríbenos por WhatsApp y coordinamos tu visita."


# ---------------------------------------------------------------- generadores locales


def _local_listing(brief: ContentBrief) -> ListingOutput:
    facts = _facts(brief.property_context)
    zone = _zone_text(brief.zones)
    suffix, title = TYPE_LABELS[brief.campaign_type]
    headline = f"{title} en {brief.zones[0]}" if brief.zones and brief.campaign_type in ("property_sale", "property_rent") else title
    lines = []
    if brief.campaign_type == "owner_acquisition":
        lines.append(f"¿Tienes una propiedad{' en ' + zone if zone else ''} y quieres venderla o arrendarla?")
        lines.append("Te ayudamos a publicarla, mostrarla y atender a los interesados.")
    elif brief.campaign_type == "brand":
        org = brief.organization_name or "Nuestra inmobiliaria"
        lines.append(f"{org} te acompaña a encontrar tu próximo hogar{' en ' + zone if zone else ''}.")
    else:
        lines.append(f"Te presentamos esta propiedad {suffix}{' en ' + zone if zone else ''}.")
    if facts:
        lines.append("\n".join("• " + fact for fact in facts))
    cta = _cta(brief)
    lines.append(cta)
    primary_text = "\n\n".join(lines)[:2000]
    return ListingOutput(
        headline=headline[:80],
        primary_text=primary_text,
        highlights=facts[:6],
        call_to_action=cta,
        missing_information=_missing(brief.property_context) if brief.campaign_type in ("property_sale", "property_rent") else [],
        compliance_notes=_compliance(brief.property_context, primary_text),
    )


def _local_video(brief: ContentBrief) -> VideoScriptOutput:
    facts = _facts(brief.property_context)
    zone = _zone_text(brief.zones)
    suffix, _title = TYPE_LABELS[brief.campaign_type]
    hook = {
        "property_sale": "¿Buscas tu próximo hogar" + (f" en {brief.zones[0]}" if brief.zones else "") + "?",
        "property_rent": "¿Buscas dónde vivir" + (f" en {brief.zones[0]}" if brief.zones else "") + "?",
        "owner_acquisition": "¿Quieres vender o arrendar tu propiedad sin complicarte?",
        "brand": "Así trabajamos para encontrar tu próximo hogar.",
    }[brief.campaign_type]
    first = facts[0] if facts else "Los ambientes principales"
    second = facts[1] if len(facts) > 1 else "Los detalles que la hacen especial"
    third = facts[2] if len(facts) > 2 else (f"La zona: {zone}" if zone else "El entorno y los accesos")
    cta = _cta(brief)
    scenes = [
        VideoScene(start_s=0, end_s=3, visual="Toma de apertura: fachada o vista más atractiva.", voiceover=hook),
        VideoScene(start_s=3, end_s=12, visual="Recorrido por el espacio principal.", voiceover=first + "."),
        VideoScene(start_s=12, end_s=20, visual="Detalle del segundo ambiente o terminaciones.", voiceover=second + "."),
        VideoScene(start_s=20, end_s=26, visual="Exterior, entorno o zona.", voiceover=third + "."),
        VideoScene(start_s=26, end_s=30, visual="Placa final con logo y WhatsApp.", voiceover=cta),
    ]
    caption_parts = [hook, f"Propiedad {suffix}{' en ' + zone if zone else ''}."]
    caption_parts += ["• " + fact for fact in facts[:4]]
    caption_parts.append(cta)
    caption = "\n".join(caption_parts)[:2200]
    return VideoScriptOutput(
        hook=hook[:120],
        scenes=scenes,
        call_to_action=cta,
        caption=caption,
        missing_information=_missing(brief.property_context) if brief.campaign_type in ("property_sale", "property_rent") else [],
        compliance_notes=_compliance(brief.property_context, caption),
    )


INQUIRY_TOPICS = {
    "precio": (r"(precio|cu[aá]nto|valor|cuesta|sale)", FACT_CHECKS["precio"]),
    "mascotas": (r"(mascota|perro|gato)", r"(mascota|perro|gato)"),
    "financiación": (r"(cr[eé]dito|financ|cuotas|hipoteca)", r"(cr[eé]dito|financ|cuotas|hipoteca)"),
    "expensas o administración": (r"(expensa|administraci|gastos comunes)", r"(expensa|administraci|gastos comunes)"),
}


def _local_reply(brief: ContentBrief) -> InquiryReplyOutput:
    inquiry = _clean(brief.inquiry or "")
    if not inquiry:
        raise ValueError("Falta el mensaje del interesado (inquiry).")
    lowered_q = inquiry.lower()
    context = brief.property_context or ""
    lowered_c = context.lower()
    facts = _facts(context)

    answered, unknown = [], []
    for topic, (ask_pattern, fact_pattern) in INQUIRY_TOPICS.items():
        if re.search(ask_pattern, lowered_q):
            matching = [fact for fact in facts if re.search(fact_pattern, fact.lower())]
            if matching:
                answered.append(matching[0])
            elif re.search(fact_pattern, lowered_c):
                answered.append(context.strip()[:200])
            else:
                unknown.append(topic)

    parts = ["¡Hola! Gracias por escribirnos."]
    if re.search(r"disponible|sigue|todav[ií]a", lowered_q):
        parts.append("Te confirmamos la disponibilidad en breve.")
        unknown.append("disponibilidad actual")
    if answered:
        parts.append("Sobre lo que preguntas: " + "; ".join(answered) + ".")
    if unknown:
        parts.append("Sobre " + ", ".join(unknown) + ", lo confirmamos con el equipo y te respondemos enseguida.")
    if not answered and not unknown and facts:
        parts.append("Algunos datos de la propiedad: " + "; ".join(facts[:3]) + ".")
    parts.append("¿Te gustaría coordinar una visita? Dinos qué día y horario te queda mejor.")
    reply = " ".join(parts)[:1000]
    return InquiryReplyOutput(
        reply=reply,
        needs_human=bool(unknown),
        reason=("Falta información para responder: " + ", ".join(unknown)) if unknown else "",
        missing_information=unknown,
    )


LOCAL_GENERATORS = {
    "ficha_propiedad": _local_listing,
    "guion_video": _local_video,
    "respuesta_consulta": _local_reply,
}


# ---------------------------------------------------------------- OpenAI

SYSTEM_PROMPTS = {
    "ficha_propiedad": (
        "Eres el redactor inmobiliario de Sectora. Escribe en español neutro una ficha de propiedad para redes y anuncios. "
        "Usa SOLO los datos del brief: no inventes precios, medidas, ambientes, amenities ni condiciones. "
        "Si falta un dato importante (precio, área, habitaciones), agrégalo a missing_information. "
        "Evita cualquier lenguaje discriminatorio en avisos de vivienda y anótalo en compliance_notes si el brief lo trae. "
        "El título tiene como máximo 80 caracteres. Termina con un llamado a escribir por WhatsApp."
    ),
    "guion_video": (
        "Eres el guionista de videos verticales de Sectora. Escribe en español neutro un guion de unos 30 segundos "
        "con escenas consecutivas (start_s, end_s), una toma y un texto en off por escena, gancho en los primeros 3 segundos "
        "y llamado a la acción final. Usa SOLO los datos del brief; lo que falte va a missing_information. "
        "Evita lenguaje discriminatorio en avisos de vivienda."
    ),
    "respuesta_consulta": (
        "Eres el asistente de atención de una inmobiliaria. Propón una respuesta breve, cordial y en español neutro "
        "a la consulta del interesado, usando SOLO los datos del brief. Si la consulta pide un dato que no está en el brief, "
        "no lo inventes: indica que el equipo lo confirmará, marca needs_human=true y explica el motivo. "
        "Invita siempre a coordinar una visita. La respuesta la revisa y la envía una persona."
    ),
}


def _openai_generate(agent_id: str, brief: ContentBrief) -> BaseModel:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY no está configurada. Configúrala en engine/apps/api/.env.")
    if not model:
        raise RuntimeError("OPENAI_MODEL no está configurado. Indica un modelo habilitado para tu cuenta.")
    from openai import OpenAI

    client = OpenAI(api_key=api_key, timeout=45.0, max_retries=1)
    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM_PROMPTS[agent_id]},
            {"role": "user", "content": brief.model_dump_json()},
        ],
        text_format=OUTPUT_MODELS[agent_id],
    )
    parsed = response.output_parsed
    if parsed is None:
        raise ValueError("El modelo no devolvió una salida estructurada.")
    return parsed


# ---------------------------------------------------------------- punto de entrada


def generate_content(agent_id: str, brief: ContentBrief) -> dict:
    if agent_id not in CONTENT_AGENTS:
        raise KeyError(agent_id)
    provider = os.getenv("AI_PROVIDER", "local").strip().lower() or "local"
    if provider == "local":
        output = LOCAL_GENERATORS[agent_id](brief)
        method = "local_template"
        notice = "Borrador generado con plantillas locales a partir de tus datos. No usa IA ni publica nada."
    elif provider == "openai":
        output = _openai_generate(agent_id, brief)
        method = "openai_structured_output"
        notice = "Borrador generado con IA. Revisa cada dato antes de aprobarlo. No se publica nada."
    else:
        raise RuntimeError("AI_PROVIDER debe ser 'local' u 'openai'.")
    return {
        "agent_id": agent_id,
        "agent_name": CONTENT_AGENTS[agent_id].name,
        "method": method,
        "approval_required": True,
        "output": output.model_dump(mode="json"),
        "notice": notice,
    }
