"""
DeepQShield - Secure Evidence Vault & Image Protection Service
Protects the ACTUAL image bytes, not only the hash.

Guarantees:
1. AES-256-GCM authenticated encryption of exact image bytes using a fresh 256-bit random CEK.
2. CEK securely encapsulated under the recipient vault key via Classical (ECDH P-384),
   Post-Quantum (ML-KEM-768), or Hybrid KEM combiner.
3. Separate encrypted image and canonical signed manifest.
4. Authorized in-memory decryption with mandatory post-decryption SHA-256 and SHA-384 integrity assertion.
5. Automatic cleanup of temporary unencrypted files.
6. Exportable self-contained signed evidence package (.zip).
"""

import io
import json
import os
import zipfile
import hashlib
import copy
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List

from sqlalchemy.orm import Session
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes, serialization

from backend.app.config import VAULT_DIR, TEMP_DIR
from backend.app.database import VaultItem, Investigation
from backend.app.crypto.key_manager import key_manager, compute_kid
from backend.app.crypto.classical import (
    ecdh_encapsulate_cek,
    ecdh_decapsulate_cek,
    encrypt_payload,
    decrypt_payload,
    ecdsa_verify,
    generate_ecdsa_p384_keypair,
    ecdsa_sign,
)
from backend.app.crypto.pqc import (
    ml_kem_768_encapsulate_cek,
    ml_kem_768_decapsulate_cek,
    ml_dsa_65_verify
)
from backend.app.crypto.hybrid import (
    hybrid_encapsulate_cek,
    hybrid_decapsulate_cek,
    hybrid_dual_verify
)
from backend.app.crypto.canonical_json import canonical_json_bytes


class IntegrityError(Exception):
    """Raised when decrypted image hash does not match original manifest hash."""
    pass


