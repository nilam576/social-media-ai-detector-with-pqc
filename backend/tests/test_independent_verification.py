"""
DeepQShield - Independent Verification, Standalone Package Verifier & Tamper Rejection Test Suite
Validates:
1. Valid evidence verification across all 8 independent checks with exact schema
2. Standalone ZIP package verification without SQLite database dependency
3. Security defenses against path traversal and forbidden files in ZIPs
4. Safe in-memory 7-scenario tamper rejection demonstration (fail-closed assertions)
5. Rejection of corrupted ciphertext (AEAD authentication)
6. Rejection of tampered manifest (digital signature protection)
7. Rejection of untrusted signer keys (keystore trust chain)
8. Live 17-probe System Acceptance endpoint (/api/v1/system/acceptance-tests)
9. Cryptographic persistence and non-repudiation across key reloads
"""

import io
import json
import zipfile
import hashlib
import copy
import pytest
from PIL import Image

from backend.app.vault.vault_service import EvidenceVaultService
from backend.app.pipeline.pipeline import execute_forensic_pipeline
from backend.app.crypto.key_manager import key_manager
from backend.app.crypto.classical import generate_ecdsa_p384_keypair, ecdsa_sign
from backend.app.crypto.canonical_json import canonical_json_bytes
from backend.app.database import SessionLocal, VaultItem


@pytest.fixture(scope="module")
def active_vault_evidence_id():
    """Retrieves an existing valid vault evidence ID or creates a fresh one."""
    import uuid
    db = SessionLocal()
    try:
        items = db.query(VaultItem).order_by(VaultItem.created_at.desc()).limit(10).all()
        for it in items:
            try:
                rep = EvidenceVaultService.verify_vault_evidence(it.evidence_id)
                if rep.get("overall_passed"):
                    return it.evidence_id
            except Exception:
                continue

        # If none found, create a fresh one via pipeline
        ev_id = f"TEST-VERIF-{uuid.uuid4().hex[:8]}"
        img = Image.new("RGB", (224, 224), color=(80, 120, 160))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        raw_bytes = buf.getvalue()
        res = execute_forensic_pipeline(
            investigation_id=ev_id,
            image_bytes=raw_bytes,
            filename="test_verif_image.jpg",
            selected_model_id="deepqshield",
            security_mode="hybrid"
        )
        return res["evidence_id"]
    finally:
        db.close()


def test_independent_verification_all_8_checks(active_vault_evidence_id):
    """Verifies that all 8 independent checks return valid status, algorithm, and reasons."""
    report = EvidenceVaultService.verify_vault_evidence(active_vault_evidence_id)

    assert report["overall_passed"] is True
    assert "checks" in report
    checks = report["checks"]

    expected_checks = [
        "canonical_manifest_consistency",
        "ecdsa_signature",
        "ml_dsa_signature",
        "signer_trust",
        "aes_gcm_decryption",
        "sha256_image_integrity",
        "sha384_image_integrity",
        "overall_verification"
    ]

    for c in expected_checks:
        assert c in checks, f"Missing required check: {c}"
        chk = checks[c]
        assert chk["status"] in ("PASS", "FAIL", "NOT_APPLICABLE", "NOT_TESTED")
        assert len(chk["algorithm"]) > 0
        assert len(chk["verifiable_diagnostic_reason"]) > 0
        assert len(chk["timestamp_utc"]) > 0

    # Specific assertions
    assert checks["canonical_manifest_consistency"]["status"] == "PASS"
    assert checks["ecdsa_signature"]["status"] == "PASS"
    assert checks["ml_dsa_signature"]["status"] == "PASS"
    assert checks["signer_trust"]["status"] == "PASS"
    assert checks["aes_gcm_decryption"]["status"] == "PASS"
    assert checks["sha256_image_integrity"]["status"] == "PASS"
    assert checks["sha384_image_integrity"]["status"] == "PASS"
    assert checks["overall_verification"]["status"] == "PASS"


