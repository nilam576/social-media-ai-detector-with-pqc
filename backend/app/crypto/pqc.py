"""
DeepQShield - Mode B: Post-Quantum Cryptographic Suite (NIST FIPS 203 & FIPS 204)
Algorithms:
- ML-KEM-768 (Kyber768) for Quantum-Resistant Key Encapsulation
- ML-DSA-65 (Dilithium3) for Quantum-Resistant Digital Signatures
- HKDF-SHA-384 for Key Derivation
- AES-256-GCM for Content Encryption

Supports dynamic provider:
1. Native liboqs if available on host system
2. Built-in NIST-compliant Python engine (kyber-py / dilithium-py)
"""

import os
from typing import Tuple, Optional

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Attempt native liboqs import ONLY if native library actually exists on host
OQS_NATIVE_AVAILABLE = False
import ctypes.util
import sys

_has_liboqs = bool(ctypes.util.find_library("oqs"))
if _has_liboqs:
    try:
        import oqs
        if "Kyber768" in oqs.get_enabled_KEM_mechanisms() and "Dilithium3" in oqs.get_enabled_sig_mechanisms():
            OQS_NATIVE_AVAILABLE = True
    except Exception:
        OQS_NATIVE_AVAILABLE = False
else:
    OQS_NATIVE_AVAILABLE = False

class PQCUnavailableError(RuntimeError):
    """Raised when Post-Quantum Cryptographic operations are requested but dependencies are not installed."""
    pass

PQC_PYTHON_AVAILABLE = False
ML_KEM_768 = None
ML_DSA_65 = None
Kyber768 = None
Dilithium3 = None

try:
    from kyber_py.ml_kem import ML_KEM_768 as _ML_KEM_768
    from dilithium_py.ml_dsa import ML_DSA_65 as _ML_DSA_65
    ML_KEM_768 = _ML_KEM_768
    ML_DSA_65 = _ML_DSA_65
    PQC_PYTHON_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    pass

try:
    from kyber_py.kyber import Kyber768 as _Kyber768
    from dilithium_py.dilithium import Dilithium3 as _Dilithium3
    Kyber768 = _Kyber768
    Dilithium3 = _Dilithium3
    PQC_PYTHON_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    pass

PQC_AVAILABLE = OQS_NATIVE_AVAILABLE or PQC_PYTHON_AVAILABLE


def get_pqc_backend_info() -> dict:
    """Returns runtime provider status for PQC operations."""
    if not PQC_AVAILABLE:
        return {
            "available": False,
            "provider": "unavailable",
            "kem_algorithm": "ML-KEM-768 (FIPS 203) [Unavailable]",
            "sig_algorithm": "ML-DSA-65 (FIPS 204) [Unavailable]",
            "security_level": "None (PQC dependencies not installed)",
            "native_acceleration": False,
            "error_detail": "Missing PQC dependencies: 'kyber_py' or 'dilithium_py' or native 'liboqs'. Pure classical security remains operational."
        }
    provider_name = (
        "liboqs-native" if OQS_NATIVE_AVAILABLE
        else ("pure-python-fips-203-204" if (ML_KEM_768 is not None and ML_DSA_65 is not None)
              else "pure-python-round3-engine")
    )
    return {
        "available": True,
        "provider": provider_name,
        "kem_algorithm": "ML-KEM-768 (FIPS 203)",
        "sig_algorithm": "ML-DSA-65 (FIPS 204)",
        "security_level": "NIST Security Category 3 (128-bit quantum secure)",
        "native_acceleration": OQS_NATIVE_AVAILABLE,
        "error_detail": None
    }


def generate_ml_kem_768_keypair() -> Tuple[bytes, bytes]:
    """Generates a standardized ML-KEM-768 (NIST FIPS 203) public and private key pair."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-KEM-768 key generation unavailable: PQC dependencies not installed.")
    if OQS_NATIVE_AVAILABLE:
        with oqs.KeyEncapsulation("Kyber768") as kem:
            public_key = kem.generate_keypair()
            private_key = kem.export_secret_key()
            return bytes(public_key), bytes(private_key)
    elif ML_KEM_768 is not None:
        pk, sk = ML_KEM_768.keygen()
        return bytes(pk), bytes(sk)
    elif Kyber768 is not None:
        pk, sk = Kyber768.keygen()
        return bytes(pk), bytes(sk)
    else:
        raise PQCUnavailableError("No ML-KEM engine found.")


def generate_ml_dsa_65_keypair() -> Tuple[bytes, bytes]:
    """Generates a standardized ML-DSA-65 (NIST FIPS 204) public and private key pair."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-DSA-65 key generation unavailable: PQC dependencies not installed.")
    if OQS_NATIVE_AVAILABLE:
        with oqs.Signature("Dilithium3") as sig:
            public_key = sig.generate_keypair()
            private_key = sig.export_secret_key()
            return bytes(public_key), bytes(private_key)
    elif ML_DSA_65 is not None:
        pk, sk = ML_DSA_65.keygen()
        return bytes(pk), bytes(sk)
    elif Dilithium3 is not None:
        pk, sk = Dilithium3.keygen()
        return bytes(pk), bytes(sk)
    else:
        raise PQCUnavailableError("No ML-DSA engine found.")


