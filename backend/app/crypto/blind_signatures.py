"""
DeepQShield - RFC 9474 RSA Blind Signatures with Appendix (RSABSSA)
Standardized RSA Blind Signatures (RFC 9474, RSABSSA-SHA384-PSS)
alongside an explicitly labeled Educational Baseline (Textbook RSA Blinding).

Architecture:
1. RSABSSARequester (Client): Prepares canonical commitment, performs EMSA-PSS encoding,
   samples secret blinding scalar r coprime to N, and blinds the encoded message.
   After receiving the blind signature, computes the unblinded RSASSA-PSS signature.
2. BlindSigningAuthority (Notary): Independent entity holding the 3072-bit RSA private key.
   Computes s' = (blinded_int)^d mod N. Authority NEVER sees the plaintext message,
   the commitment, or the secret blinding factor r.
3. RSABSSAVerifier (Public / Relying Party): Standalone verifier executing standardized
   RSASSA-PSS verification (RFC 8017 / RFC 9474) using SHA-384 and 48-byte salt.

Cryptographic Note:
RSA Blind Signatures provide mathematical privacy and zero-knowledge certification against
classical observers, but are NOT post-quantum secure (vulnerable to Shor's algorithm on quantum computers).
"""

import math
import os
import hashlib
import time
from typing import Dict, Any, Tuple, Optional

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature


def _mgf1(mgf_seed: bytes, mask_len: int, hash_func=hashlib.sha384) -> bytes:
    """RFC 8017 / RFC 9474 Mask Generation Function 1 (MGF1)."""
    h_len = hash_func().digest_size
    t = bytearray()
    for counter in range(math.ceil(mask_len / h_len)):
        c = counter.to_bytes(4, byteorder="big")
        t.extend(hash_func(mgf_seed + c).digest())
    return bytes(t[:mask_len])


def _emsa_pss_encode(m: bytes, em_bits: int, salt: Optional[bytes] = None, hash_func=hashlib.sha384) -> bytes:
    """
    Standard RFC 8017 Section 9.1.1 EMSA-PSS encoding with SHA-384.
    Produces encoded message EM such that OS2IP(EM) is in Z_n and verifiable via RSASSA-PSS.
    """
    h_len = hash_func().digest_size
    s_len = len(salt) if salt is not None else h_len
    if salt is None:
        salt = os.urandom(s_len)
    em_len = math.ceil(em_bits / 8)
    if em_len < h_len + s_len + 2:
        raise ValueError(f"Encoding error: em_len ({em_len}) too small for h_len ({h_len}) and s_len ({s_len})")

    m_hash = hash_func(m).digest()
    m_prime = b"\x00" * 8 + m_hash + salt
    h = hash_func(m_prime).digest()
    ps = b"\x00" * (em_len - s_len - h_len - 2)
    db = ps + b"\x01" + salt
    db_mask = _mgf1(h, em_len - h_len - 1, hash_func=hash_func)
    masked_db = bytes(a ^ b for a, b in zip(db, db_mask))

    # Clear leftmost (8*em_len - em_bits) bits to ensure OS2IP(EM) < 2^em_bits <= N
    zero_bits = 8 * em_len - em_bits
    if zero_bits > 0:
        masked_db = bytes([masked_db[0] & (0xFF >> zero_bits)]) + masked_db[1:]
    return masked_db + h + b"\xbc"


def _modinv(a: int, m: int) -> int:
    """Computes modular inverse a^-1 mod m using C-accelerated pow."""
    return pow(a, -1, m)


def _get_random_coprime(n: int) -> int:
    """Generates random secret blinding factor r in [2, n-1] coprime to n."""
    k_bytes = math.ceil(n.bit_length() / 8)
    while True:
        r = int.from_bytes(os.urandom(k_bytes), byteorder="big") % (n - 2) + 2
        if math.gcd(r, n) == 1:
            return r


