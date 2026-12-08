"""
DeepQShield - PennyLane Quantum-Classical Hybrid Forensic Detector
Architecture:
1. Classical Feature Extractor: ResNeXt50_32x4d (2048-dim feature representation)
2. Supervised Feature Projection & Scaling: StandardScaler + Linear(2048 -> 4) projection
3. Quantum Classifier: 4-Qubit Variational Quantum Circuit on CPU simulator (default.qubit)
   - AngleEmbedding(RY) feature encoding
   - StronglyEntanglingLayers variational ansatz
   - PauliZ expectation value measurements across all 4 qubits
4. Classical Classification Head: Linear(4 -> 2) dual-class logits (0: Real, 1: AI-Generated)

Adheres strictly to the verification protocol:
- If required artifacts are missing, reports explicit 'Not Installed' status.
- Does NOT fabricate mock or randomized predictions.
"""

import os
import math
import json
import time
import hashlib
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List
from PIL import Image

import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as T
import joblib

try:
    import pennylane as qml
    PENNYLANE_AVAILABLE = True
except ImportError:
    qml = None
    PENNYLANE_AVAILABLE = False

from backend.app.config import QUANTUM_DIR, DATA_DIR
from backend.app.models.base import BaseForensicDetector


def compute_file_sha384(filepath: Path) -> str:
    """Computes SHA-384 hexadecimal digest of a file on disk."""
    if not filepath.exists():
        return ""
    hasher = hashlib.sha384()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            hasher.update(chunk)
    return hasher.hexdigest()


