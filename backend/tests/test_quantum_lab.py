"""
DeepQShield - Quantum Research Lab and Model Integration Tests
Verifies PennyLane hybrid quantum classifier, endpoints, simulation,
inspection, benchmarks, and full pipeline integration.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.models.registry import model_registry

client = TestClient(app)


def test_quantum_model_registration():
    """Verify PennyLane quantum model is cleanly registered in the registry."""
    models = model_registry.list_models()
    q_models = [m for m in models if "quantum" in m["model_id"] or "pennylane" in m["model_id"]]
    assert len(q_models) >= 1
    q_ids = [m["model_id"] for m in q_models]
    assert "pennylane-quantum-seed-123" in q_ids
    for q_meta in q_models:
        assert q_meta["is_available"] is True


def test_quantum_lab_status_endpoint():
    """Verify GET /api/v1/quantum/status returns valid PennyLane environment."""
    res = client.get("/api/v1/quantum/status")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["pennylane_installed"] is True
    assert data["active_qubits"] == 4
    assert "default.qubit" in data["default_backend"]
    assert data["quantum_details"]["is_installed"] is True


def test_quantum_circuit_spec_endpoint():
    """Verify GET /api/v1/quantum/circuit-spec returns structural topology and parameters."""
    res = client.get("/api/v1/quantum/circuit-spec")
    assert res.status_code == 200
    data = res.json()
    assert data["qubits"] == 4
    assert data["variational_layers"] == 2
    assert data["quantum_state_space_dim"] == 16
    assert len(data["circuit_ascii"]) > 20
    assert len(data["gate_breakdown"]) >= 5
    assert data["parameter_summary"]["total_trainable_parameters"] == 65798


def test_quantum_simulation_endpoint():
    """Verify POST /api/v1/quantum/simulate executes CPU state-vector simulation."""
    req_body = {
        "input_angles": [0.7854, -1.5708, 2.3562, -0.5236],
        "layers": 3
    }
    res = client.post("/api/v1/quantum/simulate", json=req_body)
    assert res.status_code == 200
    data = res.json()
    assert data["qubits"] == 4
    assert len(data["expectation_values"]) == 4
    for i in range(4):
        ev = data["expectation_values"][f"wire_{i}_Z"]
        assert -1.0 <= ev <= 1.0
        prob = data["approx_excited_probabilities"][f"wire_{i}"]
        assert 0.0 <= prob <= 1.0
    assert data["simulation_latency_ms"] >= 0.0


def test_quantum_image_inspection_endpoint():
    """Verify POST /api/v1/quantum/inspect-image runs real CNN feature projection."""
    res = client.post("/api/v1/quantum/inspect-image", json={"dataset_filename": "sample_real_01.jpg"})
    assert res.status_code == 200
    data = res.json()
    assert data["prediction"] in ["Real", "AI-Generated"]
    assert 0.0 <= data["confidence"] <= 1.0
    assert "quantum_breakdown" in data
    assert len(data["quantum_breakdown"]["quantum_angles_rad"]) == 4
    assert len(data["quantum_breakdown"]["expectation_values"]) == 4


def test_quantum_benchmarks_endpoint():
    """Verify GET /api/v1/quantum/benchmarks loads empirical test metrics."""
    res = client.get("/api/v1/quantum/benchmarks")
    assert res.status_code == 200
    bench = res.json()
    assert len(bench) >= 5
    q_entry = next((b for b in bench if "Quantum" in b.get("Type", "")), None)
    assert q_entry is not None
    assert "PennyLane Hybrid" in q_entry["Model"]
    assert float(q_entry["Accuracy"]) > 0.5


def test_quantum_model_full_investigation_pipeline():
    """
    Test end-to-end investigation with pennylane-quantum-4qubit selected:
    Image -> PennyLane Quantum Classifier -> Manifest -> AES-GCM Encrypt -> Sign -> Vault -> Verify.
    """
    # 1. Start investigation
    init_res = client.post(
        "/api/v1/analysis/investigate",
        data={
            "source_type": "dataset",
            "dataset_filename": "sample_real_01.jpg",
            "selected_model_id": "pennylane-quantum-seed-123",
            "security_mode": "hybrid",
            "signature_algorithm": "hybrid_dual"
        }
    )
    assert init_res.status_code == 200
    inv_id = init_res.json()["investigation_id"]

    # 2. Get investigation record
    rec_res = client.get(f"/api/v1/analysis/{inv_id}")
    assert rec_res.status_code == 200
    rec = rec_res.json()
    assert rec["status"] == "completed"
    assert rec["selected_model_id"] == "pennylane-quantum-seed-123"
    assert rec["ai_prediction"] in ["Real", "AI-Generated"]
    assert rec["is_verified"] is True

    # 3. Verify in vault
    verify_res = client.get(f"/api/v1/vault/{inv_id}/verify")
    assert verify_res.status_code == 200
    v_report = verify_res.json()
    assert v_report["overall_passed"] is True
    assert v_report["all_signatures_valid"] is True
    assert v_report["diagnostics"]["image_hash_match"] is True
    assert v_report["diagnostics"]["manifest_digest_valid"] is True
