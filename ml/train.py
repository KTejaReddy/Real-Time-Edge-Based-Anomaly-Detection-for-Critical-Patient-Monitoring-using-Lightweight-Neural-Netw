"""Training pipeline for all lightweight edge models.

Usage:
    python train.py --epochs 30 --samples 20000 --architecture tiny_cnn
    python train.py --epochs 30 --samples 20000 --all            # train all

Runs on CPU by default (edge hardware targets); --device cuda works too.
Checkpoints + metrics are written under `runs/<architecture>/`.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

import numpy as np

from data import ANOMALY_LABELS, generate_dataset
from models import (
    TORCH_AVAILABLE,
    IsolationForestModel,
    build_torch_model,
)

N_CLASSES = len(ANOMALY_LABELS) + 1  # + normal


def train_torch(
    architecture: str,
    X: np.ndarray,
    y: np.ndarray,
    epochs: int,
    batch_size: int,
    lr: float,
    device: str,
    run_dir: Path,
) -> dict:
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader, TensorDataset

    Xt = torch.tensor(X, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.long)
    n = len(Xt)
    split = int(n * 0.8)
    train_ds = TensorDataset(Xt[:split], yt[:split])
    val_ds = TensorDataset(Xt[split:], yt[split:])
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size)

    model = build_torch_model(architecture, window=X.shape[1], n_classes=N_CLASSES).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()

    epoch_metrics = []
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss, correct, seen = 0.0, 0, 0
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            out = model(xb)
            loss = criterion(out, yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(xb)
            correct += (out.argmax(1) == yb).sum().item()
            seen += len(xb)

        model.eval()
        val_loss, val_correct, val_seen = 0.0, 0, 0
        with torch.no_grad():
            for xb, yb in val_loader:
                xb, yb = xb.to(device), yb.to(device)
                out = model(xb)
                val_loss += criterion(out, yb).item() * len(xb)
                val_correct += (out.argmax(1) == yb).sum().item()
                val_seen += len(xb)

        epoch_metrics.append(
            {
                "epoch": epoch,
                "train_loss": round(total_loss / seen, 4),
                "val_loss": round(val_loss / val_seen, 4),
                "train_acc": round(correct / seen, 4),
                "val_acc": round(val_correct / val_seen, 4),
            }
        )
        if epoch % 5 == 0 or epoch == epochs:
            m = epoch_metrics[-1]
            print(f"  epoch {epoch:02d}  train_loss {m['train_loss']:.4f}  val_loss {m['val_loss']:.4f}  val_acc {m['val_acc']:.3f}")

    # final eval
    model.eval()
    all_preds, all_true = [], []
    with torch.no_grad():
        for xb, yb in val_loader:
            xb = xb.to(device)
            all_preds.extend(model(xb).argmax(1).cpu().tolist())
            all_true.extend(yb.tolist())
    acc = np.mean(np.array(all_preds) == np.array(all_true))
    params = sum(p.numel() for p in model.parameters())

    torch.save(model.state_dict(), run_dir / "model.pt")
    return {
        "architecture": architecture,
        "accuracy": round(float(acc), 4),
        "params_millions": round(params / 1e6, 4),
        "epoch_metrics": epoch_metrics,
        "train_loss": epoch_metrics[-1]["train_loss"],
        "val_loss": epoch_metrics[-1]["val_loss"],
        "framework": "pytorch",
        "model_path": str(run_dir / "model.pt"),
    }


def train_forest(X: np.ndarray, y: np.ndarray, run_dir: Path) -> dict:
    model = IsolationForestModel().fit(X)
    scores = model.anomaly_scores(X)
    true_anomaly = (y > 0).astype(int)
    # choose threshold that maximizes F1
    best = {"f1": 0.0, "thr": 0.5, "acc": 0.0, "prec": 0.0, "rec": 0.0}
    for thr in np.linspace(0.2, 0.9, 15):
        pred = (scores > thr).astype(int)
        tp = np.sum((pred == 1) & (true_anomaly == 1))
        fp = np.sum((pred == 1) & (true_anomaly == 0))
        fn = np.sum((pred == 0) & (true_anomaly == 1))
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        f1 = 2 * prec * rec / max(prec + rec, 1e-9)
        acc = np.mean(pred == true_anomaly)
        if f1 > best["f1"]:
            best = {"f1": round(float(f1), 4), "thr": round(float(thr), 3),
                    "acc": round(float(acc), 4), "prec": round(float(prec), 4),
                    "rec": round(float(rec), 4)}

    import pickle

    with open(run_dir / "forest.pkl", "wb") as fh:
        pickle.dump(model, fh)
    return {
        "architecture": "isolation_forest",
        "framework": "sklearn",
        "accuracy": best["acc"],
        "f1_score": best["f1"],
        "precision": best["prec"],
        "recall": best["rec"],
        "threshold": best["thr"],
        "model_path": str(run_dir / "forest.pkl"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train EdgeCare lightweight models")
    parser.add_argument("--architecture", default="tiny_cnn",
                        choices=["tiny_cnn", "tiny_lstm", "autoencoder", "isolation_forest"])
    parser.add_argument("--all", action="store_true", help="train every architecture")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--samples", type=int, default=20000)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--output", default="runs")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    os.makedirs(args.output, exist_ok=True)

    archs = ["tiny_cnn", "tiny_lstm", "autoencoder", "isolation_forest"] if args.all else [args.architecture]
    X, y = generate_dataset(args.samples, seed=args.seed)
    print(f"dataset: {X.shape} windows, {len(ANOMALY_LABELS) + 1} classes")

    results = []
    for arch in archs:
        print(f"\n=== training {arch} ===")
        run_dir = Path(args.output) / arch
        run_dir.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        if arch == "isolation_forest":
            result = train_forest(X, y, run_dir)
        else:
            if not TORCH_AVAILABLE:
                print("  torch not installed - skipping (numpy-only smoke mode)")
                continue
            result = train_torch(arch, X, y, args.epochs, args.batch_size, args.lr, args.device, run_dir)
        result["duration_s"] = round(time.perf_counter() - t0, 1)
        results.append(result)
        with open(run_dir / "metrics.json", "w") as fh:
            json.dump(result, fh, indent=2)
        print(f"  done in {result['duration_s']}s  acc={result.get('accuracy')}")

    with open(os.path.join(args.output, "summary.json"), "w") as fh:
        json.dump(results, fh, indent=2)
    print(f"\nSummary written to {args.output}/summary.json")


if __name__ == "__main__":
    main()