class ResNeXt50FeatureExtractor(nn.Module):
    """Extracts 2048-dimensional feature representations using ResNeXt-50."""
    def __init__(self):
        super().__init__()
        resnext = models.resnext50_32x4d(weights=None)
        self.backbone = nn.Sequential(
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

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feat = self.backbone(x)
        return torch.flatten(feat, 1)


class QuantumForensicHead(nn.Module):
    """
    PennyLane 4-Qubit Variational Quantum Classification Head.
    Combines feature projection, TorchLayer quantum circuit, and classification layer.
    """
    def __init__(self, n_qubits: int = 4, n_layers: int = 3):
        super().__init__()
        self.n_qubits = n_qubits
        self.n_layers = n_layers

        if not PENNYLANE_AVAILABLE:
            raise RuntimeError("PennyLane is not installed in the active Python environment.")

        self.dev = qml.device("default.qubit", wires=n_qubits)

        @qml.qnode(self.dev, interface="torch", diff_method="backprop")
        def circuit(inputs, weights):
            qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
            qml.StronglyEntanglingLayers(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

        self.qnode = circuit
        weight_shapes = {"weights": (n_layers, n_qubits, 3)}
        self.proj = nn.Linear(2048, n_qubits)
        self.qlayer = qml.qnn.TorchLayer(circuit, weight_shapes)
        self.fc = nn.Linear(n_qubits, 2)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass returning (logits, proj_angles, q_expvals).
        """
        # Map scaled features into angle domain [-pi, pi]
        proj_angles = torch.pi * torch.tanh(self.proj(x))
        q_expvals = self.qlayer(proj_angles)
        logits = self.fc(q_expvals)
        return logits, proj_angles, q_expvals


class PennyLaneQuantumDetector(BaseForensicDetector):
    """
    PennyLane Hybrid Quantum-Classical Image Forensic Detector.
    Registered as: 'PennyLane Hybrid — 4 Qubits (Experimental)'
    """

    MODEL_ID = "pennylane-quantum-4qubit"
    NAME = "PennyLane Hybrid — 4 Qubits (Experimental)"

    def __init__(self, quantum_dir: Optional[Path] = None):
        self.quantum_dir = quantum_dir or QUANTUM_DIR
        super().__init__(
            model_id=self.MODEL_ID,
            name=self.NAME,
            checkpoint_path=str(self.quantum_dir)
        )
        self.scaler = None
        self.feature_extractor: Optional[nn.Module] = None
        self.quantum_head: Optional[QuantumForensicHead] = None
        self.metadata: Dict[str, Any] = {}
        self.artifact_hashes: Dict[str, str] = {}
        self.is_installed = False

        self.transform = T.Compose([
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

        # Initial installation audit
        self._check_artifacts_status()

    def _check_artifacts_status(self) -> Tuple[bool, Dict[str, bool]]:
        """Audits the presence of the 5 required training artifacts."""
        required = [
            "quantum_head_best_state.pth",
            "resnext50_imagenet_feature_extractor.pth",
            "feature_standard_scaler.joblib",
            "model_metadata.json",
            "test_metrics.csv"
        ]
        status = {}
        all_present = True
        for artifact in required:
            exists = (self.quantum_dir / artifact).exists()
            status[artifact] = exists
            if not exists:
                all_present = False

        self.is_installed = all_present and PENNYLANE_AVAILABLE
        return self.is_installed, status

    def get_status_info(self) -> Dict[str, Any]:
        """Returns installation and provenance details."""
        installed, status = self._check_artifacts_status()
        return {
            "model_id": self.model_id,
            "name": self.name,
            "is_installed": installed,
            "status_label": "Installed & Ready" if installed else "Not Installed",
            "pennylane_installed": PENNYLANE_AVAILABLE,
            "quantum_directory": str(self.quantum_dir),
            "artifacts_present": status,
            "hashes": self.artifact_hashes,
            "qubits": 4,
            "ansatz": "AngleEmbedding(RY) + StronglyEntanglingLayers + PauliZ",
            "simulation_backend": "default.qubit (CPU)"
        }

    def load(self, device: str = "cpu") -> bool:
        """Loads trained weights, scaler, and quantum circuit."""
        installed, status = self._check_artifacts_status()
        if not installed:
            missing = [k for k, v in status.items() if not v]
            self.is_loaded = False
            raise FileNotFoundError(
                f"PennyLane Quantum Model is Not Installed. Missing artifacts: {missing} in '{self.quantum_dir}'."
            )

        self.device = "cpu"  # Quantum simulation is CPU-bound
        try:
            # 1. Load Feature Extractor
            feat_ckpt_path = self.quantum_dir / "resnext50_imagenet_feature_extractor.pth"
            self.feature_extractor = ResNeXt50FeatureExtractor()
            sd_feat = torch.load(feat_ckpt_path, map_location="cpu")
            if "state_dict" in sd_feat:
                sd_feat = sd_feat["state_dict"]
            self.feature_extractor.load_state_dict(sd_feat, strict=False)
            self.feature_extractor.eval()

            # 2. Load Fitted Feature Scaler
            scaler_path = self.quantum_dir / "feature_standard_scaler.joblib"
            self.scaler = joblib.load(scaler_path)

            # 3. Load Metadata
            meta_path = self.quantum_dir / "model_metadata.json"
            self.metadata = json.loads(meta_path.read_text("utf-8"))
            n_layers = self.metadata.get("layers", 3)

            # 4. Construct & Load Quantum Head
            qhead_path = self.quantum_dir / "quantum_head_best_state.pth"
            self.quantum_head = QuantumForensicHead(n_qubits=4, n_layers=n_layers)
            sd_qhead = torch.load(qhead_path, map_location="cpu")
            if "state_dict" in sd_qhead:
                sd_qhead = sd_qhead["state_dict"]
            self.quantum_head.load_state_dict(sd_qhead)
            self.quantum_head.eval()

            # 5. Compute Artifact Hashes for Provenance
            for fname in [
                "quantum_head_best_state.pth",
                "resnext50_imagenet_feature_extractor.pth",
                "feature_standard_scaler.joblib",
                "model_metadata.json",
                "test_metrics.csv"
            ]:
                self.artifact_hashes[fname] = compute_file_sha384(self.quantum_dir / fname)

            self.is_loaded = True
            return True

        except Exception as e:
            self.is_loaded = False
            raise RuntimeError(f"Failed to load PennyLane Quantum Model: {e}")

    def unload(self):
        """Releases quantum model and feature extractor from memory."""
        if self.quantum_head is not None:
            del self.quantum_head
            self.quantum_head = None
        if self.feature_extractor is not None:
            del self.feature_extractor
            self.feature_extractor = None
        self.scaler = None
        self.is_loaded = False

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        """
        Executes genuine hybrid quantum-classical forensic inference.
        """
        if not self.is_loaded:
            self.load()

        t_start = time.perf_counter()

        # Step 1: Preprocessing
        if image.mode != "RGB":
            image = image.convert("RGB")
        img_tensor = self.transform(image).unsqueeze(0)

        # Step 2: Feature Extraction (ResNeXt-50)
        t_feat0 = time.perf_counter()
        with torch.no_grad():
            raw_features = self.feature_extractor(img_tensor).cpu().numpy()
        t_feat = (time.perf_counter() - t_feat0) * 1000

        # Step 3: Train-Fitted Feature Standard Scaling
        scaled_features = self.scaler.transform(raw_features)
        scaled_tensor = torch.tensor(scaled_features, dtype=torch.float32)

        # Step 4: Quantum Simulation & Classification
        t_q0 = time.perf_counter()
        with torch.no_grad():
            logits, proj_angles, q_expvals = self.quantum_head(scaled_tensor)
            probs = torch.softmax(logits, dim=1).squeeze().tolist()
        t_q = (time.perf_counter() - t_q0) * 1000

        t_total = (time.perf_counter() - t_start) * 1000

        prob_real = float(probs[0])
        prob_fake = float(probs[1])
        prediction = "Real" if prob_real >= 0.5 else "AI-Generated"
        confidence = round(max(prob_real, prob_fake), 4)

        expvals_list = [round(float(v), 4) for v in q_expvals.squeeze().tolist()]
        angles_list = [round(float(v), 4) for v in proj_angles.squeeze().tolist()]

        return {
            "model_id": self.model_id,
            "model_name": self.name,
            "architecture": "ResNeXt-50 + 4-Qubit Variational Quantum Classifier (PennyLane)",
            "prediction": prediction,
            "confidence": confidence,
            "probabilities": {
                "real": round(prob_real, 4),
                "ai_generated": round(prob_fake, 4)
            },
            "latency_ms": round(t_total, 2),
            "device": "cpu (default.qubit)",
            "quantum_execution": {
                "qubits": 4,
                "circuit_ansatz": "StronglyEntanglingLayers",
                "embedding": "AngleEmbedding(RY)",
                "expectation_values": expvals_list,
                "projected_angles_rad": angles_list,
                "quantum_angles_rad": angles_list,
                "feature_extraction_ms": round(t_feat, 2),
                "quantum_simulation_ms": round(t_q, 2),
                "simulation_backend": "default.qubit"
            },
            "artifact_provenance": {
                "quantum_head_sha384": self.artifact_hashes.get("quantum_head_best_state.pth", ""),
                "feature_extractor_sha384": self.artifact_hashes.get("resnext50_imagenet_feature_extractor.pth", ""),
                "scaler_sha384": self.artifact_hashes.get("feature_standard_scaler.joblib", "")
            }
        }


class FeatureProjector(nn.Module):
    """
    Exact Supervised 2048 -> 32 -> 4 Feature Projection Block matching training architecture.
    Linear(2048, 32) -> LayerNorm(32) -> GELU -> Dropout(0.40) -> Linear(32, 4) -> Tanh -> Multiply by pi/2.
    """
    def __init__(self, in_features: int = 2048, hidden: int = 32, out_features: int = 4, dropout: float = 0.40):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, hidden),
            nn.LayerNorm(hidden),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden, out_features)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.net(x)
        return torch.tanh(out) * (math.pi / 2.0)


# Backwards compatibility alias
ColabProjectorNet = FeatureProjector


class ClassicalMatchedModel(nn.Module):
    """
    Exact Classical Matched Model Architecture (Seed 123):
    FeatureProjector(2048->4 with Tanh*pi/2) -> Linear(4, 2).
    """
    def __init__(self):
        super().__init__()
        self.projector = FeatureProjector(2048, 32, 4, dropout=0.40)
        self.head = nn.Linear(4, 2)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        proj = self.projector(x)
        return self.head(proj)


class PennyLaneQuantumModel(nn.Module):
    """
    Exact PennyLane Quantum-Classical Hybrid Architecture (Seed 123):
    FeatureProjector(2048->4 with Tanh*pi/2) -> 4 Qubits, 2 StronglyEntanglingLayers, AngleEmbedding(RY), PauliZ expectation measurements -> Linear(4, 2).
    """
    def __init__(self, n_qubits: int = 4, n_layers: int = 2):
        super().__init__()
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.projector = FeatureProjector(2048, 32, n_qubits, dropout=0.40)

        if not PENNYLANE_AVAILABLE:
            raise RuntimeError("PennyLane is required for PennyLaneQuantumModel.")

        self.dev = qml.device("default.qubit", wires=n_qubits)

        @qml.qnode(self.dev, interface="torch", diff_method="backprop")
        def circuit(inputs, weights):
            qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
            qml.StronglyEntanglingLayers(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

        weight_shapes = {"weights": (n_layers, n_qubits, 3)}
        self.quantum = qml.qnn.TorchLayer(circuit, weight_shapes)
        self.head = nn.Linear(n_qubits, 2)

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        # Feature projector maps scaled features to angle space [-pi/2, pi/2]
        proj_angles = self.projector(x)
        q_expvals = self.quantum(proj_angles)
        logits = self.head(q_expvals)
        return logits, proj_angles, q_expvals


# Backwards compatibility alias
ColabQuantumModel = PennyLaneQuantumModel


class PennyLaneQuantumSeed123Detector(BaseForensicDetector):
    """
    PennyLane Hybrid Quantum — 4 Qubits, Seed 123
    Model ID: 'pennylane-quantum-seed-123'
    Loads Colab seed 123 checkpoint with 2 quantum layers and 4 qubits.
    """
    MODEL_ID = "pennylane-quantum-seed-123"
    NAME = "PennyLane Hybrid Quantum — 4 Qubits, Seed 123"

    def __init__(self, quantum_dir: Optional[Path] = None):
        self.quantum_dir = quantum_dir or QUANTUM_DIR
        super().__init__(
            model_id=self.MODEL_ID,
            name=self.NAME,
            checkpoint_path=str(self.find_checkpoint() or (DATA_DIR.parent / "updated_pennylane_quantum_seed_123.pth"))
        )
        self.model: Optional[PennyLaneQuantumModel] = None
        self.feature_extractor: Optional[ResNeXt50FeatureExtractor] = None
        self.scaler = None
        self.scaler_path: Optional[Path] = None
        self.metadata: Dict[str, Any] = {}
        self.artifact_hashes: Dict[str, str] = {}
        self.transform = T.Compose([
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def find_checkpoint(self) -> Optional[Path]:
        candidates = [
            DATA_DIR.parent / "updated_pennylane_quantum_seed_123.pth",
            self.quantum_dir / "colab" / "updated_pennylane_quantum_seed_123.pth",
            self.quantum_dir / "updated_pennylane_quantum_seed_123.pth"
        ]
        for c in candidates:
            if c.exists() and c.is_file():
                return c
        return None

    def find_scaler(self) -> Optional[Path]:
        candidates = [
            self.quantum_dir / "colab" / "updated_feature_scaler.joblib",
            self.quantum_dir / "updated_feature_scaler.joblib",
            DATA_DIR.parent / "updated_feature_scaler.joblib",
            self.quantum_dir / "feature_standard_scaler.joblib"
        ]
        for c in candidates:
            if c.exists() and c.is_file():
                return c
        return None

    def is_installed(self) -> bool:
        ckpt = self.find_checkpoint()
        feat_ckpt = self.quantum_dir / "resnext50_imagenet_feature_extractor.pth"
        scaler = self.find_scaler()
        return bool(ckpt and feat_ckpt.exists() and scaler and PENNYLANE_AVAILABLE)

    def load(self, device: str = "cpu") -> bool:
        ckpt_path = self.find_checkpoint()
        if not ckpt_path:
            raise FileNotFoundError(
                "Colab PennyLane checkpoint 'updated_pennylane_quantum_seed_123.pth' not found in workspace."
            )
        if not PENNYLANE_AVAILABLE:
            raise RuntimeError("PennyLane is not installed in the active environment.")

        feat_ckpt_path = self.quantum_dir / "resnext50_imagenet_feature_extractor.pth"
        if not feat_ckpt_path.exists():
            raise FileNotFoundError(
                f"Required feature extractor artifact 'resnext50_imagenet_feature_extractor.pth' missing at '{feat_ckpt_path}'."
            )

        scaler_path = self.find_scaler()
        if not scaler_path:
            raise FileNotFoundError(
                "Required training StandardScaler artifact missing. Please ensure 'updated_feature_scaler.joblib' or 'feature_standard_scaler.joblib' is present."
            )

        self.device = "cpu"
        try:
            # 1. Feature extractor on GPU if available, otherwise CPU
            cnn_device = "cuda" if torch.cuda.is_available() else "cpu"
            self.feature_extractor = ResNeXt50FeatureExtractor()
            sd_feat = torch.load(feat_ckpt_path, map_location="cpu")
            if "state_dict" in sd_feat:
                sd_feat = sd_feat["state_dict"]
            self.feature_extractor.load_state_dict(sd_feat, strict=False)
            self.feature_extractor.to(cnn_device)
            self.feature_extractor.eval()

            # 2. Scaler
            self.scaler_path = scaler_path
            self.scaler = joblib.load(scaler_path)

            # 3. Model checkpoint with strict=True
            d = torch.load(ckpt_path, map_location="cpu")
            self.metadata = {k: v for k, v in d.items() if k != "state_dict"}
            n_layers = self.metadata.get("n_quantum_layers", 2)
            n_qubits = self.metadata.get("n_qubits", 4)

            self.model = PennyLaneQuantumModel(n_qubits=n_qubits, n_layers=n_layers)
            self.model.load_state_dict(d["state_dict"], strict=True)
            self.model.eval()

            # 4. Hash provenance
            self.artifact_hashes["checkpoint_sha384"] = compute_file_sha384(ckpt_path)
            self.artifact_hashes["feature_extractor_sha384"] = compute_file_sha384(feat_ckpt_path)
            self.artifact_hashes["scaler_sha384"] = compute_file_sha384(scaler_path)
            self.artifact_hashes["scaler_filename"] = scaler_path.name

            self.is_loaded = True
            return True
        except Exception as e:
            self.is_loaded = False
            raise RuntimeError(f"Failed to load PennyLane Quantum Seed 123 model: {e}")

    def unload(self):
        self.model = None
        self.feature_extractor = None
        self.scaler = None
        self.is_loaded = False

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        if not self.is_loaded or self.model is None or self.feature_extractor is None:
            self.load()

        t_start = time.perf_counter()
        if image.mode != "RGB":
            image = image.convert("RGB")

        cnn_device = "cuda" if torch.cuda.is_available() else "cpu"
        img_tensor = self.transform(image).unsqueeze(0).to(cnn_device)

        t_feat0 = time.perf_counter()
        with torch.no_grad():
            raw_features = self.feature_extractor(img_tensor).cpu().numpy()
        t_feat = (time.perf_counter() - t_feat0) * 1000

        if self.scaler is not None:
            scaled_features = self.scaler.transform(raw_features)
        else:
            scaled_features = raw_features
        scaled_tensor = torch.tensor(scaled_features, dtype=torch.float32, device="cpu")

        t_q0 = time.perf_counter()
        with torch.no_grad():
            logits, proj_angles, q_expvals = self.model(scaled_tensor)
            probs = torch.softmax(logits, dim=1).squeeze().tolist()
        t_q = (time.perf_counter() - t_q0) * 1000
        t_total = (time.perf_counter() - t_start) * 1000

        prob_real = float(probs[0])
        prob_fake = float(probs[1])
        prediction = "Real" if prob_real >= 0.5 else "AI-Generated"
        confidence = round(max(prob_real, prob_fake), 4)

        expvals_list = [round(float(v), 4) for v in q_expvals.squeeze().tolist()]
        angles_list = [round(float(v), 4) for v in proj_angles.squeeze().tolist()]

        return {
            "model_id": self.model_id,
            "model_name": self.name,
            "architecture": "ResNeXt-50 + 2-Layer 4-Qubit VQC (Colab Seed 123)",
            "prediction": prediction,
            "confidence": confidence,
            "probabilities": {
                "real": round(prob_real, 4),
                "ai_generated": round(prob_fake, 4)
            },
            "raw_real_softmax": round(prob_real, 4),
            "raw_fake_softmax": round(prob_fake, 4),
            "calibration_status": "Uncalibrated Raw Softmax",
            "latency_ms": round(t_total, 2),
            "device": f"CNN: {cnn_device.upper()}, Quantum: CPU (default.qubit)",
            "checkpoint_sha384": self.artifact_hashes.get("checkpoint_sha384", ""),
            "preprocessing": "Resize((224, 224)) -> ImageNet Normalization -> StandardScaler",
            "quantum_execution": {
                "qubits": 4,
                "layers": 2,
                "circuit_ansatz": "StronglyEntanglingLayers (2 layers)",
                "embedding": "AngleEmbedding(RY)",
                "expectation_values": expvals_list,
                "projected_angles_rad": angles_list,
                "quantum_angles_rad": angles_list,
                "feature_extraction_ms": round(t_feat, 2),
                "quantum_simulation_ms": round(t_q, 2),
                "simulation_backend": "default.qubit"
            },
            "artifact_provenance": self.artifact_hashes
        }


# Backwards compatibility alias
PennyLaneColabQuantumDetector = PennyLaneQuantumSeed123Detector


class ClassicalMatchedSeed123Detector(BaseForensicDetector):
    """
    Classical Matched CNN — Seed 123
    Model ID: 'classical-matched-seed-123'
    Direct matched baseline: ResNeXt-50 + FeatureProjector(2048->32->4 with Tanh*pi/2) -> Linear(4, 2).
    """
    MODEL_ID = "classical-matched-seed-123"
    NAME = "Classical Matched CNN — Seed 123"

    def __init__(self, quantum_dir: Optional[Path] = None):
        self.quantum_dir = quantum_dir or QUANTUM_DIR
        super().__init__(
            model_id=self.MODEL_ID,
            name=self.NAME,
            checkpoint_path=str(self.find_checkpoint() or (DATA_DIR.parent / "updated_classical_matched_seed_123.pth"))
        )
        self.model: Optional[ClassicalMatchedModel] = None
        self.feature_extractor: Optional[ResNeXt50FeatureExtractor] = None
        self.scaler = None
        self.scaler_path: Optional[Path] = None
        self.artifact_hashes: Dict[str, str] = {}
        self.transform = T.Compose([
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def find_checkpoint(self) -> Optional[Path]:
        candidates = [
            DATA_DIR.parent / "updated_classical_matched_seed_123.pth",
            self.quantum_dir / "colab" / "updated_classical_matched_seed_123.pth",
            self.quantum_dir / "updated_classical_matched_seed_123.pth"
        ]
        for c in candidates:
            if c.exists() and c.is_file():
                return c
        return None

    def find_scaler(self) -> Optional[Path]:
        candidates = [
            self.quantum_dir / "colab" / "updated_feature_scaler.joblib",
            self.quantum_dir / "updated_feature_scaler.joblib",
            DATA_DIR.parent / "updated_feature_scaler.joblib",
            self.quantum_dir / "feature_standard_scaler.joblib"
        ]
        for c in candidates:
            if c.exists() and c.is_file():
                return c
        return None

    def is_installed(self) -> bool:
        ckpt = self.find_checkpoint()
        feat_ckpt = self.quantum_dir / "resnext50_imagenet_feature_extractor.pth"
        scaler = self.find_scaler()
        return bool(ckpt and feat_ckpt.exists() and scaler)

    def load(self, device: str = "cpu") -> bool:
        ckpt_path = self.find_checkpoint()
        if not ckpt_path:
            raise FileNotFoundError(
                "Classical matched checkpoint 'updated_classical_matched_seed_123.pth' not found in workspace."
            )

        feat_ckpt_path = self.quantum_dir / "resnext50_imagenet_feature_extractor.pth"
        if not feat_ckpt_path.exists():
            raise FileNotFoundError(
                f"Required feature extractor artifact 'resnext50_imagenet_feature_extractor.pth' missing at '{feat_ckpt_path}'."
            )

        scaler_path = self.find_scaler()
        if not scaler_path:
            raise FileNotFoundError(
                "Required training StandardScaler artifact missing. Please ensure 'updated_feature_scaler.joblib' or 'feature_standard_scaler.joblib' is present."
            )

        self.device = "cpu"
        try:
            cnn_device = "cuda" if torch.cuda.is_available() else "cpu"
            self.feature_extractor = ResNeXt50FeatureExtractor()
            sd_feat = torch.load(feat_ckpt_path, map_location="cpu")
            if "state_dict" in sd_feat:
                sd_feat = sd_feat["state_dict"]
            self.feature_extractor.load_state_dict(sd_feat, strict=False)
            self.feature_extractor.to(cnn_device)
            self.feature_extractor.eval()

            self.scaler_path = scaler_path
            self.scaler = joblib.load(scaler_path)

            d = torch.load(ckpt_path, map_location="cpu")
            self.model = ClassicalMatchedModel()
            self.model.load_state_dict(d["state_dict"], strict=True)
            self.model.eval()

            self.artifact_hashes["checkpoint_sha384"] = compute_file_sha384(ckpt_path)
            self.artifact_hashes["feature_extractor_sha384"] = compute_file_sha384(feat_ckpt_path)
            self.artifact_hashes["scaler_sha384"] = compute_file_sha384(scaler_path)
            self.artifact_hashes["scaler_filename"] = scaler_path.name

            self.is_loaded = True
            return True
        except Exception as e:
            self.is_loaded = False
            raise RuntimeError(f"Failed to load Classical Matched model: {e}")

    def unload(self):
        self.model = None
        self.feature_extractor = None
        self.scaler = None
        self.is_loaded = False

    def predict(self, image: Image.Image) -> Dict[str, Any]:
        if not self.is_loaded or self.model is None or self.feature_extractor is None:
            self.load()

        t_start = time.perf_counter()
        if image.mode != "RGB":
            image = image.convert("RGB")

        cnn_device = "cuda" if torch.cuda.is_available() else "cpu"
        img_tensor = self.transform(image).unsqueeze(0).to(cnn_device)

        t_feat0 = time.perf_counter()
        with torch.no_grad():
            raw_features = self.feature_extractor(img_tensor).cpu().numpy()
        t_feat = (time.perf_counter() - t_feat0) * 1000

        if self.scaler is not None:
            scaled_features = self.scaler.transform(raw_features)
        else:
            scaled_features = raw_features
        scaled_tensor = torch.tensor(scaled_features, dtype=torch.float32, device="cpu")

        t_infer0 = time.perf_counter()
        with torch.no_grad():
            logits = self.model(scaled_tensor)
            probs = torch.softmax(logits, dim=1).squeeze().tolist()
        t_infer = (time.perf_counter() - t_infer0) * 1000
        t_total = (time.perf_counter() - t_start) * 1000

        prob_real = float(probs[0])
        prob_fake = float(probs[1])
        prediction = "Real" if prob_real >= 0.5 else "AI-Generated"
        confidence = round(max(prob_real, prob_fake), 4)

        return {
            "model_id": self.model_id,
            "model_name": self.name,
            "architecture": "ResNeXt-50 + 2048->32->4->2 Classical MLP (Seed 123)",
            "prediction": prediction,
            "confidence": confidence,
            "probabilities": {
                "real": round(prob_real, 4),
                "ai_generated": round(prob_fake, 4)
            },
            "raw_real_softmax": round(prob_real, 4),
            "raw_fake_softmax": round(prob_fake, 4),
            "calibration_status": "Uncalibrated Raw Softmax",
            "latency_ms": round(t_total, 2),
            "device": f"CNN: {cnn_device.upper()}, Classifier: CPU",
            "checkpoint_sha384": self.artifact_hashes.get("checkpoint_sha384", ""),
            "preprocessing": "Resize((224, 224)) -> ImageNet Normalization -> StandardScaler",
            "artifact_provenance": self.artifact_hashes
        }


# Backwards compatibility alias
ColabClassicalMatchedDetector = ClassicalMatchedSeed123Detector

