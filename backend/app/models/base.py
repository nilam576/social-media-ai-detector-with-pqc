"""
DeepQShield - Abstract AI Forensic Detector Interface
Defines standard inference contract, device management, and provenance tracking.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from PIL import Image
import torch


class BaseForensicDetector(ABC):
    """Abstract base class for all synthetic image detectors in DeepQShield."""
    
    def __init__(self, model_id: str, name: str, checkpoint_path: str):
        self.model_id = model_id
        self.name = name
        self.checkpoint_path = checkpoint_path
        self.device = "cpu"
        self.model: Optional[torch.nn.Module] = None
        self.is_loaded = False

    @abstractmethod
    def load(self, device: str = "cpu") -> bool:
        """Loads weights from checkpoint onto specified device."""
        pass

    def unload(self):
        """Safely unloads model from memory and clears cache."""
        if self.model is not None:
            del self.model
            self.model = None
        self.is_loaded = False
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    @abstractmethod
    def predict(self, image: Image.Image) -> Dict[str, Any]:
        """
        Runs real inference on an input PIL image.
        Returns:
            {
                "model_id": str,
                "model_name": str,
                "prediction": "Real" | "AI-Generated",
                "confidence": float (0.0 to 1.0),
                "probabilities": {"real": float, "fake": float},
                "latency_ms": float,
                "device": str
            }
        """
        pass
