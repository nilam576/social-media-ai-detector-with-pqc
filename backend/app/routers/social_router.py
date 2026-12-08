"""
DeepQShield - Social Media Ingestion API Router
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

from backend.app.social.connectors import social_registry

router = APIRouter(prefix="/social", tags=["Social Media Ingestion"])


class SocialImportRequest(BaseModel):
    platform: str
    target_url_or_id: str


@router.get("/connectors", response_model=List[Dict[str, Any]])
def list_connectors():
    """Returns configuration, permissions, rate-limits, and health of all social media connectors."""
    return social_registry.list_connectors()


@router.post("/test-import")
def test_import_media(req: SocialImportRequest):
    """
    Tests media retrieval from an authorized social platform.
    Returns metadata and byte stats without executing full forensic pipeline.
    """
    try:
        connector = social_registry.get_connector(req.platform)
        res = connector.fetch_image(req.target_url_or_id)
        return {
            "status": "success",
            "platform": res["platform"],
            "filename": res["filename"],
            "bytes_retrieved": len(res["image_bytes"]),
            "retrieval_timestamp": res["retrieval_timestamp"],
            "transformation_provenance": res["transformation_provenance"]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