def test_zip_package_export_and_offline_verification(active_vault_evidence_id):
    """Verifies exported ZIP package can be verified offline without SQLite database."""
    zip_buf = EvidenceVaultService.export_evidence_package_zip(active_vault_evidence_id)
    zip_bytes = zip_buf.getvalue()
    assert len(zip_bytes) > 0

    # Inspect zip structure
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as z:
        names = z.namelist()
        assert any(n.endswith("manifest.json") for n in names)
        assert any(n.endswith("image.enc") for n in names)
        assert any(n.endswith("signatures.json") for n in names)
        assert any(n.endswith("public_verification_keys.json") for n in names)

    # Independent standalone verification
    report = EvidenceVaultService.verify_exported_package(zip_bytes)
    assert report["overall_passed"] is True
    assert report["package_metadata"]["verified_offline_without_db"] is True
    assert report["checks"]["overall_verification"]["status"] == "PASS"


def test_zip_package_security_defenses():
    """Asserts that malicious ZIPs (path traversal, executables) are rejected."""
    # 1. Path traversal attack
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("../etc/passwd", "root:x:0:0")
    with pytest.raises(ValueError, match="path traversal"):
        EvidenceVaultService.verify_exported_package(buf.getvalue())

    # 2. Executable inside package
    buf2 = io.BytesIO()
    with zipfile.ZipFile(buf2, "w") as z:
        z.writestr("evidence_001/manifest.json", "{}")
        z.writestr("evidence_001/signatures.json", "{}")
        z.writestr("evidence_001/malware.exe", b"MZ\x90\x00")
    with pytest.raises(ValueError, match="Forbidden executable"):
        EvidenceVaultService.verify_exported_package(buf2.getvalue())


def test_tamper_suite_in_memory_rejection(active_vault_evidence_id):
    """Executes the 7-scenario tamper rejection demonstration and verifies fail-closed security."""
    report = EvidenceVaultService.run_tamper_demonstration(active_vault_evidence_id)

    assert report["total_scenarios_tested"] == 7
    assert report["all_defenses_passed"] is True
    assert report["security_status"] == "TAMPER_REJECTION_VALIDATED"

    scenarios = {s["scenario_id"]: s for s in report["scenarios"]}

    # Original untampered baseline MUST pass
    assert scenarios["original"]["actual_outcome"] == "PASS"
    assert scenarios["original"]["defense_passed"] is True

    # All 6 tamper scenarios MUST be rejected fail-closed
    tamper_ids = [
        "ciphertext_modified",
        "manifest_modified",
        "ecdsa_removed",
        "mldsa_removed",
        "untrusted_signer_key",
        "image_bytes_modified"
    ]
    for tid in tamper_ids:
        assert tid in scenarios, f"Missing scenario: {tid}"
        sc = scenarios[tid]
        assert sc["actual_outcome"] == "FAIL", f"Tamper scenario '{tid}' was NOT rejected!"
        assert sc["defense_passed"] is True, f"Defense failed for '{tid}'"
        assert len(sc["failure_reasons"]) > 0


def test_negative_ciphertext_bit_flip_fails_closed(active_vault_evidence_id):
    """Asserts that corrupting even 1 bit in encrypted image causes AEAD authentication failure."""
    from backend.app.config import VAULT_DIR
    item_dir = VAULT_DIR / active_vault_evidence_id
    manifest = json.loads((item_dir / "manifest.json").read_text("utf-8"))
    signatures = json.loads((item_dir / "signatures.json").read_text("utf-8"))
    enc_image = bytearray((item_dir / "image.enc").read_bytes())

    # Corrupt bit
    enc_image[32] ^= 0x01

    report = EvidenceVaultService.verify_evidence_components(
        evidence_id=active_vault_evidence_id,
        manifest=manifest,
        signatures=signatures,
        encrypted_image_bytes=bytes(enc_image),
        allow_private_key_decryption=True
    )

    assert report["overall_passed"] is False
    assert report["checks"]["aes_gcm_decryption"]["status"] == "FAIL"
    assert report["checks"]["sha256_image_integrity"]["status"] == "FAIL"
    assert report["checks"]["sha384_image_integrity"]["status"] == "FAIL"
    assert report["checks"]["overall_verification"]["status"] == "FAIL"


