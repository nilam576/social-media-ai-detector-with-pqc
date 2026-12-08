"""
DeepQShield - Digital Signature Lab
Supports 5 independently selectable signature algorithms:
1. ECDSA P-384 / SHA-384 (Elliptic Curve Cryptography)
2. RSA-PSS 3072 / SHA-384 (Rivest-Shamir-Adleman Probabilistic Signature Scheme)
3. Ed25519 (Edwards-curve Digital Signature Algorithm, RFC 8032)
4. ML-DSA-65 (Module-Lattice Digital Signature Algorithm, FIPS 204)
5. Hybrid ECDSA P-384 + ML-DSA-65 (Dual-Signature Policy)

Each evaluation measures:
- Sign time (ms)
- Verify time (ms)
- Signature size (bytes)
- Public key size (bytes)
- Positive verification status
- Negative tamper rejection status (detecting bit flipped in message or signature)
"""

import time
import os
from typing import Dict, Any, Tuple

from cryptography.hazmat.primitives.asymmetric import ec, rsa, ed25519, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature

from backend.app.crypto.pqc import (
    generate_ml_dsa_65_keypair,
    ml_dsa_65_sign,
    ml_dsa_65_verify
)


# Cached demo keypairs for rapid benchmark execution
_KEY_CACHE = {}


def _get_cached_keys(algorithm: str):
    if algorithm in _KEY_CACHE:
        return _KEY_CACHE[algorithm]

    if algorithm == "ECDSA_P384":
        priv = ec.generate_private_key(ec.SECP384R1())
        pub = priv.public_key()
        _KEY_CACHE[algorithm] = (priv, pub)
    elif algorithm == "RSA_PSS_SHA384":
        priv = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        pub = priv.public_key()
        _KEY_CACHE[algorithm] = (priv, pub)
    elif algorithm == "ED25519":
        priv = ed25519.Ed25519PrivateKey.generate()
        pub = priv.public_key()
        _KEY_CACHE[algorithm] = (priv, pub)
    elif algorithm == "ML_DSA_65":
        pub, priv = generate_ml_dsa_65_keypair()
        _KEY_CACHE[algorithm] = (priv, pub)
    elif algorithm == "HYBRID_ECDSA_ML_DSA":
        ec_priv = ec.generate_private_key(ec.SECP384R1())
        ec_pub = ec_priv.public_key()
        dsa_pub, dsa_priv = generate_ml_dsa_65_keypair()
        _KEY_CACHE[algorithm] = ((ec_priv, dsa_priv), (ec_pub, dsa_pub))

    return _KEY_CACHE[algorithm]


