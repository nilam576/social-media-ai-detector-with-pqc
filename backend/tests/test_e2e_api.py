"""
DeepQShield - Full End-to-End API Integration Test
Tests all endpoints using FastAPI TestClient to ensure 100% functionality.
"""

import os
import sys
import time
import pytest
from fastapi.testclient import TestClient

# Ensure workspace root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.app.main import app

client = TestClient(app)

def test_01_health_and_root():
    # Test health check
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    print("\n[PASS] Health check verified.")

    # Test SPA root serving
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "text/html" in root_res.headers.get("content-type", "")
    print("[PASS] SPA root index.html serving verified.")


def test_02_model_registry():
    res = client.get("/api/v1/models")
    assert res.status_code == 200
    models = res.json()
    assert len(models) >= 7
    model_ids = [m["model_id"] for m in models]
    assert any("deepqshield" in m for m in model_ids)
    assert any("resnet50" in m for m in model_ids)
    assert any("pennylane-quantum" in m for m in model_ids)
    assert any("classical-matched" in m for m in model_ids)
    assert any("ensemble" in m for m in model_ids)
    print(f"[PASS] Model registry verified with {len(models)} models: {model_ids}")


def test_03_investigate_and_vault_lifecycle():
    # Check dataset samples
    sample_res = client.get("/api/v1/analysis/dataset-samples")
    assert sample_res.status_code == 200
    samples = sample_res.json()
    assert len(samples) > 0
    test_sample = samples[0]["filename"]
    print(f"[INFO] Using test dataset sample: {test_sample}")

    # Launch investigation via dataset sample
    start_res = client.post(
        "/api/v1/analysis/investigate",
        data={
            "source_type": "dataset",
            "dataset_filename": test_sample,
            "selected_model_id": "deepqshield",
            "security_mode": "hybrid",
            "signature_suite": "hybrid",
            "confidentiality_years": "25",
            "blind_signature": "false"
        }
    )
    assert start_res.status_code == 200
    inv_id = start_res.json()["investigation_id"]
    print(f"[PASS] Investigation launched: {inv_id}")

    # Wait for completion (pipeline runs in background thread)
    max_wait = 20
    start_t = time.time()
    completed = False
    while time.time() - start_t < max_wait:
        prog_res = client.get(f"/api/v1/analysis/{inv_id}/progress")
        assert prog_res.status_code == 200
        prog = prog_res.json()
        if prog["stage"] == "COMPLETED":
            completed = True
            break
        elif prog["stage"] == "FAILED":
            pytest.fail(f"Pipeline failed: {prog.get('error')}")
        time.sleep(0.5)

    assert completed, "Investigation did not complete within timeout"
    print(f"[PASS] Investigation completed successfully in {time.time() - start_t:.2f}s")

    # Fetch investigation record
    inv_rec_res = client.get(f"/api/v1/analysis/{inv_id}")
    assert inv_rec_res.status_code == 200
    rec = inv_rec_res.json()
    assert rec["ai_prediction"] in ["Real", "AI-Generated"]
    assert rec["sha384"] is not None
    assert rec["status"] == "completed"
    print(f"[PASS] Investigation record: {rec['ai_prediction']} ({rec['ai_confidence']*100:.1f}%)")

    # Verify vault entry
    vault_items_res = client.get("/api/v1/vault")
    assert vault_items_res.status_code == 200
    vault_items = vault_items_res.json()
    assert any(item["evidence_id"] == inv_id for item in vault_items)
    print(f"[PASS] Vault entry verified in {len(vault_items)} items.")

    # Test authorized image byte decryption
    decrypted_img_res = client.get(f"/api/v1/vault/{inv_id}/image")
    assert decrypted_img_res.status_code == 200
    assert len(decrypted_img_res.content) > 1000
    print(f"[PASS] Decrypted image bytes retrieved ({len(decrypted_img_res.content)} bytes).")

    # Test evidence verification
    verify_res = client.get(f"/api/v1/vault/{inv_id}/verify")
    assert verify_res.status_code == 200
    v_data = verify_res.json()
    assert v_data["overall_passed"] is True
    assert v_data["diagnostics"]["image_hash_match"] is True
    assert v_data["diagnostics"]["manifest_digest_valid"] is True
    print("[PASS] Full cryptographic verification passed with all signatures valid.")

    # Test reports export
    json_rep = client.get(f"/api/v1/reports/{inv_id}/json")
    assert json_rep.status_code == 200
    assert json_rep.json()["evidence_id"] == inv_id

    html_rep = client.get(f"/api/v1/reports/{inv_id}/html")
    assert html_rep.status_code == 200
    assert "DEEPQSHIELD" in html_rep.text

    pdf_rep = client.get(f"/api/v1/reports/{inv_id}/pdf")
    assert pdf_rep.status_code == 200
    assert pdf_rep.content.startswith(b"%PDF")
    print(f"[PASS] PDF report successfully generated ({len(pdf_rep.content)} bytes).")


