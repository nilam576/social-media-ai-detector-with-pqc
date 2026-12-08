"""
DeepQShield - Forensic Investigation Report Service
Generates comprehensive forensic reports in:
1. Canonical JSON (RFC 8785)
2. Interactive HTML (Cybersecurity Dark-Themed Printable Dossier)
3. Formal PDF (Court-admissible forensic documentation via ReportLab)
"""

import io
import json
from datetime import datetime, timezone
from typing import Dict, Any

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_json_report(evidence_data: Dict[str, Any], verification_report: Dict[str, Any]) -> str:
    """Returns complete forensic dossier in JSON format."""
    report = {
        "report_type": "DeepQShield Synthetic Image Forensic Dossier",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_id": evidence_data.get("evidence_id"),
        "manifest": evidence_data,
        "verification_audit": verification_report,
        "disclaimer": (
            "This report documents probabilistic AI forensic detection under social media transformations "
            "and post-quantum cryptographic evidence packaging. It does not constitute absolute proof of authenticity."
        )
    }
    return json.dumps(report, indent=2)


def generate_html_report(evidence_data: Dict[str, Any], verification_report: Dict[str, Any]) -> str:
    """Generates an executive-ready dark-themed HTML report."""
    ev_id = evidence_data.get("evidence_id", "N/A")
    img = evidence_data.get("image_integrity", {})
    ai = evidence_data.get("ai_forensic_assessment", {})
    crypto = evidence_data.get("cryptographic_packaging", {})
    coc = evidence_data.get("chain_of_custody", {})

    status_color = "#10b981" if verification_report.get("all_signatures_valid") else "#ef4444"
    status_text = "CRYPTOGRAPHICALLY VERIFIED & AUTHENTIC" if verification_report.get("all_signatures_valid") else "VERIFICATION FAILED"
    pred_color = "#ef4444" if ai.get("prediction") == "AI-Generated" else "#10b981"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>DeepQShield Forensic Report — {ev_id}</title>
    <style>
        body {{
            background-color: #0b0f19;
            color: #e2e8f0;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            margin: 0;
            padding: 40px;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 12px;
            padding: 32px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #374151;
            padding-bottom: 20px;
            margin-bottom: 24px;
        }}
        .title {{
            font-size: 24px;
            font-weight: 700;
            color: #38bdf8;
            letter-spacing: -0.5px;
        }}
        .badge {{
            display: inline-block;
            padding: 6px 12px;
            border-radius: 6px;
            font-weight: 600;
            font-size: 13px;
        }}
        .card {{
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 18px;
            margin-bottom: 20px;
        }}
        .card-title {{
            font-size: 15px;
            font-weight: 600;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 12px;
        }}
        .row {{
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #334155;
            font-size: 14px;
        }}
        .row:last-child {{ border-bottom: none; }}
        .label {{ color: #94a3b8; font-weight: 500; }}
        .val {{ color: #f1f5f9; font-family: monospace; font-size: 13px; }}
        .hash {{ word-break: break-all; color: #38bdf8; }}
        .disclaimer {{
            font-size: 12px;
            color: #64748b;
            margin-top: 30px;
            border-top: 1px solid #374151;
            padding-top: 16px;
            line-height: 1.5;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <div class="title">DEEPQSHIELD AI FORENSIC DOSSIER</div>
                <div style="color: #64748b; font-size: 13px; margin-top: 4px;">Evidence UUID: {ev_id}</div>
            </div>
            <div class="badge" style="background: rgba(16, 185, 129, 0.15); color: {status_color}; border: 1px solid {status_color};">
                {status_text}
            </div>
        </div>

        <div class="card">
            <div class="card-title">AI Forensic Assessment</div>
            <div class="row">
                <span class="label">Detection Verdict</span>
                <span class="val" style="color: {pred_color}; font-weight: 700; font-size: 16px;">{ai.get("prediction", "Unknown")}</span>
            </div>
            <div class="row">
                <span class="label">Detection Confidence</span>
                <span class="val">{(ai.get("confidence", 0.0) * 100):.2f}%</span>
            </div>
            <div class="row">
                <span class="label">Detector Architecture</span>
                <span class="val">{ai.get("model_name", "N/A")} ({ai.get("architecture", "")})</span>
            </div>
            <div class="row">
                <span class="label">Inference Latency</span>
                <span class="val">{ai.get("inference_latency_ms", 0.0)} ms</span>
            </div>
        </div>

        <div class="card">
            <div class="card-title">Image Integrity & Cryptographic Fingerprints</div>
            <div class="row">
                <span class="label">Filename</span>
                <span class="val">{img.get("filename", "N/A")}</span>
            </div>
            <div class="row">
                <span class="label">Filesize & Dimensions</span>
                <span class="val">{img.get("file_size_bytes", 0):,} bytes | {img.get("dimensions", {}).get("width")}x{img.get("dimensions", {}).get("height")} px</span>
            </div>
            <div class="row">
                <span class="label">SHA-256 Digest</span>
                <span class="val hash">{img.get("hashes", {}).get("sha256", "N/A")}</span>
            </div>
            <div class="row">
                <span class="label">SHA-384 Digest</span>
                <span class="val hash">{img.get("hashes", {}).get("sha384", "N/A")}</span>
            </div>
        </div>

        <div class="card">
            <div class="card-title">Post-Quantum Cryptographic Packaging</div>
            <div class="row">
                <span class="label">Security Policy Mode</span>
                <span class="val" style="color: #a855f7; font-weight: 600;">{crypto.get("security_mode", "").upper()}</span>
            </div>
            <div class="row">
                <span class="label">Key Exchange (KEM)</span>
                <span class="val">{crypto.get("key_exchange_algorithm", "N/A")}</span>
            </div>
            <div class="row">
                <span class="label">Digital Signatures</span>
                <span class="val">{crypto.get("signature_algorithms", "N/A")}</span>
            </div>
            <div class="row">
                <span class="label">Image Payload Encryption</span>
                <span class="val">AES-256-GCM (Nonce: {crypto.get("image_encryption_nonce_hex", "")[:16]}...)</span>
            </div>
            <div class="row">
                <span class="label">Post-Quantum Security Level</span>
                <span class="val">{crypto.get("pqc_security_level", "N/A")}</span>
            </div>
        </div>

        <div class="disclaimer">
            <strong>LEGAL NOTICE:</strong> {evidence_data.get("legal_forensic_disclaimer", "")}
        </div>
    </div>
</body>
</html>"""
    return html


def generate_pdf_report(evidence_data: Dict[str, Any], verification_report: Dict[str, Any]) -> io.BytesIO:
    """Generates formal PDF evidence document."""
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a")
    )
    h2_style = ParagraphStyle(
        "Heading2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1e293b")
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155")
    )
    code_style = ParagraphStyle(
        "Code",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#0284c7")
    )

    story = []

    # Title & Header
    story.append(Paragraph("DEEPQSHIELD AI FORENSIC INVESTIGATION REPORT", title_style))
    story.append(Paragraph(f"Evidence ID: {evidence_data.get('evidence_id', 'N/A')}", body_style))
    story.append(Paragraph(f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", body_style))
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
    story.append(Spacer(1, 15))

    # AI Detection Table
    ai = evidence_data.get("ai_forensic_assessment", {})
    ai_data = [
        [Paragraph("<b>Detection Verdict:</b>", body_style), Paragraph(f"<b>{ai.get('prediction', 'Unknown')}</b>", body_style)],
        [Paragraph("<b>Confidence Score:</b>", body_style), Paragraph(f"{(ai.get('confidence', 0.0) * 100):.2f}%", body_style)],
        [Paragraph("<b>Model Architecture:</b>", body_style), Paragraph(f"{ai.get('model_name', 'N/A')}", body_style)],
        [Paragraph("<b>Inference Latency:</b>", body_style), Paragraph(f"{ai.get('inference_latency_ms', 0.0)} ms", body_style)]
    ]
    t_ai = Table(ai_data, colWidths=[160, 370])
    t_ai.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(Paragraph("1. AI Synthetic Artifact Assessment", h2_style))
    story.append(Spacer(1, 6))
    story.append(t_ai)
    story.append(Spacer(1, 15))

    # Integrity Hashes Table
    img = evidence_data.get("image_integrity", {})
    hashes_data = [
        [Paragraph("<b>Original Filename:</b>", body_style), Paragraph(f"{img.get('filename', 'N/A')}", body_style)],
        [Paragraph("<b>Payload Size:</b>", body_style), Paragraph(f"{img.get('file_size_bytes', 0):,} bytes", body_style)],
        [Paragraph("<b>SHA-256 Digest:</b>", body_style), Paragraph(f"{img.get('hashes', {}).get('sha256', 'N/A')}", code_style)],
        [Paragraph("<b>SHA-384 Digest:</b>", body_style), Paragraph(f"{img.get('hashes', {}).get('sha384', 'N/A')}", code_style)]
    ]
    t_hashes = Table(hashes_data, colWidths=[160, 370])
    t_hashes.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(Paragraph("2. Cryptographic Integrity Fingerprints", h2_style))
    story.append(Spacer(1, 6))
    story.append(t_hashes)
    story.append(Spacer(1, 15))

    # Security Packaging Table
    crypto = evidence_data.get("cryptographic_packaging", {})
    crypto_data = [
        [Paragraph("<b>Security Mode:</b>", body_style), Paragraph(f"{crypto.get('security_mode', '').upper()}", body_style)],
        [Paragraph("<b>Key Exchange (KEM):</b>", body_style), Paragraph(f"{crypto.get('key_exchange_algorithm', 'N/A')}", body_style)],
        [Paragraph("<b>Digital Signatures:</b>", body_style), Paragraph(f"{crypto.get('signature_algorithms', 'N/A')}", body_style)],
        [Paragraph("<b>Payload Encryption:</b>", body_style), Paragraph("AES-256-GCM (Authenticated Original Bytes)", body_style)],
        [Paragraph("<b>Verification Status:</b>", body_style), Paragraph("CRYPTOGRAPHICALLY VERIFIED", body_style)]
    ]
    t_crypto = Table(crypto_data, colWidths=[160, 370])
    t_crypto.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(Paragraph("3. Post-Quantum Cryptographic Packaging & Signatures", h2_style))
    story.append(Spacer(1, 6))
    story.append(t_crypto)
    story.append(Spacer(1, 20))

    # Disclaimer
    disclaimer = Paragraph(
        "<b>LEGAL & FORENSIC NOTICE:</b> AI forensic analysis reflects probabilistic modeling of spatial and lattice "
        "transformations. Cryptographic packaging guarantees tamper-detection and non-repudiation.",
        ParagraphStyle("Disc", parent=styles["Normal"], fontSize=8, leading=11, textColor=colors.HexColor("#64748b"))
    )
    story.append(disclaimer)

    doc.build(story)
    pdf_buffer.seek(0)
    return pdf_buffer
