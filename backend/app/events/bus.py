"""Lightweight async event bus. Services publish; handlers subscribe.

Events:
  vitals.received        data: {patient_id, vitals, risk_score, anomaly}
  alert.created          data: Alert dict
  alert.updated          data: Alert dict
  device.status          data: device dict
  inference.completed    data: inference dict
  model.deployed         data: model dict
  notification.created   data: notification dict
  simulation.completed   data: simulation dict
"""
import asyncio
import logging
from collections import defaultdict
from typing import Awaitable, Callable

logger = logging.getLogger("edgecare.events")

Handler = Callable[[str, dict], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        self._subscribers[event].append(handler)

    async def publish(self, event: str, data: dict) -> None:
        for handler in list(self._subscribers.get(event, [])):
            try:
                await handler(event, data)
            except Exception:  # noqa: BLE001 - handlers must never break the publisher
                logger.exception("event handler failed for %s", event)


bus = EventBus()