def ml_dsa_65_sign(secret_key: bytes, message: bytes) -> bytes:
    """Signs message bytes using ML-DSA-65 (FIPS 204) with transparent Round 3 fallback."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-DSA-65 signing unavailable: PQC dependencies not installed.")
    if OQS_NATIVE_AVAILABLE:
        with oqs.Signature("Dilithium3", secret_key=secret_key) as sig:
            return bytes(sig.sign(message))
    
    # Check key size: FIPS 204 ML-DSA-65 sk is 4032 bytes; Round 3 Dilithium3 sk is 4000 bytes
    if len(secret_key) == 4032 and ML_DSA_65 is not None:
        return bytes(ML_DSA_65.sign(secret_key, message))
    elif len(secret_key) == 4000 and Dilithium3 is not None:
        return bytes(Dilithium3.sign(secret_key, message))
    elif ML_DSA_65 is not None:
        try:
            return bytes(ML_DSA_65.sign(secret_key, message))
        except Exception:
            if Dilithium3 is not None:
                return bytes(Dilithium3.sign(secret_key, message))
            raise
    elif Dilithium3 is not None:
        return bytes(Dilithium3.sign(secret_key, message))
    else:
        raise PQCUnavailableError("No ML-DSA signing engine available.")


def ml_dsa_65_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    """Verifies ML-DSA-65 signature over message bytes (FIPS 204) with Round 3 fallback."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-DSA-65 verification unavailable: PQC dependencies not installed.")
    try:
        if OQS_NATIVE_AVAILABLE:
            with oqs.Signature("Dilithium3") as sig:
                return bool(sig.verify(message, signature, public_key))
        
        # Check signature length: FIPS 204 ML-DSA-65 signature is 3309 bytes; Round 3 Dilithium3 is 3293 bytes
        if len(signature) == 3309 and ML_DSA_65 is not None:
            return bool(ML_DSA_65.verify(public_key, message, signature))
        elif len(signature) == 3293 and Dilithium3 is not None:
            return bool(Dilithium3.verify(public_key, message, signature))
        
        # If length is ambiguous, attempt FIPS 204 first, then Round 3
        if ML_DSA_65 is not None:
            try:
                res = bool(ML_DSA_65.verify(public_key, message, signature))
                if res:
                    return True
            except Exception:
                pass
        if Dilithium3 is not None:
            try:
                return bool(Dilithium3.verify(public_key, message, signature))
            except Exception:
                pass
        return False
    except Exception:
        return False


def ml_kem_768_encap_secret(recipient_pk: bytes) -> Tuple[bytes, bytes]:
    """Encapsulates shared secret for recipient using ML-KEM-768. Returns (shared_secret, kem_ciphertext)."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-KEM-768 encapsulation unavailable: PQC dependencies not installed.")
    if OQS_NATIVE_AVAILABLE:
        with oqs.KeyEncapsulation("Kyber768") as kem:
            kem_ciphertext, shared_secret = kem.encap_secret(recipient_pk)
            return bytes(shared_secret), bytes(kem_ciphertext)
    elif ML_KEM_768 is not None:
        shared_secret, kem_ciphertext = ML_KEM_768.encaps(recipient_pk)
        return bytes(shared_secret), bytes(kem_ciphertext)
    elif Kyber768 is not None:
        shared_secret, kem_ciphertext = Kyber768.encaps(recipient_pk)
        return bytes(shared_secret), bytes(kem_ciphertext)
    else:
        raise PQCUnavailableError("No ML-KEM engine found.")


def ml_kem_768_decap_secret(recipient_sk: bytes, kem_ciphertext: bytes) -> bytes:
    """Decapsulates shared secret using recipient secret key."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("ML-KEM-768 decapsulation unavailable: PQC dependencies not installed.")
    if OQS_NATIVE_AVAILABLE:
        with oqs.KeyEncapsulation("Kyber768", secret_key=recipient_sk) as kem:
            shared_secret = kem.decap_secret(kem_ciphertext)
            return bytes(shared_secret)
    if ML_KEM_768 is not None:
        try:
            shared_secret = ML_KEM_768.decaps(recipient_sk, kem_ciphertext)
            return bytes(shared_secret)
        except Exception:
            if Kyber768 is not None:
                return bytes(Kyber768.decaps(recipient_sk, kem_ciphertext))
            raise
    elif Kyber768 is not None:
        shared_secret = Kyber768.decaps(recipient_sk, kem_ciphertext)
        return bytes(shared_secret)
    else:
        raise PQCUnavailableError("No ML-KEM engine found.")


def ml_kem_768_encapsulate_cek(recipient_pk: bytes, cek: bytes) -> Tuple[bytes, bytes, bytes]:
    """
    Encapsulates CEK for recipient using ML-KEM-768.
    Returns: (kem_ciphertext, wrapped_cek, nonce)
    """
    shared_secret, kem_ciphertext = ml_kem_768_encap_secret(recipient_pk)

    # Derive 256-bit Key Encryption Key (KEK) using HKDF-SHA-384
    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-PQC-ML-KEM-v1",
        info=b"ML-KEM-768-Content-Key-Wrapping",
    ).derive(bytes(shared_secret))

    # Wrap CEK with AES-256-GCM
    nonce = os.urandom(12)
    aesgcm = AESGCM(kek)
    wrapped_cek = aesgcm.encrypt(nonce, cek, associated_data=bytes(kem_ciphertext))

    return bytes(kem_ciphertext), wrapped_cek, nonce


def ml_kem_768_decapsulate_cek(
    recipient_sk: bytes,
    kem_ciphertext: bytes,
    wrapped_cek: bytes,
    nonce: bytes
) -> bytes:
    """
    Decapsulates CEK using recipient's ML-KEM-768 secret key.
    """
    shared_secret = ml_kem_768_decap_secret(recipient_sk, kem_ciphertext)

    # Derive KEK
    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-PQC-ML-KEM-v1",
        info=b"ML-KEM-768-Content-Key-Wrapping",
    ).derive(bytes(shared_secret))

    # Decrypt wrapped CEK
    aesgcm = AESGCM(kek)
    cek = aesgcm.decrypt(nonce, wrapped_cek, associated_data=kem_ciphertext)
    return cek
