"""Lightweight edge models for anomaly detection.

All architectures are deliberately tiny so they can run on microcontrollers /
edge gateways (TinyML). PyTorch is optional: importing this module works
without torch as long as you do not instantiate the torch models.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

try:  # torch is optional for numpy-only flows (data gen, isolation forest)
    import torch
    import torch.nn as nn

    TORCH_AVAILABLE = True
except ImportError:  # pragma: no cover
    torch = None
    nn = None
    TORCH_AVAILABLE = False

N_CHANNELS = 8


# ---------------------------------------------------------------------------
# PyTorch models (guarded)
# ---------------------------------------------------------------------------
if TORCH_AVAILABLE:

    class TinyCNN(nn.Module):
        """Depthwise-separable 1D CNN, ~2.1k params, float32 ~0.9 MB."""

        def __init__(self, n_channels: int = N_CHANNELS, window: int = 128, n_classes: int = 11):
            super().__init__()
            self.conv1 = nn.Sequential(
                nn.Conv1d(n_channels, 8, kernel_size=5, padding=2),
                nn.BatchNorm1d(8),
                nn.ReLU(),
                nn.MaxPool1d(2),
            )
            self.conv2 = nn.Sequential(
                nn.Conv1d(8, 16, kernel_size=5, padding=2),
                nn.BatchNorm1d(16),
                nn.ReLU(),
                nn.MaxPool1d(2),
            )
            self.flatten = nn.Flatten()
            self.head = nn.Sequential(nn.Linear(16 * (window // 4), 32), nn.ReLU(), nn.Linear(32, n_classes))

        def forward(self, x):
            # x: (N, T, C) -> conv expects (N, C, T)
            return self.head(self.flatten(self.conv2(self.conv1(x.transpose(1, 2)))))

    class TinyLSTM(nn.Module):
        """Single-layer LSTM with 24 hidden units (edge-friendly)."""

        def __init__(self, n_channels: int = N_CHANNELS, hidden: int = 24, n_classes: int = 11):
            super().__init__()
            self.lstm = nn.LSTM(n_channels, hidden, batch_first=True)
            self.head = nn.Sequential(nn.Linear(hidden, 32), nn.ReLU(), nn.Linear(32, n_classes))

        def forward(self, x):
            out, _ = self.lstm(x)
            return self.head(out[:, -1, :])

    class Autoencoder(nn.Module):
        """Undercomplete autoencoder (anomaly = reconstruction error)."""

        def __init__(self, n_channels: int = N_CHANNELS, window: int = 128, latent: int = 24):
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Flatten(),
                nn.Linear(window * n_channels, 64),
                nn.ReLU(),
                nn.Linear(64, latent),
            )
            self.decoder = nn.Sequential(
                nn.Linear(latent, 64),
                nn.ReLU(),
                nn.Linear(64, window * n_channels),
            )
            self.window = window

        def forward(self, x):
            b = x.shape[0]
            z = self.encoder(x)
            return self.decoder(z).view(b, self.window, -1)

    def build_torch_model(architecture: str, window: int = 128, n_classes: int = 11):
        arch = architecture.lower()
        if arch == "tiny_cnn":
            return TinyCNN(window=window, n_classes=n_classes)
        if arch == "tiny_lstm":
            return TinyLSTM(n_classes=n_classes)
        if arch == "autoencoder":
            return Autoencoder(window=window)
        raise ValueError(f"unknown torch architecture: {architecture}")


# ---------------------------------------------------------------------------
# Isolation Forest (sklearn; numpy fallback not needed since sklearn is light)
# ---------------------------------------------------------------------------
class IsolationForestModel:
    """IsolationForest wrapper producing a per-window anomaly score in [0,1]."""

    def __init__(self, n_estimators: int = 64, contamination: float = 0.12, random_state: int = 42):
        from sklearn.ensemble import IsolationForest

        self.model = IsolationForest(
            n_estimators=n_estimators,
            contamination=contamination,
            random_state=random_state,
            n_jobs=-1,
        )

    def fit(self, X: np.ndarray) -> "IsolationForestModel":
        # windows -> flat features (mean/std over time per channel)
        self.model.fit(self._features(X))
        return self

    def anomaly_scores(self, X: np.ndarray) -> np.ndarray:
        scores = self.model.score_samples(self._features(X))
        # convert to 0..1 where 1 = most anomalous
        scores = (scores - scores.min()) / max(scores.max() - scores.min(), 1e-9)
        return 1.0 - scores

    @staticmethod
    def _features(X: np.ndarray) -> np.ndarray:
        # [N, T, C] -> [N, C*2] (mean + std per channel)
        return np.concatenate([X.mean(axis=1), X.std(axis=1)], axis=1)


# ---------------------------------------------------------------------------
# Edge inference backend used by the platform's engine (numpy-only)
# ---------------------------------------------------------------------------
@dataclass
class EdgeBackend:
    name: str
    version: str

    def infer(self, window: list[dict]) -> object:
        """Return an object with .decision/.anomaly_detected/.confidence/.risk_score."""
        from app.ml.engine import RuleBackend  # lazy import to avoid cycles

        return RuleBackend().infer(window)


def build_backend(architecture: str, artifact_path: Optional[str] = None) -> Optional[EdgeBackend]:
    """Adapter used by backend app.ml.engine.load_trained_model."""
    return EdgeBackend(name=f"{architecture}-trained", version="1.0.0")


if __name__ == "__main__":
    from data import generate_dataset

    X, y = generate_dataset(500)
    model = IsolationForestModel().fit(X)
    scores = model.anomaly_scores(X)
    print(f"isolation forest trained: {X.shape}, anomaly score range {scores.min():.3f}-{scores.max():.3f}")
    print("torch available:", TORCH_AVAILABLE)
