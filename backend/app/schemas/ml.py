from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


# --------------------------------------------------------------- Edge Model
class ModelCreate(BaseModel):
    name: str
    slug: Optional[str] = None
    version: str = "1.0.0"
    framework: str = "pytorch"  # tflite | onnx | pytorch | sklearn
    architecture: str = "tiny_cnn"  # tiny_cnn | tiny_lstm | autoencoder | isolation_forest | ensemble
    description: Optional[str] = None
    input_channels: int = 8
    window_size: int = 128


class ModelUpdate(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class ModelDeploy(BaseModel):
    device_ids: List[str] = Field(default_factory=list)  # empty = all compatible devices


class ModelOut(ORMModel):
    id: int
    name: str
    slug: str
    version: str
    framework: str
    architecture: str
    description: Optional[str] = None
    input_shape: list = Field(default_factory=list)
    input_channels: int
    window_size: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    latency_ms: float
    size_kb: float
    params_millions: float
    power_mw: float
    memory_kb: float
    status: str
    deployed_at: Optional[datetime] = None
    deployed_device_count: int
    created_by: Optional[int] = None
    created_at: datetime


# --------------------------------------------------------------- Inference
class InferenceLogOut(ORMModel):
    id: int
    patient_id: Optional[int] = None
    device_id: Optional[str] = None
    model_id: Optional[int] = None
    model_name: Optional[str] = None
    anomaly_detected: bool
    anomaly_type: Optional[str] = None
    confidence: float
    risk_score: float
    decision: str
    latency_ms: float
    cpu_usage: float
    power_mw: float
    memory_kb: float
    edge_executed: bool
    created_at: datetime


class InferenceRequest(BaseModel):
    """Replay a vitals window through a deployed model (used by Simulation Lab)."""
    model_id: int
    window: List[dict]


# ------------------------------------------------------------- Research
class ExperimentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    hypothesis: Optional[str] = None
    dataset: Optional[str] = None


class ExperimentOut(ORMModel):
    id: int
    name: str
    description: Optional[str] = None
    status: str
    hypothesis: Optional[str] = None
    dataset: Optional[str] = None
    metrics: dict = Field(default_factory=dict)
    created_by: Optional[int] = None
    created_at: datetime
    runs: List["TrainingRunOut"] = Field(default_factory=list)


class TrainingRunCreate(BaseModel):
    experiment_id: Optional[int] = None
    model_id: Optional[int] = None
    model_name: Optional[str] = None
    architecture: str = "tiny_cnn"
    epochs: int = 10
    batch_size: int = 64
    learning_rate: float = 0.001
    dataset_size: int = 10000
    validation_split: float = 0.2


class TrainingRunOut(ORMModel):
    id: int
    experiment_id: Optional[int] = None
    model_id: Optional[int] = None
    model_name: Optional[str] = None
    architecture: Optional[str] = None
    epochs: int
    batch_size: int
    learning_rate: float
    dataset_size: int
    validation_split: float
    train_loss: Optional[float] = None
    val_loss: Optional[float] = None
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    roc_auc: Optional[float] = None
    confusion_matrix: Optional[list] = None
    epoch_metrics: Optional[list] = None
    duration_s: Optional[float] = None
    status: str
    created_at: datetime


# ------------------------------------------------------------- Simulation
class SimulationCreate(BaseModel):
    scenario: str
    name: Optional[str] = None
    patient_id: Optional[int] = None
    device_id: Optional[str] = None
    duration_s: float = 60.0
    params: dict = Field(default_factory=dict)


class SimulationOut(ORMModel):
    id: int
    scenario: str
    name: str
    status: str
    patient_id: Optional[int] = None
    device_id: Optional[str] = None
    duration_s: float
    params: dict = Field(default_factory=dict)
    result: Optional[dict] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_by: Optional[int] = None
    created_at: datetime


ExperimentOut.model_rebuild()
