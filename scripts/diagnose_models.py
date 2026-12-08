import sys
from pathlib import Path

# Add project root and unbuffer
sys.stdout.reconfigure(line_buffering=True)
sys.path.insert(0, str(Path(__file__).parent.parent))

from PIL import Image
import torch

from backend.app.models.registry import model_registry

def run_diagnostics():
    img_dir = Path("data/dataset")
    images = sorted(img_dir.glob("*.jpg"))
    print(f"Found {len(images)} images in {img_dir}\n")

    models_to_test = [
        "deepqshield-tuned-v2",
        "resnet50-tuned",
        "efficientnet-b4-robust",
        "vit-b16-optimized",
        "pennylane-quantum-4qubit",
        "ensemble-multi-model"
    ]

    for img_path in images:
        img = Image.open(img_path).convert("RGB")
        print("=" * 70)
        print(f"IMAGE: {img_path.name} | Dimensions: {img.size} | Mode: {img.mode}")
        print("=" * 70)
        for m_id in models_to_test:
            try:
                det = model_registry.get_detector(m_id)
                res = det.predict(img)
                pred = res["prediction"]
                conf = res["confidence"]
                p_real = res["probabilities"].get("real", 0.0)
                p_fake = res["probabilities"].get("ai_generated", 0.0)
                lat = res.get("latency_ms", 0.0)
                print(f"  [{m_id:25s}] -> Pred: {pred:12s} | P(Real)={p_real:.4f} | P(Fake)={p_fake:.4f} | Conf={conf:.4f} | Lat={lat:.1f}ms")
            except Exception as e:
                print(f"  [{m_id:25s}] -> ERROR: {e}")
        print()

if __name__ == "__main__":
    run_diagnostics()