def test_04_crypto_and_policy():
    # Test Policy Engine (Mode D)
    policy_res = client.post(
        "/api/v1/crypto/recommend",
        json={
            "confidentiality_years": 30,
            "recipient_pqc_capable": True,
            "recipient_classical_only": False,
            "trust_policy": "dual_signature",
            "package_size_critical": False,
            "fips_203_204_mandated": True
        }
    )
    assert policy_res.status_code == 200
    p_data = policy_res.json()
    assert p_data["recommended_mode"] in ["hybrid", "pqc"]
    print(f"[PASS] Policy engine recommendation: {p_data['recommended_mode'].upper()} (Confidence: {p_data['confidence_score']})")

    # Test Public Keys
    keys_res = client.get("/api/v1/crypto/keys")
    assert keys_res.status_code == 200
    keys = keys_res.json()
    assert "ecdh_p384_pem" in keys
    assert "ml_kem_768_public_key_hex" in keys
    print("[PASS] Vault public keys repository retrieved.")


def test_05_signature_lab():
    sig_res = client.get("/api/v1/signature-lab/evaluate")
    assert sig_res.status_code == 200
    sigs = sig_res.json()
    assert len(sigs) == 5
    codes = [s["code"].upper() for s in sigs]
    assert any("ECDSA" in c for c in codes)
    assert any("ML_DSA" in c for c in codes)
    assert any("HYBRID" in c for c in codes)
    print(f"[PASS] Signature lab evaluated {len(sigs)} schemes: {codes}")


def test_06_blind_signatures():
    blind_res = client.post(
        "/api/v1/blind-signatures/execute",
        json={"commitment_text": "e2e_test_forensic_manifest_commitment"}
    )
    assert blind_res.status_code == 200
    b_data = blind_res.json()
    assert "RFC 9474" in b_data["standard"]
    assert b_data["verification_status"] == "PASSED"
    print(f"[PASS] RFC 9474 Blind Signature verified in {b_data['stages']['total_latency_ms']:.2f} ms")


def test_07_social_connectors():
    conn_res = client.get("/api/v1/social/connectors")
    assert conn_res.status_code == 200
    conns = conn_res.json()
    assert len(conns) == 7
    platform_ids = [c["platform_id"] for c in conns]
    assert "youtube" in platform_ids
    assert "reddit" in platform_ids
    assert "whatsapp" in platform_ids
    print(f"[PASS] Social media connectors verified: {platform_ids}")


def test_08_compare_all_detectors():
    """Verify POST /api/v1/analysis/compare-all evaluates all active detectors and detects divergence."""
    res = client.post("/api/v1/analysis/compare-all", data={"dataset_filename": "sample_synthetic_01.jpg"})
    assert res.status_code == 200
    data = res.json()
    assert data["total_models_evaluated"] >= 6
    assert isinstance(data["divergence_alert"], bool)
    assert data["real_votes"] >= 0
    assert data["ai_generated_votes"] >= 0
    print(f"[PASS] Compare-All endpoint verified with {data['total_models_evaluated']} detectors, Agreement={data.get('agreement_status')}")


def test_09_signatures_vs_blind():
    """Verify GET /api/v1/benchmarks/signatures-vs-blind provides matrix comparison."""
    res = client.get("/api/v1/benchmarks/signatures-vs-blind")
    assert res.status_code == 200
    data = res.json()
    assert "comparison_matrix" in data
    assert len(data["comparison_matrix"]) >= 5
    matrix_schemes = [row["scheme"] for row in data["comparison_matrix"]]
    assert any("ML-DSA" in s for s in matrix_schemes)
    assert any("RSABSSA" in s for s in matrix_schemes)
    print(f"[PASS] Signatures vs Blind benchmark verified with {len(data['comparison_matrix'])} schemes")


if __name__ == "__main__":
    test_01_health_and_root()
    test_02_model_registry()
    test_03_investigate_and_vault_lifecycle()
    test_04_crypto_and_policy()
    test_05_signature_lab()
    test_06_blind_signatures()
    test_07_social_connectors()
    test_08_compare_all_detectors()
    test_09_signatures_vs_blind()
    print("\n=======================================================")
    print("  ALL END-TO-END DEEPQSHIELD API TESTS PASSED (100%)!  ")
    print("=======================================================")
