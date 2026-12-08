"""
DeepQShield - Forensic Evidence Manifest Builder
Builds RFC 8785 Canonical Evidence Manifests containing:
- Exact image bytes hashes (SHA-256 and SHA-384)
- Physical image attributes & extracted metadata
- AI detector provenance, checkpoint hashes, latency, and calibrated prediction
- Cryptographic encapsulation records (wrapped CEK, nonces, recipient key fingerprints)
- Digital signatures and RFC 9474 blind signature certificates
- Forensic chain-of-custody timestamps and non-repudiation assertions
- Mandatory forensic disclaimer
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional

from backend.app.crypto.canonical_json import canonical_json_bytes, canonical_digest, canonicalize


def build_evidence_manifest(
    evidence_id: str,
    image_metadata: Dict[str, Any],
    ai_inference_result: Dict[str, Any],
    crypto_metadata: Dict[str, Any],
    source_info: Dict[str, Any],
    multi_model_assessment: Optional[Dict[str, Any]] = None,
    image_history_analysis: Optional[Dict[str, Any]] = None,
    ensemble_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Constructs an RFC 8785 compliant canonical evidence manifest dictionary.
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    manifest = {
        "manifest_version": "DeepQShield-v2.0-RFC8785",
        "evidence_id": evidence_id,
        "created_at_utc": now_iso,
        "chain_of_custody": {
            "origin_system": "DeepQShield-Forensic-Investigation-Platform",
            "acquisition_mode": source_info.get("source_type", "direct_upload"),
            "source_platform": source_info.get("source_platform", "local_file"),
            "source_url": source_info.get("source_url", None),
            "media_preservation": "Original bytes preserved unmodified prior to vault encryption"
        },
        "image_integrity": {
            "filename": image_metadata["filename"],
            "file_size_bytes": image_metadata["file_size_bytes"],
            "mime_type": image_metadata["mime_type"],
            "dimensions": {
                "width": image_metadata["width"],
                "height": image_metadata["height"]
            },
            "hashes": {
                "sha256": image_metadata["sha256"],
                "sha384": image_metadata["sha384"]
            },
            "embedded_exif_tags": image_metadata.get("exif", {})
        },
        "ai_forensic_assessment": {
            "model_id": ai_inference_result["model_id"],
            "model_name": ai_inference_result["model_name"],
            "architecture": ai_inference_result.get("architecture", "Deep Neural Network"),
            "prediction": ai_inference_result["prediction"],
            "confidence": ai_inference_result["confidence"],
            "probabilities": ai_inference_result["probabilities"],
            "inference_latency_ms": ai_inference_result["latency_ms"],
            "device": ai_inference_result["device"],
            "member_breakdown": ai_inference_result.get("member_breakdown", None)
        },
        "cryptographic_packaging": {
            "security_mode": crypto_metadata["security_mode"],
            "key_exchange_algorithm": crypto_metadata.get("key_exchange_algorithm", "ECDH-P384"),
            "signature_algorithms": crypto_metadata["signature_algorithms"],
            "content_encryption_cipher": "AES-256-GCM",
            "aad_binding": crypto_metadata.get("aad_binding", ""),
            "image_encryption_nonce_hex": crypto_metadata["image_nonce_hex"],
            "wrapped_cek_hex": crypto_metadata["wrapped_cek_hex"],
            "wrap_nonce_hex": crypto_metadata.get("wrap_nonce_hex", ""),
            "ephemeral_key_hex": crypto_metadata.get("ephemeral_key_hex", ""),
            "kem_ciphertext_hex": crypto_metadata.get("kem_ciphertext_hex", ""),
            "recipient_key_fingerprint": crypto_metadata.get("recipient_fingerprint", "N/A"),
            "pqc_security_level": crypto_metadata.get("pqc_security_level", "NIST Category 3")
        },
        "legal_forensic_disclaimer": (
            "NOTICE: AI-assisted synthetic image detection reflects probabilistic statistical artifact analysis "
            "and does not constitute absolute or infallible mathematical proof that an image is genuine or synthetic. "
            "This package establishes cryptographic immutability, tamper-detection, and non-repudiation of the evaluated "
            "media and its forensic record."
        )
    }

    # Optional multi-model sections (populated by auto/multi-model pipeline runs)
    if multi_model_assessment is not None:
        manifest["multi_model_assessment"] = multi_model_assessment
    if image_history_analysis is not None:
        manifest["image_history_analysis"] = image_history_analysis
    if ensemble_config is not None:
        manifest["ensemble_config"] = ensemble_config

    return manifest


def get_canonical_manifest_digest(manifest: Dict[str, Any], algorithm: str = "sha384") -> str:
    """Computes deterministic hexadecimal digest of manifest using RFC 8785 canonicalization."""
    return canonical_digest(manifest, algorithm=algorithm)
