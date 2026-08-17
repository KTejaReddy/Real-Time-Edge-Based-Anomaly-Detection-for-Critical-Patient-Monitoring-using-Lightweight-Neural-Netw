"""Edge inference engine.

The engine simulates on-device inference for the IoT platform. It supports a
pluggable backend registry so the real models trained in the `ml/` package
(Tiny CNN / Tiny LSTM / Autoencoder / Isolation Forest) can be loaded when
available, and falls back to a deterministic NumPy rule engine so the backend
runs standalone with zero heavy dependencies.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Clinical reference ranges used by the lightweight rule backend.
# ---------------------------------------------------------------------------
REFERENCE_RANGES: dict[str, tuple[float, float, float, float]] = {
    # channel: (hard_low, soft_low, soft_high, hard_high)
    "hr": (40.0, 60.0, 100.0, 130.0),          # bpm
    "spo2": (80.0, 90.0, 100.0, 100.0),        # %
    "temperature": (34.0, 36.0, 37.8, 39.5),   # C
    "respiration": (8.0, 12.0, 20.0, 30.0),    # breaths/min
    "systolic": (70.0, 90.0, 140.0, 180.0),    # mmHg
    "diastolic": (40.0, 60.0, 90.0, 110.0),    # mmHg
    "stress_index": (0.0, 0.0, 45.0, 80.0),    # 0-100
}

ANOMALY_TYPES = {
    "bradycardia": ("hr", "low", "Heart rate critically low"),
    "tachycardia": ("hr", "high", "Heart rate critically high"),
    "hypoxia": ("spo2", "low", "Oxygen saturation critically low"),
    "hyperthermia": ("temperature", "high", "Core temperature critically high"),
    "hypothermia": ("temperature", "low", "Core temperature critically low"),
    "bradypnea": ("respiration", "low", "Respiration rate critically low"),
    "tachypnea": ("respiration", "high", "Respiration rate critically high"),
    "hypertension": ("systolic", "high", "Systolic pressure critically high"),
    "hypotension": ("systolic", "low", "Systolic pressure critically low"),
}


@dataclass
class InferenceResult:
    decision: str                      # normal | warning | critical
    anomaly_detected: bool
    anomaly_type: Optional[str]
    confidence: float
    risk_score: float
    latency_ms: float
    details: dict = field(default_factory=dict)


class RuleBackend:
    """Deterministic clinical-rules engine used as the default edge backend."""

    name = "rule-engine"
    latency_ms = 1.2
    cpu_usage = 2.0
    power_mw = 35.0
    memory_kb = 180.0

    def infer(self, window: list[dict]) -> InferenceResult:
        t0 = time.perf_counter()
        if not window:
            return InferenceResult("normal", False, None, 0.0, 0.0, 0.0)

        latest = window[-1]
        anomalies: list[tuple[str, float, str]] = []  # (type, confidence, severity)
        for anomaly_type, (channel, direction, _desc) in ANOMALY_TYPES.items():
            if channel not in latest or latest[channel] is None:
                continue
            value = float(latest[channel])
            hard_low, soft_low, soft_high, hard_high = REFERENCE_RANGES[channel]
            if direction == "low" and value <= soft_low:
                depth = max(0.0, (soft_low - value) / max(soft_low - hard_low, 1e-6))
                confidence = min(0.99, 0.7 + 0.29 * depth)
                severity = "critical" if value <= hard_low else "warning"
                anomalies.append((anomaly_type, confidence, severity))
            elif direction == "high" and value >= soft_high:
                depth = max(0.0, (value - soft_high) / max(hard_high - soft_high, 1e-6))
                confidence = min(0.99, 0.7 + 0.29 * depth)
                severity = "critical" if value >= hard_high else "warning"
                anomalies.append((anomaly_type, confidence, severity))

        # Z-score trend detection across the window (drift / arrhythmia proxy)
        trend_anomalies = self._detect_trend(window)

        anomalies = sorted(anomalies, key=lambda x: x[1], reverse=True)
        if not anomalies and not trend_anomalies:
            latency = (time.perf_counter() - t0) * 1000
            return InferenceResult("normal", False, None, 0.0, self._risk(latest, window), latency)

        worst = anomalies[0] if anomalies else trend_anomalies[0]
        severity = worst[2]
        decision = "critical" if severity == "critical" else "warning"
        risk = max(self._risk(latest, window), 0.65 if decision == "warning" else 0.85)
        latency = (time.perf_counter() - t0) * 1000
        return InferenceResult(
            decision=decision,
            anomaly_detected=True,
            anomaly_type=worst[0],
            confidence=worst[1],
            risk_score=min(0.99, risk),
            latency_ms=latency,
            details={"anomalies": [a[0] for a in anomalies], "severity": severity},
        )

    @staticmethod
    def _detect_trend(window: list[dict]) -> list[tuple[str, float, str]]:
        """Detect persistent drift (e.g., rising HR trend) via linear fit on HR."""
        if len(window) < 20:
            return []
        hr = np.array([w.get("hr") for w in window if w.get("hr") is not None], dtype=float)
        if len(hr) < 20:
            return []
        x = np.arange(len(hr), dtype=float)
        slope = np.polyfit(x, hr, 1)[0] / len(hr)
        if slope > 0.15:  # strong rising trend across window
            return [("arrhythmia", min(0.95, 0.7 + slope), "warning")]
        return []

    @staticmethod
    def _risk(latest: dict, window: list[dict]) -> float:
        """Composite risk 0..1 from current deviation + volatility."""
        score = 0.0
        for channel, (hard_low, soft_low, soft_high, hard_high) in REFERENCE_RANGES.items():
            v = latest.get(channel)
            if v is None:
                continue
            v = float(v)
            if v < soft_low:
                score += min(1.0, (soft_low - v) / max(soft_low - hard_low, 1e-6)) * 0.4
            elif v > soft_high:
                score += min(1.0, (v - soft_high) / max(hard_high - soft_high, 1e-6)) * 0.4
        vals = [w.get("hr") for w in window if w.get("hr") is not None][-60:]
        if len(vals) >= 5:
            std = float(np.std(vals))
            score += min(1.0, std / 25.0) * 0.2
        return min(0.99, round(score, 3))


# ---------------------------------------------------------------------------
# Pluggable backend registry (real ml/ models register here when importable).
# ---------------------------------------------------------------------------
class ModelRegistry:
    def __init__(self) -> None:
        self._backends: dict[str, Any] = {"rule-engine": RuleBackend()}
        self._default = "rule-engine"

    def register(self, name: str, backend: Any) -> None:
        self._backends[name] = backend

    def get(self, name: Optional[str] = None) -> Any:
        if name is None:
            return self._backends[self._default]
        return self._backends.get(name, self._backends[self._default])

    def list_backends(self) -> list[str]:
        return list(self._backends.keys())


registry = ModelRegistry()


def load_trained_model(architecture: str, artifact_path: Optional[str] = None) -> None:
    """Best-effort registration of real trained models from the ml/ package.

    The `ml/` package defines PyTorch models; they are only importable when
    torch is installed. Missing torch must never break the backend.
    """
    try:
        import sys
        from pathlib import Path

        # The repo-level `ml/` package is a sibling of `backend/`; make it
        # importable and register its trained backend if torch is installed.
        repo_ml = str(Path(__file__).resolve().parents[3] / "ml")
        if repo_ml not in sys.path:
            sys.path.insert(0, repo_ml)
        from ml.models import build_backend  # type: ignore

        backend = build_backend(architecture, artifact_path)
        if backend is not None:
            registry.register(f"{architecture}-{backend.version}", backend)
    except Exception:  # noqa: BLE001 - torch not installed is expected on slim deploys
        pass


def run_inference(window: list[dict], model_name: Optional[str] = None) -> InferenceResult:
    return registry.get(model_name).infer(window)
