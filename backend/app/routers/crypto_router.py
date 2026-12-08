"""
DeepQShield - Cryptographic Policy & Key Management API Router
"""

from fastapi import APIRouter
from typing import Dict, Any

from backend.app.crypto.policy_engine import evaluate_security_policy, PolicyInput, PolicyRecommendation
from backend.app.crypto.key_manager import key_manager
from backend.app.crypto.pqc import get_pqc_backend_info

router = APIRouter(prefix="/crypto", tags=["Cryptographic Services"])


@router.post("/recommend", response_model=PolicyRecommendation)
def recommend_security_policy(policy_input: PolicyInput):
    """
    Evaluates multi-factor constraints (confidentiality horizon, verifier capabilities,
    package size limits, and compliance mandates) and returns recommended security mode with rationale.
    """
    return evaluate_security_policy(policy_input)


@router.get("/keys")
def get_public_identity_keys():
    """
    Returns public key fingerprints, algorithms, and certificates.
    Private keys are strictly guarded and never exposed.
    """
    fp = key_manager.get_public_fingerprints()
    k = fp.get("keys", {})
    return {
        "vault_keys": fp,
        "pqc_runtime_status": get_pqc_backend_info(),
        "ecdh_p384_pem": k.get("classical_ecdh_p384", {}).get("public_key_pem", ""),
        "ecdsa_p384_pem": k.get("classical_ecdsa_p384", {}).get("public_key_pem", ""),
        "ml_kem_768_public_key_hex": k.get("post_quantum_ml_kem_768", {}).get("public_key_hex", ""),
        "ml_dsa_65_public_key_hex": k.get("post_quantum_ml_dsa_65", {}).get("public_key_hex", "")
    }
