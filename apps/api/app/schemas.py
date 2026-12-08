from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator
CampaignType = Literal["property_sale", "property_rent", "owner_acquisition", "brand"]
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
    def clean_zones(cls, value):
        cleaned = list(dict.fromkeys(z.strip() for z in value if z.strip()))
        if not cleaned: raise ValueError("Selecciona al menos una zona.")
        return cleaned
    @field_validator("whatsapp_number")
    @classmethod
    def validate_phone(cls, value):
        if len("".join(c for c in value if c.isdigit())) < 8: raise ValueError("Incluye el código de país.")
        return value
class CampaignDraftRead(BaseModel):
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
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}
