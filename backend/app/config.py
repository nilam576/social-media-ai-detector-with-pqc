"""
DeepQShield - Configuration Module
Centralized configuration for models, directories, vault paths, and default security policies.
"""

from pathlib import Path
import os
import torch

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = BASE_DIR / "backend"
DATA_DIR = BASE_DIR / "data"

VAULT_DIR = DATA_DIR / "vault"
KEYS_DIR = DATA_DIR / "keys"
DATASET_DIR = DATA_DIR / "dataset"
TEMP_DIR = DATA_DIR / "temp"

# Ensure all primary data directories exist
for directory in [VAULT_DIR, KEYS_DIR, DATASET_DIR, TEMP_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = f"sqlite:///{DATA_DIR / 'deepqshield.db'}"

# Model Checkpoint Paths
def find_checkpoint(filename: str) -> Path:
    for candidate in [
        BASE_DIR / filename,
        BASE_DIR.parent / filename,
        DATA_DIR / "models" / filename,
        BASE_DIR / "models" / filename
    ]:
        if candidate.exists():
            return candidate
    return BASE_DIR / filename

DEEPQSHIELD_CHECKPOINT = find_checkpoint("deepqshield_tuned_v2_best.pth")
RESNET50_CHECKPOINT = find_checkpoint("resnet50_tuned_run_best.pth")
EFFICIENTNET_CHECKPOINT = find_checkpoint("efficientnet_b4_robust_finetuned.pth")
VIT_CHECKPOINT = find_checkpoint("vit_b16_best_optimized.pth")

# Quantum Artifacts Directory
def find_quantum_dir() -> Path:
    for candidate in [
        DATA_DIR / "models" / "quantum",
        BASE_DIR / "data" / "models" / "quantum",
        BASE_DIR / "models" / "quantum",
        BASE_DIR.parent / "MajorProject" / "Quantum" / "improved_v2",
        BASE_DIR / "quantum_artifacts"
    ]:
        if candidate.exists() and (candidate / "quantum_head_best_state.pth").exists():
            return candidate
    return DATA_DIR / "models" / "quantum"

QUANTUM_DIR = find_quantum_dir()

# Device Configuration
DEFAULT_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Supported Security Modes
SECURITY_MODES = ["automatic", "classical", "pqc", "hybrid"]

# Supported Signature Algorithms
SIGNATURE_ALGORITHMS = [
    "ECDSA_P384",
    "RSA_PSS_SHA384",
    "ED25519",
    "ML_DSA_65",
    "HYBRID_ECDSA_ML_DSA"
]

# Supported Image Extensions
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".jfif", ".tiff"}
MAX_IMAGE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Server Settings
API_PREFIX = "/api/v1"
APP_TITLE = "DeepQShield — AI Forensics & Post-Quantum Evidence Packaging"
APP_VERSION = "2.0.0"
