from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


class ResearchExperiment(Base, TimestampMixin):
    __tablename__ = "research_experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="planned", index=True, nullable=False)
    # planned | running | completed | failed
    hypothesis: Mapped[Optional[str]] = mapped_column(Text(), nullable=True)
    dataset: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    runs: Mapped[list["TrainingRun"]] = relationship(
        back_populates="experiment", cascade="all, delete-orphan", lazy="selectin"
    )


class TrainingRun(Base):
    __tablename__ = "training_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    experiment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("research_experiments.id"), index=True, nullable=True)
    model_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    architecture: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    epochs: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    batch_size: Mapped[int] = mapped_column(Integer, default=64, nullable=False)
    learning_rate: Mapped[float] = mapped_column(Float, default=0.001, nullable=False)
    dataset_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_split: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)

    train_loss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    val_loss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    accuracy: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    precision: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recall: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    f1_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    roc_auc: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    confusion_matrix: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    epoch_metrics: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)  # per-epoch losses/acc
    duration_s: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True, nullable=False)
    # queued | running | completed | failed
    log_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(), default=utcnow, index=True, nullable=False)

    experiment: Mapped[Optional["ResearchExperiment"]] = relationship(back_populates="runs")
