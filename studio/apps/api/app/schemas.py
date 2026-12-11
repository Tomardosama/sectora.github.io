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
    source: str = "manual"
    agent_output: dict | None = None


# ---------------------------------------------------------------- agentes

ContentAgent = Literal["ficha_propiedad", "guion_video"]


class GenerateDraftRequest(BaseModel):
    agent: ContentAgent
    name: str = Field(min_length=3, max_length=140)
    campaign_type: CampaignType
    budget_cop: float = Field(gt=0, le=100_000_000)
    duration_days: int = Field(ge=1, le=90)
    whatsapp_number: str = Field(min_length=8, max_length=30)
    zones: list[str] = Field(min_length=1, max_length=12)
    property_context: str = Field(default="", max_length=1500)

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


class InquiryReplyRequest(BaseModel):
    inquiry: str = Field(min_length=3, max_length=1500)
    property_context: str = Field(default="", max_length=1500)
    campaign_id: int | None = None


# ---------------------------------------------------------------- acceso

Role = Literal["owner", "admin", "editor", "reviewer"]
AssignableRole = Literal["admin", "editor", "reviewer"]


def _normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or cleaned.startswith("@") or cleaned.endswith("@") or " " in cleaned:
        raise ValueError("Ingresa un correo válido.")
    return cleaned


class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=200)
    country: str = Field(default="", max_length=60)
    currency: str = Field(default="COP", min_length=3, max_length=3)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.strip().lower()


class MemberCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    role: AssignableRole
    password: str = Field(min_length=10, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class UserRead(BaseModel):
    id: int
    name: str
    email: str


class OrganizationRead(BaseModel):
    id: int
    name: str
    country: str
    currency: str
    role: Role


class SessionRead(BaseModel):
    """El token de sesión no viaja en el cuerpo: va en una cookie HttpOnly."""

    expires_at: datetime
    csrf_token: str
    user: UserRead
    organization: OrganizationRead
    organizations: list[OrganizationRead]


class MeRead(BaseModel):
    csrf_token: str
    user: UserRead
    organization: OrganizationRead
    organizations: list[OrganizationRead]


class PasswordResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.strip().lower()


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=10, max_length=200)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=10, max_length=200)


class ResetLinkRead(BaseModel):
    url: str
    expires_at: datetime


class MemberRead(BaseModel):
    user_id: int
    name: str
    email: str
    role: Role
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
