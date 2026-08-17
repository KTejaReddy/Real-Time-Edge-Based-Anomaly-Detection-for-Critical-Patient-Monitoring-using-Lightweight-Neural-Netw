"""Inference service: run + log inference results, replay windows."""
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.ml.engine import run_inference
from app.models.inference import InferenceLog
from app.repositories.domain import InferenceRepository
from app.ws.manager import manager


class InferenceService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = InferenceRepository(db)

    def execute(
        self,
        *,
        window: list[dict],
        patient_id: Optional[int] = None,
        device_id: Optional[str] = None,
        model_id: Optional[int] = None,
        model_name: Optional[str] = None,
        edge_executed: bool = True,
        cpu_usage: float = 0.0,
        power_mw: float = 0.0,
        memory_kb: float = 0.0,
    ) -> InferenceLog:
        result = run_inference(window, model_name)
        log = self.repo.create(
            patient_id=patient_id,
            device_id=device_id,
            model_id=model_id,
            model_name=model_name,
            input_signature={"window_size": len(window)},
            anomaly_detected=result.anomaly_detected,
            anomaly_type=result.anomaly_type,
            confidence=result.confidence,
            risk_score=result.risk_score,
            decision=result.decision,
            latency_ms=result.latency_ms,
            cpu_usage=cpu_usage,
            power_mw=power_mw,
            memory_kb=memory_kb,
            edge_executed=edge_executed,
        )
        self.db.commit()

        payload = {
            "id": log.id,
            "patient_id": log.patient_id,
            "device_id": log.device_id,
            "model_name": log.model_name,
            "anomaly_detected": log.anomaly_detected,
            "anomaly_type": log.anomaly_type,
            "confidence": log.confidence,
            "risk_score": log.risk_score,
            "decision": log.decision,
            "latency_ms": log.latency_ms,
            "created_at": log.created_at.isoformat(),
        }
        safe_spawn(lambda: bus.publish("inference.completed", payload))
        safe_spawn(lambda: manager.broadcast("inference", "inference_update", payload))
        return log


inference = lambda db: InferenceService(db)  # noqa: E731
