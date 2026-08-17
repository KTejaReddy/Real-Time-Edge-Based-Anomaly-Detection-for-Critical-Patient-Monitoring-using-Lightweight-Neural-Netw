"""Telemetry pipeline: ingest vitals -> run edge inference -> raise alerts -> fan out."""
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.ml.engine import run_inference
from app.models.vitals import VitalsReading
from app.repositories.domain import PatientRepository, VitalsRepository
from app.services.alert_service import AlertService
from app.ws.manager import manager

logger = logging.getLogger("edgecare.telemetry")

# dedupe: don't spam identical alerts for the same patient/channel within N minutes
_DEDUPE_WINDOW_S = 300
_last_alert: dict[tuple[int, str], float] = {}

_RECOMMENDATIONS = {
    "bradycardia": "Prepare atropine; check HR trend; notify cardiology.",
    "tachycardia": "Assess for fever/hypovolemia; obtain 12-lead ECG; monitor rhythm.",
    "hypoxia": "Administer O2; verify SpO2 probe placement; check airway.",
    "hyperthermia": "Antipyretics; cooling protocol; blood cultures if febrile.",
    "hypothermia": "Active rewarming; warm IV fluids; monitor core temp.",
    "bradypnea": "Assess airway; consider naloxone if opioid-related; support ventilation.",
    "tachypnea": "Evaluate respiratory distress; ABG; treat underlying cause.",
    "hypertension": "Evaluate for hypertensive emergency; titrate anti-hypertensives.",
    "hypotension": "Fluid bolus; assess perfusion; consider vasopressors.",
    "arrhythmia": "Obtain rhythm strip; review for AF/VT; cardiology consult.",
    "device_failure": "Swap device; verify sensor connection; check battery.",
    "sensor_failure": "Reattach sensor; calibrate; verify waveform quality.",
    "low_battery": "Replace device battery or dock for charging immediately.",
    "disconnection": "Re-establish connection; verify gateway link; check MQTT status.",
}

_SEVERITY_BY_DECISION = {"warning": "high", "critical": "critical"}


class TelemetryService:
    def __init__(self, db: Session):
        self.db = db
        self.vitals_repo = VitalsRepository(db)
        self.patients = PatientRepository(db)

    def ingest(self, payload: dict) -> VitalsReading:
        """Single-sample ingestion from edge simulator / MQTT bridge."""
        patient_id = int(payload["patient_id"])
        device_id = payload.get("device_id")

        reading = self.vitals_repo.create(
            patient_id=patient_id,
            device_id=device_id,
            hr=payload.get("hr"),
            spo2=payload.get("spo2"),
            temperature=payload.get("temperature"),
            respiration=payload.get("respiration"),
            systolic=payload.get("systolic"),
            diastolic=payload.get("diastolic"),
            stress_index=payload.get("stress_index"),
            ecg_hrv=payload.get("ecg_hrv"),
            measured_at=payload.get("measured_at"),
        )
        self.db.flush()

        # Edge inference on a rolling window (last ~60 samples)
        window = self._rolling_window(patient_id, 60)
        result = run_inference(window)

        reading.risk_score = result.risk_score
        reading.anomaly = result.anomaly_detected
        self.db.commit()

        if result.anomaly_detected:
            self._maybe_alert(patient_id, device_id, result)

        # Fan out to monitoring clients (throttled ~1/sec via caller)
        safe_spawn(lambda: manager.broadcast(
                "vitals",
                "vitals_update",
                {
                    "patient_id": patient_id,
                    "device_id": device_id,
                    "hr": reading.hr,
                    "spo2": reading.spo2,
                    "temperature": reading.temperature,
                    "respiration": reading.respiration,
                    "systolic": reading.systolic,
                    "diastolic": reading.diastolic,
                    "stress_index": reading.stress_index,
                    "risk_score": reading.risk_score,
                    "anomaly": reading.anomaly,
                    "measured_at": reading.measured_at.isoformat(),
                },
            ))
        safe_spawn(lambda: bus.publish("vitals.received", {"patient_id": patient_id}))
        return reading

    def _rolling_window(self, patient_id: int, n: int) -> list[dict]:
        rows = self.vitals_repo.recent_vitals(patient_id, window_s=3600, limit=n)
        return [
            {
                "hr": r.hr,
                "spo2": r.spo2,
                "temperature": r.temperature,
                "respiration": r.respiration,
                "systolic": r.systolic,
                "diastolic": r.diastolic,
                "stress_index": r.stress_index,
            }
            for r in rows
        ]

    def _maybe_alert(self, patient_id: int, device_id: Optional[str], result) -> None:
        import time

        key = (patient_id, result.anomaly_type or "unknown")
        now = time.time()
        if key in _last_alert and now - _last_alert[key] < _DEDUPE_WINDOW_S:
            return
        _last_alert[key] = now

        patient = self.patients.get(patient_id)
        alert_type = result.anomaly_type or "irregular_ecg"
        try:
            AlertService(self.db).create_alert(
                patient_id=patient_id,
                device_id=device_id,
                alert_type=alert_type,
                severity=_SEVERITY_BY_DECISION.get(result.decision, "high"),
                message=f"{alert_type.replace('_', ' ').title()} detected for "
                f"{patient.full_name if patient else f'patient #{patient_id}'} "
                f"(confidence {result.confidence * 100:.0f}%)",
                recommended_action=_RECOMMENDATIONS.get(alert_type, "Notify clinical team."),
                confidence=result.confidence,
                risk_score=result.risk_score,
                source="edge",
            )
        except Exception:  # noqa: BLE001
            logger.exception("failed to raise alert for patient %s", patient_id)


telemetry = lambda db: TelemetryService(db)  # noqa: E731