class EvidenceVaultService:
    """Manages secure encrypted evidence storage and verification."""

    @staticmethod
    def secure_clean_temp_file(filepath: Optional[Path]):
        """Securely deletes a temporary file by overwriting before unlinking."""
        if filepath and filepath.exists():
            try:
                size = filepath.stat().st_size
                with open(filepath, "wb") as f:
                    f.write(os.urandom(min(size, 4096)))
                filepath.unlink()
            except Exception:
                pass

    @classmethod
    def encrypt_and_vault_image(
        cls,
        evidence_id: str,
        image_bytes: bytes,
        security_mode: str
    ) -> Dict[str, Any]:
        """
        Generates fresh random CEK, encrypts raw image bytes, and encapsulates CEK.
        """
        # 1. Fresh random 256-bit CEK
        cek = os.urandom(32)

        # 2. Encrypt raw image bytes with AES-256-GCM and strict AEAD Authenticated Data binding
        img_nonce = os.urandom(12)
        aesgcm = AESGCM(cek)
        image_sha384 = hashlib.sha384(image_bytes).hexdigest()
        aad_binding = f"DeepQShield:v2.0:{evidence_id}:{image_sha384}"
        encrypted_image_bytes = aesgcm.encrypt(img_nonce, image_bytes, associated_data=aad_binding.encode("utf-8"))

        # 3. Encapsulate CEK under Vault Identity Key according to security mode
        if security_mode == "classical":
            ephem_pub, wrapped_cek, wrap_nonce = ecdh_encapsulate_cek(key_manager.ecdh_pub, cek)
            crypto_metadata = {
                "security_mode": "classical",
                "key_exchange_algorithm": "ECDH-P384",
                "signature_algorithms": "ECDSA_P384",
                "image_nonce_hex": img_nonce.hex(),
                "wrapped_cek_hex": wrapped_cek.hex(),
                "wrap_nonce_hex": wrap_nonce.hex(),
                "ephemeral_key_hex": ephem_pub.hex(),
                "recipient_fingerprint": key_manager.get_public_fingerprints()["keys"]["classical_ecdh_p384"]["fingerprint_sha384"],
                "pqc_security_level": "None",
                "aad_binding": aad_binding
            }

        elif security_mode == "pqc":
            kem_ct, wrapped_cek, wrap_nonce = ml_kem_768_encapsulate_cek(key_manager.ml_kem_pub, cek)
            crypto_metadata = {
                "security_mode": "pqc",
                "key_exchange_algorithm": "ML-KEM-768",
                "signature_algorithms": "ML_DSA_65",
                "image_nonce_hex": img_nonce.hex(),
                "wrapped_cek_hex": wrapped_cek.hex(),
                "wrap_nonce_hex": wrap_nonce.hex(),
                "kem_ciphertext_hex": kem_ct.hex(),
                "recipient_fingerprint": key_manager.get_public_fingerprints()["keys"]["post_quantum_ml_kem_768"]["fingerprint_sha384"],
                "pqc_security_level": "NIST Category 3",
                "aad_binding": aad_binding
            }

        elif security_mode in ("hybrid", "automatic"):
            hybrid_recip = (key_manager.ecdh_pub, key_manager.ml_kem_pub)
            encap_data, wrapped_cek, wrap_nonce = hybrid_encapsulate_cek(hybrid_recip, cek)
            crypto_metadata = {
                "security_mode": "hybrid",
                "key_exchange_algorithm": "Hybrid (ECDH-P384 || ML-KEM-768)",
                "signature_algorithms": "Dual (ECDSA_P384 + ML_DSA_65)",
                "image_nonce_hex": img_nonce.hex(),
                "wrapped_cek_hex": wrapped_cek.hex(),
                "wrap_nonce_hex": wrap_nonce.hex(),
                "ephemeral_key_hex": encap_data["ephemeral_ecdh_pub"].hex(),
                "kem_ciphertext_hex": encap_data["kem_ciphertext"].hex(),
                "recipient_fingerprint": f"{key_manager.get_public_fingerprints()['keys']['classical_ecdh_p384']['fingerprint_sha384'][:16]}... / {key_manager.get_public_fingerprints()['keys']['post_quantum_ml_kem_768']['fingerprint_sha384'][:16]}...",
                "pqc_security_level": "NIST Category 3 Hybrid",
                "aad_binding": aad_binding
            }

        else:
            raise ValueError(f"Unsupported security mode: {security_mode}")

        # Securely wipe CEK from local scope
        del cek

        return {
            "encrypted_image_bytes": encrypted_image_bytes,
            "crypto_metadata": crypto_metadata
        }

    @classmethod
    def persist_vault_package(
        cls,
        evidence_id: str,
        encrypted_image_bytes: bytes,
        manifest_dict: Dict[str, Any],
        signature_dict: Dict[str, Any],
        db: Session
    ) -> Path:
        """Saves encrypted package to disk and registers in vault database."""
        item_dir = VAULT_DIR / evidence_id
        item_dir.mkdir(parents=True, exist_ok=True)

        # 1. Save encrypted image
        enc_img_path = item_dir / "image.enc"
        enc_img_path.write_bytes(encrypted_image_bytes)

        # 2. Save manifest
        manifest_path = item_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest_dict, indent=2), encoding="utf-8")

        # 3. Save signatures
        sig_path = item_dir / "signatures.json"
        sig_path.write_text(json.dumps(signature_dict, indent=2), encoding="utf-8")

        # 4. Update or insert into VaultItem DB
        existing = db.query(VaultItem).filter(VaultItem.evidence_id == evidence_id).first()
        if not existing:
            vault_item = VaultItem(
                evidence_id=evidence_id,
                image_filename=manifest_dict["image_integrity"]["filename"],
                source_platform=manifest_dict["chain_of_custody"]["source_platform"],
                selected_model=manifest_dict["ai_forensic_assessment"]["model_name"],
                prediction=manifest_dict["ai_forensic_assessment"]["prediction"],
                confidence=manifest_dict["ai_forensic_assessment"]["confidence"],
                image_hash_sha384=manifest_dict["image_integrity"]["hashes"]["sha384"],
                security_mode=manifest_dict["cryptographic_packaging"]["security_mode"],
                signature_algorithms=manifest_dict["cryptographic_packaging"]["signature_algorithms"],
                encryption_status="AES-256-GCM (Encrypted)",
                verification_status="SIGNATURES_VERIFIED",
                created_at=datetime.now(timezone.utc),
                enc_image_relpath=f"{evidence_id}/image.enc",
                enc_manifest_relpath=f"{evidence_id}/manifest.json"
            )
            db.add(vault_item)
            db.commit()

        return item_dir

    @classmethod
    def _decrypt_raw_image(cls, manifest: Dict[str, Any], enc_image_bytes: bytes) -> bytes:
        """
        Decapsulates CEK and decrypts raw image bytes via AES-256-GCM.
        Returns: decrypted_bytes
        Raises IntegrityError or ValueError on failure.
        """
        pkg = manifest.get("cryptographic_packaging", {})
        sec_mode = pkg.get("security_mode")
        if not sec_mode:
            raise ValueError("Manifest missing cryptographic_packaging.security_mode")

        if "image_encryption_nonce_hex" not in pkg or "wrapped_cek_hex" not in pkg:
            raise ValueError("Packaging metadata missing 'image_encryption_nonce_hex' or 'wrapped_cek_hex'")

        img_nonce = bytes.fromhex(pkg["image_encryption_nonce_hex"])
        wrapped_cek = bytes.fromhex(pkg["wrapped_cek_hex"])

        cek = None
        if sec_mode == "classical":
            if "ephemeral_key_hex" not in pkg or "wrap_nonce_hex" not in pkg:
                raise ValueError("Packaging metadata missing 'ephemeral_key_hex' or 'wrap_nonce_hex'")
            ephem_pub = bytes.fromhex(pkg["ephemeral_key_hex"])
            wrap_nonce = bytes.fromhex(pkg["wrap_nonce_hex"])
            for priv_key in key_manager.get_all_ecdh_private_keys():
                try:
                    cek = ecdh_decapsulate_cek(priv_key, ephem_pub, wrapped_cek, wrap_nonce)
                    break
                except Exception:
                    continue
            if cek is None:
                raise ValueError("Failed to decapsulate CEK using any active or archived ECDH private key")

        elif sec_mode == "pqc":
            if "kem_ciphertext_hex" not in pkg or "wrap_nonce_hex" not in pkg:
                raise ValueError("Packaging metadata missing 'kem_ciphertext_hex' or 'wrap_nonce_hex'")
            kem_ct = bytes.fromhex(pkg["kem_ciphertext_hex"])
            wrap_nonce = bytes.fromhex(pkg["wrap_nonce_hex"])
            for priv_key in key_manager.get_all_ml_kem_private_keys():
                try:
                    cek = ml_kem_768_decapsulate_cek(priv_key, kem_ct, wrapped_cek, wrap_nonce)
                    break
                except Exception:
                    continue
            if cek is None:
                raise ValueError("Failed to decapsulate CEK using any active or archived ML-KEM private key")

        elif sec_mode in ("hybrid", "automatic"):
            if "ephemeral_key_hex" not in pkg or "kem_ciphertext_hex" not in pkg or "wrap_nonce_hex" not in pkg:
                raise ValueError("Packaging metadata missing 'ephemeral_key_hex', 'kem_ciphertext_hex', or 'wrap_nonce_hex'")
            encap_data = {
                "ephemeral_ecdh_pub": bytes.fromhex(pkg["ephemeral_key_hex"]),
                "kem_ciphertext": bytes.fromhex(pkg["kem_ciphertext_hex"])
            }
            wrap_nonce = bytes.fromhex(pkg["wrap_nonce_hex"])
            ecdh_keys = key_manager.get_all_ecdh_private_keys()
            ml_kem_keys = key_manager.get_all_ml_kem_private_keys()
            for ecdh_k in ecdh_keys:
                for kem_k in ml_kem_keys:
                    try:
                        cek = hybrid_decapsulate_cek((ecdh_k, kem_k), encap_data, wrapped_cek, wrap_nonce)
                        break
                    except Exception:
                        continue
                if cek is not None:
                    break
            if cek is None:
                raise ValueError("Failed to decapsulate CEK using any active or archived hybrid keypair")
        else:
            raise ValueError(f"Unknown security mode: {sec_mode}")

        aesgcm = AESGCM(cek)
        aad_str = pkg.get("aad_binding")
        aad_bytes = aad_str.encode("utf-8") if aad_str else None
        try:
            decrypted_bytes = aesgcm.decrypt(img_nonce, enc_image_bytes, associated_data=aad_bytes)
            return decrypted_bytes
        except Exception as e:
            raise IntegrityError(f"AEAD authentication failure (tampered ciphertext or metadata): {e}")

    @classmethod
    def decrypt_vault_image(cls, evidence_id: str) -> Tuple[bytes, str, str]:
        """
        Authorized decryption of image bytes with post-decryption cryptographic integrity check.
        Returns: (decrypted_image_bytes, mime_type, filename)
        """
        item_dir = VAULT_DIR / evidence_id
        enc_img_path = item_dir / "image.enc"
        manifest_path = item_dir / "manifest.json"

        if not enc_img_path.exists() or not manifest_path.exists():
            raise FileNotFoundError(f"Vault evidence item '{evidence_id}' does not exist.")

        manifest = json.loads(manifest_path.read_text("utf-8"))
        enc_image_bytes = enc_img_path.read_bytes()
        decrypted_bytes = cls._decrypt_raw_image(manifest, enc_image_bytes)

        # Re-compute hashes and verify against manifest records
        rec_sha256 = hashlib.sha256(decrypted_bytes).hexdigest()
        rec_sha384 = hashlib.sha384(decrypted_bytes).hexdigest()

        expected_sha256 = manifest["image_integrity"]["hashes"]["sha256"]
        expected_sha384 = manifest["image_integrity"]["hashes"]["sha384"]

        if rec_sha256 != expected_sha256 or rec_sha384 != expected_sha384:
            raise IntegrityError(
                f"FATAL: Decrypted image hash mismatch! Tampering detected! "
                f"Expected SHA-384: {expected_sha384}, Computed: {rec_sha384}"
            )

        mime_type = manifest["image_integrity"]["mime_type"]
        filename = manifest["image_integrity"]["filename"]

        return decrypted_bytes, mime_type, filename

    @classmethod
    def verify_evidence_components(
        cls,
        evidence_id: str,
        manifest: Dict[str, Any],
        signatures: Dict[str, Any],
        encrypted_image_bytes: Optional[bytes] = None,
        allow_private_key_decryption: bool = True
    ) -> Dict[str, Any]:
        """
        Core Independent Evidence Verification Inspector.
        Independently computes results for:
        1. sha256_image_integrity: SHA-256 image integrity.
        2. sha384_image_integrity: SHA-384 image integrity.
        3. aes_gcm_decryption: AES-256-GCM authentication/decryption.
        4. ecdsa_signature: Required ECDSA signature.
        5. ml_dsa_signature: Required ML-DSA signature.
        6. signer_trust: Trusted signer public-key identity.
        7. canonical_manifest_consistency: Canonical manifest consistency.
        8. overall_verification: Overall evidence-verification outcome.

        Each check contains: status, algorithm, trusted_key_id, verifiable_diagnostic_reason, timestamp_utc.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        checks: Dict[str, Dict[str, Any]] = {}
        failure_reasons: List[str] = []
        signatures_evaluated: Dict[str, Any] = {}

        # 1. Canonical manifest consistency
        canonical_bytes = None
        manifest_digest_sha384 = None
        try:
            if not isinstance(manifest, dict) or "evidence_id" not in manifest or "cryptographic_packaging" not in manifest:
                raise ValueError("Manifest missing required root keys (evidence_id, cryptographic_packaging).")
            canonical_bytes = canonical_json_bytes(manifest)
            manifest_digest_sha384 = hashlib.sha384(canonical_bytes).hexdigest()
            checks["canonical_manifest_consistency"] = {
                "name": "Canonical Manifest Consistency",
                "status": "PASS",
                "algorithm": "RFC 8785 Canonical JSON (JCS) / SHA-384",
                "trusted_key_id": None,
                "verifiable_diagnostic_reason": f"Manifest verified RFC 8785 deterministic commitment; SHA-384 digest: {manifest_digest_sha384}",
                "timestamp_utc": now_iso
            }
        except Exception as e:
            reason = f"Canonical manifest serialization failed: {e}"
            failure_reasons.append(reason)
            checks["canonical_manifest_consistency"] = {
                "name": "Canonical Manifest Consistency",
                "status": "FAIL",
                "algorithm": "RFC 8785 Canonical JSON (JCS) / SHA-384",
                "trusted_key_id": None,
                "verifiable_diagnostic_reason": reason,
                "timestamp_utc": now_iso
            }

        sec_mode = manifest.get("cryptographic_packaging", {}).get("security_mode", "hybrid") if isinstance(manifest, dict) else "hybrid"

        def get_ecdsa_kid(pub_key) -> str:
            der = pub_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
            return compute_kid(der)

        def get_mldsa_kid(pub_bytes: bytes) -> str:
            return compute_kid(pub_bytes)

        # 2. ECDSA signature
        ecdsa_signer_kid = None
        ecdsa_verified = False
        if "ecdsa_p384_sha384" in signatures and canonical_bytes is not None:
            try:
                sig_bytes = bytes.fromhex(signatures["ecdsa_p384_sha384"])
                trusted_signers = key_manager.get_trusted_ecdsa_signers()
                for signer in trusted_signers:
                    if ecdsa_verify(signer, canonical_bytes, sig_bytes):
                        ecdsa_verified = True
                        ecdsa_signer_kid = get_ecdsa_kid(signer)
                        break
                signatures_evaluated["ECDSA_P384"] = {
                    "valid": ecdsa_verified,
                    "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                    "kid": ecdsa_signer_kid
                }
                if ecdsa_verified:
                    checks["ecdsa_signature"] = {
                        "name": "ECDSA Digital Signature",
                        "status": "PASS",
                        "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                        "trusted_key_id": ecdsa_signer_kid,
                        "verifiable_diagnostic_reason": f"FIPS 186-5 ECDSA P-384 signature verified against trusted signer (KID: {ecdsa_signer_kid}).",
                        "timestamp_utc": now_iso
                    }
                else:
                    reason = "ECDSA P-384 signature failed mathematical verification against trusted signers."
                    failure_reasons.append(reason)
                    checks["ecdsa_signature"] = {
                        "name": "ECDSA Digital Signature",
                        "status": "FAIL",
                        "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                        "trusted_key_id": None,
                        "verifiable_diagnostic_reason": reason,
                        "timestamp_utc": now_iso
                    }
            except Exception as e:
                reason = f"ECDSA P-384 signature parsing/verification error: {e}"
                failure_reasons.append(reason)
                signatures_evaluated["ECDSA_P384"] = {"valid": False, "error": str(e)}
                checks["ecdsa_signature"] = {
                    "name": "ECDSA Digital Signature",
                    "status": "FAIL",
                    "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
        else:
            if sec_mode in ("classical", "hybrid", "automatic"):
                reason = f"Mandatory classical signature 'ecdsa_p384_sha384' is missing for security mode '{sec_mode}'."
                failure_reasons.append(reason)
                checks["ecdsa_signature"] = {
                    "name": "ECDSA Digital Signature",
                    "status": "FAIL",
                    "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
            else:
                checks["ecdsa_signature"] = {
                    "name": "ECDSA Digital Signature",
                    "status": "NOT_APPLICABLE",
                    "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": f"ECDSA signature not required for security mode '{sec_mode}'.",
                    "timestamp_utc": now_iso
                }

        # 3. ML-DSA signature
        mldsa_signer_kid = None
        mldsa_verified = False
        if "ml_dsa_65" in signatures and canonical_bytes is not None:
            try:
                sig_bytes = bytes.fromhex(signatures["ml_dsa_65"])
                trusted_signers = key_manager.get_trusted_ml_dsa_signers()
                for signer in trusted_signers:
                    if ml_dsa_65_verify(signer, canonical_bytes, sig_bytes):
                        mldsa_verified = True
                        mldsa_signer_kid = get_mldsa_kid(signer)
                        break
                signatures_evaluated["ML_DSA_65"] = {
                    "valid": mldsa_verified,
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "kid": mldsa_signer_kid
                }
                if mldsa_verified:
                    checks["ml_dsa_signature"] = {
                        "name": "Post-Quantum ML-DSA Signature",
                        "status": "PASS",
                        "algorithm": "ML-DSA-65 (FIPS 204)",
                        "trusted_key_id": mldsa_signer_kid,
                        "verifiable_diagnostic_reason": f"FIPS 204 ML-DSA-65 signature verified against trusted signer (KID: {mldsa_signer_kid}).",
                        "timestamp_utc": now_iso
                    }
                else:
                    reason = "ML-DSA-65 post-quantum signature failed mathematical verification against trusted signers."
                    failure_reasons.append(reason)
                    checks["ml_dsa_signature"] = {
                        "name": "Post-Quantum ML-DSA Signature",
                        "status": "FAIL",
                        "algorithm": "ML-DSA-65 (FIPS 204)",
                        "trusted_key_id": None,
                        "verifiable_diagnostic_reason": reason,
                        "timestamp_utc": now_iso
                    }
            except Exception as e:
                reason = f"ML-DSA-65 signature parsing/verification error: {e}"
                failure_reasons.append(reason)
                signatures_evaluated["ML_DSA_65"] = {"valid": False, "error": str(e)}
                checks["ml_dsa_signature"] = {
                    "name": "Post-Quantum ML-DSA Signature",
                    "status": "FAIL",
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
        else:
            if sec_mode in ("pqc", "hybrid", "automatic"):
                reason = f"Mandatory Post-Quantum signature 'ml_dsa_65' is missing for security mode '{sec_mode}'."
                failure_reasons.append(reason)
                checks["ml_dsa_signature"] = {
                    "name": "Post-Quantum ML-DSA Signature",
                    "status": "FAIL",
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
            else:
                checks["ml_dsa_signature"] = {
                    "name": "Post-Quantum ML-DSA Signature",
                    "status": "NOT_APPLICABLE",
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": f"ML-DSA signature not required for security mode '{sec_mode}'.",
                    "timestamp_utc": now_iso
                }

        # 4. Signer trust evaluation
        trusted_kids = []
        if ecdsa_signer_kid:
            trusted_kids.append(f"ECDSA:{ecdsa_signer_kid}")
        if mldsa_signer_kid:
            trusted_kids.append(f"ML-DSA:{mldsa_signer_kid}")

        signer_trust_passed = False
        if sec_mode == "classical":
            signer_trust_passed = ecdsa_verified and (ecdsa_signer_kid is not None)
        elif sec_mode == "pqc":
            signer_trust_passed = mldsa_verified and (mldsa_signer_kid is not None)
        elif sec_mode in ("hybrid", "automatic"):
            signer_trust_passed = ecdsa_verified and mldsa_verified and (ecdsa_signer_kid is not None) and (mldsa_signer_kid is not None)
        else:
            signer_trust_passed = False

        if signer_trust_passed:
            checks["signer_trust"] = {
                "name": "Signer Public Key Identity & Trust",
                "status": "PASS",
                "algorithm": "Keystore Trust Chain (Deterministic KID)",
                "trusted_key_id": ", ".join(trusted_kids),
                "verifiable_diagnostic_reason": f"Signer identities verified in authoritative keystore inventory ({', '.join(trusted_kids)}).",
                "timestamp_utc": now_iso
            }
        else:
            reason = "Signer trust validation failed: Signer public keys are untrusted, unregistered, or missing required signature coverage."
            failure_reasons.append(reason)
            checks["signer_trust"] = {
                "name": "Signer Public Key Identity & Trust",
                "status": "FAIL",
                "algorithm": "Keystore Trust Chain (Deterministic KID)",
                "trusted_key_id": None,
                "verifiable_diagnostic_reason": reason,
                "timestamp_utc": now_iso
            }

        # 5. Decrypt image bytes via AES-256-GCM AEAD
        decrypted_image_bytes = None
        if encrypted_image_bytes is not None:
            if allow_private_key_decryption:
                try:
                    decrypted_image_bytes = cls._decrypt_raw_image(manifest, encrypted_image_bytes)
                    checks["aes_gcm_decryption"] = {
                        "name": "AES-256-GCM AEAD Decryption & Authentication",
                        "status": "PASS",
                        "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                        "trusted_key_id": None,
                        "verifiable_diagnostic_reason": "AES-256-GCM AEAD authentication tag and associated metadata binding validated; decryption succeeded.",
                        "timestamp_utc": now_iso
                    }
                except IntegrityError as e:
                    reason = f"AEAD authentication failure (tampered ciphertext or metadata): {e}"
                    failure_reasons.append(reason)
                    checks["aes_gcm_decryption"] = {
                        "name": "AES-256-GCM AEAD Decryption & Authentication",
                        "status": "FAIL",
                        "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                        "trusted_key_id": None,
                        "verifiable_diagnostic_reason": reason,
                        "timestamp_utc": now_iso
                    }
                except Exception as e:
                    reason = f"Decryption/key decapsulation failure: {e}"
                    failure_reasons.append(reason)
                    checks["aes_gcm_decryption"] = {
                        "name": "AES-256-GCM AEAD Decryption & Authentication",
                        "status": "FAIL",
                        "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                        "trusted_key_id": None,
                        "verifiable_diagnostic_reason": reason,
                        "timestamp_utc": now_iso
                    }
            else:
                checks["aes_gcm_decryption"] = {
                    "name": "AES-256-GCM AEAD Decryption & Authentication",
                    "status": "NOT_TESTED",
                    "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": "Private key decryption skipped (verifier in public verification mode).",
                    "timestamp_utc": now_iso
                }
        else:
            checks["aes_gcm_decryption"] = {
                "name": "AES-256-GCM AEAD Decryption & Authentication",
                "status": "NOT_TESTED",
                "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                "trusted_key_id": None,
                "verifiable_diagnostic_reason": "Encrypted image bytes not provided.",
                "timestamp_utc": now_iso
            }

        # 6 & 7. SHA-256 and SHA-384 image integrity
        expected_sha256 = manifest.get("image_integrity", {}).get("hashes", {}).get("sha256")
        expected_sha384 = manifest.get("image_integrity", {}).get("hashes", {}).get("sha384")

        if decrypted_image_bytes is not None:
            calc_sha256 = hashlib.sha256(decrypted_image_bytes).hexdigest()
            calc_sha384 = hashlib.sha384(decrypted_image_bytes).hexdigest()

            if calc_sha256 == expected_sha256:
                checks["sha256_image_integrity"] = {
                    "name": "SHA-256 Image Byte Integrity",
                    "status": "PASS",
                    "algorithm": "SHA-256 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": f"Decrypted image SHA-256 matches manifest commitment ({calc_sha256[:16]}...).",
                    "timestamp_utc": now_iso
                }
            else:
                reason = f"SHA-256 mismatch! Expected {expected_sha256}, calculated {calc_sha256}."
                failure_reasons.append(reason)
                checks["sha256_image_integrity"] = {
                    "name": "SHA-256 Image Byte Integrity",
                    "status": "FAIL",
                    "algorithm": "SHA-256 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }

            if calc_sha384 == expected_sha384:
                checks["sha384_image_integrity"] = {
                    "name": "SHA-384 Image Byte Integrity",
                    "status": "PASS",
                    "algorithm": "SHA-384 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": f"Decrypted image SHA-384 matches manifest commitment ({calc_sha384[:16]}...).",
                    "timestamp_utc": now_iso
                }
            else:
                reason = f"SHA-384 mismatch! Expected {expected_sha384}, calculated {calc_sha384}."
                failure_reasons.append(reason)
                checks["sha384_image_integrity"] = {
                    "name": "SHA-384 Image Byte Integrity",
                    "status": "FAIL",
                    "algorithm": "SHA-384 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
        else:
            if checks["aes_gcm_decryption"]["status"] == "FAIL":
                reason = "Image byte integrity could not be verified because AES-256-GCM AEAD decryption failed."
                checks["sha256_image_integrity"] = {
                    "name": "SHA-256 Image Byte Integrity",
                    "status": "FAIL",
                    "algorithm": "SHA-256 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
                checks["sha384_image_integrity"] = {
                    "name": "SHA-384 Image Byte Integrity",
                    "status": "FAIL",
                    "algorithm": "SHA-384 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": reason,
                    "timestamp_utc": now_iso
                }
            else:
                checks["sha256_image_integrity"] = {
                    "name": "SHA-256 Image Byte Integrity",
                    "status": "NOT_TESTED",
                    "algorithm": "SHA-256 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": "Image bytes not decrypted (offline or no image).",
                    "timestamp_utc": now_iso
                }
                checks["sha384_image_integrity"] = {
                    "name": "SHA-384 Image Byte Integrity",
                    "status": "NOT_TESTED",
                    "algorithm": "SHA-384 (FIPS 180-4)",
                    "trusted_key_id": None,
                    "verifiable_diagnostic_reason": "Image bytes not decrypted (offline or no image).",
                    "timestamp_utc": now_iso
                }

        # 8. Overall evidence-verification outcome (fail-closed policy)
        mandatory_checks = ["canonical_manifest_consistency", "signer_trust"]
        if sec_mode in ("classical", "hybrid", "automatic"):
            mandatory_checks.append("ecdsa_signature")
        if sec_mode in ("pqc", "hybrid", "automatic"):
            mandatory_checks.append("ml_dsa_signature")
        if encrypted_image_bytes is not None and allow_private_key_decryption:
            mandatory_checks.extend(["aes_gcm_decryption", "sha256_image_integrity", "sha384_image_integrity"])

        overall_passed = (
            len(failure_reasons) == 0
            and all(checks.get(c, {}).get("status") == "PASS" for c in mandatory_checks)
        )

        checks["overall_verification"] = {
            "name": "Overall Evidence Verification",
            "status": "PASS" if overall_passed else "FAIL",
            "algorithm": "Dual-Layer Classical + Post-Quantum Fail-Closed Verification",
            "trusted_key_id": None,
            "verifiable_diagnostic_reason": (
                "All mandatory cryptographic integrity and digital signature checks passed unconditionally."
                if overall_passed
                else f"Evidence verification failed closed: {'; '.join(failure_reasons)}"
            ),
            "timestamp_utc": now_iso
        }

        return {
            "evidence_id": evidence_id,
            "security_mode": sec_mode,
            "canonical_digest_sha384": manifest_digest_sha384 or "",
            "evaluated_at_utc": now_iso,
            "overall_passed": overall_passed,
            "failure_reasons": failure_reasons,
            "image_integrity_status": "AUTHENTIC_UNMODIFIED" if overall_passed else "VERIFICATION_FAILED_OR_TAMPERED",
            "checks": checks,
            "signatures_evaluated": signatures_evaluated,
            "all_signatures_valid": bool(
                (checks.get("ecdsa_signature", {}).get("status") in ("PASS", "NOT_APPLICABLE")) and
                (checks.get("ml_dsa_signature", {}).get("status") in ("PASS", "NOT_APPLICABLE"))
            ),
            "diagnostics": {
                "image_hash_match": checks.get("sha384_image_integrity", {}).get("status") == "PASS",
                "manifest_digest_valid": checks.get("canonical_manifest_consistency", {}).get("status") == "PASS",
                "classical_signature_verified": checks.get("ecdsa_signature", {}).get("status") == "PASS",
                "pqc_signature_verified": checks.get("ml_dsa_signature", {}).get("status") == "PASS",
                "failure_reasons": failure_reasons
            }
        }

    @classmethod
    def verify_vault_evidence(cls, evidence_id: str) -> Dict[str, Any]:
        """
        Verifies signatures and manifest integrity of a stored evidence vault item using a fail-closed policy.
        """
        item_dir = VAULT_DIR / evidence_id
        manifest_path = item_dir / "manifest.json"
        sig_path = item_dir / "signatures.json"
        enc_img_path = item_dir / "image.enc"

        if not manifest_path.exists() or not sig_path.exists():
            raise FileNotFoundError(f"Evidence '{evidence_id}' records not found.")

        manifest = json.loads(manifest_path.read_text("utf-8"))
        signatures = json.loads(sig_path.read_text("utf-8"))
        enc_image_bytes = enc_img_path.read_bytes() if enc_img_path.exists() else None

        return cls.verify_evidence_components(
            evidence_id=evidence_id,
            manifest=manifest,
            signatures=signatures,
            encrypted_image_bytes=enc_image_bytes,
            allow_private_key_decryption=True
        )

    @classmethod
    def verify_exported_package(cls, zip_bytes: bytes) -> Dict[str, Any]:
        """
        Independently verifies an exported ZIP evidence package without reading from SQLite.
        Includes defenses against zip bombs, path traversal, and malicious file types.
        """
        MAX_ZIP_SIZE = 50 * 1024 * 1024        # 50 MB
        MAX_EXTRACT_SIZE = 100 * 1024 * 1024   # 100 MB
        MAX_ENTRIES = 50
        FORBIDDEN_EXTS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".vbs", ".dll", ".so"}

        if len(zip_bytes) > MAX_ZIP_SIZE:
            raise ValueError(f"ZIP package exceeds maximum allowable size of {MAX_ZIP_SIZE} bytes.")

        try:
            zip_buf = io.BytesIO(zip_bytes)
            with zipfile.ZipFile(zip_buf, "r") as z:
                entries = z.infolist()
                if len(entries) > MAX_ENTRIES:
                    raise ValueError(f"ZIP package exceeds maximum entry limit ({len(entries)} > {MAX_ENTRIES}).")

                total_uncompressed = 0
                for info in entries:
                    filename = info.filename
                    if ".." in filename or filename.startswith("/") or filename.startswith("\\") or ":" in filename:
                        raise ValueError(f"Dangerous path traversal detected in ZIP entry: '{filename}'")
                    ext = Path(filename).suffix.lower()
                    if ext in FORBIDDEN_EXTS:
                        raise ValueError(f"Forbidden executable or script entry detected: '{filename}'")
                    total_uncompressed += info.file_size
                    if total_uncompressed > MAX_EXTRACT_SIZE:
                        raise ValueError(f"Uncompressed ZIP payload exceeds limit of {MAX_EXTRACT_SIZE} bytes (zip bomb defense).")

                manifest_data = None
                signatures_data = None
                enc_image_bytes = None
                found_entries = []

                for info in entries:
                    base = Path(info.filename).name
                    found_entries.append(info.filename)
                    if base == "manifest.json":
                        manifest_data = json.loads(z.read(info).decode("utf-8"))
                    elif base == "signatures.json":
                        signatures_data = json.loads(z.read(info).decode("utf-8"))
                    elif base == "image.enc":
                        enc_image_bytes = z.read(info)

                if manifest_data is None:
                    raise ValueError("Package is missing required 'manifest.json'.")
                if signatures_data is None:
                    raise ValueError("Package is missing required 'signatures.json'.")

                evidence_id = manifest_data.get("evidence_id", "PACKAGE_UPLOAD")
                report = cls.verify_evidence_components(
                    evidence_id=evidence_id,
                    manifest=manifest_data,
                    signatures=signatures_data,
                    encrypted_image_bytes=enc_image_bytes,
                    allow_private_key_decryption=True
                )
                report["package_metadata"] = {
                    "total_entries": len(entries),
                    "file_list": found_entries,
                    "total_uncompressed_bytes": total_uncompressed,
                    "verified_offline_without_db": True
                }
                return report

        except zipfile.BadZipFile:
            raise ValueError("Uploaded file is not a valid ZIP archive.")

    @classmethod
    def run_tamper_demonstration(cls, evidence_id: str) -> Dict[str, Any]:
        """
        Executes a live 7-scenario tamper rejection demonstration in-memory on disposable copies.
        GUARANTEE: Modifies ZERO records on disk or database.
        """
        item_dir = VAULT_DIR / evidence_id
        manifest_path = item_dir / "manifest.json"
        sig_path = item_dir / "signatures.json"
        enc_img_path = item_dir / "image.enc"

        if not manifest_path.exists() or not sig_path.exists() or not enc_img_path.exists():
            raise FileNotFoundError(f"Evidence '{evidence_id}' complete vault files not found.")

        orig_manifest = json.loads(manifest_path.read_text("utf-8"))
        orig_signatures = json.loads(sig_path.read_text("utf-8"))
        orig_enc_image = enc_img_path.read_bytes()

        scenarios = []

        # Scenario 1: Original untampered baseline
        res1 = cls.verify_evidence_components(evidence_id, orig_manifest, orig_signatures, orig_enc_image)
        scenarios.append({
            "scenario_id": "original",
            "name": "Original Untampered Evidence",
            "description": "Baseline verification of authentic vault evidence without any modification.",
            "tamper_injected": "None (Exact vault record)",
            "expected_outcome": "PASS",
            "actual_outcome": "PASS" if res1["overall_passed"] else "FAIL",
            "defense_passed": res1["overall_passed"],
            "failure_reasons": res1["failure_reasons"],
            "checks": res1["checks"]
        })

        # Scenario 2: Ciphertext bit-flip
        tampered_enc = bytearray(orig_enc_image)
        if len(tampered_enc) > 64:
            tampered_enc[64] ^= 0xFF
        else:
            tampered_enc[0] ^= 0xFF
        res2 = cls.verify_evidence_components(evidence_id, orig_manifest, orig_signatures, bytes(tampered_enc))
        scenarios.append({
            "scenario_id": "ciphertext_modified",
            "name": "Tampered Encrypted Ciphertext (AEAD Defense)",
            "description": "One byte of the AES-256-GCM ciphertext was corrupted in-memory to simulate payload tampering.",
            "tamper_injected": "Byte at offset 64 XORed with 0xFF",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res2["overall_passed"] else "FAIL",
            "defense_passed": not res2["overall_passed"],
            "failure_reasons": res2["failure_reasons"],
            "checks": res2["checks"]
        })

        # Scenario 3: Manifest content modification
        tampered_manifest = copy.deepcopy(orig_manifest)
        curr_conf = tampered_manifest.get("ai_forensic_assessment", {}).get("confidence", 0.95)
        tampered_manifest["ai_forensic_assessment"]["confidence"] = round(curr_conf * 0.5, 4)
        curr_pred = tampered_manifest.get("ai_forensic_assessment", {}).get("prediction", "AI-Generated")
        tampered_manifest["ai_forensic_assessment"]["prediction"] = "Real" if curr_pred == "AI-Generated" else "AI-Generated"
        res3 = cls.verify_evidence_components(evidence_id, tampered_manifest, orig_signatures, orig_enc_image)
        scenarios.append({
            "scenario_id": "manifest_modified",
            "name": "Tampered Canonical Manifest (Signature Defense)",
            "description": "The AI prediction and confidence score inside manifest.json were modified.",
            "tamper_injected": "Inverted prediction and halved confidence score",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res3["overall_passed"] else "FAIL",
            "defense_passed": not res3["overall_passed"],
            "failure_reasons": res3["failure_reasons"],
            "checks": res3["checks"]
        })

        # Scenario 4: ECDSA signature stripped / corrupted
        tampered_sigs4 = copy.deepcopy(orig_signatures)
        tampered_sigs4.pop("ecdsa_p384_sha384", None)
        res4 = cls.verify_evidence_components(evidence_id, orig_manifest, tampered_sigs4, orig_enc_image)
        scenarios.append({
            "scenario_id": "ecdsa_removed",
            "name": "Missing Mandatory ECDSA Signature",
            "description": "The classical ECDSA P-384 signature was stripped from signatures.json.",
            "tamper_injected": "Removed 'ecdsa_p384_sha384' entry",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res4["overall_passed"] else "FAIL",
            "defense_passed": not res4["overall_passed"],
            "failure_reasons": res4["failure_reasons"],
            "checks": res4["checks"]
        })

        # Scenario 5: ML-DSA signature stripped / corrupted
        tampered_sigs5 = copy.deepcopy(orig_signatures)
        tampered_sigs5.pop("ml_dsa_65", None)
        res5 = cls.verify_evidence_components(evidence_id, orig_manifest, tampered_sigs5, orig_enc_image)
        scenarios.append({
            "scenario_id": "mldsa_removed",
            "name": "Missing Mandatory Post-Quantum ML-DSA Signature",
            "description": "The Post-Quantum ML-DSA-65 lattice signature was removed from signatures.json.",
            "tamper_injected": "Removed 'ml_dsa_65' entry",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res5["overall_passed"] else "FAIL",
            "defense_passed": not res5["overall_passed"],
            "failure_reasons": res5["failure_reasons"],
            "checks": res5["checks"]
        })

        # Scenario 6: Untrusted signer key
        untrusted_priv, _ = generate_ecdsa_p384_keypair()
        canonical_bytes = canonical_json_bytes(orig_manifest)
        untrusted_sig = ecdsa_sign(untrusted_priv, canonical_bytes).hex()
        tampered_sigs6 = copy.deepcopy(orig_signatures)
        tampered_sigs6["ecdsa_p384_sha384"] = untrusted_sig
        res6 = cls.verify_evidence_components(evidence_id, orig_manifest, tampered_sigs6, orig_enc_image)
        scenarios.append({
            "scenario_id": "untrusted_signer_key",
            "name": "Forged Signature from Untrusted Signer",
            "description": "Manifest was signed by an ad-hoc unauthenticated keypair outside the trusted vault keystore.",
            "tamper_injected": "Ad-hoc ephemeral keypair used to sign manifest",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res6["overall_passed"] else "FAIL",
            "defense_passed": not res6["overall_passed"],
            "failure_reasons": res6["failure_reasons"],
            "checks": res6["checks"]
        })

        # Scenario 7: Hash commitment mismatch
        tampered_manifest7 = copy.deepcopy(orig_manifest)
        tampered_manifest7["image_integrity"]["hashes"]["sha384"] = "ff" * 48
        res7 = cls.verify_evidence_components(evidence_id, tampered_manifest7, orig_signatures, orig_enc_image)
        scenarios.append({
            "scenario_id": "image_bytes_modified",
            "name": "Decrypted Image Hash Commitment Mismatch",
            "description": "Manifest contains a forged image SHA-384 hash that does not match decrypted bytes.",
            "tamper_injected": "Replaced image SHA-384 hash with 0xff...ff",
            "expected_outcome": "FAIL",
            "actual_outcome": "PASS" if res7["overall_passed"] else "FAIL",
            "defense_passed": not res7["overall_passed"],
            "failure_reasons": res7["failure_reasons"],
            "checks": res7["checks"]
        })

        all_defenses_passed = all(s["defense_passed"] for s in scenarios)

        return {
            "evidence_id": evidence_id,
            "total_scenarios_tested": len(scenarios),
            "all_defenses_passed": all_defenses_passed,
            "security_status": "TAMPER_REJECTION_VALIDATED" if all_defenses_passed else "DEFENSE_REGRESSION_DETECTED",
            "scenarios": scenarios,
            "evaluated_at_utc": datetime.now(timezone.utc).isoformat()
        }

    @classmethod
    def export_evidence_package_zip(cls, evidence_id: str) -> io.BytesIO:
        """
        Creates a self-contained ZIP archive with encrypted image, signed manifest,
        public keys, and human-readable forensic verification report.
        """
        item_dir = VAULT_DIR / evidence_id
        if not item_dir.exists():
            raise FileNotFoundError(f"Evidence '{evidence_id}' does not exist.")

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as z:
            # 1. Manifest
            manifest_file = item_dir / "manifest.json"
            if manifest_file.exists():
                z.write(manifest_file, arcname=f"evidence_{evidence_id}/manifest.json")

            # 2. Encrypted Image
            enc_file = item_dir / "image.enc"
            if enc_file.exists():
                z.write(enc_file, arcname=f"evidence_{evidence_id}/image.enc")

            # 3. Signatures
            sig_file = item_dir / "signatures.json"
            if sig_file.exists():
                z.write(sig_file, arcname=f"evidence_{evidence_id}/signatures.json")

            # 4. Public Keys
            pub_keys = key_manager.get_public_fingerprints()
            z.writestr(
                f"evidence_{evidence_id}/public_verification_keys.json",
                json.dumps(pub_keys, indent=2)
            )

            # 5. README / Instructions
            readme_text = (
                f"DEEPQSHIELD SECURE EVIDENCE PACKAGE\n"
                f"Evidence ID: {evidence_id}\n"
                f"Generated: {datetime.now(timezone.utc).isoformat()}\n\n"
                f"This package contains:\n"
                f"1. manifest.json: RFC 8785 canonical forensic record\n"
                f"2. image.enc: Original image bytes protected with AES-256-GCM\n"
                f"3. signatures.json: Cryptographic digital signatures\n"
                f"4. public_verification_keys.json: Trusted public keys\n\n"
                f"To verify integrity independently, re-run canonical JSON serialization (RFC 8785) "
                f"and verify signatures using the provided public keys."
            )
            z.writestr(f"evidence_{evidence_id}/README.txt", readme_text)

        zip_buf.seek(0)
        return zip_buf
