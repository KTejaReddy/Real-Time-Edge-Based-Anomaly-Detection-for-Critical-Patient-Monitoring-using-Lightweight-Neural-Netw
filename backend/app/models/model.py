from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class EdgeModel(Base, TimestampMixin):
    __tablename__ = "edge_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    framework: Mapped[str] = mapped_column(String(24), default="pytorch", nullable=False)
    # tflite | onnx | pytorch | sklearn
    architecture: Mapped[str] = mapped_column(String(32), nullable=False)
    # tiny_cnn | tiny_lstm | autoencoder | isolation_forest | ensemble | heng

    description: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    input_shape: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    input_channels: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    window_size: Mapped[int] = mapped_column(Integer, default=128, nullable=False)

    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    precision: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recall: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    size_kb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    params_millions: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    power_mw: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    memory_kb: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    status: Mapped[str] = mapped_column(String(24), default="draft", index=True, nullable=False)
    # draft | validating | validated | deployed | archived
    deployed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(), nullable=True)
    deployed_device_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    artifact_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    created_by: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
