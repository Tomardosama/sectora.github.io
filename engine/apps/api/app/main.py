import hmac
import os
import re
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .ai_service import generate_agent_draft
from .content_agents import CONTENT_AGENTS, GenerateRequest, generate_content, list_content_agents
from .database import Base, engine, get_db
from .models import AgentSpecification
from .orm_models import AgentExecutionRecord, AgentSpecificationRecord

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Agent Factory API",
    version="0.3.0",
    description="Agent Factory API with persistent specifications and an initial intake draft flow.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class IntakeRequest(BaseModel):
    business_need: str = Field(min_length=15, max_length=3000)


class DryRunRequest(BaseModel):
    input_text: str = Field(min_length=1, max_length=5000)


TOOL_CATALOG = [
    {
        "id": "documents.read",
        "name": "Lectura de documentos",
        "description": "Permite leer documentos proporcionados explícitamente al agente.",
        "category": "documents",
        "permission_level": "read_only",
        "requires_human_approval": False,
        "implementation_status": "not_implemented",
        "enabled": False,
    }
]


def suggest_agent_name(text: str) -> str:
    lowered = text.lower()
    if any(term in lowered for term in ("factura", "facturas", "proveedor", "importe")):
        return "Gestor de facturas"
    if any(term in lowered for term in ("documento", "documentos", "archivo", "archivos", "carpeta")):
        return "Gestor de documentos"
    if any(term in lowered for term in ("cliente", "clientes", "consulta", "consultas")):
        return "Asistente de atención al cliente"
    if any(term in lowered for term in ("venta", "ventas", "comercial", "prospecto")):
        return "Asistente comercial"

    cleaned = text.strip(" .!?")
    for prefix in ("quiero un agente que ", "necesito un agente que ", "quiero que un agente "):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    topic = " ".join(cleaned.split()[:5]).strip().capitalize()
    return f"Agente de {topic}"[:80]


def build_intake_draft(business_need: str):
    """Create a transparent rule-based draft; this is not an LLM-generated result."""
    cleaned = " ".join(business_need.split())
    name = suggest_agent_name(cleaned)

    lowered = cleaned.lower()
    inputs = []
    if any(term in lowered for term in ("document", "archivo", "pdf", "carpeta")):
        inputs.append({"name": "documentos", "description": "Archivos o documentos que el usuario indique"})
    if any(term in lowered for term in ("cliente", "consulta", "venta", "email", "correo")):
        inputs.append({"name": "datos_de_solicitud", "description": "Consulta, datos o mensaje recibido"})
    if not inputs:
        inputs.append({"name": "solicitud", "description": "Instrucciones e información proporcionadas por el usuario"})

    return {
        "name": name,
        "description": f"Agente diseñado para ayudar con esta necesidad: {cleaned[:430]}",
        "goal": cleaned[:1000],
        "inputs": inputs,
        "tools": [],
        "autonomy_level": "supervised",
        "approval_required": True,
        "success_criteria": [
            "Cumple el objetivo definido por el usuario",
            "Solicita aprobación antes de ejecutar acciones externas",
            "Informa claramente el resultado y los errores"
        ],
        "draft_method": "rule_based_preview",
        "notice": "Borrador inicial basado en reglas. Todavía no utiliza un modelo de IA ni ejecuta herramientas."
    }


def serialize_record(record: AgentSpecificationRecord):
    return {
        "id": record.id,
        "name": record.name,
        "description": record.description,
        "goal": record.goal,
        "inputs": record.inputs,
        "tools": record.tools,
        "autonomy_level": record.autonomy_level,
        "approval_required": record.approval_required,
        "success_criteria": record.success_criteria,
        "created_at": record.created_at.isoformat(),
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "agent-factory-api",
        "version": "0.3.0",
    }


@app.get("/api/v1/tools")
def list_available_tools():
    """Return the centrally defined tool catalog; no tool is executable yet."""
    return {
        "items": TOOL_CATALOG,
        "notice": "Catálogo informativo. Las integraciones están deshabilitadas y no ejecutan acciones.",
    }


def require_engine_key(
    key: Annotated[str | None, Header(alias="X-Engine-Key")] = None,
) -> None:
    """Si ENGINE_API_KEY está configurada, solo quien la conoce (Sectora Studio) puede generar contenido."""
    expected = os.getenv("ENGINE_API_KEY", "")
    if expected and (key is None or not hmac.compare_digest(key, expected)):
        raise HTTPException(status_code=401, detail="Clave del motor no válida.")


@app.get("/api/v1/content-agents")
def get_content_agents():
    return {
        "items": list_content_agents(),
        "notice": "Los agentes proponen borradores. Nada se publica sin aprobación humana.",
    }


@app.post("/api/v1/content-agents/{agent_id}/generate")
def generate_with_content_agent(
    agent_id: str,
    request: GenerateRequest,
    _key: None = Depends(require_engine_key),
):
    if agent_id not in CONTENT_AGENTS:
        raise HTTPException(status_code=404, detail="No existe ese agente de contenido.")
    try:
        return generate_content(agent_id, request.brief)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="No se pudo generar el contenido con el proveedor de IA. Revisa la configuración y vuelve a intentar.",
        ) from exc


