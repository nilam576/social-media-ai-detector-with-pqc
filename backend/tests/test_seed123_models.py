"""
DeepQShield - Comprehensive Seed 123 Integration Test Suite
Verifies Tests A through K:
- Test A: Checkpoint architecture and strict loading
- Test B: Parameter counts (Classical: 65,774, Quantum: 65,798)
- Test C: Output shapes and continuous probabilities
- Test D: ResNeXt-50 feature extractor integration
- Test E: StandardScaler integration
- Test F: Model registry integration & status reporting
- Test G: Comparative inference endpoint (POST /api/v1/quantum/compare-models)
- Test H: Real test image evaluation (sample_real_01.jpg)
- Test I: Gemini synthetic evaluation (sample_synthetic_01.jpg, unmanipulated)
- Test J: Circuit specification endpoint (GET /api/v1/quantum/circuit-spec)
- Test K: End-to-end forensic pipeline, dual signing & vault verification
"""

import os
import torch
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.models.registry import model_registry
from backend.app.models.pennylane_quantum import (
    ClassicalMatchedModel,
    PennyLaneQuantumModel,
    ClassicalMatchedSeed123Detector,
    PennyLaneQuantumSeed123Detector
)

client = TestClient(app)


def test_a_checkpoint_architecture_and_strict_loading():
    """Test A: Verify both checkpoints exist and load with strict=True with 0 missing/unexpected keys."""
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    classical_ckpt = os.path.join(root_dir, "updated_classical_matched_seed_123.pth")
    quantum_ckpt = os.path.join(root_dir, "updated_pennylane_quantum_seed_123.pth")

    assert os.path.exists(classical_ckpt), f"Missing {classical_ckpt}"
    assert os.path.exists(quantum_ckpt), f"Missing {quantum_ckpt}"

    c_sd = torch.load(classical_ckpt, map_location="cpu")
    q_sd = torch.load(quantum_ckpt, map_location="cpu")

    # Load into architectures with strict=True
    c_model = ClassicalMatchedModel()
    c_state = c_sd.get("state_dict", c_sd.get("model_state_dict"))
    c_res = c_model.load_state_dict(c_state, strict=True)
    assert len(c_res.missing_keys) == 0
    assert len(c_res.unexpected_keys) == 0

    q_model = PennyLaneQuantumModel()
    q_state = q_sd.get("state_dict", q_sd.get("model_state_dict"))
    q_res = q_model.load_state_dict(q_state, strict=True)
    assert len(q_res.missing_keys) == 0
    assert len(q_res.unexpected_keys) == 0


def test_b_parameter_counts():
    """Test B: Verify exact parameter counts: Classical: 65,774, Quantum: 65,798."""
    c_model = ClassicalMatchedModel()
    q_model = PennyLaneQuantumModel()

    c_params = sum(p.numel() for p in c_model.parameters())
    q_params = sum(p.numel() for p in q_model.parameters())

    assert c_params == 65774, f"Expected 65,774 parameters for classical model, got {c_params}"
    assert q_params == 65798, f"Expected 65,798 parameters for quantum model, got {q_params}"
    # Quantum has 24 variational parameters (2 * 4 * 3 = 24)
    assert q_params - c_params == 24


def test_c_output_shapes_and_continuous_probabilities():
    """Test C: Forward pass outputs shape [B, 2] and softmax probabilities sum to 1.0."""
    c_model = ClassicalMatchedModel()
    c_model.eval()
    q_model = PennyLaneQuantumModel()
    q_model.eval()

    dummy_input = torch.randn(2, 2048)

    with torch.no_grad():
        c_logits = c_model(dummy_input)
        q_logits, angles, q_ev = q_model(dummy_input)

    assert c_logits.shape == (2, 2)
    assert q_logits.shape == (2, 2)
    assert len(angles) == 2
    assert len(q_ev) == 2

    c_probs = torch.softmax(c_logits, dim=1)
    q_probs = torch.softmax(q_logits, dim=1)

    for i in range(2):
        assert abs(c_probs[i].sum().item() - 1.0) < 1e-4
        assert abs(q_probs[i].sum().item() - 1.0) < 1e-4
        assert 0.0 <= c_probs[i][0].item() <= 1.0
        assert 0.0 <= c_probs[i][1].item() <= 1.0


def test_d_resnext50_feature_extractor_integration():
    """Test D: ResNeXt-50 feature extractor produces 2048-dim feature vectors."""
    det = ClassicalMatchedSeed123Detector()
    det.load()
    assert det.feature_extractor is not None

    device = next(det.feature_extractor.parameters()).device
    dummy_img = torch.randn(1, 3, 224, 224, device=device)
    with torch.no_grad():
        feats = det.feature_extractor(dummy_img)

    assert feats.shape == (1, 2048)
    assert not torch.isnan(feats).any()


def test_e_standard_scaler_integration():
    """Test E: Training-fitted StandardScaler loads and scales 2048-dim vectors without fitting."""
    det = PennyLaneQuantumSeed123Detector()
    det.load()
    assert det.scaler is not None
    assert hasattr(det.scaler, "mean_")
    assert det.scaler.mean_.shape == (2048,)
    assert det.scaler.scale_.shape == (2048,)


