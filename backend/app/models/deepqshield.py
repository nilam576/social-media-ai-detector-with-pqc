"""
DeepQShield - Primary Forensic Architecture
Architecture: ResNeXt50_32x4d Backbone + Learned Lattice Feature Projections + Concatenation Fusion + Squeeze-and-Excitation Attention + Dual-Class Output.

Exact Checkpoint Alignment:
- Checkpoint: deepqshield_tuned_v2_best.pth
- Backbone: 2048-dim feature representation
- Lattice Stage: Multi-level learned lattice basis projection into 256-dim space with LayerNorm
- Fusion: 2304 -> 512 dim projection
- Attention: 512 -> 128 -> 512 channel-wise recalibration gate
- Classification: 512 -> 128 -> 2 classes (0: Real, 1: AI-Generated / Fake)
"""

import time
from typing import Dict, Any
from PIL import Image
import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as T

from backend.app.models.base import BaseForensicDetector


class LatticeProjectionLayer(nn.Module):
    """Projects spatial features onto a learned lattice basis with LayerNorm stabilization."""
    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        self.basis = nn.Parameter(torch.empty(in_features, out_features))
        self.layer_norm = nn.LayerNorm(out_features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x is (B, in_features)
        proj = torch.matmul(x, self.basis)
        return self.layer_norm(proj)


class DeepQShieldNet(nn.Module):
    """Exact PyTorch module definition matching deepqshield_tuned_v2_best.pth."""
    def __init__(self):
        super().__init__()
        resnext = models.resnext50_32x4d(weights=None)
        self.backbone_features = nn.Sequential(
            resnext.conv1,
            resnext.bn1,
            resnext.relu,
            resnext.maxpool,
            resnext.layer1,
            resnext.layer2,
            resnext.layer3,
            resnext.layer4,
            nn.AdaptiveAvgPool2d((1, 1))
        )
        self.lattice_stage = nn.Sequential(
            LatticeProjectionLayer(2048, 256),
            nn.GELU(),
            LatticeProjectionLayer(256, 256),
            nn.GELU()
        )
        self.fusion_mlp = nn.Sequential(
            nn.Linear(2304, 512),
            nn.GELU(),
            nn.Dropout(0.2)
        )
        self.attention = nn.Sequential(
            nn.Linear(512, 128),
            nn.GELU(),
            nn.Linear(128, 512),
            nn.Sigmoid()
        )
        self.classifier = nn.Sequential(
            nn.Linear(512, 128),
            nn.GELU(),
            nn.Dropout(0.2),
            nn.Linear(128, 2)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feats = self.backbone_features(x)
        feats_flat = torch.flatten(feats, 1)  # (B, 2048)
        lat = self.lattice_stage(feats_flat)  # (B, 256)
        concat = torch.cat([feats_flat, lat], dim=1)  # (B, 2304)
        fused = self.fusion_mlp(concat)  # (B, 512)
        attn = self.attention(fused)     # (B, 512)
        attended = fused * attn
        out = self.classifier(attended)  # (B, 2)
        return out


class DeepQShieldDetector(BaseForensicDetector):
    """Detector wrapper providing preprocessing, device management, and inference."""

    def __init__(self, checkpoint_path: str):
        super().__init__(
            model_id="deepqshield-tuned-v2",
            name="DeepQShield Lattice-Augmented ResNeXt",
            checkpoint_path=checkpoint_path
        )
        self.transform = T.Compose([
            T.Resize(256),
            T.CenterCrop(224),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def load(self, device: str = "cpu") -> bool:
        try:
            self.device = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
            net = DeepQShieldNet()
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
            raise RuntimeError(f"Failed to load DeepQShield checkpoint: {e}")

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
            "architecture": "ResNeXt50_32x4d + Lattice + Attention",
            "checkpoint_f1": 0.9697
        }
