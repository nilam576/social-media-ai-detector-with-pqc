"""
DeepQShield - Automated Image Analysis & Investigation Router
Handles file uploads, dataset references, and kicks off the 12-stage automated forensic pipeline.
"""

import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List

import hashlib
import io
import json
import time
from PIL import Image

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.config import DATASET_DIR
from backend.app.database import get_db, Investigation
from backend.app.pipeline.pipeline import (
    execute_forensic_pipeline,
    get_pipeline_progress
)
from backend.app.social.connectors import social_registry
from backend.app.models.registry import model_registry
from backend.app.vault.vault_service import EvidenceVaultService

router = APIRouter(prefix="/analysis", tags=["Automated Analysis"])


@router.get("/dataset-samples", response_model=List[Dict[str, Any]])
def list_dataset_samples():
    """Lists pre-loaded sample dataset images for one-click testing."""
    samples = []
    if DATASET_DIR.exists():
        for p in DATASET_DIR.iterdir():
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                label_hint = "Synthetic / AI-Generated" if "synthetic" in p.name.lower() else "Real / Captured"
                if "whatsapp" in p.name.lower():
                    label_hint += " (WhatsApp Compressed)"
                samples.append({
                    "filename": p.name,
                    "size_bytes": p.stat().st_size,
                    "label_hint": label_hint,
                    "preview_url": f"/api/v1/analysis/dataset-samples/{p.name}"
                })
    return sorted(samples, key=lambda x: x["filename"])


@router.get("/dataset-samples/{filename}")
def get_dataset_sample_image(filename: str):
    """Serves sample dataset image bytes."""
    file_path = DATASET_DIR / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Sample image not found")
    return FileResponse(file_path)


@router.post("/investigate")
async def start_investigation(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    dataset_filename: Optional[str] = Form(None),
    social_platform: Optional[str] = Form(None),
    social_target: Optional[str] = Form(None),
    selected_model: Optional[str] = Form(None),
    selected_model_id: Optional[str] = Form(None),
    security_mode: str = Form("hybrid"),
    signature_algorithm: str = Form("HYBRID_ECDSA_ML_DSA"),
    enable_blind_signature: bool = Form(False),
    db: Session = Depends(get_db)
):
    """
    Main Investigation Entrypoint:
    Accepts image via Direct Upload, Dataset Sample, or Authorized Social Media Connector.
    Automatically executes the entire 12-stage forensic pipeline.
    """
    raw_model = selected_model_id or selected_model or "deepqshield-tuned-v2"
    target_model_id = "deepqshield-tuned-v2" if raw_model == "auto" else raw_model
    image_bytes = None
    filename = "image.jpg"
    source_info = {"source_type": "upload", "source_platform": "Direct Local File Upload"}

    # 1. Direct Upload
    if file is not None and file.filename:
        image_bytes = await file.read()
        filename = file.filename
        source_info = {
            "source_type": "direct_upload",
            "source_platform": "Local Workspace File",
            "original_name": file.filename
        }

    # 2. Dataset Sample Selection
    elif dataset_filename:
        path = DATASET_DIR / dataset_filename
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"Dataset file '{dataset_filename}' not found.")
        image_bytes = path.read_bytes()
        filename = dataset_filename
        source_info = {
            "source_type": "dataset_import",
            "source_platform": "DeepQShield Forensic Benchmark Dataset",
            "dataset_reference": dataset_filename
        }

    # 3. Social Media Ingestion
    elif social_platform and social_target:
        try:
            connector = social_registry.get_connector(social_platform)
            media_info = connector.fetch_image(social_target)
            image_bytes = media_info["image_bytes"]
            filename = media_info["filename"]
            source_info = {
                "source_type": "social_media_import",
                "source_platform": media_info["platform"],
                "source_url": media_info.get("source_url"),
                "source_identifier": media_info.get("source_identifier"),
                "transformation_provenance": media_info.get("transformation_provenance")
            }
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Social media import failed: {str(e)}")

    else:
        raise HTTPException(
            status_code=400,
            detail="Must provide an image file, select a dataset sample, or specify a valid social media source."
        )

    investigation_id = str(uuid.uuid4())

    # Pre-register investigation in database
    inv = Investigation(
        id=investigation_id,
        original_filename=filename,
        file_size_bytes=len(image_bytes),
        sha256="",
        sha384="",
        source_type=source_info.get("source_type", "upload"),
        source_platform=source_info.get("source_platform", "Direct"),
        source_url=source_info.get("source_url"),
        selected_model_id=target_model_id,
        security_mode=security_mode,
        signature_algorithm=signature_algorithm,
        status="running"
    )
    db.add(inv)
    db.commit()

    # Launch pipeline in background task
    background_tasks.add_task(
        execute_forensic_pipeline,
        investigation_id=investigation_id,
        image_bytes=image_bytes,
        filename=filename,
        selected_model_id=target_model_id,
        security_mode=security_mode,
        signature_algorithm=signature_algorithm,
        enable_blind_signature=enable_blind_signature,
        source_info=source_info
    )

    return {
        "investigation_id": investigation_id,
        "status": "running",
        "message": "Forensic pipeline initialized and running in background.",
        "progress_endpoint": f"/api/v1/analysis/{investigation_id}/progress"
    }