@app.post("/api/v1/intake/draft")
def create_intake_draft(request: IntakeRequest):
    try:
        return generate_agent_draft(request.business_need)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="No se pudo generar el borrador con el proveedor de IA. Revisá la configuración y volvé a intentar.",
        ) from exc


@app.post("/api/v1/agent-specifications/validate")
def validate_agent_specification(specification: AgentSpecification):
    return {
        "valid": True,
        "message": "Agent specification structure is valid.",
        "specification": specification.model_dump(mode="json"),
    }


@app.post("/api/v1/agent-specifications", status_code=201)
def create_agent_specification(
    specification: AgentSpecification, db: Session = Depends(get_db)
):
    record = AgentSpecificationRecord(**specification.model_dump(mode="json"))
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_record(record)


@app.get("/api/v1/agent-specifications")
def list_agent_specifications(db: Session = Depends(get_db)):
    records = (
        db.query(AgentSpecificationRecord)
        .order_by(AgentSpecificationRecord.id.desc())
        .all()
    )
    return {"items": [serialize_record(record) for record in records]}


@app.put("/api/v1/agent-specifications/{specification_id}")
def update_agent_specification(
    specification_id: int,
    specification: AgentSpecification,
    db: Session = Depends(get_db),
):
    record = db.get(AgentSpecificationRecord, specification_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")

    for field, value in specification.model_dump(mode="json").items():
        setattr(record, field, value)

    db.commit()
    db.refresh(record)
    return serialize_record(record)


@app.post("/api/v1/agent-specifications/{specification_id}/duplicate", status_code=201)
def duplicate_agent_specification(
    specification_id: int, db: Session = Depends(get_db)
):
    original = db.get(AgentSpecificationRecord, specification_id)
    if original is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")

    base_name = re.sub(r" \(copia(?: \d+)?\)$", "", original.name, flags=re.IGNORECASE)
    existing_names = {
        name for (name,) in db.query(AgentSpecificationRecord.name).all()
    }
    copy_number = 2
    while True:
        suffix = f" (copia {copy_number})"
        candidate_name = f"{base_name[:80 - len(suffix)]}{suffix}"
        if candidate_name not in existing_names:
            break
        copy_number += 1

    duplicate = AgentSpecificationRecord(
        name=candidate_name,
        description=original.description,
        goal=original.goal,
        inputs=original.inputs,
        tools=original.tools,
        autonomy_level=original.autonomy_level,
        approval_required=original.approval_required,
        success_criteria=original.success_criteria,
    )
    db.add(duplicate)
    db.commit()
    db.refresh(duplicate)
    return serialize_record(duplicate)


def build_rule_based_plan(input_text: str, agent_name: str, agent_goal: str, agent_inputs: list, agent_tools: list[str]) -> list[dict]:
    """Build an offline plan informed by the task and configured inputs; never execute tools."""
    lowered = input_text.lower()
    document_terms = ("documento", "documentos", "archivo", "archivos", "carpeta")
    invoice_terms = ("factura", "facturas", "proveedor", "importe")
    contract_terms = ("contrato", "contratos", "vencen", "vencimiento", "vence")
    duplicate_terms = ("duplicado", "duplicados", "repetido", "repetidos")

    actions = [{
        "id": "understand_request",
        "type": "analysis",
        "description": f"Interpretar la solicitud y contrastarla con el objetivo del agente «{agent_name}»: {agent_goal[:240]}",
        "requires_approval": False,
        "will_execute": False,
    }]

    configured_inputs = [
        item.get("name", "entrada") for item in agent_inputs
        if isinstance(item, dict) and item.get("name")
    ]
    if configured_inputs:
        input_names = ", ".join(configured_inputs)
        actions.append({
            "id": "check_agent_inputs",
            "type": "analysis",
            "description": f"Verificar qué información está disponible para las entradas configuradas del agente: {input_names}. Señalar cualquier dato faltante antes de continuar.",
            "requires_approval": False,
            "will_execute": False,
        })

    matched_domain = False
    if any(term in lowered for term in invoice_terms):
        matched_domain = True
        actions.extend([
            {
                "id": "extract_invoice_fields",
                "type": "analysis",
                "description": "Identificar en las facturas los campos disponibles: proveedor, fecha, número e importe, señalando los datos que falten.",
                "requires_approval": False,
                "will_execute": False,
            },
            {
                "id": "propose_invoice_grouping",
                "type": "proposal",
                "description": "Proponer una organización de las facturas por proveedor y período, sin mover ni modificar archivos.",
                "requires_approval": True,
                "will_execute": False,
            },
        ])
    if any(term in lowered for term in contract_terms):
        matched_domain = True
        actions.extend([
            {
                "id": "inspect_contract_dates",
                "type": "analysis",
                "description": "Localizar fechas de vencimiento en los contratos y marcar los documentos cuya fecha no pueda determinarse.",
                "requires_approval": False,
                "will_execute": False,
            },
            {
                "id": "prepare_expiration_report",
                "type": "proposal",
                "description": "Preparar un listado de contratos próximos a vencer, con fecha detectada y referencia al documento.",
                "requires_approval": False,
                "will_execute": False,
            },
        ])
    if any(term in lowered for term in duplicate_terms):
        matched_domain = True
        actions.extend([
            {
                "id": "compare_document_candidates",
                "type": "analysis",
                "description": "Comparar nombres, tamaños y contenido disponible para detectar posibles documentos duplicados.",
                "requires_approval": False,
                "will_execute": False,
            },
            {
                "id": "propose_duplicate_review",
                "type": "proposal",
                "description": "Presentar grupos de posibles duplicados para revisión humana; no eliminar ni sobrescribir archivos.",
                "requires_approval": True,
                "will_execute": False,
            },
        ])
    if any(term in lowered for term in document_terms):
        matched_domain = True
        actions.extend([
            {
                "id": "classify_documents",
                "type": "analysis",
                "description": "Proponer categorías para los documentos según su contenido y señalar aquellos que no puedan clasificarse con confianza.",
                "requires_approval": False,
                "will_execute": False,
            },
            {
                "id": "propose_folder_structure",
                "type": "proposal",
                "description": "Diseñar una estructura de carpetas y asignar cada documento a una ubicación sugerida, sin mover ni renombrar archivos.",
                "requires_approval": True,
                "will_execute": False,
            },
        ])
    if not matched_domain:
        actions.append({
            "id": "prepare_task_proposal",
            "type": "proposal",
            "description": "Preparar una propuesta de pasos concretos para cumplir la solicitud e identificar la información que falta.",
            "requires_approval": True,
            "will_execute": False,
        })

    actions.append({
        "id": "check_result",
        "type": "validation",
        "description": "Comprobar que el plan responde a la solicitud y a los criterios de éxito definidos; informar dudas y límites.",
        "requires_approval": False,
        "will_execute": False,
    })

    # A configured tool name is only an authorization declaration, not a live integration.
    required_tools = {
        "extract_invoice_fields": "documents.read",
        "inspect_contract_dates": "documents.read",
        "compare_document_candidates": "documents.read",
        "classify_documents": "documents.read",
    }
    configured_tools = set(agent_tools or [])
    for action in actions:
        required_tool = required_tools.get(action["id"])
        if required_tool:
            authorized = required_tool in configured_tools
            action["required_tool"] = required_tool
            action["tool_authorized"] = authorized
            action["execution_status"] = (
                "authorized_but_not_implemented" if authorized else "tool_not_authorized"
            )
        elif action["type"] == "proposal" and action["requires_approval"]:
            action["execution_status"] = "proposal_requires_human_approval"
        else:
            action["execution_status"] = "local_analysis_only"

    return actions


def serialize_execution(record: AgentExecutionRecord):
    return {
        "id": record.id,
        "agent_specification_id": record.agent_specification_id,
        "status": record.status,
        "input_text": record.input_text,
        "planned_actions": record.planned_actions,
        "result": record.result,
        "created_at": record.created_at.isoformat(),
    }


@app.post("/api/v1/agent-specifications/{specification_id}/dry-runs", status_code=201)
def create_agent_dry_run(
    specification_id: int,
    request: DryRunRequest,
    db: Session = Depends(get_db),
):
    specification = db.get(AgentSpecificationRecord, specification_id)
    if specification is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")

    planned_actions = build_rule_based_plan(
        request.input_text,
        specification.name,
        specification.goal,
        specification.inputs or [],
        specification.tools or [],
    )
    result = {
        "summary": "Plan generado en modo local. No se ejecutó ninguna acción externa.",
        "planning_method": "local_rules_v1",
        "external_actions_executed": 0,
        "approval_required_before_real_execution": True,
        "agent_goal": specification.goal,
        "success_criteria": specification.success_criteria,
        "notice": "Este planificador usa reglas locales; todavía no utiliza un modelo de IA.",
    }
    execution = AgentExecutionRecord(
        agent_specification_id=specification.id,
        status="simulated",
        input_text=request.input_text,
        planned_actions=planned_actions,
        result=result,
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)
    return serialize_execution(execution)


@app.get("/api/v1/agent-specifications/{specification_id}/executions")
def list_agent_executions(
    specification_id: int, db: Session = Depends(get_db)
):
    specification = db.get(AgentSpecificationRecord, specification_id)
    if specification is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")
    records = (
        db.query(AgentExecutionRecord)
        .filter(AgentExecutionRecord.agent_specification_id == specification_id)
        .order_by(AgentExecutionRecord.id.desc())
        .all()
    )
    return {"items": [serialize_execution(record) for record in records]}


@app.get("/api/v1/executions/{execution_id}")
def get_agent_execution(execution_id: int, db: Session = Depends(get_db)):
    record = db.get(AgentExecutionRecord, execution_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Agent execution not found.")
    return serialize_execution(record)


@app.get("/api/v1/agent-specifications/{specification_id}")
def get_agent_specification(specification_id: int, db: Session = Depends(get_db)):
    record = db.get(AgentSpecificationRecord, specification_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")
    return serialize_record(record)
