from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import AgentSpecification
from .orm_models import AgentSpecificationRecord

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Agent Factory API",
    version="0.2.0",
    description="API foundation for Agent Factory, including persistent agent specifications.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
        "version": "0.2.0",
    }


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


@app.get("/api/v1/agent-specifications/{specification_id}")
def get_agent_specification(specification_id: int, db: Session = Depends(get_db)):
    record = db.get(AgentSpecificationRecord, specification_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Agent specification not found.")
    return serialize_record(record)
