"""Simulation Lab: realistic scenario runner that drives telemetry + alerts.

Scenarios emulate what an edge device would send during a clinical event.
Each scenario is a function that yields (delay_seconds, vitals_patch, events[]).
"""
import asyncio
import math
import random
import time
from datetime import datetime
from typing import AsyncIterator, Callable

from sqlalchemy.orm import Session

from app.models.simulation import SimulationRun
from app.repositories.domain import PatientRepository
from app.services.telemetry_service import TelemetryService

SCENARIOS: dict[str, Callable[[dict], AsyncIterator[tuple[float, dict, list[str]]]]] = {}


def scenario(name: str):
    def deco(fn):
        SCENARIOS[name] = fn
        return fn

    return deco


def _base_vitals(seed: int) -> dict:
    rng = random.Random(seed)
    return {
        "hr": 72 + rng.uniform(-4, 4),
        "spo2": 97.5 + rng.uniform(-1.2, 0.5),
        "temperature": 36.7 + rng.uniform(-0.2, 0.2),
        "respiration": 15 + rng.uniform(-1, 1),
        "systolic": 120 + rng.uniform(-6, 6),
        "diastolic": 78 + rng.uniform(-4, 4),
        "stress_index": 20 + rng.uniform(-5, 5),
    }


@scenario("cardiac_arrest")
async def _cardiac_arrest(params):
    base = _base_vitals(11)
    yield 0.0, {**base}, ["scenario.started"]
    for i in range(60):
        # HR collapses toward PEA/asystole; SpO2 falls; temp stable
        hr = max(0, 82 - i * 1.6)
        spo2 = max(55, 97 - i * 0.7)
        yield 1.0, {**base, "hr": hr, "spo2": spo2, "stress_index": 5}, (["anomaly.hr"] if hr < 35 else [])
    yield 1.0, {**base, "hr": 0, "spo2": 40, "stress_index": 0}, ["anomaly.hr", "anomaly.spo2", "event.flatline"]


@scenario("arrhythmia")
async def _arrhythmia(params):
    base = _base_vitals(22)
    for i in range(90):
        # irregular bursts of tachycardia
        if 20 <= i < 25 or 45 <= i < 50 or 70 <= i < 75:
            hr = 148 + random.uniform(-8, 8)
        else:
            hr = 74 + random.uniform(-6, 6)
        yield 1.0, {**base, "hr": hr}, (["anomaly.hr"] if hr > 130 else [])


@scenario("respiratory_failure")
async def _respiratory_failure(params):
    base = _base_vitals(33)
    for i in range(90):
        resp = max(2, 15 - i * 0.15)
        spo2 = max(62, 97 - i * 0.4)
        yield 1.0, {**base, "respiration": resp, "spo2": spo2}, (["anomaly.respiration"] if resp < 9 else [])


@scenario("sensor_failure")
async def _sensor_failure(params):
    base = _base_vitals(44)
    for i in range(60):
        if 15 <= i < 25:
            yield 1.0, {**base, "spo2": None}, ["event.sensor_lost"]
        else:
            yield 1.0, base, []


@scenario("battery_failure")
async def _battery_failure(params):
    base = _base_vitals(55)
    for i in range(60):
        battery = max(0, 100 - i * 1.7)
        yield 1.0, base, (["event.low_battery"] if battery <= 15 else []) + (["event.device_offline"] if battery == 0 else [])


@scenario("network_failure")
async def _network_failure(params):
    base = _base_vitals(66)
    for i in range(60):
        if 10 <= i < 30:
            yield 1.0, None, ["event.link_down"]
        else:
            yield 1.0, base, []


@scenario("cloud_failure")
async def _cloud_failure(params):
    base = _base_vitals(77)
    for i in range(60):
        # Edge continues local inference; cloud down
        yield 1.0, base, (["event.cloud_unreachable"] if i == 5 else [])
        if i == 20:
            yield 0.0, {**base, "hr": 158}, ["anomaly.hr", "event.edge_autonomy"]


@scenario("edge_recovery")
async def _edge_recovery(params):
    base = _base_vitals(88)
    for i in range(90):
        if 10 <= i < 25:
            yield 1.0, {**base, "hr": 44}, ["anomaly.hr"]
        elif 25 <= i < 35:
            yield 1.0, {**base, "hr": 96}, ["event.edge_restarting"]
        else:
            yield 1.0, {**base, "hr": 76}, ["event.edge_recovered"]


@scenario("alert_propagation")
async def _alert_propagation(params):
    base = _base_vitals(99)
    events = ["event.cloud_unreachable", "event.link_down", "event.sensor_lost", "event.low_battery"]
    for i in range(80):
        if i < len(events):
            yield 1.0, base, [events[i]]
        else:
            yield 1.0, base, []


class SimulationService:
    def __init__(self, db: Session):
        self.db = db
        self.telemetry = TelemetryService(db)
        self.patients = PatientRepository(db)

    def create(self, data, actor_id: int | None = None) -> SimulationRun:
        run = SimulationRun(
            scenario=data.scenario,
            name=data.name or data.scenario.replace("_", " ").title(),
            patient_id=data.patient_id,
            device_id=data.device_id,
            duration_s=data.duration_s,
            params=data.params,
            created_by=actor_id,
        )
        self.db.add(run)
        self.db.commit()
        return run

    def get(self, run_id: int) -> SimulationRun | None:
        return self.db.get(SimulationRun, run_id)

    async def run(self, run: SimulationRun) -> SimulationRun:
        generator = SCENARIOS.get(run.scenario)
        if not generator:
            run.status = "aborted"
            self.db.commit()
            return run

        run.status = "running"
        run.started_at = datetime.utcnow().replace(tzinfo=None)
        self.db.commit()

        patient_id = run.patient_id or self._pick_patient()
        try:
            async for delay, vitals_patch, _events in generator(run.params):
                if vitals_patch is not None:
                    payload = {"patient_id": patient_id, "device_id": run.device_id, **vitals_patch}
                    self.telemetry.ingest(payload)
                await asyncio.sleep(delay)
            run.status = "completed"
            run.result = {
                "patient_id": patient_id,
                "samples": int(run.duration_s / 1.0),
                "alerts_raised": self._count_new_alerts(patient_id, run.started_at),
            }
        except Exception:  # noqa: BLE001
            run.status = "aborted"
            run.result = {"error": "simulation aborted"}
        run.completed_at = datetime.utcnow().replace(tzinfo=None)
        self.db.commit()
        return run

    def _pick_patient(self) -> int:
        patient = self.patients.list(limit=1)
        return patient[0].id if patient else 1

    def _count_new_alerts(self, patient_id: int, since) -> int:
        from app.models.alert import Alert

        return self.db.query(Alert).filter(Alert.patient_id == patient_id, Alert.created_at >= since).count()

    def list_scenarios(self) -> list[dict]:
        return [
            {
                "key": key,
                "name": key.replace("_", " ").title(),
                "description": (fn.__doc__ or "Simulated clinical event scenario.").strip(),
            }
            for key, fn in SCENARIOS.items()
        ]


simulation_svc = lambda db: SimulationService(db)  # noqa: E731
