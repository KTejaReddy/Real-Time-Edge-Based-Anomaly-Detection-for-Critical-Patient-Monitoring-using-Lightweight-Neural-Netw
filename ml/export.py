"""Export trained torch models to ONNX and (via onnx2tf) TFLite for MCU
deployment. Also writes the quantized int8 variant sizes used by the
Model Manager UI.

Usage:
    python export.py --architecture tiny_cnn --weights runs/tiny_cnn/model.pt
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from models import TORCH_AVAILABLE, build_torch_model


def export_torch(architecture: str, weights: str, window: int = 128, out_dir: str = "runs") -> dict:
    if not TORCH_AVAILABLE:
        print("torch not installed - export skipped")
        return {}
    import torch

    model = build_torch_model(architecture, window=window)
    state = torch.load(weights, map_location="cpu")
    model.load_state_dict(state)
    model.eval()

    out = Path(out_dir) / architecture
    out.mkdir(parents=True, exist_ok=True)

    dummy = torch.randn(1, window, 8)
    onnx_path = out / "model.onnx"
    torch.onnx.export(
        model, dummy, onnx_path,
        input_names=["window"], output_names=["logits"],
        opset_version=17, dynamic_axes={"window": {0: "batch"}},
    )
    size_bytes = onnx_path.stat().st_size

    report = {
        "architecture": architecture,
        "onnx_path": str(onnx_path),
        "onnx_size_kb": round(size_bytes / 1024, 1),
        "quantized_int8_estimate_kb": round(size_bytes / 1024 / 4, 1),
        "tflite_note": "Convert with: onnx2tf -i model.onnx -o tflite/ (int8 via full-integer quantization)",
    }
    with open(out / "export.json", "w") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps(report, indent=2))
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--architecture", default="tiny_cnn")
    parser.add_argument("--weights", required=True)
    parser.add_argument("--window", type=int, default=128)
    parser.add_argument("--out", default="runs")
    args = parser.parse_args()
    export_torch(args.architecture, args.weights, args.window, args.out)


if __name__ == "__main__":
    main()
