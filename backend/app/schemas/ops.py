from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


# ------------------------------------------------------------ Integrations
class IntegrationCreate(BaseModel):
    name: str
    provider: str
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)


class IntegrationUpdate(BaseModel):
    name: Optional[str] = None
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class IntegrationOut(ORMModel):
    id: int
    name: str
    provider: str
    status: str
    endpoint: Optional[str] = None
    api_key_masked: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    latency_ms: float
    last_checked_at: Optional[datetime] = None
    last_error: Optional[str] = None
    health: Dict[str, Any] = Field(default_factory=dict)
    is_healthy: bool
    created_at: datetime


class IntegrationTestOut(BaseModel):
    success: bool
    latency_ms: float
    message: str
    detail: Optional[str] = None


class IntegrationLogOut(ORMModel):
    id: int
    integration_id: int
    event: str
    request_summary: Optional[str] = None
    response_status: Optional[int] = None
    latency_ms: float
    success: bool
    created_at: datetime


# ---------------------------------------------------------- Notifications
class NotificationOut(ORMModel):
    id: int
    user_id: Optional[int] = None
    title: str
    message: str
    level: str
    category: str
    action_url: Optional[str] = None
    read: bool
    read_at: Optional[datetime] = None
    created_at: datetime


class MarkReadRequest(BaseModel):
    ids: Optional[List[int]] = None  # None => all


# ---------------------------------------------------------------- Audit
class AuditLogOut(ORMModel):
    id: int
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    actor_role: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Optional[dict] = None
    ip_address: Optional[str] = None
    outcome: str
    created_at: datetime


# ---------------------------------------------------------------- Settings
class SystemSettings(BaseModel):
    alert_auto_escalation: bool = True
    escalation_after_minutes: int = 5
    critical_alert_ttl_minutes: int = 1440
    telemetry_interval_s: int = 2
    mqtt_enabled: bool = False
    inference_confidence_threshold: float = 0.85
    edge_upload_strategy: str = "summary_only"  # summary_only | full | hybrid
    bandwidth_save_mode: bool = True
    retention_days_vitals: int = 30
    retention_days_alerts: int = 90
    twilio_enabled: bool = False
    sms_alert_threshold: str = "critical"
    email_alert_threshold: str = "high"
