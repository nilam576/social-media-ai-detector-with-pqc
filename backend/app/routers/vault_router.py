"""
DeepQShield - Evidence Vault API Router
Manages encrypted evidence listings, authorized in-memory decryption,
cryptographic verification, and self-contained evidence export.
"""

import io
import os
import json
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Depends, Response, Header, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db, VaultItem, Investigation
from backend.app.vault.vault_service import EvidenceVaultService, IntegrityError
from backend.app.crypto.key_manager import key_manager, INVENTORY_FILE

router = APIRouter(prefix="/vault", tags=["Evidence Vault"])

DEFAULT_VAULT_AUTH_TOKEN = os.getenv("DEEPQSHIELD_VAULT_TOKEN", "deepqshield-dev-vault-auth-token")


def verify_vault_access(
    x_vault_token: Optional[str] = Header(None, alias="X-Vault-Token"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
    leaked_query_token: Optional[str] = Query(None, alias="token", include_in_schema=False)
) -> bool:
    """
    Enforces authorization on sensitive vault operations (image decryption and raw ZIP export).
    Validates token strictly from 'X-Vault-Token' or 'Authorization: Bearer <token>' headers.
    Prohibits passing sensitive credentials in URL query parameters (OWASP / NIST CWE-598 compliance).
    """
    if leaked_query_token:
        raise HTTPException(
            status_code=400,
            detail="Security Policy Violation: Authorization tokens must not be passed in URL query parameters to prevent leakage in access logs and referrer headers. Use 'X-Vault-Token' or 'Authorization: Bearer' headers instead."
        )

    token = x_vault_token
    if not token and authorization:
        if authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
        else:
            token = authorization.strip()

    configured_token = os.getenv("DEEPQSHIELD_VAULT_TOKEN")

    if configured_token:
        if not token or token != configured_token:
            raise HTTPException(
                status_code=403,
                detail="Forbidden: Valid 'X-Vault-Token' or 'Authorization: Bearer' header required to access private evidence."
            )
    else:
        # Default local dev mode: reject explicitly invalid tokens if supplied
        if token is not None and token not in (DEFAULT_VAULT_AUTH_TOKEN, "bearer-local-dev", ""):
            raise HTTPException(
                status_code=403,
                detail="Forbidden: Invalid vault authorization token provided."
            )
    return True


@router.get("", response_model=List[Dict[str, Any]])
def list_vault_items(db: Session = Depends(get_db)):
    """Lists all encrypted evidence items in the secure vault."""
    items = db.query(VaultItem).order_by(VaultItem.created_at.desc()).all()
    return [
        {
            "evidence_id": item.evidence_id,
            "filename": item.image_filename,
            "source_platform": item.source_platform,
            "model_name": item.selected_model,
            "prediction": item.prediction,
            "confidence": item.confidence,
            "image_hash_sha384": item.image_hash_sha384,
            "security_mode": item.security_mode,
            "signature_algorithms": item.signature_algorithms,
            "encryption_status": item.encryption_status,
            "verification_status": item.verification_status,
            "created_at": item.created_at.isoformat() if item.created_at else None
        }
        for item in items
    ]


@router.get("/{evidence_id}")
def get_vault_item_details(evidence_id: str, db: Session = Depends(get_db)):
    """Retrieves detailed record and manifest for a specific vault item."""
    item = db.query(VaultItem).filter(VaultItem.evidence_id == evidence_id).first()
    if not item:
        raise HTTPException(status_code=404, detail=f"Evidence '{evidence_id}' not found in vault.")

    return {
        "evidence_id": item.evidence_id,
        "filename": item.image_filename,
        "source_platform": item.source_platform,
        "model_name": item.selected_model,
        "prediction": item.prediction,
        "confidence": item.confidence,
        "image_hash_sha384": item.image_hash_sha384,
        "security_mode": item.security_mode,
        "signature_algorithms": item.signature_algorithms,
        "encryption_status": item.encryption_status,
        "verification_status": item.verification_status,
        "created_at": item.created_at.isoformat() if item.created_at else None
    }


@router.delete("/{evidence_id}")
def delete_vault_item(evidence_id: str, db: Session = Depends(get_db)):
    """
    Deletes a specific evidence record from the vault, investigation history,
    image similarity index, and physical disk storage.
    """
    import shutil
    from backend.app.config import VAULT_DIR
    from backend.app.database import ImageSimilarityRecord

    item = db.query(VaultItem).filter(VaultItem.evidence_id == evidence_id).first()
    inv = db.query(Investigation).filter(Investigation.id == evidence_id).first()

    if not item and not inv:
        raise HTTPException(status_code=404, detail=f"Evidence item '{evidence_id}' not found.")

    db.query(VaultItem).filter(VaultItem.evidence_id == evidence_id).delete()
    db.query(Investigation).filter(Investigation.id == evidence_id).delete()
    db.query(ImageSimilarityRecord).filter(ImageSimilarityRecord.investigation_id == evidence_id).delete()
    db.commit()

    target_dir = VAULT_DIR / evidence_id
    if target_dir.exists():
        shutil.rmtree(target_dir, ignore_errors=True)

    return {"success": True, "deleted_id": evidence_id, "message": "Evidence record successfully deleted."}


@router.delete("")
def clear_all_vault_items(db: Session = Depends(get_db)):
    """
    Purges all evidence records, investigations, perceptual hash records,
    and encrypted physical vault folders.
    """
    import shutil
    from backend.app.config import VAULT_DIR
    from backend.app.database import ImageSimilarityRecord

    count_vault = db.query(VaultItem).count()
    count_inv = db.query(Investigation).count()

    db.query(VaultItem).delete()
    db.query(Investigation).delete()
    db.query(ImageSimilarityRecord).delete()
    db.commit()

    if VAULT_DIR.exists():
        for sub in VAULT_DIR.iterdir():
            if sub.is_dir():
                shutil.rmtree(sub, ignore_errors=True)

    return {
        "success": True,
        "message": f"All evidence records purged ({count_vault} vault items, {count_inv} investigations).",
        "purged_vault_items": count_vault,
        "purged_investigations": count_inv,
    }


@router.get("/{evidence_id}/image")
def get_decrypted_vault_image(evidence_id: str, _auth: bool = Depends(verify_vault_access)):
    """
    Authorized Image Decryption:
    Unwraps CEK, decrypts AES-256-GCM ciphertext, verifies SHA-384 post-decryption integrity,
    and returns image stream. Requires valid authorization token.
    """
    try:
        decrypted_bytes, mime_type, filename = EvidenceVaultService.decrypt_vault_image(evidence_id)
        return StreamingResponse(
            io.BytesIO(decrypted_bytes),
            media_type=mime_type,
            headers={"Content-Disposition": f"inline; filename={filename}"}
        )
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=f"Evidence Tamper Alert: {str(e)}")
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Decryption failed: {str(e)}")