def run_signature_evaluation(algorithm: str, message: bytes = None) -> Dict[str, Any]:
    """
    Executes a complete real signature lifecycle test: key retrieval, signing, positive
    verification, and tamper resistance test (flipping bits).
    """
    if message is None:
        message = b"DeepQShield-Forensic-Manifest-Commitment-Evidence-Verification-Payload"

    keys = _get_cached_keys(algorithm)
    
    t0 = time.perf_counter()
    tampered_msg = bytearray(message)
    tampered_msg[0] ^= 0x01
    tampered_msg = bytes(tampered_msg)

    if algorithm == "ECDSA_P384":
        priv, pub = keys
        # Sign
        t_sign_start = time.perf_counter()
        sig = priv.sign(message, ec.ECDSA(hashes.SHA384()))
        t_sign_end = time.perf_counter()

        # Verify
        t_verify_start = time.perf_counter()
        try:
            pub.verify(sig, message, ec.ECDSA(hashes.SHA384()))
            verified = True
        except Exception:
            verified = False
        t_verify_end = time.perf_counter()

        # Tamper test
        try:
            pub.verify(sig, tampered_msg, ec.ECDSA(hashes.SHA384()))
            tamper_rejected = False
        except Exception:
            tamper_rejected = True

        pub_bytes = pub.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        return {
            "algorithm": "ECDSA P-384 / SHA-384",
            "code": "ECDSA_P384",
            "family": "Elliptic Curve (Weierstrass SECP384R1)",
            "pqc_status": "Classical (Vulnerable to Shor's Algorithm)",
            "security_bits": 192,
            "sign_time_ms": round((t_sign_end - t_sign_start) * 1000, 3),
            "verify_time_ms": round((t_verify_end - t_verify_start) * 1000, 3),
            "signature_size_bytes": len(sig),
            "public_key_size_bytes": len(pub_bytes),
            "verification_status": "PASSED" if verified else "FAILED",
            "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE",
            "signature_sample_hex": sig.hex()[:48] + "...",
            "description": "Standard NIST elliptic curve signature. Extremely compact but not quantum-resistant."
        }

    elif algorithm == "RSA_PSS_SHA384":
        priv, pub = keys
        # Sign
        t_sign_start = time.perf_counter()
        sig = priv.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA384()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA384()
        )
        t_sign_end = time.perf_counter()

        # Verify
        t_verify_start = time.perf_counter()
        try:
            pub.verify(
                sig,
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA384()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA384()
            )
            verified = True
        except Exception:
            verified = False
        t_verify_end = time.perf_counter()

        # Tamper test
        try:
            pub.verify(
                sig,
                tampered_msg,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA384()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA384()
            )
            tamper_rejected = False
        except Exception:
            tamper_rejected = True

        pub_bytes = pub.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        return {
            "algorithm": "RSA-PSS 3072 / SHA-384",
            "code": "RSA_PSS_SHA384",
            "family": "Integer Factorization (RSA)",
            "pqc_status": "Classical (Vulnerable to Shor's Algorithm)",
            "security_bits": 128,
            "sign_time_ms": round((t_sign_end - t_sign_start) * 1000, 3),
            "verify_time_ms": round((t_verify_end - t_verify_start) * 1000, 3),
            "signature_size_bytes": len(sig),
            "public_key_size_bytes": len(pub_bytes),
            "verification_status": "PASSED" if verified else "FAILED",
            "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE",
            "signature_sample_hex": sig.hex()[:48] + "...",
            "description": "Probabilistic Signature Scheme with proven security reduction. Widely accepted in courts."
        }

    elif algorithm == "ED25519":
        priv, pub = keys
        # Sign
        t_sign_start = time.perf_counter()
        sig = priv.sign(message)
        t_sign_end = time.perf_counter()

        # Verify
        t_verify_start = time.perf_counter()
        try:
            pub.verify(sig, message)
            verified = True
        except Exception:
            verified = False
        t_verify_end = time.perf_counter()

        # Tamper test
        try:
            pub.verify(sig, tampered_msg)
            tamper_rejected = False
        except Exception:
            tamper_rejected = True

        pub_bytes = pub.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )

        return {
            "algorithm": "Ed25519 (RFC 8032)",
            "code": "ED25519",
            "family": "Twisted Edwards Curve (Curve25519)",
            "pqc_status": "Classical (Vulnerable to Shor's Algorithm)",
            "security_bits": 128,
            "sign_time_ms": round((t_sign_end - t_sign_start) * 1000, 3),
            "verify_time_ms": round((t_verify_end - t_verify_start) * 1000, 3),
            "signature_size_bytes": len(sig),
            "public_key_size_bytes": len(pub_bytes),
            "verification_status": "PASSED" if verified else "FAILED",
            "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE",
            "signature_sample_hex": sig.hex()[:48] + "...",
            "description": "High-speed modern elliptic curve signature with fixed 64-byte signature size."
        }

    elif algorithm == "ML_DSA_65":
        priv, pub = keys
        # Sign
        t_sign_start = time.perf_counter()
        sig = ml_dsa_65_sign(priv, message)
        t_sign_end = time.perf_counter()

        # Verify
        t_verify_start = time.perf_counter()
        verified = ml_dsa_65_verify(pub, message, sig)
        t_verify_end = time.perf_counter()

        # Tamper test
        tamper_rejected = not ml_dsa_65_verify(pub, tampered_msg, sig)

        return {
            "algorithm": "ML-DSA-65 (Dilithium3, FIPS 204)",
            "code": "ML_DSA_65",
            "family": "Module-Lattice (Module Learning With Errors / SIS)",
            "pqc_status": "Post-Quantum Secure (NIST Category 3)",
            "security_bits": 128,
            "sign_time_ms": round((t_sign_end - t_sign_start) * 1000, 3),
            "verify_time_ms": round((t_verify_end - t_verify_start) * 1000, 3),
            "signature_size_bytes": len(sig),
            "public_key_size_bytes": len(pub),
            "verification_status": "PASSED" if verified else "FAILED",
            "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE",
            "signature_sample_hex": sig.hex()[:48] + "...",
            "description": "Primary NIST standardized post-quantum digital signature algorithm. Immune to Shor's algorithm."
        }

    elif algorithm == "HYBRID_ECDSA_ML_DSA":
        (ec_priv, dsa_priv), (ec_pub, dsa_pub) = keys
        # Sign both
        t_sign_start = time.perf_counter()
        sig_ec = ec_priv.sign(message, ec.ECDSA(hashes.SHA384()))
        sig_dsa = ml_dsa_65_sign(dsa_priv, message)
        t_sign_end = time.perf_counter()

        # Verify both
        t_verify_start = time.perf_counter()
        try:
            ec_pub.verify(sig_ec, message, ec.ECDSA(hashes.SHA384()))
            v_ec = True
        except Exception:
            v_ec = False
        v_dsa = ml_dsa_65_verify(dsa_pub, message, sig_dsa)
        verified = v_ec and v_dsa
        t_verify_end = time.perf_counter()

        # Tamper test (flip bit in message)
        try:
            ec_pub.verify(sig_ec, tampered_msg, ec.ECDSA(hashes.SHA384()))
            t_ec = True
        except Exception:
            t_ec = False
        t_dsa = ml_dsa_65_verify(dsa_pub, tampered_msg, sig_dsa)
        tamper_rejected = (not t_ec) and (not t_dsa)

        total_sig_len = len(sig_ec) + len(sig_dsa)
        ec_pub_len = len(ec_pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo))
        total_pub_len = ec_pub_len + len(dsa_pub)

        return {
            "algorithm": "Hybrid ECDSA P-384 + ML-DSA-65",
            "code": "HYBRID_ECDSA_ML_DSA",
            "family": "Dual Hybrid (ECC Weierstrass + Module Lattice)",
            "pqc_status": "Post-Quantum Secure + Classical Defense-in-Depth",
            "security_bits": 192,
            "sign_time_ms": round((t_sign_end - t_sign_start) * 1000, 3),
            "verify_time_ms": round((t_verify_end - t_verify_start) * 1000, 3),
            "signature_size_bytes": total_sig_len,
            "public_key_size_bytes": total_pub_len,
            "verification_status": "PASSED" if verified else "FAILED",
            "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE",
            "signature_sample_hex": sig_ec.hex()[:24] + "...+" + sig_dsa.hex()[:24] + "...",
            "description": "Dual-signature hybrid policy requiring both classical ECDSA and post-quantum ML-DSA to pass."
        }

    else:
        raise ValueError(f"Unknown signature algorithm: {algorithm}")