class BlindSigningAuthority:
    """
    Independent External Signing Authority / Notary (RFC 9474 Signer Role).
    Holds the RSA private key and executes blind signing without learning message content.
    """
    def __init__(self, key_size: int = 3072):
        self.priv = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
        self.pub = self.priv.public_key()
        self.name = "DeepQShield-Decentralized-Forensic-Authority-01"
        self.n = self.priv.private_numbers().public_numbers.n
        self.e = self.priv.private_numbers().public_numbers.e
        self.d = self.priv.private_numbers().d
        self.key_size_bits = key_size

    def get_public_numbers(self) -> Tuple[int, int]:
        return self.n, self.e

    def get_public_key(self) -> rsa.RSAPublicKey:
        return self.pub

    def get_public_pem(self) -> str:
        return self.pub.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode("utf-8")

    def blind_sign(self, blinded_int: int) -> int:
        """
        Signs the blinded integer: s' = (blinded_int)^d mod n.
        CRITICAL PRIVACY GUARANTEE: The Authority possesses NO information about the
        underlying message M, commitment hash, or blinding factor r.
        """
        if not (0 <= blinded_int < self.n):
            raise ValueError("Blinded integer out of range [0, n-1]")
        return pow(blinded_int, self.d, self.n)


class RSABSSARequester:
    """
    Client / Requester Role (RFC 9474).
    Prepares the message commitment, EMSA-PSS encoding, blinds the request,
    and unblinds the resulting signature.
    """
    def __init__(self, n: int, e: int):
        self.n = n
        self.e = e
        self.k_len = (n.bit_length() + 7) // 8
        self.em_bits = n.bit_length() - 1

    def blind(self, message_bytes: bytes, salt: Optional[bytes] = None) -> Tuple[int, Dict[str, Any]]:
        """
        Executes RSABSSA-SHA384-PSS Blinding:
        1. Encodes message with EMSA-PSS into EM
        2. Converts EM to integer m
        3. Samples random secret r coprime to N
        4. Computes blinded message: m' = (m * r^e) mod N
        """
        if salt is None:
            salt = os.urandom(48)  # 48 bytes matching SHA-384 output length
        
        em = _emsa_pss_encode(message_bytes, self.em_bits, salt=salt, hash_func=hashlib.sha384)
        m_int = int.from_bytes(em, byteorder="big")
        if m_int >= self.n:
            raise ValueError("Encoded message integer exceeds RSA modulus")

        r = _get_random_coprime(self.n)
        r_inv = _modinv(r, self.n)
        r_pow_e = pow(r, self.e, self.n)
        blinded_int = (m_int * r_pow_e) % self.n

        state = {
            "message": message_bytes,
            "salt": salt,
            "r": r,
            "r_inv": r_inv,
            "m_int": m_int,
            "em": em
        }
        return blinded_int, state

    def unblind(self, blind_sig_int: int, state: Dict[str, Any]) -> Tuple[bytes, int]:
        """
        Unblinds authority response:
        s = (s' * r^-1) mod N
        Returns: (unblinded_signature_bytes, s_int)
        """
        r_inv = state["r_inv"]
        unblinded_sig_int = (blind_sig_int * r_inv) % self.n
        sig_bytes = unblinded_sig_int.to_bytes(self.k_len, byteorder="big")
        return sig_bytes, unblinded_sig_int


class RSABSSAVerifier:
    """
    Independent Verifier Role.
    Verifies the unblinded signature using standard RSASSA-PSS verification.
    """
    @staticmethod
    def verify(pub: rsa.RSAPublicKey, message_bytes: bytes, signature_bytes: bytes) -> bool:
        """
        Verifies standard RSASSA-PSS signature over message bytes using SHA-384 and 48-byte salt.
        Interoperable with standard cryptography.hazmat verifier.
        """
        try:
            pub.verify(
                signature_bytes,
                message_bytes,
                padding.PSS(mgf=padding.MGF1(hashes.SHA384()), salt_length=48),
                hashes.SHA384()
            )
            return True
        except (InvalidSignature, ValueError, Exception):
            return False


# Global Authority Instance
_AUTHORITY = BlindSigningAuthority(key_size=3072)


def get_authority_public_pem() -> str:
    """Exports authority public key in PEM format."""
    return _AUTHORITY.get_public_pem()


