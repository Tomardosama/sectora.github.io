from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CampaignDraft(Base):
    __tablename__ = "campaign_drafts"
    __table_args__ = (
        Index("ix_campaign_drafts_status_created", "status", "id"),
    )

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
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    activities: Mapped[list["CampaignActivity"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="CampaignActivity.id.desc()",
    )


class CampaignActivity(Base):
    __tablename__ = "campaign_activities"
    __table_args__ = (Index("ix_campaign_activities_created", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    campaign_id: Mapped[int] = mapped_column(
        ForeignKey("campaign_drafts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    actor: Mapped[str] = mapped_column(String(80), default="system", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    campaign: Mapped[CampaignDraft] = relationship(back_populates="activities")