def test_negative_manifest_modification_fails_closed(active_vault_evidence_id):
    """Asserts that modifying any manifest field breaks deterministic digital signatures."""
    from backend.app.config import VAULT_DIR
    item_dir = VAULT_DIR / active_vault_evidence_id
    manifest = json.loads((item_dir / "manifest.json").read_text("utf-8"))
    signatures = json.loads((item_dir / "signatures.json").read_text("utf-8"))
    enc_image = (item_dir / "image.enc").read_bytes()

    # Tamper AI confidence score
    tampered_manifest = copy.deepcopy(manifest)
    tampered_manifest["ai_forensic_assessment"]["confidence"] = 0.9999

    report = EvidenceVaultService.verify_evidence_components(
        evidence_id=active_vault_evidence_id,
        manifest=tampered_manifest,
        signatures=signatures,
        encrypted_image_bytes=enc_image,
        allow_private_key_decryption=True
    )

    assert report["overall_passed"] is False
    assert report["checks"]["ecdsa_signature"]["status"] == "FAIL"
    assert report["checks"]["ml_dsa_signature"]["status"] == "FAIL"
    assert report["checks"]["overall_verification"]["status"] == "FAIL"


def test_negative_untrusted_signer_key_fails_closed(active_vault_evidence_id):
    """Asserts that signatures produced by keys outside the trusted keystore are rejected."""
    from backend.app.config import VAULT_DIR
    item_dir = VAULT_DIR / active_vault_evidence_id
    manifest = json.loads((item_dir / "manifest.json").read_text("utf-8"))
    enc_image = (item_dir / "image.enc").read_bytes()

    # Generate rogue untrusted signer
    rogue_priv, _ = generate_ecdsa_p384_keypair()
    canonical_bytes = canonical_json_bytes(manifest)
    rogue_sig = ecdsa_sign(rogue_priv, canonical_bytes).hex()

    tampered_signatures = {
        "ecdsa_p384_sha384": rogue_sig
    }

    report = EvidenceVaultService.verify_evidence_components(
        evidence_id=active_vault_evidence_id,
        manifest=manifest,
        signatures=tampered_signatures,
        encrypted_image_bytes=enc_image,
        allow_private_key_decryption=True
    )

    assert report["overall_passed"] is False
    assert report["checks"]["ecdsa_signature"]["status"] == "FAIL"
    assert report["checks"]["signer_trust"]["status"] == "FAIL"
    assert report["checks"]["overall_verification"]["status"] == "FAIL"


def test_live_system_acceptance_endpoint():
    """Asserts that GET /api/v1/system/acceptance-tests returns 100% operational across all 17 probes."""
    from fastapi.testclient import TestClient
    from backend.app.main import app
    client = TestClient(app)
    res = client.get("/api/v1/system/acceptance-tests")
    assert res.status_code == 200
    data = res.json()

    assert data["overall_status"] == "ALL_SYSTEMS_OPERATIONAL"
    assert data["total_probes_run"] == 17
    assert data["passed"] == 17
    assert data["failed"] == 0

    probe_ids = {r["id"] for r in data["results"]}
    expected_ids = {
        "fastapi_core",
        "sqlite_database",
        "detector_resnext",
        "detector_resnet50",
        "detector_efficientnet",
        "detector_vit",
        "detector_classical_matched",
        "detector_pennylane",
        "shared_backbone_scaler",
        "classical_crypto",
        "pqc_crypto",
        "hybrid_crypto",
        "aes_gcm_vault",
        "zip_exporter",
        "independent_inspector",
        "blind_signatures_lab",
        "social_connectors"
    }
    assert expected_ids.issubset(probe_ids)


def test_persistence_across_key_manager_reloads(active_vault_evidence_id):
    """Asserts that evidence remains verifiable even when key_manager reloads from disk."""
    from backend.app.crypto.key_manager import VaultKeyManager
    fresh_km = VaultKeyManager()
    assert fresh_km.ecdsa_pub is not None

    report = EvidenceVaultService.verify_vault_evidence(active_vault_evidence_id)
    assert report["overall_passed"] is True
    assert report["checks"]["overall_verification"]["status"] == "PASS"
