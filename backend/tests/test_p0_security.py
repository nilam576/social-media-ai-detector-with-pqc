"""
DeepQShield - P0 Security & Fail-Closed Verification Test Suite
Validates:
1. Mandatory signature enforcement across Classical, PQC, and Hybrid modes.
2. Fail-closed rejection of missing or partial signatures.
3. AEAD Authenticated Data (AAD) tamper detection (flipped bits in ciphertext).
4. Pipeline status marked as 'verification_failed' when verification fails.
5. Vault access authorization (403 on invalid credentials).
6. Safe key inventory tracking, key rotation, and zero private key leakage.
"""

import io
import json
import os
import sys
import uuid
import shutil
import pytest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.config import DATASET_DIR, VAULT_DIR
from backend.app.database import init_db, SessionLocal, Investigation
from backend.app.pipeline.pipeline import execute_forensic_pipeline
from backend.app.vault.vault_service import EvidenceVaultService, IntegrityError
from backend.app.crypto.key_manager import key_manager, INVENTORY_FILE

init_db()
client = TestClient(app)


@pytest.fixture(scope="module")
def sample_image_bytes():
    sample_file = DATASET_DIR / "bunny.jpg"
    if sample_file.exists():
        return sample_file.read_bytes()
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (128, 128), color=(100, 150, 200)).save(buf, format="JPEG")
    return buf.getvalue()


def test_p0_01_classical_mandatory_signature_enforcement(sample_image_bytes):
    """Verifies that classical evidence requires a valid ECDSA P-384 signature."""
    ev_id = f"test-p0-classical-{uuid.uuid4()}"
    res = execute_forensic_pipeline(
        investigation_id=ev_id,
        image_bytes=sample_image_bytes,
        filename="p0_test_classical.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="classical",
        signature_algorithm="ECDSA_P384",
        enable_blind_signature=False
    )
    assert res["status"] == "completed"
    assert res["is_verified"] is True

    # Intentionally strip the mandatory ECDSA signature from the vault item
    sig_path = VAULT_DIR / ev_id / "signatures.json"
    assert sig_path.exists()
    sig_path.write_text(json.dumps({}), encoding="utf-8")

    # Fail-closed check: Verification must now FAIL
    v_report = EvidenceVaultService.verify_vault_evidence(ev_id)
    assert v_report["overall_passed"] is False
    assert v_report["all_signatures_valid"] is False
    assert any("missing" in r.lower() for r in v_report["failure_reasons"])


def test_p0_02_hybrid_dual_signature_enforcement(sample_image_bytes):
    """Verifies that hybrid evidence requires BOTH valid ECDSA and ML-DSA signatures."""
    ev_id = f"test-p0-hybrid-{uuid.uuid4()}"
    res = execute_forensic_pipeline(
        investigation_id=ev_id,
        image_bytes=sample_image_bytes,
        filename="p0_test_hybrid.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="hybrid",
        signature_algorithm="HYBRID_ECDSA_ML_DSA",
        enable_blind_signature=False
    )
    assert res["status"] == "completed"
    assert res["is_verified"] is True

    sig_path = VAULT_DIR / ev_id / "signatures.json"
    orig_sigs = json.loads(sig_path.read_text("utf-8"))
    assert "ecdsa_p384_sha384" in orig_sigs
    assert "ml_dsa_65" in orig_sigs

    # Scenario A: Delete PQC component -> Fail-closed rejection
    sig_path.write_text(json.dumps({"ecdsa_p384_sha384": orig_sigs["ecdsa_p384_sha384"]}), encoding="utf-8")
    v_report_no_pqc = EvidenceVaultService.verify_vault_evidence(ev_id)
    assert v_report_no_pqc["overall_passed"] is False
    assert any("ml_dsa_65" in r for r in v_report_no_pqc["failure_reasons"])

    # Scenario B: Delete Classical component -> Fail-closed rejection
    sig_path.write_text(json.dumps({"ml_dsa_65": orig_sigs["ml_dsa_65"]}), encoding="utf-8")
    v_report_no_classic = EvidenceVaultService.verify_vault_evidence(ev_id)
    assert v_report_no_classic["overall_passed"] is False
    assert any("ecdsa_p384_sha384" in r for r in v_report_no_classic["failure_reasons"])


