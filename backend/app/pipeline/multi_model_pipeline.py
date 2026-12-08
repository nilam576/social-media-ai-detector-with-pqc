"""
DeepQShield — Multi-Model Forensic Pipeline
Runs all 6 independent detectors on an uploaded image in parallel using
ThreadPoolExecutor.  Returns per-model results and top-3 ensemble fusion.

The ensemble is NOT included in the per-model result list.  It is computed
separately as a derived fusion from the top-3 selected independent detectors.
"""

import io
import time
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Any, List, Optional

from PIL import Image

from backend.app.models.registry import model_registry
from backend.app.models.ensemble_config import (
    ModelResult,
    EnsembleResult,
    compute_ensemble_result,
    ENSEMBLE_SELECTION_CONFIG,
)


# The 6 independent detector IDs — ensemble-multi-model is excluded.
INDEPENDENT_DETECTOR_IDS = [
    "deepqshield-tuned-v2",
    "resnet50-tuned",
    "efficientnet-b4-robust",
    "vit-b16-optimized",
    "classical-matched-seed-123",
    "pennylane-quantum-seed-123",
]


def _run_single_detector(model_id: str, pil_image: Image.Image) -> ModelResult:
    """Executes inference on a single detector.  Returns a ModelResult."""
    meta = model_registry._metadata.get(model_id, {})
    is_quantum = "quantum" in model_id or "pennylane" in model_id

    try:
        detector = model_registry.get_detector(model_id)
        pred = detector.predict(pil_image)

        prob_real = pred.get("probabilities", {}).get("real", 0.0)
        prob_fake = pred.get("probabilities", {}).get(
            "ai_generated",
            pred.get("probabilities", {}).get("fake", 0.0),
        )

        return ModelResult(
            model_id=model_id,
            model_name=meta.get("name", pred.get("model_name", model_id)),
            prediction=pred.get("prediction", "Unknown"),
            raw_real_softmax=round(prob_real, 4),
            raw_fake_softmax=round(prob_fake, 4),
            confidence=round(pred.get("confidence", 0.0), 4),
            latency_ms=round(pred.get("latency_ms", 0.0), 2),
            device=pred.get("device", model_registry.device),
            checkpoint_sha384=meta.get("checkpoint_sha384", "N/A"),
            preprocessing_version=meta.get("required_preprocessing", "Standard"),
            is_quantum=is_quantum,
            validation_accuracy=meta.get("validation_accuracy", 0.0),
            validation_f1=meta.get("validation_f1", 0.0),
            scaler_provenance_status=meta.get("scaler_provenance_status", "NOT_APPLICABLE"),
            quantum_execution=pred.get("quantum_execution") if is_quantum else None,
            status="OK",
            error=None,
        )

    except Exception as exc:
        return ModelResult(
            model_id=model_id,
            model_name=meta.get("name", model_id),
            prediction="Error",
            raw_real_softmax=0.0,
            raw_fake_softmax=0.0,
            confidence=0.0,
            latency_ms=0.0,
            device=model_registry.device,
            checkpoint_sha384=meta.get("checkpoint_sha384", "N/A"),
            preprocessing_version=meta.get("required_preprocessing", "Standard"),
            is_quantum=is_quantum,
            validation_accuracy=meta.get("validation_accuracy", 0.0),
            validation_f1=meta.get("validation_f1", 0.0),
            scaler_provenance_status=meta.get("scaler_provenance_status", "NOT_APPLICABLE"),
            quantum_execution=None,
            status="FAILED",
            error=str(exc),
        )


def run_all_detectors(
    image_bytes: bytes,
    filename: str,
    detector_ids: Optional[List[str]] = None,
    max_workers: int = 4,
) -> Dict[str, Any]:
    """
    Runs all 6 independent detectors in parallel and computes the top-3 ensemble.

    Returns a dict with:
      - per_model_results: list of per-model result dicts
      - ensemble: ensemble result dict (with validation status)
      - image_sha256, image_sha384
      - image_size [w, h]
      - filename
      - total_models_run, successful_models, failed_models
    """
    if detector_ids is None:
        # Only use registered independent detectors
        registered_ids = set(model_registry._detectors.keys())
        detector_ids = [m for m in INDEPENDENT_DETECTOR_IDS if m in registered_ids]

    pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = pil_image.size

    sha256 = hashlib.sha256(image_bytes).hexdigest()
    sha384 = hashlib.sha384(image_bytes).hexdigest()

    model_results: List[ModelResult] = []

    # Run in parallel
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_run_single_detector, mid, pil_image): mid
            for mid in detector_ids
        }
        for future in as_completed(futures):
            model_results.append(future.result())

    # Sort by original order for deterministic output
    order_map = {mid: i for i, mid in enumerate(INDEPENDENT_DETECTOR_IDS)}
    model_results.sort(key=lambda r: order_map.get(r.model_id, 999))

    # Compute top-3 ensemble
    ensemble: EnsembleResult = compute_ensemble_result(model_results)

    successful = [r for r in model_results if r.status == "OK"]
    failed = [r for r in model_results if r.status == "FAILED"]

    return {
        "filename": filename,
        "image_sha256": sha256,
        "image_sha384": sha384,
        "image_size": [width, height],
        "total_models_run": len(model_results),
        "successful_models": len(successful),
        "failed_models": len(failed),
        "per_model_results": [asdict(r) for r in model_results],
        "ensemble": asdict(ensemble),
        "ensemble_config": {
            "version": ENSEMBLE_SELECTION_CONFIG["version"],
            "status": ENSEMBLE_SELECTION_CONFIG["status"],
            "top_three_model_ids": ENSEMBLE_SELECTION_CONFIG["top_three_model_ids"],
            "selection_basis": ENSEMBLE_SELECTION_CONFIG["selection_basis"],
            "fusion_algorithm": ENSEMBLE_SELECTION_CONFIG["fusion_algorithm"],
            "weights": ENSEMBLE_SELECTION_CONFIG["weights"],
        },
    }
