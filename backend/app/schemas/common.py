from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class Message(BaseModel):
    message: str


class Page(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int


def paginate(items: List[T], total: int, page: int, page_size: int) -> Page[T]:
    return Page(items=items, total=total, page=page, page_size=page_size, pages=max(1, (total + page_size - 1) // page_size))


class KpiValue(BaseModel):
    label: str
    value: float
    unit: str = ""
    delta_pct: Optional[float] = None
    trend: str = "neutral"  # up | down | neutral


class DashboardSummary(BaseModel):
    patients_online: int
    critical_patients: int
    healthy_patients: int
    edge_devices: int
    offline_devices: int
    avg_battery: float
    hospital_occupancy: float
    today_alerts: int
    emergency_alerts: int
    ai_accuracy: float
    avg_inference_ms: float
    cpu_usage: float
    ram_usage: float
    bandwidth_saved_mb: float
    cloud_requests_saved: int
    kpis: List[KpiValue] = Field(default_factory=list)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
