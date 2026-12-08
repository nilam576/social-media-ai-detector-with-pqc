"""
DeepQShield - Mode C: Hybrid Classical-Post-Quantum Cryptographic Suite
Construction:
- Hybrid KEM Combiner: Concatenation-based combiner uniting ECDH P-384 and ML-KEM-768 shared secrets:
    Z_combined = Z_ecdh || Z_kem
    Derived KEK = HKDF-SHA-384(
        ikm=Z_combined,
        salt=b"DeepQShield-Hybrid-Salt-v1",
        info=b"DeepQShield-Hybrid-ECDH-P384-ML-KEM-768-v1",
        length=32
    )
- Dual Signature Policy:
    Both ECDSA P-384 / SHA-384 AND ML-DSA-65 (Dilithium3) signatures are generated over
    the exact RFC 8785 Canonical JSON evidence manifest. Both must pass verification.
- Content Encryption: AES-256-GCM with fresh 96-bit nonce.

Specification Reference:
Follows the dual-signature and PRF/HKDF-combiner principles aligned with NIST SP 800-227
(Recommendations for Discrete Logarithm-based and Lattice-based Hybrid Schemes) and
IETF hybrid key exchange design guidelines.
"""

import os
from typing import Tuple, Dict, Any

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backend.app.crypto.classical import (
    generate_ecdh_p384_keypair,
    generate_ecdsa_p384_keypair,
    ecdsa_sign,
    ecdsa_verify
)
from backend.app.crypto.pqc import (
    generate_ml_kem_768_keypair,
    generate_ml_dsa_65_keypair,
    ml_kem_768_encapsulate_cek,
    ml_kem_768_decapsulate_cek,
    ml_kem_768_encap_secret,
    ml_kem_768_decap_secret,
    ml_dsa_65_sign,
    ml_dsa_65_verify,
    PQC_AVAILABLE,
    PQCUnavailableError,
)


