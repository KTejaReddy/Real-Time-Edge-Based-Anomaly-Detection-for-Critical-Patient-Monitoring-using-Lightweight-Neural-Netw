"""Synthetic ICU vitals dataset generator.

Produces fixed-length windows over 8 physiological channels with injected
anomalies, mirroring what an edge wearable would stream:

    hr, spo2, temperature, respiration, systolic, diastolic,
    stress_index, ecg_hrv

Anomalies: bradycardia, tachycardia, hypoxia, hyperthermia, hypothermia,
bradypnea, tachypnea, hypotension, hypertension, arrhythmia (trend noise).
"""
from __future__ import annotations

import random
from typing import Optional

import numpy as np

CHANNELS = [
    "hr",
    "spo2",
    "temperature",
    "respiration",
    "systolic",
    "diastolic",
    "stress_index",
    "ecg_hrv",
]

# (baseline, amplitude, min, max)
_BASELINES = {
    "hr": (75.0, 6.0, 35.0, 170.0),
    "spo2": (97.5, 1.0, 55.0, 100.0),
    "temperature": (36.8, 0.15, 32.0, 42.0),
    "respiration": (15.5, 1.5, 3.0, 40.0),
    "systolic": (122.0, 6.0, 60.0, 200.0),
    "diastolic": (79.0, 4.0, 35.0, 120.0),
    "stress_index": (24.0, 6.0, 0.0, 100.0),
    "ecg_hrv": (62.0, 12.0, 5.0, 180.0),
}

_ANOMALY_SHIFT = {
    "bradycardia": ("hr", -1.5),
    "tachycardia": ("hr", +2.2),
    "hypoxia": ("spo2", -3.2),
    "hyperthermia": ("temperature", +2.6),
    "hypothermia": ("temperature", -2.2),
    "bradypnea": ("respiration", -1.6),
    "tachypnea": ("respiration", +2.0),
    "hypotension": ("systolic", -1.9),
    "hypertension": ("systolic", +2.1),
    "arrhythmia": ("hr", 0.0),  # handled as high-frequency noise
}

ANOMALY_LABELS = sorted(_ANOMALY_SHIFT.keys())


def _clip(channel: str, value: float) -> float:
    _b, _a, lo, hi = _BASELINES[channel]
    return float(np.clip(value, lo, hi))


def generate_window(
    rng: random.Random,
    window_size: int = 128,
    anomaly: Optional[str] = None,
    seed_vitals: Optional[dict] = None,
) -> tuple[np.ndarray, int]:
    """Return (window [window_size x 8], anomaly_label_index)."""
    n = len(CHANNELS)
    t = np.arange(window_size)
    window = np.zeros((window_size, n))
    for ci, ch in enumerate(CHANNELS):
        base, amp, _lo, _hi = _BASELINES[ch]
        base = (seed_vitals or {}).get(ch, base)
        noise = rng.gauss(0, amp * 0.5)
        # gentle sinusoidal drift + noise
        drift = amp * 0.35 * np.sin(t / rng.uniform(12, 28) + rng.uniform(0, 6))
        window[:, ci] = base + drift + noise
        window[:, ci] += rng.gauss(0, amp * 0.15)  # sensor jitter

    label = 0
    if anomaly:
        label = ANOMALY_LABELS.index(anomaly) + 1
        ch, shift = _ANOMALY_SHIFT[anomaly]
        ci = CHANNELS.index(ch)
        onset = rng.randint(20, 60)
        ramp = np.linspace(0, 1, window_size - onset) ** 1.3
        if anomaly == "arrhythmia":
            spikes = (np.abs(np.sin(t * 0.9)) > 0.965).astype(float)
            window[onset:, ci] += spikes[onset:] * rng.uniform(25, 45)
        else:
            window[onset:, ci] += shift * ramp * np.std(window[:onset, ci]) * 2.5
        window[:, ci] = [_clip(ch, v) for v in window[:, ci]]
    return window, label


def generate_dataset(
    n_samples: int = 20000,
    window_size: int = 128,
    anomaly_rate: float = 0.18,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate a labeled dataset of windows."""
    rng = random.Random(seed)
    X = np.zeros((n_samples, window_size, len(CHANNELS)))
    y = np.zeros(n_samples, dtype=np.int64)
    for i in range(n_samples):
        anomaly = rng.choice(ANOMALY_LABELS) if rng.random() < anomaly_rate else None
        X[i], y[i] = generate_window(rng, window_size, anomaly)
    return X, y


def stream_windows(
    n: int,
    window_size: int = 128,
    seed: int = 1,
    patient_profile: Optional[dict] = None,
):
    """Yield live-ish windows one at a time (used by training/eval demos)."""
    rng = random.Random(seed)
    for _ in range(n):
        anomaly = rng.choice(ANOMALY_LABELS) if rng.random() < 0.12 else None
        yield generate_window(rng, window_size, anomaly, patient_profile)


if __name__ == "__main__":
    X, y = generate_dataset(2000, seed=7)
    print(f"dataset: {X.shape} windows, labels {dict(zip(*np.unique(y, return_counts=True)))}")
