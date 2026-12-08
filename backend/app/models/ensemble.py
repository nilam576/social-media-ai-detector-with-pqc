"""
DeepQShield - Multi-Model Forensic Ensemble Detector
Combines predictions across available registered detectors using confidence-weighted soft voting.
Provides individual model audit breakdown alongside ensemble verdict.
"""

import time
from typing import Dict, Any, List
from PIL import Image

from backend.app.models.base import BaseForensicDetector


class EnsembleDetector(BaseForensicDetector):
    def __init__(self, detectors: List[BaseForensicDetector]):
        super().__init__(
            model_id="ensemble-multi-model",
            name="DeepQShield Multi-Architecture Ensemble",
            checkpoint_path="multi-checkpoint-ensemble"
        )
        self.detectors = detectors
        self.is_loaded = True

        # Weights based on validation F1 metrics
        # DeepQShield (0.9697), ResNet-50 (0.9697), ViT-B16 (0.9612), EfficientNet-B4 (0.9580)
        self.weights = {
            "deepqshield-tuned-v2": 0.35,
            "resnet50-tuned": 0.25,
            "vit-b16-optimized": 0.25,
            "efficientnet-b4-robust": 0.15
        }

    def load(self, device: str = "cpu") -> bool:
        self.device = device
        success = False
        for det in self.detectors:
            try:
                det.load(device)
                success = True
            except Exception:
                pass
        self.is_loaded = success
        return success

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        t0 = time.perf_counter()
        member_results = []
        weighted_real_sum = 0.0
        weighted_fake_sum = 0.0
        total_weight = 0.0

        for det in self.detectors:
            try:
                res = det.predict(image)
                member_results.append(res)
                weight = self.weights.get(det.model_id, 0.25)
                weighted_real_sum += res["probabilities"]["real"] * weight
                weighted_fake_sum += res["probabilities"]["ai_generated"] * weight
                total_weight += weight
            except Exception as e:
                # Log model inference error without crashing the ensemble
                member_results.append({
                    "model_id": det.model_id,
                    "model_name": det.name,
                    "error": str(e)
                })

        latency_ms = (time.perf_counter() - t0) * 1000

        if total_weight == 0:
            raise RuntimeError("All ensemble member models failed to execute.")

        final_prob_real = weighted_real_sum / total_weight
        final_prob_fake = weighted_fake_sum / total_weight

        prediction = "AI-Generated" if final_prob_fake >= 0.50 else "Real"
        confidence = final_prob_fake if prediction == "AI-Generated" else final_prob_real

        return {
            "model_id": self.model_id,
            "model_name": self.name,
            "prediction": prediction,
            "confidence": round(confidence, 4),
            "probabilities": {
                "real": round(final_prob_real, 4),
                "ai_generated": round(final_prob_fake, 4)
            },
            "latency_ms": round(latency_ms, 2),
            "device": self.device,
            "architecture": "Weighted Soft-Voting Multi-Model Fusion",
            "member_count": len([m for m in member_results if "error" not in m]),
            "member_breakdown": member_results
        }
