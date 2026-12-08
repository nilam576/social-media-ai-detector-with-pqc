"""
DeepQShield - Digital Signature Lab API Router
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Any

from backend.app.crypto.signatures import run_signature_evaluation

router = APIRouter(prefix="/signature-lab", tags=["Digital Signature Lab"])


class CustomSignatureEvalRequest(BaseModel):
    message: str


@router.get("/evaluate", response_model=List[Dict[str, Any]])
def evaluate_all_signatures():
    """
    Evaluates all 5 supported digital signature techniques:
    1. ECDSA P-384
    2. RSA-PSS 3072
    3. Ed25519
    4. ML-DSA-65 (FIPS 204)
    5. Hybrid ECDSA + ML-DSA
    Measures real execution time, signature size, public key size, verification, and tamper rejection.
    """
    algorithms = ["ECDSA_P384", "RSA_PSS_SHA384", "ED25519", "ML_DSA_65", "HYBRID_ECDSA_ML_DSA"]
    return [run_signature_evaluation(algo) for algo in algorithms]


@router.post("/evaluate-custom")
def evaluate_custom_payload(req: CustomSignatureEvalRequest):
    """Evaluates all 5 signature techniques against custom user-provided commitment bytes."""
    msg_bytes = req.message.encode("utf-8")
    algorithms = ["ECDSA_P384", "RSA_PSS_SHA384", "ED25519", "ML_DSA_65", "HYBRID_ECDSA_ML_DSA"]
    return [run_signature_evaluation(algo, message=msg_bytes) for algo in algorithms]
