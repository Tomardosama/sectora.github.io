from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, model_validator


class AutonomyLevel(str, Enum):
    assisted = "assisted"
    supervised = "supervised"
    bounded_autonomous = "bounded_autonomous"


class AgentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)


class AgentSpecification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    goal: str = Field(min_length=1, max_length=1000)
    inputs: list[AgentInput] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    autonomy_level: AutonomyLevel = AutonomyLevel.supervised
    approval_required: bool = True
    success_criteria: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def enforce_safe_defaults(self):
        if self.autonomy_level == AutonomyLevel.bounded_autonomous and not self.tools:
            raise ValueError(
                "bounded_autonomous requires at least one explicitly authorized tool"
            )
        if self.autonomy_level == AutonomyLevel.assisted and not self.approval_required:
            raise ValueError("assisted agents cannot execute actions; approval_required must be true")
        return self