def run_rfc9474_blind_signature_pipeline(message_bytes: bytes) -> Dict[str, Any]:
    """
    Executes complete standardized RFC 9474 RSABSSA workflow with timing metrics
    and cryptographic separation between Requester and Signer Authority.
    """
    t_start = time.perf_counter()
    n, e = _AUTHORITY.get_public_numbers()
    k_len = (n.bit_length() + 7) // 8

    # Stage 1: Commitment computation
    t0 = time.perf_counter()
    msg_hash = hashlib.sha384(message_bytes).digest()
    t_hash = (time.perf_counter() - t0) * 1000

    # Stage 2: Client EMSA-PSS encoding and blinding
    t0 = time.perf_counter()
    requester = RSABSSARequester(n, e)
    blinded_int, req_state = requester.blind(message_bytes)
    t_blind = (time.perf_counter() - t0) * 1000

    # Stage 3: Signing Authority signs blinded integer (zero-knowledge)
    t0 = time.perf_counter()
    blind_sig_int = _AUTHORITY.blind_sign(blinded_int)
    t_authority_sign = (time.perf_counter() - t0) * 1000

    # Stage 4: Client unblinds signature
    t0 = time.perf_counter()
    sig_bytes, unblinded_sig_int = requester.unblind(blind_sig_int, req_state)
    t_unblind = (time.perf_counter() - t0) * 1000

    # Stage 5: Independent Verification via standard RSASSA-PSS
    t0 = time.perf_counter()
    is_valid = RSABSSAVerifier.verify(_AUTHORITY.get_public_key(), message_bytes, sig_bytes)
    
    # Negative test: Tampered message MUST fail verification
    tampered_bytes = message_bytes + b"_tampered"
    tamper_rejected = not RSABSSAVerifier.verify(_AUTHORITY.get_public_key(), tampered_bytes, sig_bytes)
    t_verify = (time.perf_counter() - t0) * 1000

    t_total = (time.perf_counter() - t_start) * 1000

    return {
        "standard": "RFC 9474 (RSABSSA-SHA384-PSS)",
        "authority_name": _AUTHORITY.name,
        "key_size_bits": _AUTHORITY.key_size_bits,
        "hash_algorithm": "SHA-384",
        "stages": {
            "commitment_generation_ms": round(t_hash, 3),
            "client_blinding_ms": round(t_blind, 3),
            "authority_signing_ms": round(t_authority_sign, 3),
            "client_unblinding_ms": round(t_unblind, 3),
            "verification_ms": round(t_verify, 3),
            "total_latency_ms": round(t_total, 3)
        },
        "artifacts": {
            "canonical_commitment_hex": msg_hash.hex(),
            "blinded_message_preview": hex(blinded_int)[:32] + "...",
            "blind_signature_preview": hex(blind_sig_int)[:32] + "...",
            "unblinded_signature_preview": hex(unblinded_sig_int)[:32] + "...",
            "signature_length_bytes": k_len,
        },
        "privacy_guarantee": "Signing authority signed without learning commitment M or blinding factor r.",
        "pqc_status": "Classical (Vulnerable to Shor's Algorithm - NOT Quantum Resistant)",
        "verification_status": "PASSED" if is_valid else "FAILED",
        "tamper_rejection": "VERIFIED_REJECTED" if tamper_rejected else "VULNERABLE"
    }


def run_textbook_blind_signature_baseline(message_bytes: bytes) -> Dict[str, Any]:
    """
    Educational Baseline: Textbook RSA Blinding without PSS padding.
    Explicitly labeled as an educational baseline with known security weaknesses.
    """
    n, e = _AUTHORITY.get_public_numbers()
    hasher = hashlib.sha256()
    hasher.update(message_bytes)
    digest = hasher.digest()
    m_raw = int.from_bytes(digest, "big") % n

    r = _get_random_coprime(n)
    r_inv = _modinv(r, n)

    # Blind
    blinded = (m_raw * pow(r, e, n)) % n
    # Sign
    blind_sig = _AUTHORITY.blind_sign(blinded)
    # Unblind
    sig = (blind_sig * r_inv) % n
    # Verify
    verified = (pow(sig, e, n) == m_raw)

    return {
        "standard": "Educational Baseline (Textbook RSA Blinding)",
        "warning": "Vulnerable to multiplicative forgery attacks. For educational and comparative purposes only.",
        "is_valid": verified,
        "pqc_status": "Classical (Non-Quantum Resistant)",
        "blinded_preview": hex(blinded)[:24] + "...",
        "unblinded_signature_preview": hex(sig)[:24] + "..."
    }
