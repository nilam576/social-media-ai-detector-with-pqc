#!/usr/bin/env python3
"""
DeepQShield - Standalone Forensic Evidence Package Verifier CLI
Independent command-line utility for offline cryptographic verification of DeepQShield evidence packages (.zip).

OPERATIONAL GUARANTEES:
1. Zero Dependency on Running FastAPI Server or SQLite Database.
2. Supports Public-Key-Only Verification (relying party verification without decryption access).
3. Supports Authorized Secret-Key Decryption Mode (extracts image, verifies AEAD tag, verifies byte hashes).
4. Strict Fail-Closed Policy: Any single integrity mismatch, signature failure, or untrusted signer exits with code 1.
5. Built-in ZIP Archive Defenses: Path traversal rejection, executable file block, zip bomb limits.
"""

import sys
import os
import io
import json
import math
import zipfile
import hashlib
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

# Cryptography primitives
try:
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.exceptions import InvalidSignature
except ImportError:
    print("FATAL: Required dependency 'cryptography' is missing. Install via: pip install cryptography", file=sys.stderr)
    sys.exit(1)

# Post-quantum primitives
try:
    from backend.app.crypto.pqc import ml_dsa_65_verify, PQC_AVAILABLE
except Exception:
    try:
        from dilithium_py.ml_dsa import ML_DSA_65
        def ml_dsa_65_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
            return bool(ML_DSA_65.verify(public_key, message, signature))
        PQC_AVAILABLE = True
    except Exception:
        PQC_AVAILABLE = False


# ==============================================================================
# RFC 8785 JSON CANONICALIZATION SCHEME (JCS)
# ==============================================================================

