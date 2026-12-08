"""
DeepQShield - Model Registry API Router
Endpoints for dynamic model discovery, hardware assignment, registration, and lifecycle.
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from backend.app.models.registry import model_registry

router = APIRouter(prefix="/models", tags=["Model Registry"])


class SetDeviceRequest(BaseModel):
    device: str = Field(..., description="'cpu' or 'cuda'")


class RegisterModelRequest(BaseModel):
    model_id: str
    name: str
    checkpoint_path: str
    architecture_type: str
    required_preprocessing: str = "Resize(256) -> CenterCrop(224) -> Normalize(ImageNet)"
    label_mapping: Dict[str, int] = {"real": 0, "fake": 1}
    supported_formats: str = "JPG, PNG, WEBP, BMP, JFIF"
    description: str = ""


@router.get("", response_model=List[Dict[str, Any]])
def list_models():
    """Lists all registered AI image detection models with live availability and load status."""
    return model_registry.list_models()


@router.post("/{model_id}/load")
def load_model(model_id: str):
    """Loads a specific model into memory on the active hardware device."""
    try:
        det = model_registry.get_detector(model_id)
        det.load(model_registry.device)
        return {
            "status": "success",
            "model_id": model_id,
            "name": det.name,
            "device": det.device,
            "is_loaded": det.is_loaded
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to load model '{model_id}': {str(e)}")


@router.post("/{model_id}/unload")
def unload_model(model_id: str):
    """Safely unloads model from memory to reclaim resources."""
    try:
        model_registry.unload_model(model_id)
        return {"status": "success", "model_id": model_id, "is_loaded": False}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/set-device")
def set_active_device(req: SetDeviceRequest):
    """Switches active hardware execution device between CPU and CUDA."""
    try:
        model_registry.set_device(req.device.lower())
        return {
            "status": "success",
            "active_device": model_registry.device
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/status", response_model=List[Dict[str, Any]])
def get_model_status():
    """
    Returns all registered detectors with live loading status, device assignment,
    checkpoint SHA-384 fingerprint, is_independent_detector flag, and scaler
    provenance status.  Independent detectors are those that can produce a
    standalone forensic verdict.  The ensemble is NOT an independent detector.
    """
    import os
    from pathlib import Path

    result = []
    for model_id, meta in model_registry._metadata.items():
        det = model_registry._detectors.get(model_id)
        ckpt_path = meta.get("checkpoint_path", "")

        # Live checkpoint existence check (skip aggregate entries)
        checkpoint_exists = False
        if ckpt_path and ckpt_path not in (
            "Ensemble Fusion (All Active Classical Models)",
        ):
            checkpoint_exists = Path(ckpt_path).exists()

        entry = {
            "model_id": model_id,
            "name": meta.get("name", model_id),
            "architecture_type": meta.get("architecture_type", "Unknown"),
            "is_independent_detector": meta.get("is_independent_detector", False),
            "scaler_provenance_status": meta.get("scaler_provenance_status", "NOT_APPLICABLE"),
            "is_available": meta.get("is_available", False),
            "is_loaded": det.is_loaded if det else False,
            "current_device": model_registry.device,
            "checkpoint_path": ckpt_path,
            "checkpoint_exists_on_disk": checkpoint_exists,
            "checkpoint_sha384": meta.get("checkpoint_sha384", "N/A"),
            "validation_accuracy": meta.get("validation_accuracy"),
            "validation_f1": meta.get("validation_f1"),
            "required_preprocessing": meta.get("required_preprocessing", "Standard"),
            "device_compatibility": meta.get("device_compatibility", "CPU"),
        }
        result.append(entry)

    return result
