"""
DeepQShield - Database & Persistence Layer
SQLAlchemy models for Model Registry, Investigations, Evidence Vault, Social Connectors, and Benchmarks.
"""

from datetime import datetime, timezone
import json
import uuid
from typing import Any, Dict, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ModelRegistration(Base):
    """Registered AI Image Detection Models."""
    __tablename__ = "model_registry"

    model_id = Column(String(64), primary_key=True)
    name = Column(String(128), nullable=False)
    checkpoint_path = Column(String(512), nullable=False)
    checkpoint_sha384 = Column(String(128), nullable=False)
    architecture_type = Column(String(128), nullable=False)
    required_preprocessing = Column(Text, default="{}")  # JSON string
    label_mapping = Column(Text, default="{}")            # JSON string: {"real": 0, "fake": 1}
    device_compatibility = Column(String(64), default="CPU, CUDA")
    is_available = Column(Boolean, default=True)
    is_loaded = Column(Boolean, default=False)
    supported_formats = Column(String(256), default="JPG, PNG, WEBP, BMP, JFIF")
    validation_accuracy = Column(Float, nullable=True)
    validation_f1 = Column(Float, nullable=True)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=get_utc_now)


class Investigation(Base):
    """Complete record of an end-to-end forensic investigation."""
    __tablename__ = "investigations"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    original_filename = Column(String(256), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    mime_type = Column(String(64), default="image/jpeg")
    sha256 = Column(String(64), nullable=False)
    sha384 = Column(String(96), nullable=False)
    
    # Input source
    source_type = Column(String(32), default="upload")  # upload | dataset | social
    source_url = Column(String(512), nullable=True)
    source_platform = Column(String(64), nullable=True)
    source_metadata = Column(Text, default="{}")        # JSON: EXIF, HTTP headers, etc.

    # AI Model Provenance
    selected_model_id = Column(String(64), nullable=False)
    ai_prediction = Column(String(32), nullable=True)   # Real | AI-Generated
    ai_confidence = Column(Float, nullable=True)
    ai_probabilities = Column(Text, default="{}")       # JSON: {"real": 0.05, "fake": 0.95}
    inference_latency_ms = Column(Float, nullable=True)

    # Cryptographic Security
    security_mode = Column(String(32), nullable=False)  # classical | pqc | hybrid | automatic
    resolved_security_mode = Column(String(32), nullable=True)
    signature_algorithm = Column(String(64), nullable=False)
    policy_recommendation_reason = Column(Text, nullable=True)

    # Vault & Artifact Paths
    status = Column(String(32), default="pending")      # pending | processing | completed | failed
    current_stage = Column(String(64), default="initialized")
    error_message = Column(Text, nullable=True)
    
    encrypted_image_path = Column(String(512), nullable=True)
    encrypted_manifest_path = Column(String(512), nullable=True)
    manifest_raw_path = Column(String(512), nullable=True)
    signature_record_path = Column(String(512), nullable=True)
    blind_signature_path = Column(String(512), nullable=True)
    
    # Cryptographic Artifacts
    encryption_nonce_hex = Column(String(64), nullable=True)
    encryption_tag_hex = Column(String(64), nullable=True)
    wrapped_cek_hex = Column(Text, nullable=True)
    public_key_fingerprint = Column(String(128), nullable=True)

    # Verification State
    is_verified = Column(Boolean, default=False)
    verification_details = Column(Text, default="{}")
    multi_model_results_json = Column(Text, nullable=True)  # JSON: multi-model run results
    image_matching_result_json = Column(Text, nullable=True)  # JSON: image history match result

    created_at = Column(DateTime, default=get_utc_now)
    completed_at = Column(DateTime, nullable=True)


class VaultItem(Base):
    """Secure Evidence Vault Index."""
    __tablename__ = "vault_items"

    evidence_id = Column(String(64), primary_key=True)
    image_filename = Column(String(256), nullable=False)
    source_platform = Column(String(64), default="Local File")
    selected_model = Column(String(128), nullable=False)
    prediction = Column(String(32), nullable=False)
    confidence = Column(Float, nullable=False)
    image_hash_sha384 = Column(String(96), nullable=False)
    security_mode = Column(String(32), nullable=False)
    signature_algorithms = Column(String(128), nullable=False)
    encryption_status = Column(String(32), default="AES-256-GCM")
    verification_status = Column(String(32), default="UNVERIFIED")
    created_at = Column(DateTime, default=get_utc_now)
    enc_image_relpath = Column(String(256), nullable=False)
    enc_manifest_relpath = Column(String(256), nullable=False)


class SocialConnector(Base):
    """Social-media platform connectors."""
    __tablename__ = "social_connectors"

    platform_id = Column(String(32), primary_key=True)
    name = Column(String(64), nullable=False)
    status = Column(String(32), default="disconnected")  # connected | disconnected | setup_required
    auth_type = Column(String(32), default="OAuth 2.0 / API Key")
    client_id = Column(String(128), nullable=True)
    access_token_masked = Column(String(64), nullable=True)
    permissions = Column(String(256), default="Read Public Posts, Inbound Media")
    rate_limit_remaining = Column(Integer, default=100)
    rate_limit_reset = Column(DateTime, nullable=True)
    supported_operations = Column(String(256), default="Fetch Image, Extract Metadata")
    last_sync_time = Column(DateTime, nullable=True)
    error_detail = Column(Text, nullable=True)


class BenchmarkResult(Base):
    """Benchmark measurements for AI and Cryptography."""
    __tablename__ = "benchmark_results"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    category = Column(String(64), nullable=False)  # ai_inference | encryption | signatures | blind_signatures
    name = Column(String(128), nullable=False)
    algorithm = Column(String(64), nullable=False)
    parameters = Column(Text, default="{}")        # JSON
    trials = Column(Integer, default=10)
    warmup_runs = Column(Integer, default=2)
    mean_ms = Column(Float, nullable=False)
    median_ms = Column(Float, nullable=False)
    std_dev_ms = Column(Float, nullable=False)
    min_ms = Column(Float, nullable=False)
    max_ms = Column(Float, nullable=False)
    package_size_bytes = Column(Integer, default=0)
    signature_size_bytes = Column(Integer, default=0)
    public_key_size_bytes = Column(Integer, default=0)
    hardware_env = Column(String(256), default="CPU x86_64")
    created_at = Column(DateTime, default=get_utc_now)


class BlindSignatureSession(Base):
    """RFC 9474 Blind Signature Execution Records."""
    __tablename__ = "blind_signature_sessions"

    session_id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    commitment_hash = Column(String(96), nullable=False)
    blinded_message_hex = Column(Text, nullable=False)
    blind_signature_hex = Column(Text, nullable=True)
    unblinded_signature_hex = Column(Text, nullable=True)
    authority_name = Column(String(128), default="DeepQShield-Autonomous-Root-CA")
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=get_utc_now)


