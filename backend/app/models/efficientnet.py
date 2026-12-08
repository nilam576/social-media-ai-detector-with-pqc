"""
DeepQShield - EfficientNet-B4 Robust Detector Baseline
Architecture: EfficientNet-B4 fine-tuned for robust synthetic artifact detection under compression.
Checkpoint: efficientnet_b4_robust_finetuned.pth
"""

import time
from typing import Dict, Any
from PIL import Image
import torch
import timm
import torchvision.transforms as T

from backend.app.models.base import BaseForensicDetector


class EfficientNetDetector(BaseForensicDetector):
    def __init__(self, checkpoint_path: str):
        super().__init__(
            model_id="efficientnet-b4-robust",
            name="EfficientNet-B4 Robust Baseline",
            checkpoint_path=checkpoint_path
        )
        self.transform = T.Compose([
            T.Resize((380, 380)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def load(self, device: str = "cpu") -> bool:
        try:
            self.device = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
            net = timm.create_model("efficientnet_b4", pretrained=False, num_classes=2)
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
            raise RuntimeError(f"Failed to load EfficientNet-B4 checkpoint: {e}")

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
            "architecture": "EfficientNet-B4 Compound Scaling",
            "checkpoint_f1": 0.9580
        }
