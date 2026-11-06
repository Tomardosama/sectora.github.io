from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .models import AgentSpecification

app = FastAPI(
    title="Agent Factory API",
    version="0.1.0",
    description="Initial API foundation for Agent Factory.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "agent-factory-api",
        "version": "0.1.0",
    }


@app.post("/api/v1/agent-specifications/validate")
def validate_agent_specification(specification: AgentSpecification):
    return {
        "valid": True,
        "message": "Agent specification structure is valid.",
        "specification": specification.model_dump(mode="json"),
    }