class ImageSimilarityRecord(Base):
    """Perceptual hash index for image history matching."""
    __tablename__ = "image_similarity_records"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    investigation_id = Column(String(64), nullable=False, index=True)
    sha256 = Column(String(64), nullable=False, index=True)
    sha384 = Column(String(96), nullable=False, index=True)
    phash_value = Column(String(64), nullable=True)   # perceptual hash hex
    dhash_value = Column(String(64), nullable=True)   # difference hash hex
    crop_hash_value = Column(Text, nullable=True)     # crop-resistant multi-hash segments
    feature_embedding_json = Column(Text, nullable=True) # deep feature embedding vector
    original_filename = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=get_utc_now)


def apply_schema_migrations():
    """Applies incremental schema migrations using raw SQL ALTER TABLE.
    Safe to call multiple times — each statement is guarded by a try/except.
    """
    from sqlalchemy import text
    migration_statements = [
        "ALTER TABLE investigations ADD COLUMN multi_model_results_json TEXT",
        "ALTER TABLE investigations ADD COLUMN image_matching_result_json TEXT",
        "ALTER TABLE image_similarity_records ADD COLUMN crop_hash_value TEXT",
        "ALTER TABLE image_similarity_records ADD COLUMN feature_embedding_json TEXT",
    ]
    with engine.connect() as conn:
        for stmt in migration_statements:
            try:
                conn.execute(text(stmt))
                conn.commit()
            except Exception:
                # Column already exists or other benign error — skip silently
                pass


def init_db():
    """Create all tables in SQLite and apply incremental migrations."""
    Base.metadata.create_all(bind=engine)
    apply_schema_migrations()


def get_db():
    """FastAPI database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
