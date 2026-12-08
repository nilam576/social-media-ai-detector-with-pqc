"""
DeepQShield - Investigation Reports Router
Exports complete forensic reports in JSON, HTML, and PDF formats.
"""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse, HTMLResponse
from sqlalchemy.orm import Session

from backend.app.config import VAULT_DIR
from backend.app.database import get_db, Investigation
from backend.app.vault.vault_service import EvidenceVaultService
from backend.app.reports.report_service import (
    generate_json_report,
    generate_html_report,
    generate_pdf_report
)

router = APIRouter(prefix="/reports", tags=["Forensic Reports"])


def _load_evidence_data_and_verification(evidence_id: str):
    item_dir = VAULT_DIR / evidence_id
    manifest_path = item_dir / "manifest.json"
    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail=f"Evidence '{evidence_id}' manifest not found.")

    evidence_data = json.loads(manifest_path.read_text("utf-8"))
    verification_report = EvidenceVaultService.verify_vault_evidence(evidence_id)
    return evidence_data, verification_report


@router.get("/{evidence_id}/json")
def get_json_report(evidence_id: str):
    """Exports machine-readable RFC 8785 JSON investigation report."""
    evidence_data, verification_report = _load_evidence_data_and_verification(evidence_id)
    report_json_str = generate_json_report(evidence_data, verification_report)
    return Response(content=report_json_str, media_type="application/json")


@router.get("/{evidence_id}/html")
def get_html_report(evidence_id: str):
    """Generates an executive-ready printable dark-themed HTML report."""
    evidence_data, verification_report = _load_evidence_data_and_verification(evidence_id)
    html_content = generate_html_report(evidence_data, verification_report)
    return HTMLResponse(content=html_content)


@router.get("/{evidence_id}/pdf")
def get_pdf_report(evidence_id: str):
    """Generates a formal court-admissible PDF forensic dossier via ReportLab."""
    evidence_data, verification_report = _load_evidence_data_and_verification(evidence_id)
    pdf_buffer = generate_pdf_report(evidence_data, verification_report)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Forensic_Report_{evidence_id}.pdf"}
    )