@router.get("/{evidence_id}/verify")
def verify_vault_item(evidence_id: str):
    """
    Verifies digital signatures and evidence integrity records using fail-closed policy.
    """
    try:
        report = EvidenceVaultService.verify_vault_evidence(evidence_id)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/verify-package")
async def verify_uploaded_package(file: UploadFile = File(...)):
    """
    Performs standalone cryptographic verification of an uploaded .zip evidence package
    without dependency on the local SQLite database.
    """
    try:
        content = await file.read()
        report = EvidenceVaultService.verify_exported_package(content)
        return report
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Package verification error: {str(e)}")


@router.post("/{evidence_id}/tamper-demo")
def run_tamper_demo(evidence_id: str):
    """
    Executes real-time 7-scenario cryptographic tamper rejection demonstration
    on in-memory disposable copies. Modifies ZERO records on disk or database.
    """
    try:
        report = EvidenceVaultService.run_tamper_demonstration(evidence_id)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tamper demo failed: {str(e)}")


@router.get("/{evidence_id}/export")
def export_evidence_package(evidence_id: str, _auth: bool = Depends(verify_vault_access)):
    """
    Downloads self-contained encrypted evidence package (.zip)
    containing manifest, encrypted image, signatures, public keys, and README.
    Requires authorization.
    """
    try:
        zip_buf = EvidenceVaultService.export_evidence_package_zip(evidence_id)
        return StreamingResponse(
            zip_buf,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=evidence_{evidence_id}.zip"}
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/security/key-inventory")
def get_vault_key_inventory(_auth: bool = Depends(verify_vault_access)):
    """
    Returns public key inventory tracking key IDs (kids), key versions, statuses,
    and rotation logs. Never exposes private key material.
    """
    if INVENTORY_FILE.exists():
        try:
            return json.loads(INVENTORY_FILE.read_text("utf-8"))
        except Exception:
            pass
    return key_manager.get_public_fingerprints()


@router.post("/security/rotate-keys")
def rotate_vault_keys(reason: str = "administrative_rotation", _auth: bool = Depends(verify_vault_access)):
    """
    Rotates active vault cryptographic keys while safely archiving previous versions.
    Historical evidence remains decryptable using the archived keys.
    """
    try:
        receipt = key_manager.rotate_keys(reason=reason)
        return receipt
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Key rotation failed: {str(e)}")

