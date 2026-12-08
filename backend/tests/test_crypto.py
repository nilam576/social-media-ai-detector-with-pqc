"""
DeepQShield - Comprehensive Cryptographic Unit & Tamper Resistance Tests
Verifies:
- RFC 8785 Canonical JSON determinism
- Classical Suite (ECDH P-384, ECDSA P-384, HKDF-SHA-384, AES-256-GCM)
- Post-Quantum Suite (ML-KEM-768, ML-DSA-65)
- Hybrid Suite (Combiner KDF & Dual Signature verification)
- Cryptographic Tamper Rejection (Flipped-bit rejection)
- RFC 9474 Blind Signature workflow
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
# Optional pytest integration
try:
    import pytest
except ImportError:
    pytest = None
from backend.app.crypto.canonical_json import canonical_json_bytes, canonical_digest, canonicalize
from backend.app.crypto.classical import (
    generate_ecdh_p384_keypair,
    generate_ecdsa_p384_keypair,
    ecdsa_sign,
    ecdsa_verify,
    ecdh_encapsulate_cek,
    ecdh_decapsulate_cek,
    encrypt_payload,
    decrypt_payload
)
from backend.app.crypto.pqc import (
    generate_ml_kem_768_keypair,
    generate_ml_dsa_65_keypair,
    ml_kem_768_encapsulate_cek,
    ml_kem_768_decapsulate_cek,
    ml_dsa_65_sign,
    ml_dsa_65_verify
)
from backend.app.crypto.hybrid import (
    generate_hybrid_recipient_keypair,
    generate_hybrid_signer_keypair,
    hybrid_encapsulate_cek,
    hybrid_decapsulate_cek,
    hybrid_dual_sign,
    hybrid_dual_verify
)
from backend.app.crypto.blind_signatures import (
    run_rfc9474_blind_signature_pipeline,
    run_textbook_blind_signature_baseline
)


def test_rfc8785_canonical_json():
    # Test key sorting and minimal whitespace
    d1 = {"z": 1, "a": 2, "m": {"b": True, "a": False}}
    d2 = {"a": 2, "m": {"a": False, "b": True}, "z": 1}
    assert canonical_json_bytes(d1) == canonical_json_bytes(d2)
    assert canonical_digest(d1, "sha384") == canonical_digest(d2, "sha384")
    assert canonicalize({"key": "val"}) == '{"key":"val"}'


def test_classical_suite_end_to_end():
    # 1. Key generation
    ecdh_priv, ecdh_pub = generate_ecdh_p384_keypair()
    ecdsa_priv, ecdsa_pub = generate_ecdsa_p384_keypair()

    # 2. CEK encapsulation
    cek = os.urandom(32)
    ephem_pub, wrapped_cek, nonce = ecdh_encapsulate_cek(ecdh_pub, cek)
    decapsulated_cek = ecdh_decapsulate_cek(ecdh_priv, ephem_pub, wrapped_cek, nonce)
    assert cek == decapsulated_cek

    # 3. Payload encryption
    payload = b"DeepQShield Classical Raw Image Payload"
    ct, p_nonce, p_key = encrypt_payload(payload, key=cek)
    decrypted = decrypt_payload(ct, key=decapsulated_cek, nonce=p_nonce)
    assert decrypted == payload

    # 4. Signing & Verification
    msg = b"Evidence Manifest To Sign"
    sig = ecdsa_sign(ecdsa_priv, msg)
    assert ecdsa_verify(ecdsa_pub, msg, sig) is True

    # 5. Tamper test
    tampered_msg = b"Evidence Manifest To Sign (Tampered)"
    assert ecdsa_verify(ecdsa_pub, tampered_msg, sig) is False


def test_pqc_suite_end_to_end():
    # 1. Key generation & FIPS parameter verification
    kem_pub, kem_priv = generate_ml_kem_768_keypair()
    dsa_pub, dsa_priv = generate_ml_dsa_65_keypair()

    assert len(kem_pub) == 1184, f"FIPS 203 ML-KEM-768 public key must be 1184 bytes, got {len(kem_pub)}"
    assert len(kem_priv) == 2400, f"FIPS 203 ML-KEM-768 secret key must be 2400 bytes, got {len(kem_priv)}"
    assert len(dsa_pub) == 1952, f"FIPS 204 ML-DSA-65 public key must be 1952 bytes, got {len(dsa_pub)}"
    assert len(dsa_priv) == 4032, f"FIPS 204 ML-DSA-65 secret key must be 4032 bytes, got {len(dsa_priv)}"

    # 2. KEM CEK encapsulation
    cek = os.urandom(32)
    kem_ct, wrapped_cek, nonce = ml_kem_768_encapsulate_cek(kem_pub, cek)
    assert len(kem_ct) == 1088, f"FIPS 203 ML-KEM-768 ciphertext must be 1088 bytes, got {len(kem_ct)}"
    decapsulated_cek = ml_kem_768_decapsulate_cek(kem_priv, kem_ct, wrapped_cek, nonce)
    assert cek == decapsulated_cek

    # 3. Signatures
    msg = b"Post-Quantum Evidence Commitment"
    sig = ml_dsa_65_sign(dsa_priv, msg)
    assert len(sig) == 3309, f"FIPS 204 ML-DSA-65 signature must be 3309 bytes, got {len(sig)}"
    assert ml_dsa_65_verify(dsa_pub, msg, sig) is True

    # 4. Tamper test
    tampered_msg = b"Post-Quantum Evidence Commitment (Tampered)"
    assert ml_dsa_65_verify(dsa_pub, tampered_msg, sig) is False


def test_hybrid_suite_end_to_end():
    recip_priv, recip_pub = generate_hybrid_recipient_keypair()
    signer_priv, signer_pub = generate_hybrid_signer_keypair()

    # 1. Hybrid KEM encapsulation
    cek = os.urandom(32)
    encap_data, wrapped_cek, nonce = hybrid_encapsulate_cek(recip_pub, cek)
    decapsulated_cek = hybrid_decapsulate_cek(recip_priv, encap_data, wrapped_cek, nonce)
    assert cek == decapsulated_cek

    # 2. Dual signatures
    msg = b"Hybrid Forensic Manifest"
    dual_sigs = hybrid_dual_sign(signer_priv, msg)
    overall, breakdown = hybrid_dual_verify(signer_pub, msg, dual_sigs)
    assert overall is True
    assert breakdown["classical_ecdsa_verified"] is True
    assert breakdown["post_quantum_ml_dsa_verified"] is True

    # 3. Tamper test
    tampered_msg = b"Hybrid Forensic Manifest (Tampered)"
    tampered_overall, _ = hybrid_dual_verify(signer_pub, tampered_msg, dual_sigs)
    assert tampered_overall is False


def test_rfc9474_blind_signatures():
    from backend.app.crypto.blind_signatures import (
        BlindSigningAuthority,
        RSABSSARequester,
        RSABSSAVerifier
    )
    # Test independent components
    authority = BlindSigningAuthority(key_size=3072)
    n, e = authority.get_public_numbers()
    requester = RSABSSARequester(n, e)

    msg = b"Blind Commitment Evidence Record"
    blinded_int, req_state = requester.blind(msg)
    blind_sig_int = authority.blind_sign(blinded_int)
    sig_bytes, unblinded_int = requester.unblind(blind_sig_int, req_state)

    # Standard RSASSA-PSS verifier
    assert RSABSSAVerifier.verify(authority.get_public_key(), msg, sig_bytes) is True
    assert RSABSSAVerifier.verify(authority.get_public_key(), msg + b"_tampered", sig_bytes) is False

    # Pipeline execution
    result = run_rfc9474_blind_signature_pipeline(msg)
    assert result["verification_status"] == "PASSED"
    assert result["tamper_rejection"] == "VERIFIED_REJECTED"
    assert result["stages"]["total_latency_ms"] > 0
    assert result["standard"] == "RFC 9474 (RSABSSA-SHA384-PSS)"

    # Educational baseline
    textbook = run_textbook_blind_signature_baseline(msg)
    assert textbook["is_valid"] is True
    assert "warning" in textbook


def test_archived_key_verification():
    from backend.app.crypto.key_manager import key_manager
    signers = key_manager.get_trusted_ecdsa_signers()
    assert len(signers) >= 1
    pqc_signers = key_manager.get_trusted_ml_dsa_signers()
    assert len(pqc_signers) >= 1


if __name__ == "__main__":
    test_rfc8785_canonical_json()
    print("[PASS] RFC 8785 Canonical JSON test passed")
    test_classical_suite_end_to_end()
    print("[PASS] Classical Suite test passed")
    test_pqc_suite_end_to_end()
    print("[PASS] PQC Suite test passed")
    test_hybrid_suite_end_to_end()
    print("[PASS] Hybrid Suite test passed")
    test_rfc9474_blind_signatures()
    print("[PASS] RFC 9474 Blind Signatures test passed")
    print("\nALL CRYPTOGRAPHIC TESTS PASSED SUCCESSFULLY!")
