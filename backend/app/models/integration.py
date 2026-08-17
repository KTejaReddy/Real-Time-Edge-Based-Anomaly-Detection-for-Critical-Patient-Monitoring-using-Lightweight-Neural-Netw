from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class Integration(Base, TimestampMixin):
    __tablename__ = "integrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    provider: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    # openai | gemini | groq | deepseek | openrouter | ollama |
    # fhir | hl7 | mqtt | twilio | firebase | email | sms | webhook
    status: Mapped[str] = mapped_column(String(24), default="disabled", index=True, nullable=False)
    # disabled | configured | connected | error

    encrypted_key: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    endpoint: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    health: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_healthy: Mapped[bool] = mapped_column(default=False, nullable=False)

    logs: Mapped[list["IntegrationLog"]] = relationship(
        back_populates="integration", cascade="all, delete-orphan", lazy="selectin"
    )


class IntegrationLog(Base):
    __tablename__ = "integration_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    integration_id: Mapped[int] = mapped_column(ForeignKey("integrations.id"), index=True, nullable=False)
    event: Mapped[str] = mapped_column(String(64), nullable=False)
    request_summary: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    response_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_body: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    success: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, index=True, nullable=False)

    integration: Mapped["Integration"] = relationship(back_populates="logs")
