"""
DeepQShield - Protected Persistent Key Manager
Manages long-lived vault recipient and signing keypairs.
Ensures evidence created today remains decryptable and verifiable after restarts.
Strict separation:
- Private keys stored only in protected local backend directory (data/keys/private/)
- Public keys and fingerprints exposed for verification (data/keys/public/)
- Private keys NEVER exposed to the frontend or public APIs
"""

import os
from pathlib import Path
from typing import Tuple, Dict, Any, Optional

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization

from backend.app.config import KEYS_DIR
from backend.app.crypto.classical import (
    generate_ecdh_p384_keypair,
    generate_ecdsa_p384_keypair,
    export_private_key_pem,
    export_public_key_pem,
    import_private_key_pem,
    import_public_key_pem,
)
from backend.app.crypto.pqc import (
    generate_ml_kem_768_keypair,
    generate_ml_dsa_65_keypair,
    PQC_AVAILABLE
)

PRIVATE_KEYS_DIR = KEYS_DIR / "private"
PUBLIC_KEYS_DIR = KEYS_DIR / "public"
ARCHIVE_KEYS_DIR = KEYS_DIR / "archive"
INVENTORY_FILE = KEYS_DIR / "key_inventory.json"

for d in [PRIVATE_KEYS_DIR, PUBLIC_KEYS_DIR, ARCHIVE_KEYS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


import json
from datetime import datetime, timezone


def compute_kid(raw_bytes: bytes) -> str:
    """Computes a deterministic 16-character hexadecimal Key ID from public key bytes."""
    h = hashes.Hash(hashes.SHA256())
    h.update(raw_bytes)
    return h.finalize().hex()[:16]


class VaultKeyManager:
    """Manages persistent cryptographic identities for the DeepQShield Evidence Vault."""
    
    def __init__(self):
        self.key_version = 1
        self._load_or_generate_classical_keys()
        self._load_or_generate_pqc_keys()
        self._sync_inventory()

    def _load_or_generate_classical_keys(self):
        # 1. Classical ECDH Recipient Key
        ecdh_priv_path = PRIVATE_KEYS_DIR / "vault_ecdh_p384_priv.pem"
        ecdh_pub_path = PUBLIC_KEYS_DIR / "vault_ecdh_p384_pub.pem"
        if ecdh_priv_path.exists() and ecdh_pub_path.exists():
            self.ecdh_priv = import_private_key_pem(ecdh_priv_path.read_text("utf-8"))
            self.ecdh_pub = import_public_key_pem(ecdh_pub_path.read_text("utf-8"))
        else:
            self.ecdh_priv, self.ecdh_pub = generate_ecdh_p384_keypair()
            ecdh_priv_path.write_text(export_private_key_pem(self.ecdh_priv), encoding="utf-8")
            ecdh_pub_path.write_text(export_public_key_pem(self.ecdh_pub), encoding="utf-8")

        # 2. Classical ECDSA Signer Key
        ecdsa_priv_path = PRIVATE_KEYS_DIR / "vault_ecdsa_p384_priv.pem"
        ecdsa_pub_path = PUBLIC_KEYS_DIR / "vault_ecdsa_p384_pub.pem"
        if ecdsa_priv_path.exists() and ecdsa_pub_path.exists():
            self.ecdsa_priv = import_private_key_pem(ecdsa_priv_path.read_text("utf-8"))
            self.ecdsa_pub = import_public_key_pem(ecdsa_pub_path.read_text("utf-8"))
        else:
            self.ecdsa_priv, self.ecdsa_pub = generate_ecdsa_p384_keypair()
            ecdsa_priv_path.write_text(export_private_key_pem(self.ecdsa_priv), encoding="utf-8")
            ecdsa_pub_path.write_text(export_public_key_pem(self.ecdsa_pub), encoding="utf-8")

    def _load_or_generate_pqc_keys(self):
        # 3. PQC ML-KEM-768 Key
        kem_priv_path = PRIVATE_KEYS_DIR / "vault_ml_kem_768_priv.bin"
        kem_pub_path = PUBLIC_KEYS_DIR / "vault_ml_kem_768_pub.bin"
        if kem_priv_path.exists() and kem_pub_path.exists():
            self.ml_kem_priv = kem_priv_path.read_bytes()
            self.ml_kem_pub = kem_pub_path.read_bytes()
        elif PQC_AVAILABLE:
            self.ml_kem_pub, self.ml_kem_priv = generate_ml_kem_768_keypair()
            kem_priv_path.write_bytes(self.ml_kem_priv)
            kem_pub_path.write_bytes(self.ml_kem_pub)
        else:
            self.ml_kem_pub = None
            self.ml_kem_priv = None

        # 4. PQC ML-DSA-65 Key
        dsa_priv_path = PRIVATE_KEYS_DIR / "vault_ml_dsa_65_priv.bin"
        dsa_pub_path = PUBLIC_KEYS_DIR / "vault_ml_dsa_65_pub.bin"
        if dsa_priv_path.exists() and dsa_pub_path.exists():
            self.ml_dsa_priv = dsa_priv_path.read_bytes()
            self.ml_dsa_pub = dsa_pub_path.read_bytes()
        elif PQC_AVAILABLE:
            self.ml_dsa_pub, self.ml_dsa_priv = generate_ml_dsa_65_keypair()
            dsa_priv_path.write_bytes(self.ml_dsa_priv)
            dsa_pub_path.write_bytes(self.ml_dsa_pub)
        else:
            self.ml_dsa_pub = None
            self.ml_dsa_priv = None

    def _sync_inventory(self):
        """Maintains persistent audit inventory of active and retired keys without exposing private material."""
        inventory = {
            "inventory_format": "DeepQShield-KeyInventory-v1",
            "last_updated_utc": datetime.now(timezone.utc).isoformat(),
            "active_version": self.key_version,
            "keys": []
        }
        if INVENTORY_FILE.exists():
            try:
                existing = json.loads(INVENTORY_FILE.read_text("utf-8"))
                inventory["keys"] = existing.get("keys", [])
                inventory["active_version"] = existing.get("active_version", 1)
                self.key_version = inventory["active_version"]
            except Exception:
                pass

        fp = self.get_public_fingerprints()
        active_kids = {k.get("kid") for k in inventory["keys"] if k.get("status") == "active"}

        for k_name, k_info in fp["keys"].items():
            kid = k_info.get("kid")
            if kid and kid not in active_kids:
                inventory["keys"].append({
                    "kid": kid,
                    "slot": k_name,
                    "algorithm": k_info.get("algorithm"),
                    "version": self.key_version,
                    "status": "active",
                    "fingerprint_sha384": k_info.get("fingerprint_sha384"),
                    "created_at_utc": datetime.now(timezone.utc).isoformat()
                })

        INVENTORY_FILE.write_text(json.dumps(inventory, indent=2), encoding="utf-8")

    def rotate_keys(self, reason: str = "scheduled_rotation") -> Dict[str, Any]:
        """
        Safely rotates active cryptographic keys.
        Historical keys are archived in data/keys/archive/ to ensure existing evidence remains decryptable.
        """
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        archive_slot = ARCHIVE_KEYS_DIR / f"v{self.key_version}_{ts}"
        archive_slot.mkdir(parents=True, exist_ok=True)

        # Archive active private & public keys
        for f in PRIVATE_KEYS_DIR.iterdir():
            if f.is_file():
                (archive_slot / f.name).write_bytes(f.read_bytes())
        for f in PUBLIC_KEYS_DIR.iterdir():
            if f.is_file():
                (archive_slot / f.name).write_bytes(f.read_bytes())

        # Update version
        self.key_version += 1

        # Generate fresh classical keys
        self.ecdh_priv, self.ecdh_pub = generate_ecdh_p384_keypair()
        (PRIVATE_KEYS_DIR / "vault_ecdh_p384_priv.pem").write_text(export_private_key_pem(self.ecdh_priv), encoding="utf-8")
        (PUBLIC_KEYS_DIR / "vault_ecdh_p384_pub.pem").write_text(export_public_key_pem(self.ecdh_pub), encoding="utf-8")

        self.ecdsa_priv, self.ecdsa_pub = generate_ecdsa_p384_keypair()
        (PRIVATE_KEYS_DIR / "vault_ecdsa_p384_priv.pem").write_text(export_private_key_pem(self.ecdsa_priv), encoding="utf-8")
        (PUBLIC_KEYS_DIR / "vault_ecdsa_p384_pub.pem").write_text(export_public_key_pem(self.ecdsa_pub), encoding="utf-8")

        # Generate fresh PQC keys if available
        if PQC_AVAILABLE:
            self.ml_kem_pub, self.ml_kem_priv = generate_ml_kem_768_keypair()
            (PRIVATE_KEYS_DIR / "vault_ml_kem_768_priv.bin").write_bytes(self.ml_kem_priv)
            (PUBLIC_KEYS_DIR / "vault_ml_kem_768_pub.bin").write_bytes(self.ml_kem_pub)

            self.ml_dsa_pub, self.ml_dsa_priv = generate_ml_dsa_65_keypair()
            (PRIVATE_KEYS_DIR / "vault_ml_dsa_65_priv.bin").write_bytes(self.ml_dsa_priv)
            (PUBLIC_KEYS_DIR / "vault_ml_dsa_65_pub.bin").write_bytes(self.ml_dsa_pub)

        # Update inventory
        if INVENTORY_FILE.exists():
            try:
                inv = json.loads(INVENTORY_FILE.read_text("utf-8"))
                for k in inv.get("keys", []):
                    if k.get("status") == "active":
                        k["status"] = "retired"
                        k["retired_at_utc"] = datetime.now(timezone.utc).isoformat()
                        k["rotation_reason"] = reason
                inv["active_version"] = self.key_version
                INVENTORY_FILE.write_text(json.dumps(inv, indent=2), encoding="utf-8")
            except Exception:
                pass

        self._sync_inventory()
        return {
            "status": "success",
            "new_version": self.key_version,
            "archive_path": str(archive_slot),
            "rotated_at_utc": datetime.now(timezone.utc).isoformat(),
            "reason": reason
        }

    def get_public_fingerprints(self) -> Dict[str, Any]:
        """Returns safe, public cryptographic identity metadata with deterministic Key IDs (kids)."""
        def sha384_hex(b: bytes) -> str:
            h = hashes.Hash(hashes.SHA384())
            h.update(b)
            return h.finalize().hex()

        ecdh_pub_der = self.ecdh_pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        ecdsa_pub_der = self.ecdsa_pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)

        keys_dict = {
            "classical_ecdh_p384": {
                "kid": compute_kid(ecdh_pub_der),
                "version": self.key_version,
                "algorithm": "ECDH (SECP384R1)",
                "fingerprint_sha384": sha384_hex(ecdh_pub_der),
                "public_key_pem": export_public_key_pem(self.ecdh_pub)
            },
            "classical_ecdsa_p384": {
                "kid": compute_kid(ecdsa_pub_der),
                "version": self.key_version,
                "algorithm": "ECDSA (SECP384R1 / SHA-384)",
                "fingerprint_sha384": sha384_hex(ecdsa_pub_der),
                "public_key_pem": export_public_key_pem(self.ecdsa_pub)
            }
        }

        if self.ml_kem_pub is not None:
            keys_dict["post_quantum_ml_kem_768"] = {
                "kid": compute_kid(self.ml_kem_pub),
                "version": self.key_version,
                "status": "active",
                "algorithm": "ML-KEM-768 (Kyber768, FIPS 203)",
                "fingerprint_sha384": sha384_hex(self.ml_kem_pub),
                "public_key_hex": self.ml_kem_pub.hex()[:64] + "...",
                "full_public_key_hex": self.ml_kem_pub.hex(),
                "public_key_bytes": len(self.ml_kem_pub)
            }
        else:
            keys_dict["post_quantum_ml_kem_768"] = {
                "status": "unavailable",
                "algorithm": "ML-KEM-768 (Kyber768, FIPS 203) [Unavailable]"
            }

        if self.ml_dsa_pub is not None:
            keys_dict["post_quantum_ml_dsa_65"] = {
                "kid": compute_kid(self.ml_dsa_pub),
                "version": self.key_version,
                "status": "active",
                "algorithm": "ML-DSA-65 (Dilithium3, FIPS 204)",
                "fingerprint_sha384": sha384_hex(self.ml_dsa_pub),
                "public_key_hex": self.ml_dsa_pub.hex()[:64] + "...",
                "full_public_key_hex": self.ml_dsa_pub.hex(),
                "public_key_bytes": len(self.ml_dsa_pub)
            }
        else:
            keys_dict["post_quantum_ml_dsa_65"] = {
                "status": "unavailable",
                "algorithm": "ML-DSA-65 (Dilithium3, FIPS 204) [Unavailable]"
            }

        return {
            "vault_identity": "DeepQShield-Autonomous-Evidence-Vault",
            "active_version": self.key_version,
            "keys": keys_dict
        }

    def get_trusted_ecdsa_signers(self):
        """Returns active ECDSA public key followed by all archived public keys."""
        signers = [self.ecdsa_pub]
        for v_dir in sorted(ARCHIVE_KEYS_DIR.glob("v*"), reverse=True):
            pem_path = v_dir / "vault_ecdsa_p384_pub.pem"
            if pem_path.exists():
                try:
                    signers.append(import_public_key_pem(pem_path.read_text("utf-8")))
                except Exception:
                    pass
        return signers

    def get_trusted_ml_dsa_signers(self):
        """Returns active ML-DSA public key followed by all archived public keys."""
        signers = [self.ml_dsa_pub] if self.ml_dsa_pub else []
        for v_dir in sorted(ARCHIVE_KEYS_DIR.glob("v*"), reverse=True):
            bin_path = v_dir / "vault_ml_dsa_65_pub.bin"
            if bin_path.exists():
                try:
                    signers.append(bin_path.read_bytes())
                except Exception:
                    pass
        return signers

    def get_all_ecdh_private_keys(self):
        """Returns active ECDH private key followed by archived private keys."""
        keys = [self.ecdh_priv]
        for v_dir in sorted(ARCHIVE_KEYS_DIR.glob("v*"), reverse=True):
            pem_path = v_dir / "vault_ecdh_p384_priv.pem"
            if pem_path.exists():
                try:
                    keys.append(import_private_key_pem(pem_path.read_text("utf-8")))
                except Exception:
                    pass
        return keys

    def get_all_ml_kem_private_keys(self):
        """Returns active ML-KEM private key followed by archived private keys."""
        keys = [self.ml_kem_priv] if self.ml_kem_priv else []
        for v_dir in sorted(ARCHIVE_KEYS_DIR.glob("v*"), reverse=True):
            bin_path = v_dir / "vault_ml_kem_768_priv.bin"
            if bin_path.exists():
                try:
                    keys.append(bin_path.read_bytes())
                except Exception:
                    pass
        return keys



# Singleton instance
key_manager = VaultKeyManager()

