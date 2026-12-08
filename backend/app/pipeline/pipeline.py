"""
DeepQShield - Automated Forensic Evidence Pipeline
Executes the mandatory 12-stage forensic processing sequence:
Image input
→ Source validation
→ Preserve original bytes
→ SHA-256 and SHA-384
→ Selected model inference
→ AI prediction
→ Evidence manifest generation
→ Cryptographic policy selection
→ Image encryption
→ Manifest packaging
→ Digital signing
→ Optional blind-signature certification
→ Secure evidence storage
→ Verification & Report Ready

Features background async processing with granular stage progress tracking.
"""

import io
import os
import json
import uuid
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image, ExifTags

from sqlalchemy.orm import Session

from backend.app.config import (
    VAULT_DIR,
    TEMP_DIR,
    MAX_IMAGE_SIZE_BYTES,
    SUPPORTED_IMAGE_EXTENSIONS
)
from backend.app.database import Investigation, SessionLocal
from backend.app.models.registry import model_registry
from backend.app.crypto.canonical_json import canonical_json_bytes, canonical_digest
from backend.app.crypto.key_manager import key_manager
from backend.app.crypto.classical import ecdsa_sign
from backend.app.crypto.pqc import ml_dsa_65_sign
from backend.app.crypto.hybrid import hybrid_dual_sign
from backend.app.crypto.policy_engine import evaluate_security_policy, PolicyInput
from backend.app.crypto.blind_signatures import run_rfc9474_blind_signature_pipeline
from backend.app.vault.vault_service import EvidenceVaultService
from backend.app.pipeline.manifest import build_evidence_manifest


# In-memory progress tracking for live UI stage updates
PIPELINE_PROGRESS: Dict[str, Dict[str, Any]] = {}


def get_pipeline_progress(investigation_id: str) -> Dict[str, Any]:
    """Retrieves live execution stage and progress percentage."""
    return PIPELINE_PROGRESS.get(investigation_id, {
        "stage": "pending",
        "progress_pct": 0,
        "detail": "Queued in forensic pipeline",
        "error": None
    })


def _update_progress(investigation_id: str, stage: str, pct: int, detail: str, error: str = None):
    PIPELINE_PROGRESS[investigation_id] = {
        "stage": stage,
        "progress_pct": pct,
        "detail": detail,
        "error": error
    }


