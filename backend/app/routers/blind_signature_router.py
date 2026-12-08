"""
DeepQShield - RFC 9474 Blind Signature Lab API Router
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any

from backend.app.crypto.blind_signatures import (
    run_rfc9474_blind_signature_pipeline,
    run_textbook_blind_signature_baseline,
    get_authority_public_pem,
    _AUTHORITY
)

router = APIRouter(prefix="/blind-signatures", tags=["Blind Signature Lab"])


class BlindSigRequest(BaseModel):
    commitment_text: str = "DeepQShield-Autonomous-Evidence-Canonical-Commitment-001"


@router.post("/execute", response_model=Dict[str, Any])
def execute_rfc9474_blind_signature(req: BlindSigRequest):
    """
    Executes standard RFC 9474 RSABSSA-SHA384-PSS blind signature workflow.
    Breaks down timing for: Commitment -> Blind -> Authority Sign -> Unblind -> Verify.
    """
    msg_bytes = req.commitment_text.encode("utf-8")
    return run_rfc9474_blind_signature_pipeline(msg_bytes)


@router.post("/textbook-baseline", response_model=Dict[str, Any])
def execute_textbook_baseline(req: BlindSigRequest):
    """
    Educational Baseline: Textbook RSA Blinding without PSS padding.
    Explicitly labeled as vulnerable to multiplicative forgery.
    """
    msg_bytes = req.commitment_text.encode("utf-8")
    return run_textbook_blind_signature_baseline(msg_bytes)


@router.get("/authority-info")
def get_authority_information():
    """Returns independent signing authority parameters and public key."""
    n, e = _AUTHORITY.get_public_numbers()
    return {
        "authority_name": _AUTHORITY.name,
        "key_size_bits": 3072,
        "public_exponent": e,
        "modulus_length_bytes": (n.bit_length() + 7) // 8,
        "public_key_pem": get_authority_public_pem()
    }
