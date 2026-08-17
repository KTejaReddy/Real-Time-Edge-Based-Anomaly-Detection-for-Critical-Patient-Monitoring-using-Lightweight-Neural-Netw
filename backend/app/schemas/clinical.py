from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


# ------------------------------------------------------------------ Patient
class PatientCreate(BaseModel):
    first_name: str
    last_name: str
    gender: str = "unknown"
    date_of_birth: Optional[date] = None
    blood_type: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    ward: str = "ICU-1"
    room: str = "A-101"
    bed: str = "01"
    primary_doctor_id: Optional[int] = None
    nurse_id: Optional[int] = None


class PatientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[date] = None
    blood_type: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: Optional[List[str]] = None
    conditions: Optional[List[str]] = None
    medications: Optional[List[str]] = None
    ward: Optional[str] = None
    room: Optional[str] = None
    bed: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    primary_doctor_id: Optional[int] = None
    nurse_id: Optional[int] = None


class PatientSummary(ORMModel):
    id: int
    mrn: str
    first_name: str
    last_name: str
    gender: str
    age: Optional[int] = None
    ward: str
    room: str
    bed: str
    status: str
    risk_score: float
    photo_url: Optional[str] = None
    admitted_at: datetime
    primary_doctor_id: Optional[int] = None
    nurse_id: Optional[int] = None


class PatientDetail(PatientSummary):
    blood_type: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    allergies: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    discharged_at: Optional[datetime] = None
    latest_vitals: Optional["VitalsReadingOut"] = None  # noqa: F821
    device_count: int = 0
    open_alerts: int = 0


# ------------------------------------------------------------------ Vitals
class VitalsReadingIn(BaseModel):
    patient_id: int
    device_id: Optional[str] = None
    hr: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    respiration: Optional[float] = None
    systolic: Optional[float] = None
    diastolic: Optional[float] = None
    stress_index: Optional[float] = None
    ecg_hrv: Optional[float] = None
    measured_at: Optional[datetime] = None


class VitalsReadingOut(ORMModel):
    id: int
    patient_id: int
    device_id: Optional[str] = None
    hr: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    respiration: Optional[float] = None
    systolic: Optional[float] = None
    diastolic: Optional[float] = None
    stress_index: Optional[float] = None
    ecg_hrv: Optional[float] = None
    risk_score: float
    anomaly: bool
    measured_at: datetime


# ------------------------------------------------------------------ Device
class DeviceCreate(BaseModel):
    device_id: str
    name: str
    device_type: str = "wearable_band"
    hardware_model: str = "EdgeBand-2000"
    firmware_version: str = "1.0.0"
    location: str = "ICU-1"
    patient_id: Optional[int] = None
    assigned_model_id: Optional[int] = None


class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    firmware_version: Optional[str] = None
    patient_id: Optional[int] = None
    assigned_model_id: Optional[int] = None
    edge_status: Optional[str] = None


class DeviceOut(ORMModel):
    id: int
    device_id: str
    name: str
    device_type: str
    hardware_model: str
    firmware_version: str
    ip_address: Optional[str] = None
    location: str
    battery_percent: float
    battery_status: str
    signal_strength: int
    cpu_usage: float
    memory_usage: float
    temperature: float
    power_mw: float
    edge_status: str
    is_connected: bool
    last_seen: datetime
    mqtt_topic: Optional[str] = None
    assigned_model_id: Optional[int] = None
    patient_id: Optional[int] = None


# ------------------------------------------------------------------- Alert
class AlertCreate(BaseModel):
    patient_id: int
    device_id: Optional[str] = None
    alert_type: str
    severity: str = "medium"
    message: str
    recommended_action: Optional[str] = None
    confidence: float = 0.9
    risk_score: float = 0.5
    source: str = "edge"


class AlertUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to_id: Optional[int] = None
    resolution_note: Optional[str] = None


class AlertAction(BaseModel):
    action: str  # acknowledge | escalate | assign | resolve | comment
    note: Optional[str] = None
    assigned_to_id: Optional[int] = None


class AlertEventOut(ORMModel):
    id: int
    alert_id: int
    action: str
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime


class AlertOut(ORMModel):
    id: int
    patient_id: int
    device_id: Optional[str] = None
    alert_type: str
    severity: str
    status: str
    source: str
    message: str
    recommended_action: Optional[str] = None
    confidence: float
    risk_score: float
    assigned_to_id: Optional[int] = None
    acknowledged_by_id: Optional[int] = None
    acknowledged_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None
    resolved_by_id: Optional[int] = None
    resolved_at: Optional[datetime] = None
    resolution_note: Optional[str] = None
    escalation_level: int
    created_at: datetime
    events: List[AlertEventOut] = Field(default_factory=list)


PatientDetail.model_rebuild()
