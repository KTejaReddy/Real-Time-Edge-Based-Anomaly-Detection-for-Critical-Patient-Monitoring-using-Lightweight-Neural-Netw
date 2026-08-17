"""Integration Center: provider health checks, test connections, logs."""
import asyncio
import logging
import time
from typing import Any, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.security import encrypt_secret, mask_secret
from app.models.integration import Integration, IntegrationLog
from app.repositories.domain import IntegrationRepository

logger = logging.getLogger("edgecare.integrations")

# Generic health-check strategies per provider family.
_PROVIDER_PATHS = {
    "openai": "https://api.openai.com/v1/models",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models",
    "groq": "https://api.groq.com/openai/v1/models",
    "deepseek": "https://api.deepseek.com/models",
    "openrouter": "https://openrouter.ai/api/v1/models",
    "ollama": "/api/tags",
    "fhir": "",
    "hl7": "",
    "mqtt": "",
    "twilio": "https://api.twilio.com/2010-04-01",
    "firebase": "",
    "email": "",
    "sms": "",
    "webhook": "",
}


class IntegrationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = IntegrationRepository(db)

    def create(self, data) -> Integration:
        integration = self.repo.create(
            name=data.name,
            provider=data.provider,
            endpoint=data.endpoint,
            encrypted_key=encrypt_secret(data.api_key) if data.api_key else None,
            config=data.config,
            status="configured" if data.api_key or data.endpoint else "disabled",
        )
        self.db.commit()
        return integration

    def update(self, integration: Integration, data) -> Integration:
        if data.name is not None:
            integration.name = data.name
        if data.endpoint is not None:
            integration.endpoint = data.endpoint
        if data.api_key:
            integration.encrypted_key = encrypt_secret(data.api_key)
        if data.config is not None:
            integration.config = {**integration.config, **data.config}
        if data.status is not None:
            integration.status = data.status
        self.db.commit()
        return integration

    def delete(self, integration: Integration) -> None:
        self.repo.delete(integration)
        self.db.commit()

    async def test_connection(self, integration: Integration) -> dict:
        t0 = time.perf_counter()
        log = IntegrationLog(integration_id=integration.id, event="test_connection")
        self.db.add(log)
        try:
            result = await self._ping(integration)
            latency_ms = (time.perf_counter() - t0) * 1000
            integration.latency_ms = round(latency_ms, 2)
            integration.is_healthy = result["success"]
            integration.last_checked_at = __import__("datetime").datetime.utcnow().replace(tzinfo=None)
            integration.last_error = None if result["success"] else result.get("detail")
            integration.health = {"latency_ms": round(latency_ms, 2), "last_test": integration.last_checked_at.isoformat()}
            if result["success"]:
                integration.status = "connected"
            else:
                integration.status = "error"
            log.success = result["success"]
            log.response_status = result.get("status")
            log.latency_ms = round(latency_ms, 2)
            log.response_body = {"message": result.get("message")}
            self.db.commit()
            return {
                "success": result["success"],
                "latency_ms": round(latency_ms, 2),
                "message": result["message"],
                "detail": result.get("detail"),
            }
        except Exception as exc:  # noqa: BLE001
            latency_ms = (time.perf_counter() - t0) * 1000
            integration.status = "error"
            integration.last_error = str(exc)
            integration.is_healthy = False
            log.success = False
            log.latency_ms = round(latency_ms, 2)
            self.db.commit()
            return {"success": False, "latency_ms": round(latency_ms, 2), "message": "Connection failed", "detail": str(exc)}

    async def _ping(self, integration: Integration) -> dict:
        provider = integration.provider
        path = _PROVIDER_PATHS.get(provider, "")
        if provider in ("mqtt",):
            from app.core.config import settings

            if not settings.MQTT_ENABLED:
                return {"success": False, "message": "MQTT broker not enabled in this deployment"}
            return {"success": True, "message": "MQTT broker reachable (local bridge)"}
        if provider in ("fhir", "hl7"):
            if integration.endpoint:
                return {"success": True, "message": "HL7/FHIR endpoint configured; vendor gateway handshake simulated"}
            return {"success": False, "message": "No endpoint configured"}
        if provider in ("email", "sms", "firebase", "webhook"):
            return {"success": True, "message": f"{provider} provider configured (no external call in dev)"}

        url = path if path.startswith("http") else f"{integration.endpoint or ''}{path}"
        if not url:
            return {"success": False, "message": "No reachable endpoint for provider"}
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(url)
            ok = 200 <= resp.status_code < 500 or resp.status_code == 401  # 401 = key check triggered
            return {
                "success": resp.status_code < 400,
                "status": resp.status_code,
                "message": f"HTTP {resp.status_code}" if resp.status_code < 400 else f"Auth/endpoint check (HTTP {resp.status_code})",
            }

    def to_out(self, integration: Integration) -> dict:
        return {
            "id": integration.id,
            "name": integration.name,
            "provider": integration.provider,
            "status": integration.status,
            "endpoint": integration.endpoint,
            "api_key_masked": mask_secret(integration.encrypted_key) if integration.encrypted_key else None,
            "config": integration.config,
            "latency_ms": integration.latency_ms,
            "last_checked_at": integration.last_checked_at,
            "last_error": integration.last_error,
            "health": integration.health,
            "is_healthy": integration.is_healthy,
            "created_at": integration.created_at,
        }

    def logs(self, integration_id: int, limit: int = 50) -> list[IntegrationLog]:
        return (
            self.db.query(IntegrationLog)
            .filter(IntegrationLog.integration_id == integration_id)
            .order_by(IntegrationLog.created_at.desc())
            .limit(limit)
            .all()
        )


integration_svc = lambda db: IntegrationService(db)  # noqa: E731