def generate_hybrid_recipient_keypair():
    """Generates recipient keypair containing both ECDH P-384 and ML-KEM-768 keys."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("Hybrid recipient keypair generation unavailable: PQC dependencies not installed.")
    ec_priv, ec_pub = generate_ecdh_p384_keypair()
    kem_pub, kem_priv = generate_ml_kem_768_keypair()
    return (ec_priv, kem_priv), (ec_pub, kem_pub)


def generate_hybrid_signer_keypair():
    """Generates signer keypair containing both ECDSA P-384 and ML-DSA-65 keys."""
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("Hybrid signer keypair generation unavailable: PQC dependencies not installed.")
    ecdsa_priv, ecdsa_pub = generate_ecdsa_p384_keypair()
    dsa_pub, dsa_priv = generate_ml_dsa_65_keypair()
    return (ecdsa_priv, dsa_priv), (ecdsa_pub, dsa_pub)


def hybrid_encapsulate_cek(
    recipient_pub: Tuple[ec.EllipticCurvePublicKey, bytes],
    cek: bytes
) -> Tuple[Dict[str, bytes], bytes, bytes]:
    """
    Combines ECDH P-384 and ML-KEM-768 to encapsulate a random 256-bit CEK.
    Returns:
        encap_package: {
            "ephemeral_ecdh_pub": bytes,
            "kem_ciphertext": bytes
        },
        wrapped_cek: bytes,
        nonce: bytes
    """
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("Hybrid CEK encapsulation unavailable: PQC dependencies not installed.")
    ec_pub, kem_pub = recipient_pub

    # 1. Classical ECDH ephemeral exchange
    ephemeral_ec_priv = ec.generate_private_key(ec.SECP384R1())
    ephemeral_ec_pub = ephemeral_ec_priv.public_key()
    ephemeral_ec_pub_bytes = ephemeral_ec_pub.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint
    )
    z_ecdh = ephemeral_ec_priv.exchange(ec.ECDH(), ec_pub)

    # 2. PQC ML-KEM-768 encapsulation
    z_kem, kem_ciphertext = ml_kem_768_encap_secret(kem_pub)

    # 3. Domain-separated Combination
    # Z_combined = Z_ecdh || Z_kem
    z_combined = z_ecdh + bytes(z_kem)

    # 4. Derive Hybrid Key Encryption Key (KEK)
    aad = ephemeral_ec_pub_bytes + bytes(kem_ciphertext)
    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-Hybrid-Salt-v1",
        info=b"DeepQShield-Hybrid-ECDH-P384-ML-KEM-768-v1",
    ).derive(z_combined)

    # 5. Wrap CEK with AES-256-GCM
    nonce = os.urandom(12)
    aesgcm = AESGCM(kek)
    wrapped_cek = aesgcm.encrypt(nonce, cek, associated_data=aad)

    encap_data = {
        "ephemeral_ecdh_pub": ephemeral_ec_pub_bytes,
        "kem_ciphertext": bytes(kem_ciphertext)
    }

    return encap_data, wrapped_cek, nonce


def hybrid_decapsulate_cek(
    recipient_priv: Tuple[ec.EllipticCurvePrivateKey, bytes],
    encap_data: Dict[str, bytes],
    wrapped_cek: bytes,
    nonce: bytes
) -> bytes:
    """
    Decapsulates CEK using both Classical ECDH and Post-Quantum ML-KEM-768 private keys.
    """
    if not PQC_AVAILABLE:
        raise PQCUnavailableError("Hybrid CEK decapsulation unavailable: PQC dependencies not installed.")
    ec_priv, kem_priv = recipient_priv
    ephemeral_ec_pub_bytes = encap_data["ephemeral_ecdh_pub"]
    kem_ciphertext = encap_data["kem_ciphertext"]

    # 1. Classical ECDH decapsulation
    ephemeral_ec_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP384R1(), ephemeral_ec_pub_bytes)
    z_ecdh = ec_priv.exchange(ec.ECDH(), ephemeral_ec_pub)

    # 2. PQC ML-KEM-768 decapsulation
    z_kem = ml_kem_768_decap_secret(kem_priv, kem_ciphertext)

    # 3. Derive Hybrid KEK
    z_combined = z_ecdh + bytes(z_kem)
    aad = ephemeral_ec_pub_bytes + kem_ciphertext
    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-Hybrid-Salt-v1",
        info=b"DeepQShield-Hybrid-ECDH-P384-ML-KEM-768-v1",
    ).derive(z_combined)

    # 4. Decrypt wrapped CEK
    aesgcm = AESGCM(kek)
    cek = aesgcm.decrypt(nonce, wrapped_cek, associated_data=aad)
    return cek


def hybrid_dual_sign(
    signer_priv: Tuple[ec.EllipticCurvePrivateKey, bytes],
    canonical_bytes: bytes
) -> Dict[str, bytes]:
    """Generates dual signatures (ECDSA P-384 + ML-DSA-65) over canonical evidence bytes."""
    ecdsa_priv, dsa_priv = signer_priv
    sig_classical = ecdsa_sign(ecdsa_priv, canonical_bytes)
    sig_pqc = ml_dsa_65_sign(dsa_priv, canonical_bytes)
    return {
        "ecdsa_p384_sha384": sig_classical,
        "ml_dsa_65": sig_pqc
    }


def hybrid_dual_verify(
    signer_pub: Tuple[ec.EllipticCurvePublicKey, bytes],
    canonical_bytes: bytes,
    dual_signatures: Dict[str, bytes]
) -> Tuple[bool, Dict[str, bool]]:
    """
    Verifies both ECDSA P-384 and ML-DSA-65 signatures.
    Returns (overall_verified, {"classical": bool, "pqc": bool}).
    """
    ecdsa_pub, dsa_pub = signer_pub
    v_classical = ecdsa_verify(ecdsa_pub, canonical_bytes, dual_signatures.get("ecdsa_p384_sha384", b""))
    v_pqc = ml_dsa_65_verify(dsa_pub, canonical_bytes, dual_signatures.get("ml_dsa_65", b""))

    overall = v_classical and v_pqc
    return overall, {
        "classical_ecdsa_verified": v_classical,
        "post_quantum_ml_dsa_verified": v_pqc
    }
