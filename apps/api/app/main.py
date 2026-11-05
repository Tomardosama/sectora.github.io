from fastapi import FastAPI
from pydantic import ValidationError

from .models import AgentSpecification

app = FastAPI(
    title="Agent Factory API",
    version="0.1.0",
    description="Initial API foundation for Agent Factory.",
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "agent-factory-api", "version": "0.1.0"}


@app.post("/api/v1/agent-specifications/validate")
def validate_agent_specification(specification: AgentSpecification):
    # Pydantic validates the structure before this handler is reached.
    return {
        "valid": True,
        "message": "Agent specification structure is valid.",
        "specification": specification.model_dump(mode="json"),
    }
