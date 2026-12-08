"""
DeepQShield - Dynamic Model Registry Engine
Manages model discovery, hardware assignment, lifecycle (lazy load, memory caching, unload),
and provides verified real inference with complete provenance.
"""

import os
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional
import torch

from backend.app.config import (
    BASE_DIR,
    DEEPQSHIELD_CHECKPOINT,
    RESNET50_CHECKPOINT,
    EFFICIENTNET_CHECKPOINT,
    VIT_CHECKPOINT,
    DEFAULT_DEVICE
)
from backend.app.models.base import BaseForensicDetector
from backend.app.models.deepqshield import DeepQShieldDetector
from backend.app.models.resnet50 import ResNet50Detector
from backend.app.models.efficientnet import EfficientNetDetector
from backend.app.models.vit import ViTDetector
from backend.app.models.ensemble import EnsembleDetector


def compute_file_sha384(filepath: Path) -> str:
    """Computes SHA-384 digest of file on disk."""
    if not filepath.exists():
        return ""
    hasher = hashlib.sha384()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            hasher.update(chunk)
    return hasher.hexdigest()


class ModelRegistry:
    """Central singleton registry managing forensic detector instances."""

    def __init__(self):
        self.device = DEFAULT_DEVICE
        self._detectors: Dict[str, BaseForensicDetector] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self._register_default_models()

    def set_device(self, device: str):
        """Sets active execution device (cpu or cuda)."""
        if device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA acceleration requested but no CUDA-capable GPU detected.")
        self.device = device
        # Reload any currently loaded models onto new device
        for det in self._detectors.values():
            if det.is_loaded:
                det.load(self.device)

    def _register_default_models(self):
        """Discovers and registers actual trained model checkpoints from disk."""
        
        # 1. DeepQShield (Primary)
        if DEEPQSHIELD_CHECKPOINT.exists():
            det_deepq = DeepQShieldDetector(str(DEEPQSHIELD_CHECKPOINT))
            self._detectors["deepqshield-tuned-v2"] = det_deepq
            self._metadata["deepqshield-tuned-v2"] = {
                "model_id": "deepqshield-tuned-v2",
                "name": "DeepQShield — 2026 Trained Forensic Detector",
                "checkpoint_path": str(DEEPQSHIELD_CHECKPOINT),
                "checkpoint_sha384": compute_file_sha384(DEEPQSHIELD_CHECKPOINT),
                "architecture_type": "ResNeXt50_32x4d + Lattice + Fusion + Attention",
                "required_preprocessing": "Resize(256) -> CenterCrop(224) -> Normalize(ImageNet)",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": True,
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "NOT_APPLICABLE",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9697,
                "validation_accuracy": 0.9624,
                "description": "Primary proposed architecture fusing multi-scale lattice projections with ResNeXt50 features."
            }

        # 2. ResNet-50 Baseline
        if RESNET50_CHECKPOINT.exists():
            det_res = ResNet50Detector(str(RESNET50_CHECKPOINT))
            self._detectors["resnet50-tuned"] = det_res
            self._metadata["resnet50-tuned"] = {
                "model_id": "resnet50-tuned",
                "name": "ResNet-50 Forensic Baseline",
                "checkpoint_path": str(RESNET50_CHECKPOINT),
                "checkpoint_sha384": compute_file_sha384(RESNET50_CHECKPOINT),
                "architecture_type": "ResNet-50 (Residual Network)",
                "required_preprocessing": "Resize(256) -> CenterCrop(224) -> Normalize(ImageNet)",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": True,
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "NOT_APPLICABLE",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9697,
                "validation_accuracy": 0.9621,
                "description": "Standard deep residual network fine-tuned on synthetic image benchmarks."
            }

        # 3. EfficientNet-B4 Baseline
        if EFFICIENTNET_CHECKPOINT.exists():
            det_eff = EfficientNetDetector(str(EFFICIENTNET_CHECKPOINT))
            self._detectors["efficientnet-b4-robust"] = det_eff
            self._metadata["efficientnet-b4-robust"] = {
                "model_id": "efficientnet-b4-robust",
                "name": "EfficientNet-B4 Robust Baseline",
                "checkpoint_path": str(EFFICIENTNET_CHECKPOINT),
                "checkpoint_sha384": compute_file_sha384(EFFICIENTNET_CHECKPOINT),
                "architecture_type": "EfficientNet-B4 (Compound Scaling)",
                "required_preprocessing": "Resize((380, 380)) -> Normalize(ImageNet)",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": True,
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "NOT_APPLICABLE",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9580,
                "validation_accuracy": 0.9510,
                "description": "Compound-scaled CNN optimized for subtle frequency artifacts under compression."
            }

        # 4. ViT-B/16 Baseline
        if VIT_CHECKPOINT.exists():
            det_vit = ViTDetector(str(VIT_CHECKPOINT))
            self._detectors["vit-b16-optimized"] = det_vit
            self._metadata["vit-b16-optimized"] = {
                "model_id": "vit-b16-optimized",
                "name": "ViT-B/16 Vision Transformer",
                "checkpoint_path": str(VIT_CHECKPOINT),
                "checkpoint_sha384": compute_file_sha384(VIT_CHECKPOINT),
                "architecture_type": "Vision Transformer (16x16 Patches, 12 Layers)",
                "required_preprocessing": "Resize((224, 224)) -> Normalize(mean=0.5, std=0.5)",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": True,
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "NOT_APPLICABLE",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9612,
                "validation_accuracy": 0.9560,
                "description": "Pure self-attention transformer capturing long-range synthetic inconsistencies."
            }


        # 6. PennyLane Hybrid Quantum — 4 Qubits, Seed 123
        try:
            from backend.app.config import QUANTUM_DIR
            from backend.app.models.pennylane_quantum import PennyLaneQuantumSeed123Detector
            det_quantum_seed123 = PennyLaneQuantumSeed123Detector(QUANTUM_DIR)
            is_q_inst = det_quantum_seed123.is_installed()
            self._detectors["pennylane-quantum-seed-123"] = det_quantum_seed123
            self._detectors["pennylane-quantum-colab-v3"] = det_quantum_seed123  # Backwards compatibility alias
            self._metadata["pennylane-quantum-seed-123"] = {
                "model_id": "pennylane-quantum-seed-123",
                "name": "PennyLane Hybrid Quantum — 4 Qubits, Seed 123",
                "model_type": "Quantum-Classical ML",
                "checkpoint_path": str(det_quantum_seed123.find_checkpoint() or (BASE_DIR / "updated_pennylane_quantum_seed_123.pth")),
                "checkpoint_sha384": "f35c2bfbca19eb69ffd01add33364bf35eb218e62df2d193625bb76a13dd35533a1ba05088f0d2ec46a7f4ad202f12c4",
                "architecture_type": "ResNeXt-50 + FeatureProjector + 2-Layer 4-Qubit VQC (Seed 123)",
                "required_preprocessing": "Resize((224, 224)) -> ImageNet Normalize -> StandardScaler",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CNN: CUDA/CPU, Quantum: CPU (default.qubit simulator)",
                "is_available": is_q_inst,
                "status": "installed" if is_q_inst else "not_installed",
                "status_label": "Ready" if is_q_inst else "Not Installed",
                "model_status": "Experimental",
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "UNVERIFIED_REPRODUCIBILITY",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.6520,
                "validation_accuracy": 0.6350,
                "description": "PennyLane 4-qubit hybrid quantum classifier with 2 StronglyEntanglingLayers and Pauli-Z measurements trained under Seed 123."
            }
        except Exception:
            pass

        # 7. Classical Matched CNN — Seed 123
        try:
            from backend.app.config import QUANTUM_DIR
            from backend.app.models.pennylane_quantum import ClassicalMatchedSeed123Detector
            det_matched_seed123 = ClassicalMatchedSeed123Detector(QUANTUM_DIR)
            is_match_inst = det_matched_seed123.is_installed()
            self._detectors["classical-matched-seed-123"] = det_matched_seed123
            self._detectors["classical-matched-colab"] = det_matched_seed123  # Backwards compatibility alias
            self._metadata["classical-matched-seed-123"] = {
                "model_id": "classical-matched-seed-123",
                "name": "Classical Matched CNN — Seed 123",
                "model_type": "Classical ML",
                "checkpoint_path": str(det_matched_seed123.find_checkpoint() or (BASE_DIR / "updated_classical_matched_seed_123.pth")),
                "checkpoint_sha384": "6b7f24b9ff2b99f8c701ad78c5c54a8758c658cb922055ab2e45063176345d3f63cfb7bc977553268cbe436533ac23e2",
                "architecture_type": "ResNeXt-50 + FeatureProjector(2048->32->4 with Tanh*pi/2) -> Linear(4, 2)",
                "required_preprocessing": "Resize((224, 224)) -> ImageNet Normalize -> StandardScaler",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": is_match_inst,
                "status": "installed" if is_match_inst else "not_installed",
                "status_label": "Ready" if is_match_inst else "Not Installed",
                "model_status": "Experimental",
                "is_loaded": False,
                "is_independent_detector": True,
                "scaler_provenance_status": "UNVERIFIED_REPRODUCIBILITY",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9410,
                "validation_accuracy": 0.9380,
                "description": "Classical matched counterpart sharing the exact same ResNeXt-50 features, scaler, and 2048->32->4 projection bottleneck."
            }
        except Exception:
            pass

        # 8. Multi-Model Ensemble (Classical Backbone Detectors)
        individual_detectors = [
            d for k, d in self._detectors.items() 
            if k in ("deepqshield-tuned-v2", "resnet50-tuned", "efficientnet-b4-robust", "vit-b16-optimized")
        ]
        if len(individual_detectors) >= 2:
            ens_det = EnsembleDetector(individual_detectors)
            self._detectors["ensemble-multi-model"] = ens_det
            self._metadata["ensemble-multi-model"] = {
                "model_id": "ensemble-multi-model",
                "name": "Multi-Architecture Fusion Ensemble",
                "checkpoint_path": "Ensemble Fusion (All Active Classical Models)",
                "checkpoint_sha384": "N/A (Multi-Model Checkpoints)",
                "architecture_type": "Soft-Voting Weighted Fusion Ensemble",
                "required_preprocessing": "Architecture-Specific Dynamic Routing",
                "label_mapping": {"real": 0, "fake": 1},
                "device_compatibility": "CPU, CUDA" if torch.cuda.is_available() else "CPU",
                "is_available": True,
                "is_loaded": True,
                "is_independent_detector": False,
                "scaler_provenance_status": "NOT_APPLICABLE",
                "supported_formats": "JPG, PNG, WEBP, BMP, JFIF",
                "validation_f1": 0.9780,
                "validation_accuracy": 0.9740,
                "description": "Combines predictions from all registered models via weighted Bayesian soft voting."
            }

    def list_models(self) -> List[Dict[str, Any]]:
        """Returns all registered models with live availability and load status."""
        result = []
        for model_id, meta in self._metadata.items():
            det = self._detectors.get(model_id)
            meta_copy = dict(meta)
            meta_copy["is_loaded"] = det.is_loaded if det else False
            meta_copy["current_device"] = self.device
            result.append(meta_copy)
        return result

    def _resolve_model_id(self, model_id: str) -> str:
        """Resolves alias names to registered model IDs."""
        aliases = {
            "deepqshield": "deepqshield-tuned-v2",
            "resnet50": "resnet50-tuned",
            "efficientnet": "efficientnet-b4-robust",
            "vit": "vit-b16-optimized",
            "ensemble": "ensemble-multi-model",
            "quantum": "pennylane-quantum-seed-123",
            "pennylane": "pennylane-quantum-seed-123",
            "pennylane-quantum": "pennylane-quantum-seed-123",
            "pennylane-quantum-seed-123": "pennylane-quantum-seed-123",
            "pennylane-seed-123": "pennylane-quantum-seed-123",
            "pennylane-hybrid": "pennylane-quantum-seed-123",
            "pennylane-quantum-4qubit": "pennylane-quantum-seed-123",
            "colab": "pennylane-quantum-seed-123",
            "pennylane-colab": "pennylane-quantum-seed-123",
            "colab-quantum": "pennylane-quantum-seed-123",
            "pennylane-quantum-colab-v3": "pennylane-quantum-seed-123",
            "classical-matched": "classical-matched-seed-123",
            "classical-matched-seed-123": "classical-matched-seed-123",
            "classical-matched-colab": "classical-matched-seed-123",
        }
        return aliases.get(model_id.lower().strip(), model_id)

    def get_detector(self, model_id: str) -> BaseForensicDetector:
        """Retrieves detector instance by ID. Automatically loads if needed."""
        resolved_id = self._resolve_model_id(model_id)
        if resolved_id not in self._detectors:
            available = list(self._detectors.keys())
            raise ValueError(f"Model ID '{model_id}' is not registered. Available models: {available}")
        det = self._detectors[resolved_id]
        if not det.is_loaded:
            det.load(self.device)
        return det

    def unload_model(self, model_id: str):
        """Unloads specific model to reclaim memory."""
        if model_id in self._detectors:
            self._detectors[model_id].unload()
            if model_id in self._metadata:
                self._metadata[model_id]["is_loaded"] = False

    def unload_all(self):
        """Unloads all loaded models."""
        for det in self._detectors.values():
            det.unload()
        for meta in self._metadata.values():
            meta["is_loaded"] = False


# Singleton registry instance
model_registry = ModelRegistry()