@router.get("/{investigation_id}/progress")
def get_progress(investigation_id: str):
    """Returns granular stage progress for live UI animation."""
    return get_pipeline_progress(investigation_id)


@router.post("/compare-all")
async def compare_all_detectors(
    file: Optional[UploadFile] = File(None),
    dataset_filename: Optional[str] = Form(None),
    investigation_id: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Evaluates the exact same input image across all 8 registered AI detectors side-by-side.
    Computes consensus agreement, raw Real/AI-Generated softmax probabilities, latencies,
    model artifact fingerprints, and flags architectural divergence warnings (e.g. Gemini false-negatives).
    """
    image_bytes: Optional[bytes] = None
    filename = "image.jpg"

    if file is not None and file.filename:
        image_bytes = await file.read()
        filename = file.filename
    elif dataset_filename:
        path = DATASET_DIR / dataset_filename
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"Dataset file '{dataset_filename}' not found.")
        image_bytes = path.read_bytes()
        filename = dataset_filename
    elif investigation_id:
        try:
            image_bytes, mime_type, filename = EvidenceVaultService.decrypt_vault_image(investigation_id)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to decrypt evidence from vault: {str(e)}")
    else:
        raise HTTPException(
            status_code=400,
            detail="Must provide an image file, specify a dataset_filename, or provide an investigation_id."
        )

    if not image_bytes or len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Provided image is empty (0 bytes).")

    sha256 = hashlib.sha256(image_bytes).hexdigest()
    sha384 = hashlib.sha384(image_bytes).hexdigest()

    try:
        pil_image = Image.open(io.BytesIO(image_bytes))
        width, height = pil_image.size
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted image format: {str(e)}")

    model_evaluations = []
    # Explicit ordered evaluation of all registered models
    target_models = [
        "deepqshield-tuned-v2",
        "resnet50-tuned",
        "efficientnet-b4-robust",
        "vit-b16-optimized",
        "classical-matched-seed-123",
        "pennylane-quantum-seed-123",
        "ensemble-multi-model"
    ]

    for model_id in target_models:
        meta = model_registry._metadata.get(model_id, {})
        is_quantum = "quantum" in model_id.lower() or "pennylane" in model_id.lower()

        try:
            detector = model_registry.get_detector(model_id)
            pred = detector.predict(pil_image)

            prob_real = pred.get("probabilities", {}).get("real", 0.0)
            prob_fake = pred.get("probabilities", {}).get("ai_generated", pred.get("probabilities", {}).get("fake", 0.0))

            model_evaluations.append({
                "model_id": model_id,
                "model_name": meta.get("name", pred.get("model_name", model_id)),
                "architecture": meta.get("architecture_type", pred.get("architecture", "Deep Neural Network")),
                "prediction": pred.get("prediction", "Unknown"),
                "confidence": pred.get("confidence", 0.0),
                "probabilities": {
                    "real": round(prob_real, 4),
                    "ai_generated": round(prob_fake, 4)
                },
                "raw_real_softmax": round(prob_real, 4),
                "raw_fake_softmax": round(prob_fake, 4),
                "latency_ms": pred.get("latency_ms", 0.0),
                "device": pred.get("device", model_registry.device),
                "checkpoint_sha384": meta.get("checkpoint_sha384", pred.get("checkpoint_sha384", "N/A")),
                "preprocessing": meta.get("required_preprocessing", pred.get("preprocessing", "Standard")),
                "calibration_status": "Uncalibrated Raw Softmax",
                "is_quantum": is_quantum,
                "validation_f1": meta.get("validation_f1", 0.0),
                "validation_accuracy": meta.get("validation_accuracy", 0.0),
                "quantum_execution": pred.get("quantum_execution") if is_quantum else None,
                "error": None
            })
        except Exception as e:
            model_evaluations.append({
                "model_id": model_id,
                "model_name": meta.get("name", model_id),
                "architecture": meta.get("architecture_type", "Unknown"),
                "prediction": "Error",
                "confidence": 0.0,
                "probabilities": {"real": 0.0, "ai_generated": 0.0},
                "raw_real_softmax": 0.0,
                "raw_fake_softmax": 0.0,
                "latency_ms": 0.0,
                "device": model_registry.device,
                "checkpoint_sha384": meta.get("checkpoint_sha384", "N/A"),
                "preprocessing": meta.get("required_preprocessing", "Standard"),
                "calibration_status": "Error",
                "is_quantum": is_quantum,
                "validation_f1": meta.get("validation_f1", 0.0),
                "validation_accuracy": meta.get("validation_accuracy", 0.0),
                "quantum_execution": None,
                "error": str(e)
            })

    # Compute consensus statistics excluding the ensemble to prevent double-counting
    standalone_models = [
        m for m in model_evaluations 
        if m["model_id"] != "ensemble-multi-model" and m["prediction"] in ("Real", "AI-Generated")
    ]
    real_votes = sum(1 for m in standalone_models if m["prediction"] == "Real")
    fake_votes = sum(1 for m in standalone_models if m["prediction"] == "AI-Generated")
    total_valid = len(standalone_models)

    if total_valid > 0:
        if real_votes > fake_votes:
            consensus_pred = "Real"
            consensus_pct = round(real_votes / total_valid * 100, 1)
        elif fake_votes > real_votes:
            consensus_pred = "AI-Generated"
            consensus_pct = round(fake_votes / total_valid * 100, 1)
        else:
            consensus_pred = "Split Decision / Inconclusive"
            consensus_pct = 50.0
    else:
        consensus_pred = "Evaluation Incomplete"
        consensus_pct = 0.0

    agreement_status = "Unanimous Consensus" if consensus_pct == 100.0 else (
        "Strong Agreement" if consensus_pct >= 75.0 else "Model Disagreement / High Divergence"
    )

    # Architectural Divergence Detection (e.g. Gemini high-fidelity false-negatives)
    classical_real_confident = sum(
        1 for m in standalone_models 
        if not m["is_quantum"] and m["prediction"] == "Real" and m["raw_real_softmax"] >= 0.85
    )
    quantum_dissent_or_uncertain = sum(
        1 for m in standalone_models 
        if m["is_quantum"] and (m["prediction"] == "AI-Generated" or abs(m["raw_real_softmax"] - m["raw_fake_softmax"]) < 0.25)
    )

    divergence_alert = (real_votes > 0 and fake_votes > 0) or (classical_real_confident >= 2 and quantum_dissent_or_uncertain >= 1)

    if divergence_alert:
        divergence_advisory = (
            "Forensic Divergence Warning: Significant architectural divergence detected across models. "
            "High-fidelity generative images (such as Google Gemini / Imagen) often lack the high-frequency "
            "lattice/checkerboard artifacts present in older diffusion/GAN training sets, leading standard "
            "spatial CNNs (ResNeXt, ResNet-50) to produce overconfident false-negative 'Real' predictions. "
            "Alternative quantum Hilbert-space projections and self-attention transformers may detect subtle "
            "non-local inconsistencies or show near-boundary uncertainty. Independent cryptographic verification "
            "and manual forensic review are strictly advised."
        )
    else:
        divergence_advisory = "Architectures show aligned consensus across feature projection spaces."

    return {
        "filename": filename,
        "image_size": [width, height],
        "image_sha256": sha256,
        "image_sha384": sha384,
        "file_size_bytes": len(image_bytes),
        "total_models_evaluated": len(model_evaluations),
        "consensus_prediction": consensus_pred,
        "consensus_percentage": consensus_pct,
        "real_votes": real_votes,
        "ai_generated_votes": fake_votes,
        "agreement_status": agreement_status,
        "divergence_alert": divergence_alert,
        "divergence_advisory": divergence_advisory,
        "models": model_evaluations
    }


@router.post("/auto")
async def auto_investigate(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    dataset_filename: Optional[str] = Form(None),
    security_mode: str = Form("hybrid"),
    signature_algorithm: str = Form("HYBRID_ECDSA_ML_DSA"),
    enable_blind_signature: bool = Form(False),
    db: Session = Depends(get_db)
):
    """
    AUTO mode investigation: runs ALL 6 independent detectors, computes top-3
    ensemble, then executes the full cryptographic evidence pipeline using
    deepqshield-tuned-v2 as the primary model for vault packaging.

    Returns multi-model results immediately and starts the vault pipeline in
    background.
    """
    from backend.app.pipeline.multi_model_pipeline import run_all_detectors

    image_bytes = None
    filename = "image.jpg"
    source_info = {"source_type": "auto_upload", "source_platform": "Auto Multi-Model Analysis"}

    if file is not None and file.filename:
        image_bytes = await file.read()
        filename = file.filename
        source_info["original_name"] = file.filename
    elif dataset_filename:
        path = DATASET_DIR / dataset_filename
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"Dataset file '{dataset_filename}' not found.")
        image_bytes = path.read_bytes()
        filename = dataset_filename
        source_info = {
            "source_type": "dataset_import",
            "source_platform": "DeepQShield Forensic Benchmark Dataset",
            "dataset_reference": dataset_filename
        }
    else:
        raise HTTPException(
            status_code=400,
            detail="Must provide an image file or specify a dataset_filename."
        )

    if not image_bytes or len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Provided image is empty.")

    # Run all detectors synchronously (blocking but parallelized internally)
    try:
        multi_result = run_all_detectors(image_bytes, filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Multi-model inference failed: {str(e)}")

    # Launch a standard vault pipeline in background using the primary detector
    investigation_id = str(uuid.uuid4())
    primary_model_id = "deepqshield-tuned-v2"

    inv = Investigation(
        id=investigation_id,
        original_filename=filename,
        file_size_bytes=len(image_bytes),
        sha256="",
        sha384="",
        source_type=source_info.get("source_type", "auto_upload"),
        source_platform=source_info.get("source_platform", "Auto"),
        selected_model_id=primary_model_id,
        security_mode=security_mode,
        signature_algorithm=signature_algorithm,
        status="running",
        multi_model_results_json=json.dumps(multi_result),
    )
    db.add(inv)
    db.commit()

    background_tasks.add_task(
        execute_forensic_pipeline,
        investigation_id=investigation_id,
        image_bytes=image_bytes,
        filename=filename,
        selected_model_id=primary_model_id,
        security_mode=security_mode,
        signature_algorithm=signature_algorithm,
        enable_blind_signature=enable_blind_signature,
        source_info=source_info
    )

    return {
        "investigation_id": investigation_id,
        "status": "running",
        "message": "All 6 independent detectors executed. Cryptographic evidence pipeline running in background.",
        "progress_endpoint": f"/api/v1/analysis/{investigation_id}/progress",
        "multi_model_results": multi_result,
    }


@router.get("/stored-hashes")
def get_stored_hashes(db: Session = Depends(get_db)):
    """
    Returns all stored image hashes (SHA-256, SHA-384, pHash, dHash)
    across all vaulted investigations for the Stored Hashes Registry tab.
    """
    from backend.app.database import ImageSimilarityRecord, Investigation

    sim_records = db.query(ImageSimilarityRecord).order_by(ImageSimilarityRecord.created_at.desc()).all()
    sim_map = {r.investigation_id: r for r in sim_records}

    investigations = db.query(Investigation).order_by(Investigation.created_at.desc()).all()

    results = []
    seen_ids = set()

    for inv in investigations:
        if not inv.sha256:
            continue
        seen_ids.add(inv.id)
        sim = sim_map.get(inv.id)

        results.append({
            "investigation_id": inv.id,
            "filename": inv.original_filename or "image.jpg",
            "file_size_bytes": inv.file_size_bytes or 0,
            "sha256": inv.sha256,
            "sha384": inv.sha384 or "",
            "phash": sim.phash_value if sim else "N/A",
            "dhash": sim.dhash_value if sim else "N/A",
            "ai_prediction": inv.ai_prediction or "Pending",
            "ai_confidence": inv.ai_confidence or 0.0,
            "security_mode": inv.resolved_security_mode or inv.security_mode or "hybrid",
            "signature_algorithm": inv.signature_algorithm or "HYBRID_ECDSA_ML_DSA",
            "is_verified": bool(inv.is_verified),
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
        })

    for sim in sim_records:
        if sim.investigation_id not in seen_ids and sim.sha256:
            results.append({
                "investigation_id": sim.investigation_id,
                "filename": sim.original_filename or "image.jpg",
                "file_size_bytes": 0,
                "sha256": sim.sha256,
                "sha384": sim.sha384 or "",
                "phash": sim.phash_value or "N/A",
                "dhash": sim.dhash_value or "N/A",
                "ai_prediction": "N/A",
                "ai_confidence": 0.0,
                "security_mode": "N/A",
                "signature_algorithm": "N/A",
                "is_verified": False,
                "created_at": sim.created_at.isoformat() if sim.created_at else None,
            })

    return results


@router.get("/image-history/{evidence_id}")
def get_image_history(evidence_id: str, db: Session = Depends(get_db)):
    """
    Returns image history matching results for a given evidence ID.
    Retrieves the stored image bytes from vault and runs perceptual matching.
    """
    from backend.app.forensics.image_matching import image_matcher
    from backend.app.vault.vault_service import EvidenceVaultService
    from dataclasses import asdict

    try:
        image_bytes, mime_type, filename = EvidenceVaultService.decrypt_vault_image(evidence_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Evidence not found or decryption failed: {str(e)}")

    result = image_matcher.check_duplicate(image_bytes, filename, db=db)
    return asdict(result)


@router.post("/compare-images")
async def compare_images(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
):
    """
    Directly compares two uploaded images using multi-tier forensic analysis:
    - Byte-level SHA-256 and SHA-384
    - Perceptual DCT Hash (pHash & dHash Hamming distance)
    - Crop-Resistant Multi-Segment Hash distance
    - Deep Neural Feature Cosine Similarity
    Returns detailed forensic match breakdown, similarity percentages, and verdict.
    """
    from backend.app.forensics.image_matching import image_matcher

    bytes_a = await file_a.read()
    bytes_b = await file_b.read()

    if not bytes_a or not bytes_b:
        raise HTTPException(status_code=400, detail="One or both uploaded files are empty.")

    try:
        result = image_matcher.compare_two_images(
            bytes_a,
            bytes_b,
            name1=file_a.filename or "Image A",
            name2=file_b.filename or "Image B"
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image comparison failed: {str(e)}")


@router.post("/audit-image")
async def audit_image_against_vault(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Uploads an arbitrary image and checks whether it matches any past investigation
    or vaulted asset via exact hash, perceptual hash, crop-resistant hash, or deep feature similarity.
    """
    from backend.app.forensics.image_matching import image_matcher
    from dataclasses import asdict

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        match_result = image_matcher.check_duplicate(
            image_bytes=image_bytes,
            filename=file.filename or "uploaded_image.jpg",
            db=db
        )
        return asdict(match_result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vault audit failed: {str(e)}")


@router.get("/{investigation_id}")
def get_investigation(investigation_id: str, db: Session = Depends(get_db)):
    """Returns complete investigation record with honest raw softmax telemetry and provenance."""
    inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    probs: Dict[str, float] = {}
    if inv.ai_probabilities:
        try:
            probs = json.loads(inv.ai_probabilities)
        except Exception:
            probs = {}

    raw_real = probs.get("real")
    raw_fake = probs.get("ai_generated", probs.get("fake"))
    if raw_real is None and inv.ai_prediction == "Real" and inv.ai_confidence:
        raw_real = inv.ai_confidence
        raw_fake = round(1.0 - inv.ai_confidence, 4)
    elif raw_fake is None and inv.ai_prediction == "AI-Generated" and inv.ai_confidence:
        raw_fake = inv.ai_confidence
        raw_real = round(1.0 - inv.ai_confidence, 4)

    meta = model_registry._metadata.get(inv.selected_model_id, {})
    ckpt_sha384 = meta.get("checkpoint_sha384", "N/A")
    preprocessing_ver = meta.get("required_preprocessing", "Standard ImageNet Normalization")
    device_used = meta.get("device_compatibility", model_registry.device)

    # Uncertainty detection: flagged if confidence < 0.70 or difference between real and fake < 0.20
    diff = abs((raw_real or 0.5) - (raw_fake or 0.5))
    confidence_val = inv.ai_confidence or 0.5
    uncertain_flag = (confidence_val < 0.70) or (diff < 0.20)

    if uncertain_flag:
        recommendation = "UNCERTAIN / NEEDS REVIEW: Softmax decision boundary is close or uncalibrated. Human forensic review recommended."
    else:
        recommendation = "Standard Review: Model reached categorical boundary under current checkpoint parameters."

    multi_model_parsed = None
    if getattr(inv, "multi_model_results_json", None):
        try:
            multi_model_parsed = json.loads(inv.multi_model_results_json)
        except Exception:
            multi_model_parsed = None

    image_matching_parsed = None
    if getattr(inv, "image_matching_result_json", None):
        try:
            image_matching_parsed = json.loads(inv.image_matching_result_json)
        except Exception:
            image_matching_parsed = None

    return {
        "id": inv.id,
        "filename": inv.original_filename,
        "file_size_bytes": inv.file_size_bytes,
        "mime_type": inv.mime_type,
        "sha256": inv.sha256,
        "sha384": inv.sha384,
        "source_type": inv.source_type,
        "source_platform": inv.source_platform,
        "source_url": inv.source_url,
        "selected_model_id": inv.selected_model_id,
        "model_name": meta.get("name", inv.selected_model_id),
        "architecture_type": meta.get("architecture_type", "Deep Neural Network"),
        "ai_prediction": inv.ai_prediction,
        "ai_confidence": inv.ai_confidence,
        "raw_probabilities": {
            "real": raw_real,
            "ai_generated": raw_fake
        },
        "raw_real_softmax": raw_real,
        "raw_fake_softmax": raw_fake,
        "calibration_status": "Uncalibrated Raw Softmax",
        "inference_latency_ms": inv.inference_latency_ms,
        "inference_device": device_used,
        "checkpoint_sha384": ckpt_sha384,
        "preprocessing_version": preprocessing_ver,
        "uncertain_review_flag": uncertain_flag,
        "review_recommendation": recommendation,
        "security_mode": inv.security_mode,
        "resolved_security_mode": inv.resolved_security_mode,
        "policy_recommendation_reason": inv.policy_recommendation_reason,
        "signature_algorithm": inv.signature_algorithm,
        "status": inv.status,
        "error_message": inv.error_message,
        "is_verified": inv.is_verified,
        "multi_model_results": multi_model_parsed,
        "image_matching_result": image_matching_parsed,
        "created_at": inv.created_at.isoformat() if inv.created_at else None,
        "completed_at": inv.completed_at.isoformat() if inv.completed_at else None
    }