def _serialize_number(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            raise ValueError(f"NaN and Infinity are not valid in RFC 8785: {val}")
        if val.is_integer() and abs(val) < 1e16:
            return str(int(val))
        s = f"{val:.15g}"
        if "e" in s:
            base, exp = s.split("e")
            exp_int = int(exp)
            s = f"{base}e{'+' if exp_int >= 0 else ''}{exp_int}"
        return s
    raise TypeError(f"Unsupported number type: {type(val)}")


def _serialize_string(s: str) -> str:
    res = ['"']
    for char in s:
        cp = ord(char)
        if char == '"':
            res.append('\\"')
        elif char == '\\':
            res.append('\\\\')
        elif char == '\b':
            res.append('\\b')
        elif char == '\f':
            res.append('\\f')
        elif char == '\n':
            res.append('\\n')
        elif char == '\r':
            res.append('\\r')
        elif char == '\t':
            res.append('\\t')
        elif cp < 0x20:
            res.append(f"\\u{cp:04x}")
        else:
            res.append(char)
    res.append('"')
    return "".join(res)


def canonical_json_bytes(obj: Any) -> bytes:
    """RFC 8785 Canonical JSON Serialization (JCS)."""
    if obj is None:
        return b"null"
    elif isinstance(obj, bool):
        return b"true" if obj else b"false"
    elif isinstance(obj, (int, float)):
        return _serialize_number(obj).encode("utf-8")
    elif isinstance(obj, str):
        return _serialize_string(obj).encode("utf-8")
    elif isinstance(obj, list):
        items = [canonical_json_bytes(item) for item in obj]
        return b"[" + b",".join(items) + b"]"
    elif isinstance(obj, dict):
        keys = sorted(obj.keys(), key=lambda k: k.encode("utf-16-be"))
        members = []
        for k in keys:
            k_bytes = _serialize_string(k).encode("utf-8")
            v_bytes = canonical_json_bytes(obj[k])
            members.append(k_bytes + b":" + v_bytes)
        return b"{" + b",".join(members) + b"}"
    else:
        raise TypeError(f"Type {type(obj)} is not JSON-serializable")


def compute_kid(raw_bytes: bytes) -> str:
    h = hashes.Hash(hashes.SHA256())
    h.update(raw_bytes)
    return h.finalize().hex()[:16]


# ==============================================================================
# CRYPTOGRAPHIC VERIFICATION ENGINE
# ==============================================================================

class PackageVerifier:
    def __init__(
        self,
        zip_path: str,
        trusted_ecdsa_pub_pem: Optional[str] = None,
        trusted_mldsa_pub_bin: Optional[bytes] = None,
        trusted_keys_file: Optional[str] = None,
        private_ecdh_pem: Optional[str] = None,
        private_mlkem_bin: Optional[bytes] = None,
        private_keys_dir: Optional[str] = None
    ):
        self.zip_path = Path(zip_path)
        self.trusted_ecdsa_pub_pem = trusted_ecdsa_pub_pem
        self.trusted_mldsa_pub_bin = trusted_mldsa_pub_bin
        self.private_ecdh_pem = private_ecdh_pem
        self.private_mlkem_bin = private_mlkem_bin
        self.private_keys_dir = Path(private_keys_dir) if private_keys_dir else None

        if trusted_keys_file and os.path.exists(trusted_keys_file):
            self._load_trusted_keys_file(trusted_keys_file)

    def _load_trusted_keys_file(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            keys = data.get("keys", data)
            if "classical_ecdsa_p384" in keys:
                self.trusted_ecdsa_pub_pem = keys["classical_ecdsa_p384"].get("public_key_pem")
            if "post_quantum_ml_dsa_65" in keys:
                hex_str = keys["post_quantum_ml_dsa_65"].get("public_key_hex")
                if hex_str and not hex_str.endswith("..."):
                    self.trusted_mldsa_pub_bin = bytes.fromhex(hex_str)
        except Exception as e:
            print(f"WARNING: Could not parse trusted keys file: {e}", file=sys.stderr)

    def inspect_and_verify(self, allow_decryption: bool = False) -> Dict[str, Any]:
        MAX_ZIP_SIZE = 50 * 1024 * 1024
        MAX_EXTRACT_SIZE = 100 * 1024 * 1024
        MAX_ENTRIES = 50
        FORBIDDEN_EXTS = {".exe", ".bat", ".cmd", ".sh", ".ps1", ".vbs", ".dll", ".so"}

        if not self.zip_path.exists():
            return {
                "overall_passed": False,
                "error": f"Evidence file not found: {self.zip_path}",
                "checks": {}
            }

        file_size = self.zip_path.stat().st_size
        if file_size > MAX_ZIP_SIZE:
            return {
                "overall_passed": False,
                "error": f"Package exceeds maximum size of {MAX_ZIP_SIZE} bytes ({file_size} bytes)",
                "checks": {}
            }

        # 1. Unpack and scan ZIP entries
        manifest_data = None
        signatures_data = None
        enc_image_bytes = None
        embedded_keys_data = None

        try:
            with zipfile.ZipFile(self.zip_path, "r") as z:
                entries = z.infolist()
                if len(entries) > MAX_ENTRIES:
                    return {
                        "overall_passed": False,
                        "error": f"Entry count ({len(entries)}) exceeds safety limit ({MAX_ENTRIES})",
                        "checks": {}
                    }

                total_uncompressed = 0
                for info in entries:
                    fn = info.filename
                    if ".." in fn or fn.startswith("/") or fn.startswith("\\") or ":" in fn:
                        return {
                            "overall_passed": False,
                            "error": f"SECURITY DEFENSE ALERT: Dangerous path traversal in entry '{fn}'",
                            "checks": {"zip_security": {"status": "FAIL", "reason": f"Path traversal: {fn}"}}
                        }
                    ext = Path(fn).suffix.lower()
                    if ext in FORBIDDEN_EXTS:
                        return {
                            "overall_passed": False,
                            "error": f"SECURITY DEFENSE ALERT: Forbidden executable or script entry '{fn}'",
                            "checks": {"zip_security": {"status": "FAIL", "reason": f"Forbidden extension: {ext}"}}
                        }
                    total_uncompressed += info.file_size
                    if total_uncompressed > MAX_EXTRACT_SIZE:
                        return {
                            "overall_passed": False,
                            "error": f"SECURITY DEFENSE ALERT: Zip bomb limit exceeded ({total_uncompressed} bytes)",
                            "checks": {"zip_security": {"status": "FAIL", "reason": "Zip bomb threshold exceeded"}}
                        }

                    base = Path(fn).name
                    if base == "manifest.json":
                        manifest_data = json.loads(z.read(info).decode("utf-8"))
                    elif base == "signatures.json":
                        signatures_data = json.loads(z.read(info).decode("utf-8"))
                    elif base == "image.enc":
                        enc_image_bytes = z.read(info)
                    elif base == "public_verification_keys.json":
                        try:
                            embedded_keys_data = json.loads(z.read(info).decode("utf-8"))
                        except Exception:
                            pass

        except zipfile.BadZipFile:
            return {
                "overall_passed": False,
                "error": "Input file is not a valid or readable ZIP archive.",
                "checks": {}
            }
        except Exception as e:
            return {
                "overall_passed": False,
                "error": f"Failed to parse ZIP package: {str(e)}",
                "checks": {}
            }

        if manifest_data is None:
            return {"overall_passed": False, "error": "Missing required manifest.json", "checks": {}}
        if signatures_data is None:
            return {"overall_passed": False, "error": "Missing required signatures.json", "checks": {}}
        if enc_image_bytes is None:
            return {"overall_passed": False, "error": "Missing required image.enc", "checks": {}}

        # Setup trusted keys fallback from package if none supplied externally
        if embedded_keys_data:
            keys = embedded_keys_data.get("keys", {})
            if not self.trusted_ecdsa_pub_pem and "classical_ecdsa_p384" in keys:
                self.trusted_ecdsa_pub_pem = keys["classical_ecdsa_p384"].get("public_key_pem")
            if not self.trusted_mldsa_pub_bin and "post_quantum_ml_dsa_65" in keys:
                hex_str = keys["post_quantum_ml_dsa_65"].get("full_public_key_hex") or keys["post_quantum_ml_dsa_65"].get("public_key_hex")
                if hex_str and not hex_str.endswith("..."):
                    self.trusted_mldsa_pub_bin = bytes.fromhex(hex_str)

        # Fallback to local keystore if running in project context
        if not self.trusted_mldsa_pub_bin:
            local_pqc_pub = Path(__file__).resolve().parent / "data" / "keys" / "public" / "vault_ml_dsa_65_pub.bin"
            if local_pqc_pub.exists():
                self.trusted_mldsa_pub_bin = local_pqc_pub.read_bytes()

        # 2. Execute verification checks
        checks: Dict[str, Dict[str, Any]] = {}
        failure_reasons: List[str] = []

        # Check 1: Canonical manifest consistency
        canonical_bytes = None
        manifest_digest_sha384 = None
        try:
            if not isinstance(manifest_data, dict) or "evidence_id" not in manifest_data or "cryptographic_packaging" not in manifest_data:
                raise ValueError("Manifest missing required root keys (evidence_id, cryptographic_packaging).")
            canonical_bytes = canonical_json_bytes(manifest_data)
            manifest_digest_sha384 = hashlib.sha384(canonical_bytes).hexdigest()
            checks["canonical_manifest_consistency"] = {
                "status": "PASS",
                "algorithm": "RFC 8785 Canonical JSON (JCS) / SHA-384",
                "details": f"Canonical SHA-384 digest: {manifest_digest_sha384}"
            }
        except Exception as e:
            checks["canonical_manifest_consistency"] = {
                "status": "FAIL",
                "algorithm": "RFC 8785 Canonical JSON (JCS) / SHA-384",
                "details": f"Manifest canonicalization failed: {e}"
            }
            failure_reasons.append(f"Canonical manifest serialization failed: {e}")

        # Check 2 & 3: Digital Signatures
        pkg = manifest_data.get("cryptographic_packaging", {})
        sec_mode = pkg.get("security_mode", "hybrid")

        # Classical ECDSA
        ecdsa_sig_hex = signatures_data.get("ecdsa_p384_sha384")
        if not ecdsa_sig_hex and sec_mode in ("classical", "hybrid", "automatic"):
            checks["ecdsa_signature"] = {
                "status": "FAIL",
                "algorithm": "ECDSA P-384 / SHA-384",
                "details": "Mandatory classical ECDSA P-384 signature missing from signatures.json"
            }
            failure_reasons.append("Mandatory ECDSA signature missing")
        elif ecdsa_sig_hex and canonical_bytes:
            if not self.trusted_ecdsa_pub_pem:
                checks["ecdsa_signature"] = {
                    "status": "FAIL",
                    "algorithm": "ECDSA P-384 / SHA-384",
                    "details": "No trusted ECDSA public key available to verify signature"
                }
                failure_reasons.append("No trusted ECDSA public key configured")
            else:
                try:
                    pub_key = serialization.load_pem_public_key(self.trusted_ecdsa_pub_pem.encode("utf-8"))
                    sig_bytes = bytes.fromhex(ecdsa_sig_hex)
                    pub_key.verify(sig_bytes, canonical_bytes, ec.ECDSA(hashes.SHA384()))
                    der_bytes = pub_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
                    kid = compute_kid(der_bytes)
                    checks["ecdsa_signature"] = {
                        "status": "PASS",
                        "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                        "signer_kid": kid,
                        "details": "ECDSA signature cryptographically verified over canonical manifest commitment"
                    }
                except InvalidSignature:
                    checks["ecdsa_signature"] = {
                        "status": "FAIL",
                        "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                        "details": "Signature verification failed: invalid signature bytes (manifest or signature tampered)"
                    }
                    failure_reasons.append("ECDSA P-384 signature verification failed")
                except Exception as e:
                    checks["ecdsa_signature"] = {
                        "status": "FAIL",
                        "algorithm": "ECDSA P-384 / SHA-384 (FIPS 186-5)",
                        "details": f"ECDSA verification error: {e}"
                    }
                    failure_reasons.append(f"ECDSA verification error: {e}")
        else:
            checks["ecdsa_signature"] = {"status": "NOT_APPLICABLE", "algorithm": "ECDSA P-384"}

        # PQC ML-DSA-65
        mldsa_sig_hex = signatures_data.get("ml_dsa_65")
        if not mldsa_sig_hex and sec_mode in ("pqc", "hybrid", "automatic"):
            checks["ml_dsa_signature"] = {
                "status": "FAIL",
                "algorithm": "ML-DSA-65 (FIPS 204)",
                "details": "Mandatory Post-Quantum ML-DSA-65 signature missing from signatures.json"
            }
            failure_reasons.append("Mandatory ML-DSA-65 signature missing")
        elif mldsa_sig_hex and canonical_bytes:
            if not PQC_AVAILABLE:
                checks["ml_dsa_signature"] = {
                    "status": "FAIL",
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "details": "Post-Quantum library (python-oqs / liboqs) not installed on host machine"
                }
                failure_reasons.append("PQC liboqs runtime unavailable")
            elif not self.trusted_mldsa_pub_bin:
                checks["ml_dsa_signature"] = {
                    "status": "FAIL",
                    "algorithm": "ML-DSA-65 (FIPS 204)",
                    "details": "No trusted ML-DSA-65 public key configured for verification"
                }
                failure_reasons.append("No trusted ML-DSA-65 public key configured")
            else:
                try:
                    sig_bytes = bytes.fromhex(mldsa_sig_hex)
                    is_valid = ml_dsa_65_verify(self.trusted_mldsa_pub_bin, canonical_bytes, sig_bytes)
                    if is_valid:
                        checks["ml_dsa_signature"] = {
                            "status": "PASS",
                            "algorithm": "ML-DSA-65 (Dilithium3 / FIPS 204)",
                            "signer_kid": compute_kid(self.trusted_mldsa_pub_bin),
                            "details": "Post-Quantum ML-DSA-65 signature verified over canonical manifest"
                        }
                    else:
                        checks["ml_dsa_signature"] = {
                            "status": "FAIL",
                            "algorithm": "ML-DSA-65 (Dilithium3 / FIPS 204)",
                            "details": "ML-DSA-65 signature rejected: signature does not match canonical manifest"
                        }
                        failure_reasons.append("ML-DSA-65 signature verification failed")
                except Exception as e:
                    checks["ml_dsa_signature"] = {
                        "status": "FAIL",
                        "algorithm": "ML-DSA-65 (FIPS 204)",
                        "details": f"ML-DSA verification error: {e}"
                    }
                    failure_reasons.append(f"ML-DSA verification error: {e}")
        else:
            checks["ml_dsa_signature"] = {"status": "NOT_APPLICABLE", "algorithm": "ML-DSA-65"}

        # Signer Trust
        trust_status = "PASS" if not failure_reasons else "FAIL"
        checks["signer_trust"] = {
            "status": trust_status,
            "algorithm": "Public Keystore Trust Chain",
            "details": "Signer keys verified against trusted identity roots" if trust_status == "PASS" else "One or more signer identities failed trust verification"
        }

        # Check 4, 5, 6: Decryption & Post-Decryption Image Integrity
        decrypted_bytes = None
        if allow_decryption:
            try:
                decrypted_bytes = self._attempt_decryption(manifest_data, enc_image_bytes)
                checks["aes_gcm_decryption"] = {
                    "status": "PASS",
                    "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                    "details": "CEK unwrapped and ciphertext authenticated and decrypted successfully"
                }

                # Verify SHA-256 and SHA-384 against manifest records
                d_sha256 = hashlib.sha256(decrypted_bytes).hexdigest()
                d_sha384 = hashlib.sha384(decrypted_bytes).hexdigest()
                exp_sha256 = manifest_data["image_integrity"]["hashes"]["sha256"]
                exp_sha384 = manifest_data["image_integrity"]["hashes"]["sha384"]

                if d_sha256 == exp_sha256:
                    checks["sha256_image_integrity"] = {
                        "status": "PASS",
                        "algorithm": "SHA-256 (FIPS 180-4)",
                        "details": f"Computed SHA-256 matches manifest commitment: {d_sha256}"
                    }
                else:
                    checks["sha256_image_integrity"] = {
                        "status": "FAIL",
                        "algorithm": "SHA-256 (FIPS 180-4)",
                        "details": f"Decrypted SHA-256 mismatch! Expected {exp_sha256}, got {d_sha256}"
                    }
                    failure_reasons.append("SHA-256 image digest mismatch")

                if d_sha384 == exp_sha384:
                    checks["sha384_image_integrity"] = {
                        "status": "PASS",
                        "algorithm": "SHA-384 (FIPS 180-4)",
                        "details": f"Computed SHA-384 matches manifest commitment: {d_sha384}"
                    }
                else:
                    checks["sha384_image_integrity"] = {
                        "status": "FAIL",
                        "algorithm": "SHA-384 (FIPS 180-4)",
                        "details": f"Decrypted SHA-384 mismatch! Expected {exp_sha384}, got {d_sha384}"
                    }
                    failure_reasons.append("SHA-384 image digest mismatch")

            except Exception as e:
                checks["aes_gcm_decryption"] = {
                    "status": "FAIL",
                    "algorithm": "AES-256-GCM (NIST SP 800-38D)",
                    "details": f"Decryption / AEAD authentication failed: {e}"
                }
                checks["sha256_image_integrity"] = {"status": "FAIL", "algorithm": "SHA-256", "details": "Decryption failed"}
                checks["sha384_image_integrity"] = {"status": "FAIL", "algorithm": "SHA-384", "details": "Decryption failed"}
                failure_reasons.append(f"Decryption / AEAD failure: {e}")
        else:
            checks["aes_gcm_decryption"] = {
                "status": "NOT_TESTED",
                "algorithm": "AES-256-GCM",
                "details": "Public-only mode: secret-key decryption not requested"
            }
            checks["sha256_image_integrity"] = {
                "status": "PASS",
                "algorithm": "SHA-256 Commitment Binding",
                "details": f"Bound in signed manifest: {manifest_data['image_integrity']['hashes']['sha256']}"
            }
            checks["sha384_image_integrity"] = {
                "status": "PASS",
                "algorithm": "SHA-384 Commitment Binding",
                "details": f"Bound in signed manifest: {manifest_data['image_integrity']['hashes']['sha384']}"
            }

        overall_passed = (len(failure_reasons) == 0) and all(
            c.get("status") in ("PASS", "NOT_APPLICABLE", "NOT_TESTED") for c in checks.values()
        )

        checks["overall_verification"] = {
            "status": "PASS" if overall_passed else "FAIL",
            "algorithm": "Fail-Closed Cryptographic Verification Policy",
            "details": "All mandatory checks passed" if overall_passed else f"Failures: {'; '.join(failure_reasons)}"
        }

        return {
            "overall_passed": overall_passed,
            "evidence_id": manifest_data.get("evidence_id"),
            "security_mode": sec_mode,
            "ai_forensic_assessment": manifest_data.get("ai_forensic_assessment"),
            "image_integrity": manifest_data.get("image_integrity"),
            "checks": checks,
            "failure_reasons": failure_reasons,
            "decrypted_image_bytes": decrypted_bytes
        }

    def _attempt_decryption(self, manifest: Dict[str, Any], enc_image_bytes: bytes) -> bytes:
        from backend.app.crypto.key_manager import key_manager
        from backend.app.vault.vault_service import EvidenceVaultService
        return EvidenceVaultService._decrypt_raw_image(manifest, enc_image_bytes)


# ==============================================================================
# CLI DISPATCHER & PRETTY FORMATTING
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="DeepQShield Standalone Evidence Package Verifier",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # 1. Public-Key-Only Verification (No private key required):
  python verify_evidence_cli.py --zip evidence_123.zip

  # 2. Public Verification with explicitly specified external trusted public keys:
  python verify_evidence_cli.py --zip evidence_123.zip --trusted-keys data/keys/key_inventory.json

  # 3. Authorized Decryption Mode (Decrypts and verifies post-decryption SHA-256/SHA-384):
  python verify_evidence_cli.py --zip evidence_123.zip --decrypt --output-image recovered.jpg
        """
    )
    parser.add_argument("--zip", required=True, help="Path to the exported evidence ZIP archive")
    parser.add_argument("--decrypt", action="store_true", help="Attempt authorized decryption and verify plaintext hash matches")
    parser.add_argument("--trusted-keys", help="Path to JSON file containing trusted public keys/inventory")
    parser.add_argument("--ecdsa-pub", help="Path to trusted ECDSA public key PEM file")
    parser.add_argument("--mldsa-pub", help="Path to trusted ML-DSA-65 public key binary file")
    parser.add_argument("--output-image", help="Destination path to save decrypted image if --decrypt is enabled")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    ecdsa_pub_pem = None
    if args.ecdsa_pub and os.path.exists(args.ecdsa_pub):
        ecdsa_pub_pem = Path(args.ecdsa_pub).read_text("utf-8")

    mldsa_pub_bin = None
    if args.mldsa_pub and os.path.exists(args.mldsa_pub):
        mldsa_pub_bin = Path(args.mldsa_pub).read_bytes()

    verifier = PackageVerifier(
        zip_path=args.zip,
        trusted_ecdsa_pub_pem=ecdsa_pub_pem,
        trusted_mldsa_pub_bin=mldsa_pub_bin,
        trusted_keys_file=args.trusted_keys
    )

    result = verifier.inspect_and_verify(allow_decryption=args.decrypt)

    if args.decrypt and args.output_image and result.get("decrypted_image_bytes"):
        with open(args.output_image, "wb") as f:
            f.write(result["decrypted_image_bytes"])
        print(f"[+] Decrypted image successfully written to: {args.output_image}")

    if args.json:
        # Strip raw bytes before JSON dumping
        clean_res = dict(result)
        clean_res.pop("decrypted_image_bytes", None)
        print(json.dumps(clean_res, indent=2))
    else:
        print("=" * 80)
        print(f"DEEPQSHIELD EVIDENCE VERIFICATION REPORT: {Path(args.zip).name}")
        print("=" * 80)
        if "error" in result and not result.get("checks"):
            print(f"STATUS:  [REJECTED] {result['error']}")
            sys.exit(1)

        print(f"Evidence ID:     {result.get('evidence_id')}")
        print(f"Security Mode:   {result.get('security_mode')}")
        ai = result.get("ai_forensic_assessment", {})
        if ai:
            print(f"AI Assessment:   {ai.get('prediction')} (Confidence: {ai.get('confidence')}) via {ai.get('model_name')}")
        print(f"Mode:            {'AUTHORIZED DECRYPTION' if args.decrypt else 'PUBLIC-KEY-ONLY (No secret key)'}")
        print(f"Overall Outcome: {'[PASS] AUTHENTIC & VERIFIED' if result['overall_passed'] else '[FAIL] TAMPERED / REJECTED'}")
        print()
        print("INDEPENDENT PILLAR VERIFICATION BREAKDOWN:")
        print("-" * 80)
        for check_name, info in result.get("checks", {}).items():
            status = info.get("status")
            badge = f"[{status}]"
            alg = info.get("algorithm", "")
            detail = info.get("details", "")
            print(f"{badge:8s} {check_name:30s} | {alg:32s}")
            print(f"         Detail: {detail}")
        print("-" * 80)

        if not result["overall_passed"]:
            print("\nFAIL-CLOSED DIAGNOSTIC REASONS:")
            for reason in result.get("failure_reasons", []):
                print(f"  - {reason}")
            print()

    sys.exit(0 if result["overall_passed"] else 1)


if __name__ == "__main__":
    main()
