from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CampaignType = Literal["property_sale", "property_rent", "owner_acquisition", "brand"]
CampaignStatus = Literal["draft", "pending_review", "approved", "changes_requested"]


class CampaignDraftCreate(BaseModel):
    name: str = Field(min_length=3, max_length=140)
    objective: Literal["whatsapp_conversations"] = "whatsapp_conversations"
    campaign_type: CampaignType
    budget_cop: float = Field(gt=0, le=100_000_000)
    duration_days: int = Field(ge=1, le=90)
    whatsapp_number: str = Field(min_length=8, max_length=30)
    zones: list[str] = Field(min_length=1, max_length=12)
    property_context: str = Field(default="", max_length=1500)
    primary_text: str = Field(min_length=20, max_length=2000)
    headline: str = Field(min_length=5, max_length=80)

    @field_validator("zones")
    @classmethod
    def clean_zones(cls, value: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(zone.strip() for zone in value if zone.strip()))
        if not cleaned:
            raise ValueError("Selecciona al menos una zona.")
        return cleaned

    @field_validator("whatsapp_number")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if len("".join(char for char in value if char.isdigit())) < 8:
            raise ValueError("Incluye el código de país.")
        return value.strip()


class CampaignDraftUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=140)
    campaign_type: CampaignType | None = None
    budget_cop: float | None = Field(default=None, gt=0, le=100_000_000)
    duration_days: int | None = Field(default=None, ge=1, le=90)
    whatsapp_number: str | None = Field(default=None, min_length=8, max_length=30)
    zones: list[str] | None = Field(default=None, min_length=1, max_length=12)
    property_context: str | None = Field(default=None, max_length=1500)
    primary_text: str | None = Field(default=None, min_length=20, max_length=2000)
    headline: str | None = Field(default=None, min_length=5, max_length=80)

    @field_validator("zones")
    @classmethod
    def clean_zones(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        cleaned = list(dict.fromkeys(zone.strip() for zone in value if zone.strip()))
        if not cleaned:
            raise ValueError("Selecciona al menos una zona.")
        return cleaned

    @field_validator("whatsapp_number")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is not None and len("".join(char for char in value if char.isdigit())) < 8:
            raise ValueError("Incluye el código de país.")
        return value.strip() if value else value


class CampaignDraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    objective: str
    campaign_type: str
    budget_cop: float
    duration_days: int
    whatsapp_number: str
    zones: list[str]
    property_context: str
    primary_text: str
    headline: str
    status: CampaignStatus
    created_at: datetime


class CampaignActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    campaign_id: int
    event_type: str
    message: str
    actor: str
    created_at: datetime
    campaign_name: str | None = None


class ReviewDecision(BaseModel):
    decision: Literal["approve", "request_changes"]
    note: str = Field(default="", max_length=500)


class DashboardSummary(BaseModel):
    total_campaigns: int
    draft_campaigns: int
    pending_review: int
    approved_campaigns: int
    changes_requested: int
    planned_budget_cop: float
