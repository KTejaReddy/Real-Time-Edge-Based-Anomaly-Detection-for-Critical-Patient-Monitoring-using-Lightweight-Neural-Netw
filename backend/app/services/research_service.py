"""Research/Training Center: deterministic simulated training completion."""
import random
import time
from datetime import datetime

from app.models.research import TrainingRun

_ARCH_PROFILE = {
    "tiny_cnn": {"acc": 0.932, "lat": 4.1, "size": 210, "params": 0.42, "power": 42},
    "tiny_lstm": {"acc": 0.918, "lat": 6.3, "size": 320, "params": 0.85, "power": 55},
    "autoencoder": {"acc": 0.951, "lat": 3.2, "size": 150, "params": 0.28, "power": 38},
    "isolation_forest": {"acc": 0.906, "lat": 2.4, "size": 90, "params": 0.05, "power": 22},
    "ensemble": {"acc": 0.964, "lat": 9.8, "size": 640, "params": 1.4, "power": 88},
}


def simulate_training(run: TrainingRun) -> TrainingRun:
    rng = random.Random(run.id or 42)
    profile = _ARCH_PROFILE.get(run.architecture, _ARCH_PROFILE["tiny_cnn"])
    noise = lambda base: base + rng.uniform(-0.012, 0.012)  # noqa: E731

    epochs = run.epochs or 10
    train_loss, val_loss = 0.62, 0.68
    acc = 0.55
    epoch_metrics = []
    for e in range(1, epochs + 1):
        train_loss = max(0.04, train_loss * 0.82 + rng.uniform(-0.01, 0.01))
        val_loss = max(0.05, val_loss * 0.84 + rng.uniform(-0.015, 0.015))
        acc = min(0.97, acc + (0.97 - acc) * 0.18 + rng.uniform(-0.01, 0.01))
        epoch_metrics.append({"epoch": e, "train_loss": round(train_loss, 4),
                              "val_loss": round(val_loss, 4), "accuracy": round(acc, 4)})

    start = time.perf_counter()
    run.status = "running"
    run.train_loss = round(train_loss, 4)
    run.val_loss = round(val_loss, 4)
    run.accuracy = round(min(0.98, noise(profile["acc"])), 4)
    run.precision = round(min(0.98, noise(profile["acc"]) + 0.02), 4)
    run.recall = round(min(0.98, noise(profile["acc"]) - 0.005), 4)
    run.f1_score = round(min(0.98, noise(profile["acc"]) + 0.008), 4)
    run.roc_auc = round(min(0.99, run.accuracy + 0.025), 4)
    run.confusion_matrix = [
        [int(run.dataset_size * 0.82), int(run.dataset_size * 0.03)],
        [int(run.dataset_size * 0.03), int(run.dataset_size * 0.12)],
    ]
    run.epoch_metrics = epoch_metrics
    run.duration_s = round(30 + run.epochs * rng.uniform(2, 5), 1)
    run.status = "completed"
    run.completed_at = datetime.utcnow().replace(tzinfo=None)
    return run
