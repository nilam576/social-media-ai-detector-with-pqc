"""
DeepQShield - Mode A: Classical Cryptographic Suite
Components:
- ECDH P-384 (NIST SECP384R1) for Key Agreement
- ECDSA P-384 / SHA-384 for Digital Signatures
- HKDF-SHA-384 for Key Derivation
- AES-256-GCM with fresh 96-bit nonces for authenticated encryption
- RFC 3394 Key Wrap / GCM CEK Encapsulation
"""

import os
from typing import Tuple, Dict, Any

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidSignature, InvalidTag


def generate_ecdh_p384_keypair() -> Tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Generates an SECP384R1 private/public keypair."""
    private_key = ec.generate_private_key(ec.SECP384R1())
    return private_key, private_key.public_key()


def generate_ecdsa_p384_keypair() -> Tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
    """Generates an ECDSA SECP384R1 signing keypair."""
    private_key = ec.generate_private_key(ec.SECP384R1())
    return private_key, private_key.public_key()


def export_public_key_pem(public_key: ec.EllipticCurvePublicKey) -> str:
    """Exports EC public key to SubjectPublicKeyInfo PEM string."""
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8")


def export_private_key_pem(private_key: ec.EllipticCurvePrivateKey) -> str:
    """Exports EC private key to PKCS8 PEM string."""
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode("utf-8")


def import_public_key_pem(pem_str: str) -> ec.EllipticCurvePublicKey:
    """Loads EC public key from PEM string."""
    return serialization.load_pem_public_key(pem_str.encode("utf-8"))


def import_private_key_pem(pem_str: str) -> ec.EllipticCurvePrivateKey:
    """Loads EC private key from PEM string."""
    return serialization.load_pem_private_key(pem_str.encode("utf-8"), password=None)


def ecdsa_sign(private_key: ec.EllipticCurvePrivateKey, data: bytes) -> bytes:
    """Signs message bytes using ECDSA P-384 with SHA-384."""
    return private_key.sign(data, ec.ECDSA(hashes.SHA384()))


def ecdsa_verify(public_key: ec.EllipticCurvePublicKey, data: bytes, signature: bytes) -> bool:
    """Verifies ECDSA P-384 signature over message bytes. Returns True if valid, False if rejected."""
    try:
        public_key.verify(signature, data, ec.ECDSA(hashes.SHA384()))
        return True
    except (InvalidSignature, Exception):
        return False


def ecdh_encapsulate_cek(recipient_pubkey: ec.EllipticCurvePublicKey, cek: bytes) -> Tuple[bytes, bytes, bytes]:
    """
    Encapsulates a fresh random 256-bit Content Encryption Key (CEK) for recipient using ECDH P-384.
    Returns:
        (ephemeral_public_key_bytes, wrapped_cek, nonce)
    """
    # Generate ephemeral keypair
    ephemeral_priv = ec.generate_private_key(ec.SECP384R1())
    ephemeral_pub = ephemeral_priv.public_key()
    ephemeral_pub_bytes = ephemeral_pub.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint
    )

    # Perform ECDH
    shared_secret = ephemeral_priv.exchange(ec.ECDH(), recipient_pubkey)

    # Derive 256-bit Key Encryption Key (KEK) using HKDF-SHA-384
    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-Classical-ECDH-v1",
        info=b"Content-Encryption-Key-Wrapping",
    ).derive(shared_secret)

    # Wrap CEK using AES-256-GCM
    nonce = os.urandom(12)
    aesgcm = AESGCM(kek)
    wrapped_cek = aesgcm.encrypt(nonce, cek, associated_data=ephemeral_pub_bytes)

    return ephemeral_pub_bytes, wrapped_cek, nonce


def ecdh_decapsulate_cek(
    recipient_privkey: ec.EllipticCurvePrivateKey,
    ephemeral_pub_bytes: bytes,
    wrapped_cek: bytes,
    nonce: bytes
) -> bytes:
    """
    Decapsulates CEK using recipient's private key and sender's ephemeral public key.
    """
    ephemeral_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP384R1(), ephemeral_pub_bytes)
    shared_secret = recipient_privkey.exchange(ec.ECDH(), ephemeral_pub)

    kek = HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=b"DeepQShield-Classical-ECDH-v1",
        info=b"Content-Encryption-Key-Wrapping",
    ).derive(shared_secret)

    aesgcm = AESGCM(kek)
    cek = aesgcm.decrypt(nonce, wrapped_cek, associated_data=ephemeral_pub_bytes)
    return cek


def encrypt_payload(plaintext: bytes, key: bytes = None) -> Tuple[bytes, bytes, bytes]:
    """
    Encrypts arbitrary byte payload (e.g. image bytes or manifest) using AES-256-GCM.
    Returns: (ciphertext, nonce, key)
    """
    if key is None:
        key = os.urandom(32)  # 256-bit random CEK
    nonce = os.urandom(12)   # 96-bit unique nonce
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data=None)
    return ciphertext, nonce, key


def decrypt_payload(ciphertext: bytes, key: bytes, nonce: bytes) -> bytes:
    """
    Decrypts AES-256-GCM ciphertext using key and nonce.
    Raises InvalidTag if tampered.
    """
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, associated_data=None)
