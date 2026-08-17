"""Edge Model Manager: registry, deployment, versioning, comparison."""
import re
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.ml.engine import registry as ml_registry
from app.models.device import EdgeDevice
from app.models.model import EdgeModel
from app.models.user import User
from app.repositories.domain import DeviceRepository, ModelRepository
from app.services.notification_service import NotificationService
from app.ws.manager import manager


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class ModelService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ModelRepository(db)

    def create(self, data, actor: Optional[User] = None) -> EdgeModel:
        model = self.repo.create(
            name=data.name,
            slug=data.slug or slugify(data.name),
            version=data.version,
            framework=data.framework,
            architecture=data.architecture,
            description=data.description,
            input_channels=data.input_channels,
            window_size=data.window_size,
            created_by=actor.id if actor else None,
        )
        self.db.commit()
        return model

    def register_metrics(self, model_id: int, metrics: dict) -> EdgeModel:
        model = self.repo.get(model_id)
        if not model:
            raise ValueError("model not found")
        for field in ("accuracy", "precision", "recall", "f1_score", "roc_auc", "latency_ms",
                      "size_kb", "params_millions", "power_mw", "memory_kb"):
            if field in metrics and metrics[field] is not None:
                setattr(model, field, metrics[field])
        self.db.commit()
        return model

    def deploy(self, model_id: int, device_ids: Optional[list[str]] = None, actor: Optional[User] = None) -> dict:
        model = self.repo.get(model_id)
        if not model:
            raise ValueError("model not found")
        devices_repo = DeviceRepository(self.db)
        if device_ids:
            devices = [devices_repo.get_by(device_id=d) for d in device_ids]
            devices = [d for d in devices if d]
        else:
            devices = devices_repo.list(filters={"is_connected": True})

        for device in devices:
            device.assigned_model_id = model.id
            device.firmware_version = f"{model.version}"
        self.db.flush()

        model.status = "deployed"
        model.deployed_at = datetime.utcnow().replace(tzinfo=None)
        model.deployed_device_count = len(devices)
        self.db.commit()

        payload = {"id": model.id, "name": model.name, "version": model.version, "devices": len(devices)}
        safe_spawn(lambda: bus.publish("model.deployed", payload))
        safe_spawn(lambda: manager.broadcast("system", "model_deployed", payload))
        NotificationService(self.db).create(
            title="Model deployed",
            message=f"{model.name} v{model.version} deployed to {len(devices)} device(s).",
            level="success",
            category="model",
        )
        return payload

    def compare(self, model_ids: list[int]) -> list[dict]:
        out = []
        for mid in model_ids:
            m = self.repo.get(mid)
            if not m:
                continue
            out.append(
                {
                    "id": m.id,
                    "name": m.name,
                    "architecture": m.architecture,
                    "framework": m.framework,
                    "accuracy": m.accuracy,
                    "precision": m.precision,
                    "recall": m.recall,
                    "f1_score": m.f1_score,
                    "roc_auc": m.roc_auc,
                    "latency_ms": m.latency_ms,
                    "size_kb": m.size_kb,
                    "params_millions": m.params_millions,
                    "power_mw": m.power_mw,
                    "memory_kb": m.memory_kb,
                    "status": m.status,
                }
            )
        return out

    def backends(self) -> list[dict]:
        return [{"name": b, "available": True} for b in ml_registry.list_backends()]


model_svc = lambda db: ModelService(db)  # noqa: E731
