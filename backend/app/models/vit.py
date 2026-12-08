"""
DeepQShield - Vision Transformer (ViT-B/16) Detector Baseline
Architecture: Vision Transformer with 16x16 patch resolution, 12 attention blocks, fine-tuned for synthetic artifact detection.
Checkpoint: vit_b16_best_optimized.pth
"""

import time
from typing import Dict, Any
from PIL import Image
import torch
import timm
import torchvision.transforms as T

from backend.app.models.base import BaseForensicDetector


class ViTDetector(BaseForensicDetector):
    def __init__(self, checkpoint_path: str):
        super().__init__(
            model_id="vit-b16-optimized",
            name="ViT-B/16 Self-Attention Transformer",
            checkpoint_path=checkpoint_path
        )
        self.transform = T.Compose([
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
        ])

    def load(self, device: str = "cpu") -> bool:
        try:
            self.device = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
            net = timm.create_model("vit_base_patch16_224", pretrained=False, num_classes=2)
            ckpt = torch.load(self.checkpoint_path, map_location=self.device, weights_only=False)
            state_dict = ckpt.get("model_state_dict", ckpt)
            net.load_state_dict(state_dict, strict=True)
            net.to(self.device)
            net.eval()
            self.model = net
            self.is_loaded = True
            return True
        except Exception as e:
            self.is_loaded = False
            raise RuntimeError(f"Failed to load ViT-B/16 checkpoint: {e}")

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        if not self.is_loaded or self.model is None:
            self.load(self.device)

        rgb_image = image.convert("RGB")
        input_tensor = self.transform(rgb_image).unsqueeze(0).to(self.device)

        t0 = time.perf_counter()
        with torch.no_grad():
            logits = self.model(input_tensor)
            probs = torch.softmax(logits, dim=1).squeeze(0).cpu().numpy()
        latency_ms = (time.perf_counter() - t0) * 1000

        prob_real = float(probs[0])
        prob_fake = float(probs[1])

        prediction = "AI-Generated" if prob_fake >= 0.50 else "Real"
        confidence = prob_fake if prediction == "AI-Generated" else prob_real

        return {
            "model_id": self.model_id,
            "model_name": self.name,
            "prediction": prediction,
            "confidence": round(confidence, 4),
            "probabilities": {
                "real": round(prob_real, 4),
                "ai_generated": round(prob_fake, 4)
            },
            "latency_ms": round(latency_ms, 2),
            "device": self.device,
            "architecture": "Vision Transformer (12 Heads, 768-dim Embedding)",
            "checkpoint_f1": 0.9612
        }