def test_f_model_registry_registration():
    """Test F: Models registered with primary IDs and genuine statuses."""
    models = model_registry.list_models()
    model_ids = [m["model_id"] for m in models]

    assert "classical-matched-seed-123" in model_ids
    assert "pennylane-quantum-seed-123" in model_ids

    # Both detectors can be retrieved
    c_det = model_registry.get_detector("classical-matched-seed-123")
    q_det = model_registry.get_detector("pennylane-quantum-seed-123")
    assert c_det is not None
    assert q_det is not None


def test_g_comparative_inference_endpoint():
    """Test G: POST /api/v1/quantum/compare-models executes shared feature extraction."""
    res = client.post(
        "/api/v1/quantum/compare-models",
        data={"dataset_filename": "sample_real_01.jpg"}
    )
    assert res.status_code == 200
    data = res.json()

    assert data["filename"] == "sample_real_01.jpg"
    assert "shared_feature_extraction_ms" in data
    assert data["shared_feature_extraction_ms"] > 0
    assert "classical_model" in data
    assert "quantum_model" in data
    assert data["classical_model"]["parameter_count"] == 65774
    assert data["quantum_model"]["parameter_count"] == 65798
    assert data["quantum_model"]["quantum_gate_weights_count"] == 24
    assert len(data["quantum_model"]["projected_angles_rad"]) == 4
    assert len(data["quantum_model"]["expectation_values"]) == 4


def test_h_real_test_image_evaluation():
    """Test H: Evaluates sample_real_01.jpg and checks valid softmax probabilities."""
    res = client.post(
        "/api/v1/quantum/compare-models",
        data={"dataset_filename": "sample_real_01.jpg"}
    )
    assert res.status_code == 200
    data = res.json()

    c = data["classical_model"]
    q = data["quantum_model"]

    assert c["prediction"] in ["Real", "AI-Generated"]
    assert q["prediction"] in ["Real", "AI-Generated"]
    assert 0.0 <= c["raw_real_softmax"] <= 1.0
    assert 0.0 <= c["raw_fake_softmax"] <= 1.0
    assert 0.0 <= q["raw_real_softmax"] <= 1.0
    assert 0.0 <= q["raw_fake_softmax"] <= 1.0
    assert abs((c["raw_real_softmax"] + c["raw_fake_softmax"]) - 1.0) < 1e-4
    assert abs((q["raw_real_softmax"] + q["raw_fake_softmax"]) - 1.0) < 1e-4


def test_i_gemini_synthetic_evaluation():
    """Test I: Evaluates sample_synthetic_01.jpg genuinely without forced manipulation."""
    res = client.post(
        "/api/v1/quantum/compare-models",
        data={"dataset_filename": "sample_synthetic_01.jpg"}
    )
    assert res.status_code == 200
    data = res.json()

    # Scores must be genuine uncalibrated probabilities directly from heads
    assert "Uncalibrated Raw Softmax" in data["calibration_status"]
    assert data["classical_model"]["raw_real_softmax"] > 0.0
    assert data["quantum_model"]["raw_real_softmax"] > 0.0


def test_j_circuit_specification_endpoint():
    """Test J: GET /api/v1/quantum/circuit-spec returns 2 layers, 24 angles, and SHA-384."""
    res = client.get("/api/v1/quantum/circuit-spec")
    assert res.status_code == 200
    data = res.json()

    assert data["qubits"] == 4
    assert data["variational_layers"] == 2
    assert data["parameter_summary"]["total_trainable_parameters"] == 65798
    assert data["parameter_summary"]["quantum_variational_parameters"] == 24
    assert len(data["trained_quantum_weights"]) == 2  # 2 layers
    for layer in data["trained_quantum_weights"]:
        assert len(layer) == 4  # 4 wires
        for wire in layer:
            assert len(wire) == 3  # alpha, beta, gamma
    assert data["checkpoint_sha384"].startswith("f35c2bfb")


def test_k_forensic_pipeline_and_vault_integration():
    """Test K: Full pipeline run with classical-matched-seed-123 and pennylane-quantum-seed-123."""
    for model_id in ["classical-matched-seed-123", "pennylane-quantum-seed-123"]:
        init_res = client.post(
            "/api/v1/analysis/investigate",
            data={
                "source_type": "dataset",
                "dataset_filename": "sample_real_01.jpg",
                "selected_model_id": model_id,
                "security_mode": "hybrid",
                "signature_algorithm": "hybrid_dual"
            }
        )
        assert init_res.status_code == 200, f"Investigation failed for {model_id}"
        inv_id = init_res.json()["investigation_id"]

        # Check investigation record
        rec_res = client.get(f"/api/v1/analysis/{inv_id}")
        assert rec_res.status_code == 200
        rec = rec_res.json()
        assert rec["status"] == "completed"
        assert rec["selected_model_id"] == model_id
        assert rec["is_verified"] is True
        assert rec["raw_real_softmax"] is not None
        assert rec["raw_fake_softmax"] is not None

        # Verify in vault
        verify_res = client.get(f"/api/v1/vault/{inv_id}/verify")
        assert verify_res.status_code == 200
        v = verify_res.json()
        assert v["overall_passed"] is True
        assert v["all_signatures_valid"] is True
        assert v["diagnostics"]["image_hash_match"] is True
        assert v["diagnostics"]["manifest_digest_valid"] is True
