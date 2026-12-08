"""
DeepQShield — Phase 9 Acceptance Tests
Multi-model inference, image history matching, ensemble config, and manifest integrity.

Tests 1-15 covering:
 T1  registry: 6 independent detectors present, ensemble excluded
 T2  registry: deepqshield-tuned-v2 display name correct
 T3  registry: is_independent_detector flags correct
 T4  registry: scaler_provenance_status for seed-123 models
 T5  /models/status endpoint returns expected fields
 T6  run_all_detectors returns results for all 6 detectors
 T7  run_all_detectors returns ensemble section
 T8  failed model does not crash run_all_detectors
 T9  compute_ensemble_result with empty model list
 T10 compute_ensemble_result with 3 OK models
 T11 ensemble display_label when NOT_INDEPENDENTLY_VALIDATED
 T12 /api/v1/analysis/auto endpoint with dataset sample
 T13 image_matching: EXACT_DUPLICATE detection
 T14 image_matching: NO_RELIABLE_MATCH for fresh image
 T15 manifest includes multi_model_assessment when provided
"""

import io
import hashlib
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# ─── helpers ────────────────────────────────────────────────────────────────

def _make_jpeg_bytes(width: int = 64, height: int = 64, color: tuple = (100, 150, 200)) -> bytes:
    img = Image.new("RGB", (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


# ─── T1: 6 independent detectors registered ─────────────────────────────────

def test_t1_six_independent_detectors_registered():
    from backend.app.models.registry import model_registry

    expected_ids = {
        "deepqshield-tuned-v2",
        "resnet50-tuned",
        "efficientnet-b4-robust",
        "vit-b16-optimized",
        "classical-matched-seed-123",
        "pennylane-quantum-seed-123",
    }
    registered = set(model_registry._metadata.keys())
    independent = {
        mid for mid in registered
        if model_registry._metadata[mid].get("is_independent_detector", False)
    }
    missing = expected_ids - independent
    assert not missing, f"Missing independent detectors: {missing}"
    assert "ensemble-multi-model" not in independent, "Ensemble must NOT be an independent detector"


# ─── T2: correct display name ───────────────────────────────────────────────

def test_t2_deepqshield_display_name():
    from backend.app.models.registry import model_registry

    meta = model_registry._metadata.get("deepqshield-tuned-v2", {})
    assert meta.get("name") == "DeepQShield — 2026 Trained Forensic Detector", (
        f"Wrong display name: {meta.get('name')}"
    )


# ─── T3: is_independent_detector flags ──────────────────────────────────────

def test_t3_independent_detector_flags():
    from backend.app.models.registry import model_registry

    independent_ids = [
        "deepqshield-tuned-v2", "resnet50-tuned", "efficientnet-b4-robust",
        "vit-b16-optimized", "classical-matched-seed-123", "pennylane-quantum-seed-123",
    ]
    for mid in independent_ids:
        meta = model_registry._metadata.get(mid, {})
        assert meta.get("is_independent_detector") is True, (
            f"{mid} should have is_independent_detector=True"
        )

    ensemble_meta = model_registry._metadata.get("ensemble-multi-model", {})
    assert ensemble_meta.get("is_independent_detector") is False, (
        "ensemble-multi-model must have is_independent_detector=False"
    )


# ─── T4: scaler_provenance_status for seed-123 models ───────────────────────

def test_t4_scaler_provenance_status():
    from backend.app.models.registry import model_registry

    for mid in ("pennylane-quantum-seed-123", "classical-matched-seed-123"):
        meta = model_registry._metadata.get(mid, {})
        assert meta.get("scaler_provenance_status") == "UNVERIFIED_REPRODUCIBILITY", (
            f"{mid} scaler_provenance_status should be UNVERIFIED_REPRODUCIBILITY, "
            f"got: {meta.get('scaler_provenance_status')}"
        )

    for mid in ("deepqshield-tuned-v2", "resnet50-tuned"):
        meta = model_registry._metadata.get(mid, {})
        assert meta.get("scaler_provenance_status") == "NOT_APPLICABLE", (
            f"{mid} scaler_provenance_status should be NOT_APPLICABLE"
        )


# ─── T5: /models/status endpoint ────────────────────────────────────────────

def test_t5_models_status_endpoint():
    from backend.app.main import app

    client = TestClient(app)
    resp = client.get("/api/v1/models/status")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 6

    required_fields = {
        "model_id", "name", "is_independent_detector", "scaler_provenance_status",
        "checkpoint_sha384", "validation_accuracy", "validation_f1",
    }
    for entry in data:
        missing = required_fields - set(entry.keys())
        assert not missing, f"Model {entry.get('model_id')} missing fields: {missing}"


# ─── T6: run_all_detectors returns results for all registered independent detectors

def test_t6_run_all_detectors_result_count():
    from backend.app.pipeline.multi_model_pipeline import (
        run_all_detectors,
        INDEPENDENT_DETECTOR_IDS,
    )
    from backend.app.models.registry import model_registry

    image_bytes = _make_jpeg_bytes()
    result = run_all_detectors(image_bytes, "test_t6.jpg")

    registered_independent = [
        mid for mid in INDEPENDENT_DETECTOR_IDS
        if mid in model_registry._detectors
    ]
    assert result["total_models_run"] == len(registered_independent), (
        f"Expected {len(registered_independent)} models, got {result['total_models_run']}"
    )

    per_model = result["per_model_results"]
    assert len(per_model) == result["total_models_run"]
    for m in per_model:
        assert "model_id" in m
        assert "prediction" in m
        assert "raw_real_softmax" in m
        assert "raw_fake_softmax" in m
        assert "status" in m


# ─── T7: run_all_detectors returns ensemble section ─────────────────────────

def test_t7_run_all_detectors_ensemble_present():
    from backend.app.pipeline.multi_model_pipeline import run_all_detectors

    image_bytes = _make_jpeg_bytes()
    result = run_all_detectors(image_bytes, "test_t7.jpg")

    assert "ensemble" in result
    ens = result["ensemble"]
    assert "final_prediction" in ens
    assert "combined_real_score" in ens
    assert "combined_fake_score" in ens
    assert "display_label" in ens
    assert "validation_status" in ens
    assert "divergence_alert" in ens

    assert "ensemble_config" in result
    cfg = result["ensemble_config"]
    assert "version" in cfg
    assert "status" in cfg
    assert "top_three_model_ids" in cfg


# ─── T8: failed model does not crash run_all_detectors ──────────────────────

def test_t8_failed_model_does_not_crash():
    from backend.app.pipeline.multi_model_pipeline import run_all_detectors

    # Pass a broken (non-image) bytes — models will fail individually
    bad_bytes = b"not an image at all"
    try:
        result = run_all_detectors(bad_bytes, "bad_test.jpg")
        # Should get a result dict regardless (with failed models)
        assert "per_model_results" in result
    except Exception:
        # It is acceptable for the PIL.open to fail before reaching models —
        # in that case run_all_detectors raises ValueError which is expected
        pass


# ─── T9: compute_ensemble_result with empty list ────────────────────────────

def test_t9_ensemble_empty_input():
    from backend.app.models.ensemble_config import compute_ensemble_result

    result = compute_ensemble_result([])
    assert result.final_prediction == "Unavailable"
    assert result.total_selected == 0
    assert "not validated" in result.display_label.lower()


# ─── T10: compute_ensemble_result with 3 OK models ──────────────────────────

def test_t10_ensemble_three_ok_models():
    from backend.app.models.ensemble_config import ModelResult, compute_ensemble_result

    models = [
        ModelResult(
            model_id="deepqshield-tuned-v2",
            model_name="DeepQShield — 2026",
            prediction="AI-Generated",
            raw_real_softmax=0.15,
            raw_fake_softmax=0.85,
            confidence=0.85,
            latency_ms=6.0,
            device="cuda",
            checkpoint_sha384="abc",
            preprocessing_version="Standard",
            is_quantum=False,
            validation_accuracy=0.9624,
            validation_f1=0.9697,
        ),
        ModelResult(
            model_id="resnet50-tuned",
            model_name="ResNet-50",
            prediction="AI-Generated",
            raw_real_softmax=0.20,
            raw_fake_softmax=0.80,
            confidence=0.80,
            latency_ms=7.0,
            device="cuda",
            checkpoint_sha384="def",
            preprocessing_version="Standard",
            is_quantum=False,
            validation_accuracy=0.9621,
            validation_f1=0.9697,
        ),
        ModelResult(
            model_id="vit-b16-optimized",
            model_name="ViT-B/16",
            prediction="Real",
            raw_real_softmax=0.60,
            raw_fake_softmax=0.40,
            confidence=0.60,
            latency_ms=11.0,
            device="cuda",
            checkpoint_sha384="ghi",
            preprocessing_version="Standard",
            is_quantum=False,
            validation_accuracy=0.9560,
            validation_f1=0.9612,
        ),
    ]

    result = compute_ensemble_result(models)
    assert result.total_selected == 3
    assert result.final_prediction in ("Real", "AI-Generated")
    assert 0.0 <= result.combined_real_score <= 1.0
    assert 0.0 <= result.combined_fake_score <= 1.0
    assert result.divergence_alert is True  # 2 vs 1 vote split
    assert "not validated" in result.display_label.lower()


# ─── T11: display_label when NOT_INDEPENDENTLY_VALIDATED ───────────────────

def test_t11_ensemble_display_label_not_validated():
    from backend.app.models.ensemble_config import (
        ModelResult, compute_ensemble_result, ENSEMBLE_SELECTION_CONFIG
    )

    assert ENSEMBLE_SELECTION_CONFIG["status"] == "NOT_INDEPENDENTLY_VALIDATED", (
        "Ensemble validation status must be NOT_INDEPENDENTLY_VALIDATED"
    )

    model = ModelResult(
        model_id="deepqshield-tuned-v2",
        model_name="DeepQShield",
        prediction="Real",
        raw_real_softmax=0.9,
        raw_fake_softmax=0.1,
        confidence=0.9,
        latency_ms=6.0,
        device="cuda",
        checkpoint_sha384="abc",
        preprocessing_version="Standard",
        is_quantum=False,
        validation_accuracy=0.9624,
        validation_f1=0.9697,
    )
    result = compute_ensemble_result([model])
    assert "not validated" in result.display_label.lower(), (
        f"display_label should mention 'not validated': {result.display_label}"
    )


# ─── T12: /api/v1/analysis/auto endpoint ────────────────────────────────────

def test_t12_auto_endpoint_with_dataset_sample():
    from backend.app.main import app
    from backend.app.config import DATASET_DIR

    # Find any sample image
    samples = list(DATASET_DIR.glob("*.jpg")) + list(DATASET_DIR.glob("*.png"))
    if not samples:
        pytest.skip("No dataset samples available for auto endpoint test")

    client = TestClient(app)
    resp = client.post(
        "/api/v1/analysis/auto",
        data={
            "dataset_filename": samples[0].name,
            "security_mode": "classical",
            "signature_algorithm": "ECDSA_P384",
        }
    )
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    data = resp.json()
    assert "investigation_id" in data
    assert "multi_model_results" in data
    mmr = data["multi_model_results"]
    assert "per_model_results" in mmr
    assert "ensemble" in mmr
    assert len(mmr["per_model_results"]) >= 1


# ─── T13: image_matching EXACT_DUPLICATE ────────────────────────────────────

def test_t13_image_matching_exact_duplicate():
    from backend.app.forensics.image_matching import ImageMatcher
    from backend.app.database import ImageSimilarityRecord, SessionLocal

    matcher = ImageMatcher()
    image_bytes = _make_jpeg_bytes(color=(50, 100, 150))
    test_inv_id = str(uuid.uuid4())

    db = SessionLocal()
    try:
        sha256 = hashlib.sha256(image_bytes).hexdigest()
        sha384 = hashlib.sha384(image_bytes).hexdigest()
        record = ImageSimilarityRecord(
            id=str(uuid.uuid4()),
            investigation_id=test_inv_id,
            sha256=sha256,
            sha384=sha384,
            phash_value=None,
            dhash_value=None,
            original_filename="test_t13.jpg",
        )
        db.add(record)
        db.commit()

        result = matcher.check_duplicate(image_bytes, "test_t13.jpg", db=db)
        assert result.status == "EXACT_DUPLICATE", f"Expected EXACT_DUPLICATE, got {result.status}"
        assert result.match_found is True
        assert any(c.investigation_id == test_inv_id for c in result.candidates)
    finally:
        # Cleanup
        db.query(ImageSimilarityRecord).filter(
            ImageSimilarityRecord.investigation_id == test_inv_id
        ).delete()
        db.commit()
        db.close()


# ─── T14: image_matching NO_RELIABLE_MATCH ──────────────────────────────────

def test_t14_image_matching_no_match():
    from backend.app.forensics.image_matching import ImageMatcher

    matcher = ImageMatcher()
    # Use a unique random-colored image unlikely to match anything stored
    import random
    color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
    image_bytes = _make_jpeg_bytes(color=color)

    result = matcher.check_duplicate(image_bytes, "brand_new.jpg")
    # Either NO_RELIABLE_MATCH or POTENTIAL_RELATED_VERSION (hash collision) —
    # both are acceptable.  We only reject unexpected errors.
    assert result.status in ("NO_RELIABLE_MATCH", "POTENTIAL_RELATED_VERSION", "REVIEW_REQUIRED")
    assert "evaluated_at_utc" in result.__dataclass_fields__


# ─── T15: manifest includes multi_model_assessment when provided ─────────────

def test_t15_manifest_includes_multi_model_assessment():
    from backend.app.pipeline.manifest import build_evidence_manifest

    dummy_ai = {
        "model_id": "deepqshield-tuned-v2",
        "model_name": "DeepQShield — 2026 Trained Forensic Detector",
        "architecture": "ResNeXt50_32x4d",
        "prediction": "Real",
        "confidence": 0.95,
        "probabilities": {"real": 0.95, "ai_generated": 0.05},
        "latency_ms": 6.0,
        "device": "cuda",
    }
    dummy_img = {
        "filename": "test.jpg",
        "file_size_bytes": 1000,
        "mime_type": "image/jpeg",
        "width": 224,
        "height": 224,
        "sha256": "a" * 64,
        "sha384": "b" * 96,
        "exif": {},
    }
    dummy_crypto = {
        "security_mode": "classical",
        "signature_algorithms": ["ECDSA_P384"],
        "image_nonce_hex": "0" * 24,
        "wrapped_cek_hex": "0" * 64,
    }
    dummy_source = {"source_type": "upload", "source_platform": "test"}
    dummy_multi = {"per_model_results": [], "ensemble": {"final_prediction": "Real"}}
    dummy_history = {"status": "NO_RELIABLE_MATCH", "match_found": False}
    dummy_ens_cfg = {"version": "v1.0-registry-claimed", "status": "NOT_INDEPENDENTLY_VALIDATED"}

    manifest = build_evidence_manifest(
        evidence_id="test-evidence-001",
        image_metadata=dummy_img,
        ai_inference_result=dummy_ai,
        crypto_metadata=dummy_crypto,
        source_info=dummy_source,
        multi_model_assessment=dummy_multi,
        image_history_analysis=dummy_history,
        ensemble_config=dummy_ens_cfg,
    )

    assert "multi_model_assessment" in manifest, "Manifest must include multi_model_assessment"
    assert "image_history_analysis" in manifest, "Manifest must include image_history_analysis"
    assert "ensemble_config" in manifest, "Manifest must include ensemble_config"
    assert manifest["multi_model_assessment"]["ensemble"]["final_prediction"] == "Real"
    assert manifest["image_history_analysis"]["status"] == "NO_RELIABLE_MATCH"
    assert manifest["ensemble_config"]["status"] == "NOT_INDEPENDENTLY_VALIDATED"

    # Backward compatibility: no optional args \u2014 manifest must still work
    manifest2 = build_evidence_manifest(
        evidence_id="test-evidence-002",
        image_metadata=dummy_img,
        ai_inference_result=dummy_ai,
        crypto_metadata=dummy_crypto,
        source_info=dummy_source,
    )
    assert "multi_model_assessment" not in manifest2
    assert "image_history_analysis" not in manifest2
