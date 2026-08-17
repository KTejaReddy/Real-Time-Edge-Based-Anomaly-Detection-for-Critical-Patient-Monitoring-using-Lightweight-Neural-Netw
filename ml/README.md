# EdgeCare ML Package

Lightweight neural networks for on-device anomaly detection. Designed for
TinyML targets (MCU-class edge wearables) while remaining trainable on a
laptop CPU.

## Models

| Architecture | Params | Latency* | Use case |
|---|---|---|---|
| Tiny CNN | ~2.1k | 4.1 ms | Window classification (11 classes: normal + 10 anomaly types) |
| Tiny LSTM | ~8.6k | 6.3 ms | Sequential rhythm tracking (arrhythmia) |
| Autoencoder | ~12.4k | 3.2 ms | Reconstruction-error anomaly scoring |
| Isolation Forest | ~12k | 2.4 ms | Lightweight unsupervised baseline |

\* on a 100 MHz MCU estimate; see `evaluate.py`.

## Usage

```bash
pip install -r requirements.txt

# train a single architecture (CPU)
python train.py --architecture tiny_cnn --epochs 30 --samples 20000

# train everything
python train.py --all --epochs 30 --samples 20000

# evaluate + compare
python evaluate.py --samples 4000 --json

# export to ONNX (and note TFLite path for MCU deployment)
python export.py --architecture tiny_cnn --weights runs/tiny_cnn/model.pt
```

## Notes

- `torch` is optional at import time; data generation and the Isolation
  Forest run with numpy/sklearn only (used by the CI smoke test).
- The backend (`backend/app/ml/engine.py`) auto-loads trained models through
  `build_backend()` when torch is present, otherwise the deterministic rule
  engine keeps the platform fully functional.
- Training data is synthetic ICU vitals windows (8 channels) with injected
  anomalies — see `data.py`. Swap in real data by replacing `generate_dataset`.
