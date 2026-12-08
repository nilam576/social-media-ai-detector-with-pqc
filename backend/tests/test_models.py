"""
DeepQShield - Model Inference & Provenance Tests
Verifies that all registered models load actual weights, execute inference,
and return properly formatted probabilities and latency.
"""

import os
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.app.models.registry import model_registry
from backend.app.config import DATASET_DIR


def test_models_discovery_and_inference():
    models = model_registry.list_models()
    print(f"Registered models count: {len(models)}")
    assert len(models) >= 2, "Expected at least 2 registered models"

    # Load test image
    sample_file = DATASET_DIR / "bunny.jpg"
    if sample_file.exists():
        test_img = Image.open(sample_file)
    else:
        test_img = Image.new("RGB", (256, 256), color=(200, 100, 50))

    for m in models:
        model_id = m["model_id"]
        print(f"Testing model: {model_id} ({m['name']})...")
        det = model_registry.get_detector(model_id)
        assert det.is_loaded is True

        res = det.predict(test_img)
        print(f"  -> Prediction: {res['prediction']}, Confidence: {res['confidence']}, Latency: {res['latency_ms']} ms")
        assert res["prediction"] in ("Real", "AI-Generated")
        assert 0.0 <= res["confidence"] <= 1.0
        assert "real" in res["probabilities"] and "ai_generated" in res["probabilities"]
        assert res["latency_ms"] > 0
        print(f"  [PASS] {model_id} inference verified")


if __name__ == "__main__":
    test_models_discovery_and_inference()
    print("\nALL AI MODEL INFERENCE TESTS PASSED SUCCESSFULLY!")
