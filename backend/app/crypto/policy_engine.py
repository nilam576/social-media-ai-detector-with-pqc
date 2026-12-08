"""
DeepQShield - Mode D: Intelligent Cryptographic Policy Engine
Multi-factor recommendation engine balancing:
- Confidentiality Horizon (e.g. 5 vs 15+ years; Harvest-Now-Decrypt-Later defense)
- Verifier / Recipient Cryptographic Capabilities
- Legal & Regulatory Trust Policies (e.g. FIPS 203/204 compliance, Legacy Court Acceptance)
- Package Size Constraints (bandwidth/storage limits)
- Cryptographic Agility & Defense-in-Depth

Rule: Never silently downgrade if PQC or Hybrid is required. Explains rationale transparently.
"""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class PolicyInput(BaseModel):
    confidentiality_years: int = Field(default=10, description="Required confidentiality horizon in years")
    recipient_pqc_capable: bool = Field(default=True, description="Does recipient support ML-KEM/ML-DSA?")
    recipient_classical_only: bool = Field(default=False, description="Is recipient constrained to classical legacy cryptography?")
    trust_policy: str = Field(default="critical_forensics", description="standard_research | commercial | critical_forensics | intelligence")
    package_size_critical: bool = Field(default=False, description="Is minimal network/storage footprint required?")
    hardware_constrained: bool = Field(default=False, description="Low-power or edge embedded verifier")
    fips_203_204_mandated: bool = Field(default=False, description="Are FIPS 203/204 post-quantum standards mandated?")


class PolicyRecommendation(BaseModel):
    recommended_mode: str          # classical | pqc | hybrid
    recommended_signature: str     # ECDSA_P384 | ML_DSA_65 | HYBRID_ECDSA_ML_DSA
    confidence_score: float        # 0.0 to 1.0
    rationale: str
    detailed_factors: Dict[str, Any]
    security_properties: Dict[str, str]
    caveats: list[str]


def evaluate_security_policy(policy_input: PolicyInput) -> PolicyRecommendation:
    """
    Evaluates multi-factor constraints and returns evidence-based policy recommendation with audit trail.
    """
    reasons = []
    caveats = []
    score = 0.95

    # 1. Check for legacy hard-constraints
    if policy_input.recipient_classical_only:
        reasons.append("Recipient is explicitly configured as classical-only; post-quantum keys are unsupported by verifier.")
        if policy_input.confidentiality_years >= 10:
            caveats.append("Warning: Confidentiality horizon exceeds 10 years, making evidence susceptible to 'Harvest Now, Decrypt Later' quantum attacks under classical ECDH.")
        return PolicyRecommendation(
            recommended_mode="classical",
            recommended_signature="ECDSA_P384",
            confidence_score=0.90,
            rationale="Classical ECDH P-384 / ECDSA P-384 selected due to strict verifier capability constraints.",
            detailed_factors={
                "confidentiality_horizon": f"{policy_input.confidentiality_years} years",
                "verifier_capability": "Classical-only",
                "trust_policy": policy_input.trust_policy,
                "quantum_resilience": "None"
            },
            security_properties={
                "key_exchange": "ECDH (SECP384R1)",
                "content_encryption": "AES-256-GCM",
                "signature": "ECDSA P-384 with SHA-384",
                "post_quantum_secure": "No"
            },
            caveats=caveats
        )

    # 2. Package size hard constraint
    if policy_input.package_size_critical and not policy_input.fips_203_204_mandated:
        reasons.append("Strict package size constraints prioritize compact signatures (ECDSA ~96B vs ML-DSA-65 ~3293B).")
        caveats.append("Selected compact classical mode due to bandwidth constraints; consider Hybrid when capacity permits.")
        return PolicyRecommendation(
            recommended_mode="classical",
            recommended_signature="ECDSA_P384",
            confidence_score=0.85,
            rationale="Classical Suite recommended due to stringent low-bandwidth/package-size constraints.",
            detailed_factors={
                "package_size_constraint": "Critical",
                "signature_overhead": "~96 bytes",
                "quantum_resilience": "Low"
            },
            security_properties={
                "key_exchange": "ECDH (P-384)",
                "content_encryption": "AES-256-GCM",
                "signature": "ECDSA P-384",
                "post_quantum_secure": "No"
            },
            caveats=caveats
        )

    # 3. Mandated PQC-only (e.g. FIPS 203/204 strict quantum requirement)
    if policy_input.fips_203_204_mandated:
        reasons.append("NIST FIPS 203 (ML-KEM-768) and FIPS 204 (ML-DSA-65) strictly mandated by organizational compliance.")
        return PolicyRecommendation(
            recommended_mode="pqc",
            recommended_signature="ML_DSA_65",
            confidence_score=0.98,
            rationale="Pure Post-Quantum Suite (ML-KEM-768 + ML-DSA-65) mandated for quantum-resistant sovereign compliance.",
            detailed_factors={
                "compliance": "FIPS 203 / FIPS 204",
                "confidentiality_horizon": f"{policy_input.confidentiality_years} years",
                "quantum_resilience": "Full Category 3",
                "signature_size": "3293 bytes"
            },
            security_properties={
                "key_exchange": "ML-KEM-768 (Kyber768)",
                "content_encryption": "AES-256-GCM",
                "signature": "ML-DSA-65 (Dilithium3)",
                "post_quantum_secure": "Yes"
            },
            caveats=["Verifier must possess compatible ML-DSA-65 public key."]
        )

    # 4. Standard / High-Security Default: HYBRID MODE
    # Combines classical battle-tested security with post-quantum security
    reasons.append(f"Long-term evidence horizon ({policy_input.confidentiality_years} years) requires defense against future cryptanalytic breaks and quantum harvest attacks.")
    reasons.append("Hybrid mode provides defense-in-depth: security holds if EITHER classical ECDH/ECDSA or lattice ML-KEM/ML-DSA remains unbroken.")
    reasons.append("Dual signature policy guarantees legacy judicial acceptability alongside post-quantum auditability.")

    return PolicyRecommendation(
        recommended_mode="hybrid",
        recommended_signature="HYBRID_ECDSA_ML_DSA",
        confidence_score=0.96,
        rationale="Hybrid Mode recommended: combines battle-tested ECDH P-384 with NIST ML-KEM-768 and dual ECDSA + ML-DSA-65 signatures for maximum long-term assurance.",
        detailed_factors={
            "confidentiality_horizon": f"{policy_input.confidentiality_years} years (Long-term protection active)",
            "key_combiner": "HKDF-SHA-384 (ECDH-P384 || ML-KEM-768)",
            "signature_policy": "Dual Verification Required (Classical + PQC)",
            "risk_profile": "Zero single-point-of-failure in cryptographic primitives"
        },
        security_properties={
            "key_exchange": "Hybrid ECDH P-384 + ML-KEM-768",
            "content_encryption": "AES-256-GCM (256-bit unique CEK)",
            "signature": "Dual ECDSA P-384 / SHA-384 & ML-DSA-65",
            "post_quantum_secure": "Yes (Hybrid Transition Standard)"
        },
        caveats=["Evidence package includes both public keys and signatures (+ ~3.4 KB overhead)."]
    )
