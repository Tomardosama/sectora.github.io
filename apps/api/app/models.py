from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class CampaignDraft(Base):
    __tablename__ = "campaign_drafts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(140))
    objective: Mapped[str] = mapped_column(String(40))
    campaign_type: Mapped[str] = mapped_column(String(40))
    budget_cop: Mapped[float] = mapped_column(Float)
    duration_days: Mapped[int] = mapped_column(Integer)
    whatsapp_number: Mapped[str] = mapped_column(String(30))
    zones: Mapped[str] = mapped_column(Text)
    property_context: Mapped[str] = mapped_column(Text, default="")
    primary_text: Mapped[str] = mapped_column(Text)
    headline: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
