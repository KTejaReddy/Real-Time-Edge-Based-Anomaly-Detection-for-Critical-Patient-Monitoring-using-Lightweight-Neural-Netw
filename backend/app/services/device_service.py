"""Edge device service: heartbeats, telemetry, offline detection, provisioning."""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.async_utils import safe_spawn
from app.events.bus import bus
from app.models.device import EdgeDevice
from app.repositories.domain import DeviceRepository
from app.services.notification_service import NotificationService
from app.ws.manager import manager


class DeviceService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DeviceRepository(db)

    def heartbeat(self, device_id: str, payload: Optional[dict] = None) -> EdgeDevice:
        device = self.repo.get_by(device_id=device_id)
        payload = payload or {}
        if not device:
            # auto-provision unknown devices (simulator onboarding)
            device = self.repo.create(
                device_id=device_id,
                name=payload.get("name", f"Device {device_id}"),
                device_type=payload.get("device_type", "wearable_band"),
                hardware_model=payload.get("hardware_model", "EdgeBand-2000"),
                firmware_version=payload.get("firmware_version", "1.0.0"),
                location=payload.get("location", "ICU-1"),
                mqtt_topic=payload.get("mqtt_topic"),
            )
        device.last_seen = datetime.utcnow().replace(tzinfo=None)
        device.is_connected = True
        if "battery_percent" in payload:
            device.battery_percent = payload["battery_percent"]
        if "signal_strength" in payload:
            device.signal_strength = payload["signal_strength"]
        if "cpu_usage" in payload:
            device.cpu_usage = payload["cpu_usage"]
        if "memory_usage" in payload:
            device.memory_usage = payload["memory_usage"]
        if "temperature" in payload:
            device.temperature = payload["temperature"]
        if "power_mw" in payload:
            device.power_mw = payload["power_mw"]
        if "edge_status" in payload:
            device.edge_status = payload["edge_status"]
        if "patient_id" in payload:
            device.patient_id = payload["patient_id"]

        was_low_battery = device.battery_percent <= 15
        device.edge_status = "low_battery" if device.battery_percent <= 15 else "online"
        self.db.commit()

        snap = self._serialize(device)
        safe_spawn(lambda: manager.broadcast("devices", "device_update", snap))
        safe_spawn(lambda: bus.publish("device.status", snap))

        if was_low_battery:
            NotificationService(self.db).create(
                title="Low battery",
                message=f"{device.name} ({device.device_id}) battery at {device.battery_percent:.0f}%.",
                level="warning",
                category="device",
            )
        return device

    def mark_offline(self, device: EdgeDevice) -> EdgeDevice:
        device.is_connected = False
        device.edge_status = "offline"
        self.db.commit()
        safe_spawn(lambda: manager.broadcast("devices", "device_offline", self._serialize(device)))
        return device

    def detect_offline(self, stale_seconds: int = 30) -> list[EdgeDevice]:
        cutoff = datetime.utcnow().replace(tzinfo=None)
        cutoff -= timedelta(seconds=stale_seconds)
        offline = []
        for device in self.repo.list():
            if device.is_connected and device.last_seen < cutoff:
                self.mark_offline(device)
                offline.append(device)
        return offline

    @staticmethod
    def _serialize(device: EdgeDevice) -> dict:
        return {
            "id": device.id,
            "device_id": device.device_id,
            "name": device.name,
            "device_type": device.device_type,
            "edge_status": device.edge_status,
            "battery_percent": device.battery_percent,
            "signal_strength": device.signal_strength,
            "cpu_usage": device.cpu_usage,
            "memory_usage": device.memory_usage,
            "temperature": device.temperature,
            "power_mw": device.power_mw,
            "is_connected": device.is_connected,
            "patient_id": device.patient_id,
            "last_seen": device.last_seen.isoformat(),
        }


device_svc = lambda db: DeviceService(db)  # noqa: E731
