"""
DeepQShield - End-to-End Forensic Evidence Pipeline Test
Tests complete 12-stage sequence:
image -> hashes -> model inference -> manifest -> AES-256-GCM image encryption
-> CEK wrap -> dual digital signing -> vault storage -> authorized decryption
-> SHA-256/384 post-decryption integrity verification!
"""

import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.app.config import DATASET_DIR
from backend.app.database import init_db
from backend.app.pipeline.pipeline import execute_forensic_pipeline
from backend.app.vault.vault_service import EvidenceVaultService

# Ensure database tables exist
init_db()


def test_full_automated_pipeline_end_to_end():
    test_img_path = DATASET_DIR / "bunny.jpg"
    assert test_img_path.exists(), "bunny.jpg missing from dataset"
    raw_bytes = test_img_path.read_bytes()

    evidence_id = str(uuid.uuid4())
    print(f"Starting test investigation with UUID: {evidence_id}")

    # Run automated pipeline in Hybrid security mode
    pipeline_result = execute_forensic_pipeline(
        investigation_id=evidence_id,
        image_bytes=raw_bytes,
        filename="test_bunny.jpg",
        selected_model_id="deepqshield-tuned-v2",
        security_mode="hybrid",
        signature_algorithm="HYBRID_ECDSA_ML_DSA",
        enable_blind_signature=True,
        source_info={"source_type": "unit_test", "source_platform": "Automated Test Suite"}
    )

    print("Pipeline result status:", pipeline_result["status"])
    assert pipeline_result["status"] == "completed"
    assert pipeline_result["is_verified"] is True
    assert pipeline_result["ai_result"]["prediction"] == "Real"
    assert pipeline_result["blind_signature"] is not None
    assert pipeline_result["blind_signature"]["verification_status"] == "PASSED"

    # Test authorized image decryption & integrity assertion
    print("Testing authorized image decryption from vault...")
    decrypted_bytes, mime_type, filename = EvidenceVaultService.decrypt_vault_image(evidence_id)
    assert len(decrypted_bytes) == len(raw_bytes)
    assert decrypted_bytes == raw_bytes
    print(f"  [PASS] Decrypted bytes exactly match original! Bytes length: {len(decrypted_bytes)}")

    # Test evidence package ZIP export
    zip_buf = EvidenceVaultService.export_evidence_package_zip(evidence_id)
    assert zip_buf.getbuffer().nbytes > 1000
    print(f"  [PASS] Evidence package ZIP exported! Archive size: {zip_buf.getbuffer().nbytes} bytes")


if __name__ == "__main__":
    test_full_automated_pipeline_end_to_end()
    print("\nALL END-TO-END FORENSIC PIPELINE TESTS PASSED SUCCESSFULLY!")