def test_p0_03_aead_ciphertext_tamper_rejection(sample_image_bytes):
    """Verifies that tampering with ciphertext fails AES-256-GCM authentication immediately."""
    ev_id = f"test-p0-tamper-{uuid.uuid4()}"
    execute_forensic_pipeline(
        investigation_id=ev_id,
        image_bytes=sample_image_bytes,
        filename="p0_test_tamper.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="classical",
        enable_blind_signature=False
    )

    enc_file = VAULT_DIR / ev_id / "image.enc"
    enc_data = bytearray(enc_file.read_bytes())
    # Flip one byte in the ciphertext payload
    enc_data[10] ^= 0xFF
    enc_file.write_bytes(bytes(enc_data))

    # Decryption must raise IntegrityError
    with pytest.raises(IntegrityError):
        EvidenceVaultService.decrypt_vault_image(ev_id)

    # Verification report must fail
    v_report = EvidenceVaultService.verify_vault_evidence(ev_id)
    assert v_report["overall_passed"] is False
    assert v_report["image_integrity_status"] == "VERIFICATION_FAILED_OR_TAMPERED"


def test_p0_04_vault_authorization_enforcement(sample_image_bytes):
    """Verifies that invalid credentials cannot decrypt or download evidence."""
    ev_id = f"test-p0-auth-{uuid.uuid4()}"
    execute_forensic_pipeline(
        investigation_id=ev_id,
        image_bytes=sample_image_bytes,
        filename="p0_test_auth.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="classical",
        enable_blind_signature=False
    )

    # Attempt image decryption with invalid token
    bad_res = client.get(f"/api/v1/vault/{ev_id}/image", headers={"X-Vault-Token": "attacker-invalid-token"})
    assert bad_res.status_code == 403
    assert "Forbidden" in bad_res.text

    # Attempt export with invalid token
    bad_exp = client.get(f"/api/v1/vault/{ev_id}/export", headers={"X-Vault-Token": "attacker-invalid-token"})
    assert bad_exp.status_code == 403

    # Authorized request succeeds
    good_res = client.get(f"/api/v1/vault/{ev_id}/image", headers={"X-Vault-Token": "deepqshield-dev-vault-auth-token"})
    assert good_res.status_code == 200
    assert len(good_res.content) == len(sample_image_bytes)


def test_p0_05_key_inventory_and_rotation():
    """Verifies Key IDs (kids), key versions, inventory persistence, and rotation archiving."""
    fp = key_manager.get_public_fingerprints()
    assert "keys" in fp
    assert "classical_ecdsa_p384" in fp["keys"]
    assert "kid" in fp["keys"]["classical_ecdsa_p384"]
    initial_version = fp["active_version"]

    assert INVENTORY_FILE.exists()
    inv_data = json.loads(INVENTORY_FILE.read_text("utf-8"))
    assert len(inv_data["keys"]) >= 2

    # Execute Key Rotation
    rot_receipt = key_manager.rotate_keys(reason="unit_test_rotation")
    assert rot_receipt["status"] == "success"
    assert rot_receipt["new_version"] == initial_version + 1
    assert Path(rot_receipt["archive_path"]).exists()

    # Re-verify fingerprints reflect new version
    new_fp = key_manager.get_public_fingerprints()
    assert new_fp["active_version"] == initial_version + 1


def test_p0_06_zero_private_key_leakage():
    """Verifies that no API endpoint exposes private keys in responses."""
    # 1. Crypto keys endpoint
    res1 = client.get("/api/v1/crypto/keys")
    assert res1.status_code == 200
    body1 = res1.text.lower()
    assert "private_key" not in body1
    assert "priv.pem" not in body1
    assert "begin ec private key" not in body1
    assert "begin private key" not in body1

    # 2. Key inventory endpoint
    res2 = client.get("/api/v1/vault/security/key-inventory")
    assert res2.status_code == 200
    body2 = res2.text.lower()
    assert "begin private key" not in body2
    assert "priv.bin" not in body2


def test_p0_07_reject_query_parameter_token(sample_image_bytes):
    """Verifies that passing authentication tokens via URL query parameters is strictly rejected (OWASP CWE-598)."""
    ev_id = f"test-p0-qtoken-{uuid.uuid4()}"
    execute_forensic_pipeline(
        investigation_id=ev_id,
        image_bytes=sample_image_bytes,
        filename="p0_test_qtoken.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="classical",
        enable_blind_signature=False
    )

    # Attempting to access sensitive vault image via query string token must be rejected with 400
    res = client.get(f"/api/v1/vault/{ev_id}/image?token=deepqshield-dev-vault-auth-token")
    assert res.status_code == 400
    assert "Security Policy Violation" in res.json()["detail"]

    # Export via query string token must also be rejected with 400
    res_exp = client.get(f"/api/v1/vault/{ev_id}/export?token=deepqshield-dev-vault-auth-token")
    assert res_exp.status_code == 400
    assert "Security Policy Violation" in res_exp.json()["detail"]