def execute_forensic_pipeline(
    investigation_id: str,
    image_bytes: bytes,
    filename: str,
    selected_model_id: str,
    security_mode: str = "automatic",
    signature_algorithm: Optional[str] = None,
    enable_blind_signature: bool = False,
    source_info: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Executes complete automated end-to-end forensic investigation pipeline.
    """
    if not signature_algorithm:
        if security_mode == "classical":
            signature_algorithm = "ECDSA_P384"
        elif security_mode == "pqc":
            signature_algorithm = "ML_DSA_65"
        else:
            signature_algorithm = "HYBRID_ECDSA_ML_DSA"
    db: Session = SessionLocal()
    investigation = db.query(Investigation).filter(Investigation.id == investigation_id).first()

    if not investigation:
        investigation = Investigation(
            id=investigation_id,
            original_filename=filename,
            file_size_bytes=len(image_bytes),
            sha256="",
            sha384="",
            selected_model_id=selected_model_id,
            security_mode=security_mode,
            signature_algorithm=signature_algorithm,
            status="running"
        )
        db.add(investigation)
        db.commit()

    if source_info is None:
        source_info = {"source_type": "upload", "source_platform": "Direct File Upload"}

    try:
        # STAGE 1: Source Validation
        _update_progress(investigation_id, "SOURCE_VALIDATION", 8, "Validating file integrity, headers, and mime type")
        if len(image_bytes) == 0:
            raise ValueError("Uploaded image is empty (0 bytes).")
        if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
            raise ValueError(f"Image exceeds size limit of {MAX_IMAGE_SIZE_BYTES // (1024*1024)} MB.")

        ext = Path(filename).suffix.lower()
        if ext and ext not in SUPPORTED_IMAGE_EXTENSIONS:
            raise ValueError(f"Unsupported file format '{ext}'. Supported: {', '.join(SUPPORTED_IMAGE_EXTENSIONS)}")

        # STAGE 2: Preserve Original Bytes & Compute Hashes
        _update_progress(investigation_id, "PRESERVE_AND_HASH", 18, "Computing cryptographic SHA-256 and SHA-384 fingerprints")
        sha256 = hashlib.sha256(image_bytes).hexdigest()
        sha384 = hashlib.sha384(image_bytes).hexdigest()

        # STAGE 3: Dimensions & EXIF Extraction
        _update_progress(investigation_id, "METADATA_EXTRACTION", 28, "Extracting spatial dimensions and embedded EXIF tags")
        try:
            pil_image = Image.open(io.BytesIO(image_bytes))
            width, height = pil_image.size
            format_name = pil_image.format or "JPEG"
            mime_type = Image.MIME.get(format_name, "image/jpeg")
            
            exif_dict = {}
            exif_raw = pil_image.getexif()
            if exif_raw:
                for k, v in exif_raw.items():
                    tag = ExifTags.TAGS.get(k, str(k))
                    # Ensure string representation
                    exif_dict[tag] = str(v)[:100]
        except Exception as e:
            raise ValueError(f"Corrupted or invalid image data: {e}")

        # STAGE 4: AI Model Selection & Inference
        _update_progress(investigation_id, "AI_INFERENCE", 42, f"Executing AI detection using model: {selected_model_id}")
        detector = model_registry.get_detector(selected_model_id)
        ai_res = detector.predict(pil_image)

        # STAGE 5: Cryptographic Policy Selection
        _update_progress(investigation_id, "POLICY_RESOLUTION", 56, "Applying cryptographic security policy and KEM combiner")
        resolved_mode = security_mode
        policy_reason = "Manual user selection"

        if security_mode == "automatic":
            rec = evaluate_security_policy(PolicyInput())
            resolved_mode = rec.recommended_mode
            policy_reason = rec.rationale

        # STAGE 6: Protect the Actual Image Bytes (AES-256-GCM + CEK Wrap)
        _update_progress(investigation_id, "IMAGE_ENCRYPTION", 68, "Encrypting original image bytes with AES-256-GCM and wrapping CEK")
        vault_crypto = EvidenceVaultService.encrypt_and_vault_image(
            evidence_id=investigation_id,
            image_bytes=image_bytes,
            security_mode=resolved_mode
        )
        encrypted_image_bytes = vault_crypto["encrypted_image_bytes"]
        crypto_meta = vault_crypto["crypto_metadata"]

        # Check Image History / Duplicate Detection
        history_match = None
        try:
            from backend.app.forensics.image_matching import image_matcher
            match_res = image_matcher.check_duplicate(image_bytes, filename, db=db)
            from dataclasses import asdict
            history_match = asdict(match_res)
        except Exception:
            history_match = None

        # Check if investigation has multi-model results precomputed (e.g. from /auto)
        multi_assessment = None
        ens_config = None
        if investigation.multi_model_results_json:
            try:
                mm_parsed = json.loads(investigation.multi_model_results_json)
                multi_assessment = {
                    "per_model_results": mm_parsed.get("per_model_results", []),
                    "ensemble": mm_parsed.get("ensemble", {}),
                    "total_models_run": mm_parsed.get("total_models_run", 0),
                    "successful_models": mm_parsed.get("successful_models", 0),
                    "failed_models": mm_parsed.get("failed_models", 0),
                }
                ens_config = mm_parsed.get("ensemble_config")
            except Exception:
                pass

        # STAGE 7: Generate RFC 8785 Canonical Evidence Manifest
        _update_progress(investigation_id, "MANIFEST_GENERATION", 78, "Building RFC 8785 Canonical Forensic Manifest")
        img_meta = {
            "filename": filename,
            "file_size_bytes": len(image_bytes),
            "mime_type": mime_type,
            "width": width,
            "height": height,
            "sha256": sha256,
            "sha384": sha384,
            "exif": exif_dict
        }
        manifest_dict = build_evidence_manifest(
            evidence_id=investigation_id,
            image_metadata=img_meta,
            ai_inference_result=ai_res,
            crypto_metadata=crypto_meta,
            source_info=source_info,
            multi_model_assessment=multi_assessment,
            image_history_analysis=history_match,
            ensemble_config=ens_config,
        )
        canonical_manifest_bytes = canonical_json_bytes(manifest_dict)

        # STAGE 8: Digital Signing
        _update_progress(investigation_id, "DIGITAL_SIGNING", 86, "Generating digital signatures according to security policy")
        signatures = {}
        if resolved_mode == "classical":
            sig = ecdsa_sign(key_manager.ecdsa_priv, canonical_manifest_bytes)
            signatures["ecdsa_p384_sha384"] = sig.hex()
        elif resolved_mode == "pqc":
            sig = ml_dsa_65_sign(key_manager.ml_dsa_priv, canonical_manifest_bytes)
            signatures["ml_dsa_65"] = sig.hex()
        else: # hybrid or automatic
            dual_sigs = hybrid_dual_sign(
                (key_manager.ecdsa_priv, key_manager.ml_dsa_priv),
                canonical_manifest_bytes
            )
            signatures["ecdsa_p384_sha384"] = dual_sigs["ecdsa_p384_sha384"].hex()
            signatures["ml_dsa_65"] = dual_sigs["ml_dsa_65"].hex()

        # STAGE 9: Optional Blind Signature Certification (RFC 9474)
        blind_record = None
        if enable_blind_signature:
            _update_progress(investigation_id, "BLIND_SIGNATURE", 92, "Executing RFC 9474 RSA Blind Notary Certification")
            blind_record = run_rfc9474_blind_signature_pipeline(canonical_manifest_bytes)

        # STAGE 10: Secure Evidence Storage in Vault
        _update_progress(investigation_id, "VAULT_STORAGE", 96, "Persisting encrypted image and signed manifest in Evidence Vault")
        vault_dir = EvidenceVaultService.persist_vault_package(
            evidence_id=investigation_id,
            encrypted_image_bytes=encrypted_image_bytes,
            manifest_dict=manifest_dict,
            signature_dict=signatures,
            db=db
        )

        # STAGE 11: Verification Check
        _update_progress(investigation_id, "VERIFICATION", 98, "Verifying evidence packaging and post-vault integrity")
        v_report = EvidenceVaultService.verify_vault_evidence(investigation_id)

        # STAGE 12: Finalize Database Record
        investigation.sha256 = sha256
        investigation.sha384 = sha384
        investigation.mime_type = mime_type
        investigation.ai_prediction = ai_res["prediction"]
        investigation.ai_confidence = ai_res["confidence"]
        investigation.ai_probabilities = json.dumps(ai_res["probabilities"])
        investigation.inference_latency_ms = ai_res["latency_ms"]
        investigation.resolved_security_mode = resolved_mode
        investigation.policy_recommendation_reason = policy_reason
        investigation.encrypted_image_path = str(vault_dir / "image.enc")
        investigation.encrypted_manifest_path = str(vault_dir / "manifest.json")
        investigation.signature_record_path = str(vault_dir / "signatures.json")
        investigation.encryption_nonce_hex = crypto_meta["image_nonce_hex"]
        investigation.wrapped_cek_hex = crypto_meta["wrapped_cek_hex"]
        investigation.is_verified = v_report["overall_passed"]
        investigation.verification_details = json.dumps(v_report)
        if history_match:
            investigation.image_matching_result_json = json.dumps(history_match)
        investigation.completed_at = datetime.now(timezone.utc)

        try:
            from backend.app.forensics.image_matching import image_matcher
            image_matcher.store_image_record(image_bytes, investigation_id, filename, db=db)
        except Exception:
            pass

        if not v_report["overall_passed"]:
            fail_reasons = "; ".join(v_report.get("failure_reasons", ["Verification check failed."]))
            investigation.status = "verification_failed"
            investigation.current_stage = "VERIFICATION_FAILED"
            investigation.error_message = f"Evidence packaging verification failed: {fail_reasons}"
            db.commit()

            _update_progress(
                investigation_id,
                "FAILED",
                0,
                "Investigation halted: cryptographic verification or integrity check failed",
                error=investigation.error_message
            )

            return {
                "evidence_id": investigation_id,
                "status": "verification_failed",
                "filename": filename,
                "hashes": {"sha256": sha256, "sha384": sha384},
                "ai_result": ai_res,
                "security_mode": resolved_mode,
                "policy_reason": policy_reason,
                "is_verified": False,
                "verification_report": v_report,
                "blind_signature": blind_record,
                "error": investigation.error_message,
                "created_at": investigation.created_at.isoformat()
            }

        investigation.status = "completed"
        investigation.current_stage = "READY"
        db.commit()

        _update_progress(investigation_id, "COMPLETED", 100, "Investigation completed and packaged in Evidence Vault")

        return {
            "evidence_id": investigation_id,
            "status": "completed",
            "filename": filename,
            "hashes": {"sha256": sha256, "sha384": sha384},
            "ai_result": ai_res,
            "security_mode": resolved_mode,
            "policy_reason": policy_reason,
            "is_verified": True,
            "verification_report": v_report,
            "blind_signature": blind_record,
            "created_at": investigation.created_at.isoformat()
        }

    except Exception as e:
        db.rollback()
        _update_progress(investigation_id, "FAILED", 0, "Investigation pipeline failed", error=str(e))
        investigation.status = "failed"
        investigation.error_message = str(e)
        db.commit()
        raise e
    finally:
        db.close()
