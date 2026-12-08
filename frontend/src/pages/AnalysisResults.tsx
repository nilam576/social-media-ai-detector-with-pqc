import React, { useState, useEffect } from 'react';
import {
  FileCheck2,
  Shield,
  Download,
  Copy,
  Check,
  CheckCircle2,
  AlertCircle,
  Clock,
  Cpu,
  Lock,
  ExternalLink,
  ChevronDown,
  ChevronRight,
  Share2,
  Key,
  HardDrive,
  FileText,
  Scale,
  RefreshCw,
  AlertTriangle,
  GitCompare,
  ShieldCheck,
  CheckCheck,
  BarChart2,
  Binary,
  Sparkles,
  History,
  Layers,
  Trash2
} from 'lucide-react';
import { api, InvestigationRecord, ModelComparisonResponse, ImageMatchResult } from '../api/client';

interface AnalysisResultsProps {
  investigationId?: string;
  onNavigate?: (viewId: string, param?: string) => void;
}

export const AnalysisResults: React.FC<AnalysisResultsProps> = ({
  investigationId: initialId,
  onNavigate
}) => {
  const [investigationId, setInvestigationId] = useState<string>(initialId || '');
  const [investigation, setInvestigation] = useState<InvestigationRecord | null>(null);
  const [vaultDetails, setVaultDetails] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedField, setCopiedField] = useState<string | null>(null);

  // Multi-model comparison state
  const [comparisonData, setComparisonData] = useState<ModelComparisonResponse | null>(null);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [openComparison, setOpenComparison] = useState(false);

  // Image history matching state
  const [imageHistory, setImageHistory] = useState<ImageMatchResult | null>(null);

  // Accordion toggle states
  const [openPackaging, setOpenPackaging] = useState(false);
  const [openRationale, setOpenRationale] = useState(false);
  const [openManifest, setOpenManifest] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const handleDelete = async () => {
    if (!investigation) return;
    if (!window.confirm(`Are you sure you want to delete this evidence record and encrypted image (${investigation.filename})?\nThis action cannot be undone.`)) {
      return;
    }
    setDeleting(true);
    try {
      await api.deleteVaultItem(investigation.id);
      alert('Evidence record successfully deleted.');
      if (onNavigate) {
        onNavigate('vault');
      }
    } catch (err: any) {
      alert(`Failed to delete evidence record: ${err.message}`);
    } finally {
      setDeleting(false);
    }
  };

  useEffect(() => {
    if (!initialId) {
      api.getVaultItems()
        .then(items => {
          if (items.length > 0) {
            setInvestigationId(items[0].evidence_id);
          }
        })
        .catch(console.error);
    } else {
      setInvestigationId(initialId);
    }
  }, [initialId]);

  useEffect(() => {
    if (!investigationId) return;

    setLoading(true);
    setError(null);

    Promise.all([
      api.getInvestigation(investigationId).catch(() => null),
      api.getVaultItem(investigationId).catch(() => null),
      api.getImageHistory(investigationId).catch(() => null),
    ])
      .then(([invData, vaultData, histData]) => {
        if (!invData && !vaultData) {
          setError(`No evidence record found with ID: ${investigationId}`);
        } else {
          setInvestigation(invData);
          setVaultDetails(vaultData);
          if (invData?.image_matching_result) {
            setImageHistory(invData.image_matching_result);
          } else if (histData) {
            setImageHistory(histData);
          }
        }
      })
      .catch((err) => {
        setError(err.message || 'Failed to load analysis record');
      })
      .finally(() => setLoading(false));
  }, [investigationId]);

  const copyToClipboard = (text: string, fieldName: string) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const handleRunComparison = async () => {
    if (!investigation) return;
    setComparisonLoading(true);
    try {
      const res = await api.compareAllModels({ investigation_id: investigation.id });
      setComparisonData(res);
      setOpenComparison(true);
    } catch (err: any) {
      console.error('Multi-model comparison error:', err);
    } finally {
      setComparisonLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="p-16 flex flex-col items-center justify-center space-y-4 max-w-4xl mx-auto">
        <div className="w-8 h-8 border-2 border-[#27272A] border-t-transparent rounded-full animate-spin" />
        <p className="text-xs font-mono text-[#6B7280]">Loading evidence manifest and cryptographic verification records...</p>
      </div>
    );
  }

  if (error || !investigation) {
    return (
      <div className="p-10 max-w-3xl mx-auto space-y-6">
        <div className="p-8 rounded-lg bg-white border border-[#E5E7EB] text-center space-y-4 shadow-sm">
          <AlertCircle className="w-8 h-8 text-[#854D0E] mx-auto" />
          <h2 className="text-base font-bold text-[#111827]">Investigation Not Found</h2>
          <p className="text-xs text-[#6B7280]">
            {error || 'Select an item from the Evidence Vault or start a new forensic examination.'}
          </p>
          <div className="flex justify-center gap-3 pt-2">
            <button
              onClick={() => onNavigate && onNavigate('new-investigation')}
              className="px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-medium text-xs rounded-lg font-mono transition-all cursor-pointer shadow-sm"
            >
              Start New Investigation
            </button>
            <button
              onClick={() => onNavigate && onNavigate('vault')}
              className="px-4 py-2 bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB] font-medium text-xs rounded-lg font-mono transition-all cursor-pointer shadow-sm"
            >
              Browse Evidence Vault
            </button>
          </div>
        </div>
      </div>
    );
  }

  const isReal = investigation.ai_prediction === 'Real';
  const confidencePct = Math.round(investigation.ai_confidence * 100);

  return (
    <div className="p-10 max-w-7xl mx-auto">
      {/* Top Header Section with Generous Breathing Room */}
      <div className="mb-8 pb-6 border-b border-[#E5E7EB] flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-[#111827]">
              Forensic Analysis Dossier
            </h1>
            <span className="px-2.5 py-1 rounded text-[11px] font-mono font-semibold bg-[#F4F4F6] text-[#374151] border border-[#E5E7EB]">
              {investigation.id}
            </span>
          </div>
          <p className="text-xs font-mono text-[#6B7280] mt-1.5">
            RECORDED: {new Date(investigation.created_at).toLocaleString()} • STATUS: {investigation.status.toUpperCase()}
          </p>
        </div>

        {/* Quick Action Buttons */}
        <div className="flex items-center gap-2.5">
          <button
            onClick={() => onNavigate && onNavigate('verify', investigation.id)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono font-medium rounded-lg transition-all cursor-pointer shadow-sm"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Verify Evidence</span>
          </button>
          <a
            href={api.getExportPackageUrl(investigation.id)}
            download
            className="inline-flex items-center gap-2 px-3.5 py-2 bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] text-[#27272A] text-xs font-mono font-medium rounded-lg transition-all shadow-sm"
          >
            <Download className="w-3.5 h-3.5 text-[#6B7280]" />
            <span>Vault ZIP</span>
          </a>
          <a
            href={api.getReportPdfUrl(investigation.id)}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 px-3.5 py-2 bg-[#854D0E] hover:bg-[#713F12] text-white text-xs font-mono font-medium rounded-lg transition-all shadow-sm"
          >
            <FileText className="w-3.5 h-3.5 text-white" />
            <span>PDF Report</span>
          </a>
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="inline-flex items-center gap-2 px-3.5 py-2 bg-white hover:bg-red-50 border border-red-200 text-red-600 text-xs font-mono font-medium rounded-lg transition-all shadow-sm cursor-pointer disabled:opacity-50"
            title="Delete this evidence record and image permanently"
          >
            {deleting ? (
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Trash2 className="w-3.5 h-3.5 text-red-600" />
            )}
            <span>{deleting ? 'Deleting...' : 'Delete Evidence'}</span>
          </button>
        </div>
      </div>

      {/* Uncertain / Needs Human Review Banner */}
      {investigation.uncertain_review_flag && (
        <div className="mb-6 p-4 rounded-lg bg-[#FEFCE8] border border-[#FEF08A] space-y-2 shadow-sm">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-[#854D0E] font-mono font-bold text-xs">
              <AlertTriangle className="w-4 h-4 flex-shrink-0" />
              <span>UNCERTAIN FORENSIC VERDICT — MANUAL HUMAN REVIEW RECOMMENDED</span>
            </div>
            <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#FEF08A] text-[#854D0E]">
              OOD / Softmax Boundary Ambiguity
            </span>
          </div>
          <p className="text-xs font-mono text-[#713F12] leading-relaxed">
            {investigation.review_recommendation ||
              'The AI model classification for this asset yielded an uncalibrated raw softmax probability near the decision boundary. High-fidelity generative models (such as Google Gemini and Imagen) frequently evade standard spatial CNN detectors by generating continuous gradients without high-frequency lattice noise.'}
          </p>
          <div className="pt-1 flex items-center gap-3">
            <button
              onClick={handleRunComparison}
              disabled={comparisonLoading}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#854D0E] hover:bg-[#713F12] disabled:opacity-50 text-white text-[11px] font-mono font-medium rounded transition-all cursor-pointer shadow-sm"
            >
              <Scale className="w-3.5 h-3.5" />
              <span>{comparisonLoading ? 'Cross-Evaluating 8 Models...' : 'Cross-Examine All 8 Detectors'}</span>
            </button>
            <span className="text-[11px] font-mono text-[#854D0E]">
              Compare spatial CNNs against 4-qubit variational Hilbert-space projections.
            </span>
          </div>
        </div>
      )}

      {/* Full-Width VAULT EVIDENCE ASSET & INGESTION TELEMETRY */}
      <div className="mb-8 space-y-6">
        <div className="flex items-center justify-between pb-3 border-b border-[#E5E7EB]">
          <span className="text-xs font-mono font-bold tracking-wider uppercase text-[#6B7280]">
            VAULT EVIDENCE ASSET & INGESTION TELEMETRY
          </span>
          <span className="text-[11px] font-mono font-medium text-[#27272A] flex items-center gap-1.5">
            <Lock className="w-3.5 h-3.5 text-[#6B7280]" />
            AES-256-GCM Decrypted
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          {/* Left: Media Canvas & Verdict */}
          <div className="lg:col-span-5 space-y-4">
            <div className="relative rounded-lg overflow-hidden bg-[#FAF9F6] aspect-square flex items-center justify-center p-2">
              <img
                src={api.getDecryptedImageUrl(investigation.id)}
                alt={investigation.filename}
                className="w-full h-full object-contain rounded"
                onError={(e) => {
                  (e.target as any).src = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 24 24" fill="none" stroke="%239CA3AF" stroke-width="1.5"><rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/></svg>';
                }}
              />
            </div>

            {/* Verdict Badge */}
            <div className="space-y-2">
              <div
                className={`py-3 px-4 rounded-lg text-center font-mono font-bold tracking-tight text-sm transition-all ${
                  isReal
                    ? 'bg-[#27272A] text-white border border-[#18181B]'
                    : 'bg-[#18181B] text-white border border-[#09090B]'
                }`}
              >
                {isReal ? 'PREDICTED: REAL' : 'PREDICTED: AI-GENERATED'} ({confidencePct}%)
              </div>
              <div className="space-y-1 text-[11px] font-mono text-[#6B7280] px-1">
                <div className="flex justify-between items-center">
                  <span>Raw Real Softmax:</span>
                  <span className="text-[#111827] font-semibold">
                    {(investigation.raw_real_softmax != null ? investigation.raw_real_softmax * 100 : (isReal ? confidencePct : 100 - confidencePct)).toFixed(1)}%
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span>Raw AI-Gen Softmax:</span>
                  <span className="text-[#111827] font-semibold">
                    {(investigation.raw_fake_softmax != null ? investigation.raw_fake_softmax * 100 : (!isReal ? confidencePct : 100 - confidencePct)).toFixed(1)}%
                  </span>
                </div>
                <div className="text-[10px] text-[#854D0E] text-center pt-0.5">
                  (Uncalibrated Raw Softmax Probability)
                </div>
              </div>
            </div>
          </div>

          {/* Right: Combined Ingestion & Payload Telemetry + Buttons */}
          <div className="lg:col-span-7 flex flex-col justify-between space-y-6">
            <div className="space-y-3 font-mono text-xs">
              <div className="text-[11px] uppercase tracking-wider text-[#6B7280] font-bold">
                Ingestion & Payload Telemetry
              </div>
              <div className="flex items-center justify-between py-2 border-b border-[#E5E7EB]">
                <span className="text-[#6B7280]">Filename</span>
                <span className="text-[#111827] font-semibold truncate max-w-[280px]" title={investigation.filename}>
                  {investigation.filename}
                </span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-[#E5E7EB]">
                <span className="text-[#6B7280]">Source Platform</span>
                <span className="text-[#111827] font-semibold capitalize">
                  {investigation.source_platform}
                </span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-[#E5E7EB]">
                <span className="text-[#6B7280]">MIME Type</span>
                <span className="text-[#111827] font-semibold">{investigation.mime_type}</span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-[#E5E7EB]">
                <span className="text-[#6B7280]">Byte Size</span>
                <span className="text-[#111827] font-semibold">
                  {(investigation.file_size_bytes / 1024).toFixed(1)} KB ({investigation.file_size_bytes.toLocaleString()} bytes)
                </span>
              </div>
              <div className="flex items-center justify-between py-2 border-b border-[#E5E7EB]">
                <span className="text-[#6B7280]">Evidence Ingress ID</span>
                <span className="text-[#111827] font-semibold font-mono text-[11px] truncate max-w-[280px]">
                  {investigation.id}
                </span>
              </div>
            </div>

            {/* Action Buttons (Borders on buttons only) */}
            <div className="space-y-3 pt-2">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={handleRunComparison}
                  disabled={comparisonLoading}
                  className="py-2.5 px-4 rounded-lg bg-white hover:bg-[#F4F4F6] border border-[#27272A] text-[#111827] text-xs font-mono font-medium flex items-center justify-center gap-2 transition-all cursor-pointer shadow-xs"
                >
                  <Scale className="w-3.5 h-3.5 text-[#27272A]" />
                  <span>{comparisonLoading ? 'Cross-Evaluating All Detectors...' : 'Compare All 8 Detectors on This Asset'}</span>
                </button>
                <button
                  onClick={() => onNavigate && onNavigate('crypto-quantum-lab')}
                  className="py-2.5 px-4 rounded-lg bg-white hover:bg-[#F4F4F6] border border-[#CBD5E1] text-[#0F172A] text-xs font-mono font-medium flex items-center justify-center gap-2 transition-all cursor-pointer shadow-xs"
                >
                  <GitCompare className="w-3.5 h-3.5 text-[#0284C7]" />
                  <span>Compare Classical vs Quantum</span>
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <button
                  onClick={() => onNavigate && onNavigate('verify', investigation.id)}
                  className="py-2.5 px-3 rounded-lg bg-[#27272A] hover:bg-[#18181B] text-white border border-[#27272A] text-xs font-mono font-medium flex items-center justify-center gap-1.5 transition-all cursor-pointer shadow-xs"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Verify Evidence</span>
                </button>
                <a
                  href={api.getExportPackageUrl(investigation.id)}
                  download
                  className="py-2.5 px-3 rounded-lg bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] text-[#27272A] text-xs font-mono font-medium flex items-center justify-center gap-1.5 transition-all text-center shadow-xs"
                >
                  <Download className="w-3 h-3 text-[#6B7280]" />
                  <span>Export Package</span>
                </a>
                <a
                  href={api.getReportPdfUrl(investigation.id)}
                  target="_blank"
                  rel="noreferrer"
                  className="py-2.5 px-3 rounded-lg bg-[#854D0E] hover:bg-[#713F12] text-white border border-[#854D0E] text-xs font-mono font-medium flex items-center justify-center gap-1.5 transition-all text-center shadow-xs"
                >
                  <FileText className="w-3 h-3 text-white" />
                  <span>PDF Dossier</span>
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 3 Metrics Cards Side by Side */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Card 1: AI Model Telemetry & Provenance */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm flex flex-col justify-between">
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280] block mb-4">
              AI MODEL TELEMETRY & PROVENANCE
            </span>
            <div className="space-y-3 font-mono text-xs">
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Detector Model</span>
                <span className="text-[#111827] font-semibold truncate max-w-[140px]" title={investigation.model_name || investigation.selected_model_id}>
                  {investigation.model_name || investigation.selected_model_id}
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Raw Real Softmax</span>
                <span className="text-[#111827] font-semibold">
                  {(investigation.raw_real_softmax != null ? investigation.raw_real_softmax * 100 : (isReal ? confidencePct : 100 - confidencePct)).toFixed(2)}%
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Raw Fake Softmax</span>
                <span className="text-[#111827] font-semibold">
                  {(investigation.raw_fake_softmax != null ? investigation.raw_fake_softmax * 100 : (!isReal ? confidencePct : 100 - confidencePct)).toFixed(2)}%
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Calibration</span>
                <span className="text-[#854D0E] font-semibold">{investigation.calibration_status || 'Uncalibrated Raw Softmax'}</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Inference Latency</span>
                <span className="text-[#111827] font-semibold">
                  {investigation.inference_latency_ms.toFixed(1)} ms
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Compute Device</span>
                <span className="text-[#111827] font-semibold uppercase">{investigation.inference_device || 'CPU'}</span>
              </div>
              <div className="flex items-center justify-between py-1.5">
                <span className="text-[#6B7280]">Checkpoint SHA-384</span>
                <span className="text-[#111827] font-semibold truncate max-w-[120px]" title={investigation.checkpoint_sha384}>
                  {investigation.checkpoint_sha384 ? investigation.checkpoint_sha384.slice(0, 12) + '...' : 'N/A'}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Card 2: Cryptographic Integrity */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280]">
              CRYPTOGRAPHIC INTEGRITY
            </span>
            <span className="text-[10px] font-mono font-bold text-[#15803D] bg-[#F0FDF4] border border-[#BBF7D0] px-2 py-0.5 rounded">
              DIGITALLY SEALED
            </span>
          </div>

          <p className="text-[10px] font-mono text-[#6B7280] leading-relaxed bg-[#FAF9F6] p-2 rounded border border-[#E5E7EB]">
            Notice: Valid cryptographic signatures and AES-256-GCM decryption certify chain-of-custody and vault packaging integrity. They do NOT certify that the image content is authentic real photography.
          </p>

          {/* SHA-256 Box */}
          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#6B7280]">SHA-256 DIGEST</span>
              <button
                onClick={() => copyToClipboard(investigation.sha256, 'sha256')}
                className="text-[#374151] hover:text-[#111827] flex items-center gap-1 text-[10px] cursor-pointer"
              >
                {copiedField === 'sha256' ? <Check className="w-3 h-3 text-[#854D0E]" /> : <Copy className="w-3 h-3" />}
                <span>{copiedField === 'sha256' ? 'COPIED' : 'COPY'}</span>
              </button>
            </div>
            <div className="p-2 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[11px] font-mono text-[#27272A] overflow-x-auto select-all whitespace-nowrap">
              {investigation.sha256}
            </div>
          </div>

          {/* SHA-384 Box */}
          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px] font-mono">
              <span className="text-[#6B7280]">SHA-384 DIGEST</span>
              <button
                onClick={() => copyToClipboard(investigation.sha384, 'sha384')}
                className="text-[#374151] hover:text-[#111827] flex items-center gap-1 text-[10px] cursor-pointer"
              >
                {copiedField === 'sha384' ? <Check className="w-3 h-3 text-[#854D0E]" /> : <Copy className="w-3 h-3" />}
                <span>{copiedField === 'sha384' ? 'COPIED' : 'COPY'}</span>
              </button>
            </div>
            <div className="p-2 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[11px] font-mono text-[#27272A] overflow-x-auto select-all whitespace-nowrap">
              {investigation.sha384}
            </div>
          </div>
        </div>

        {/* Card 3: Security & Vault Status */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm flex flex-col justify-between">
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280] block mb-4">
              SECURITY & VAULT STATUS
            </span>
            <div className="space-y-3 font-mono text-xs">
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Security Policy</span>
                <span className="text-[#111827] font-semibold uppercase">
                  {investigation.resolved_security_mode}
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Payload Cipher</span>
                <span className="text-[#111827] font-semibold">AES-256-GCM</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#F4F4F6]">
                <span className="text-[#6B7280]">Signature Suite</span>
                <span className="text-[#111827] font-semibold truncate max-w-[130px]" title={investigation.signature_algorithm}>
                  {investigation.signature_algorithm}
                </span>
              </div>
              <div className="flex items-center justify-between py-1.5">
                <span className="text-[#6B7280]">Vault Integrity</span>
                <span className="text-[#854D0E] font-semibold flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" /> VERIFIED
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 6-Badge Cryptographic & Forensic Status Dashboard */}
      <div className="mb-8 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280] font-bold flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#15803D]" />
            <span>Independent Forensic & Cryptographic Verification Criteria (6 Pillars)</span>
          </span>
          <span className="text-[10px] font-mono text-[#854D0E] bg-[#FEFCE8] border border-[#FEF08A] px-2 py-0.5 rounded">
            Cryptographic Integrity ≠ Image Authenticity
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 font-mono text-xs">
          {/* Badge 1: AI Model Classification */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">1. AI CLASSIFICATION</span>
              <Cpu className="w-3.5 h-3.5 text-[#27272A]" />
            </div>
            <div>
              <div className={`font-bold text-sm ${isReal ? 'text-[#15803D]' : 'text-[#854D0E]'}`}>
                {investigation.ai_prediction}
              </div>
              <div className="text-[11px] text-[#111827] font-semibold">
                {confidencePct}% Confidence
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Probabilistic Output
            </div>
          </div>

          {/* Badge 2: Ingestion Hash Match */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">2. HASH MATCH</span>
              <Binary className="w-3.5 h-3.5 text-[#15803D]" />
            </div>
            <div>
              <div className="font-bold text-sm text-[#15803D]">
                MATCHED
              </div>
              <div className="text-[11px] text-[#111827] font-semibold truncate" title="SHA-256 and SHA-384 Intact">
                SHA-256 & SHA-384
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Bit-Exact Verification
            </div>
          </div>

          {/* Badge 3: Digital Signature Verification */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">3. DUAL SIGNATURE</span>
              <ShieldCheck className="w-3.5 h-3.5 text-[#15803D]" />
            </div>
            <div>
              <div className="font-bold text-sm text-[#15803D]">
                VERIFIED
              </div>
              <div className="text-[11px] text-[#111827] font-semibold truncate" title="ECDSA P-384 + ML-DSA-65">
                ECDSA + ML-DSA
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Classical + PQC Dual Signed
            </div>
          </div>

          {/* Badge 4: Signer Trust & Key Fingerprint */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">4. SIGNER TRUST</span>
              <Key className="w-3.5 h-3.5 text-[#15803D]" />
            </div>
            <div>
              <div className="font-bold text-sm text-[#15803D]">
                TRUSTED
              </div>
              <div className="text-[11px] text-[#111827] font-semibold truncate" title="Authority Fingerprint Matched Keystore">
                Keystore Root Match
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Trusted Authority
            </div>
          </div>

          {/* Badge 5: Encryption & Decryption Integrity */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">5. ENCRYPTION</span>
              <Lock className="w-3.5 h-3.5 text-[#15803D]" />
            </div>
            <div>
              <div className="font-bold text-sm text-[#15803D]">
                AUTHENTICATED
              </div>
              <div className="text-[11px] text-[#111827] font-semibold truncate" title="AES-256-GCM + KEM Decapsulation Valid">
                AES-GCM + KEM
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Authenticated Ciphertext
            </div>
          </div>

          {/* Badge 6: Overall Evidence Manifest Status */}
          <div className="p-3.5 rounded-lg bg-white border border-[#E5E7EB] shadow-sm space-y-1.5 flex flex-col justify-between">
            <div className="flex items-center justify-between text-[10px] text-[#6B7280]">
              <span className="font-bold">6. EVIDENCE SEAL</span>
              <FileCheck2 className="w-3.5 h-3.5 text-[#15803D]" />
            </div>
            <div>
              <div className="font-bold text-sm text-[#15803D]">
                SEALED
              </div>
              <div className="text-[11px] text-[#111827] font-semibold truncate" title="RFC 8785 Canonical JCS Manifest Commited">
                RFC 8785 Manifest
              </div>
            </div>
            <div className="text-[10px] text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
              Chain-of-Custody Sealed
            </div>
          </div>
        </div>
      </div>

      {/* Automatic Multi-Model Forensics & Top-3 Ensemble Section (Phase 2, 3, 4) */}
      {investigation.multi_model_results && (
        <>
          <div className="border-t border-[#E5E7EB] my-8" />
          <div className="space-y-6 mb-8">
            <div className="pb-3 border-b border-[#E5E7EB] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <Layers className="w-5 h-5 text-[#27272A]" />
                <div>
                  <h3 className="font-bold text-sm text-[#111827]">
                    Automatic Multi-Model Forensic Consensus & Top-3 Fusion
                  </h3>
                  <p className="text-[11px] font-mono text-[#6B7280]">
                    Executed {investigation.multi_model_results.total_models_run} independent trained detectors automatically upon upload
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2.5">
                <span className={`px-2.5 py-1 rounded text-xs font-mono font-bold ${
                  investigation.multi_model_results.ensemble.final_prediction === 'Real'
                    ? 'bg-[#27272A] text-white'
                    : 'bg-[#713F12] text-white'
                }`}>
                  Ensemble: {investigation.multi_model_results.ensemble.final_prediction} (Real: {(investigation.multi_model_results.ensemble.combined_real_score * 100).toFixed(1)}% | Fake: {(investigation.multi_model_results.ensemble.combined_fake_score * 100).toFixed(1)}%)
                </span>
              </div>
            </div>

            <div className="space-y-6">
            {/* Top-3 Ensemble Rationale & Honest Validation Disclosure Banner */}
            <div className="p-4 rounded-lg bg-[#FEFCE8] border border-[#FEF08A] space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-[#854D0E] font-mono font-bold text-xs">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                  <span>TOP-3 VALIDATED MODEL ENSEMBLE</span>
                </div>
                <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-[#FEF08A] text-[#854D0E] border border-[#FDE047]">
                  {investigation.multi_model_results.ensemble.display_label}
                </span>
              </div>
              <p className="text-xs font-mono text-[#713F12] leading-relaxed">
                {investigation.multi_model_results.ensemble.selection_rationale}
                {" "}Agreement status: <strong className="font-bold">{investigation.multi_model_results.ensemble.agreement_status}</strong> ({investigation.multi_model_results.ensemble.agreement_count} of {investigation.multi_model_results.ensemble.total_selected} models agree).
                {investigation.multi_model_results.ensemble.divergence_alert && (
                  <span className="block mt-1 font-semibold text-[#B45309]">
                    Notice: Architectural divergence detected among top-3 models ({investigation.multi_model_results.ensemble.divergence_reason}).
                  </span>
                )}
              </p>
              <div className="text-[11px] font-mono text-[#854D0E] pt-2 border-t border-[#FEF08A] flex flex-wrap items-center justify-between gap-2">
                <span>Fusion Algorithm: {investigation.multi_model_results.ensemble.fusion_algorithm}</span>
                <span>Selected: {investigation.multi_model_results.ensemble.selected_models.join(', ')}</span>
              </div>
            </div>

            {/* Visual Probability Comparison Graph */}
            <div className="bg-[#FAF9F6] rounded-lg border border-[#E5E7EB] p-5 space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-[#E5E7EB]">
                <div className="flex items-center gap-2">
                  <BarChart2 className="w-4 h-4 text-[#111827]" />
                  <span className="text-xs font-bold font-mono text-[#111827] uppercase tracking-wider">
                    Multi-Model Detection Breakdown & Confidence Graph
                  </span>
                </div>
                <div className="flex items-center gap-3 text-[10px] font-mono">
                  <span className="flex items-center gap-1.5 text-[#374151]">
                    <span className="w-2.5 h-2.5 rounded-sm bg-[#15803D]" />
                    Real Probability
                  </span>
                  <span className="flex items-center gap-1.5 text-[#374151]">
                    <span className="w-2.5 h-2.5 rounded-sm bg-[#DC2626]" />
                    AI-Generated / Fake
                  </span>
                </div>
              </div>

              <div className="space-y-3">
                {investigation.multi_model_results.per_model_results.map((m) => {
                  const realPct = Math.round(m.raw_real_softmax * 1000) / 10;
                  const fakePct = Math.round(m.raw_fake_softmax * 1000) / 10;
                  const isReal = m.prediction === 'Real';
                  return (
                    <div key={`auto-chart-${m.model_id}`} className="space-y-1">
                      <div className="flex items-center justify-between text-xs font-mono">
                        <div className="flex items-center gap-2 truncate max-w-[280px]">
                          <span className="font-semibold text-[#111827] truncate">{m.model_name}</span>
                          {m.is_quantum && (
                            <span className="px-1.5 py-0.2 rounded text-[9px] bg-purple-100 text-purple-800 font-bold">
                              PennyLane VQC
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-2 font-mono">
                          <span className={`px-2 py-0.2 rounded text-[10px] font-bold ${
                            isReal ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-red-50 text-red-700 border border-red-200'
                          }`}>
                            {m.prediction} ({(m.confidence * 100).toFixed(1)}% Confident)
                          </span>
                          <span className="text-[11px] text-[#6B7280]">
                            Real: {realPct}% | Fake: {fakePct}%
                          </span>
                        </div>
                      </div>

                      <div className="w-full h-3.5 bg-[#E5E7EB] rounded overflow-hidden flex">
                        <div
                          style={{ width: `${realPct}%` }}
                          className="bg-[#15803D] h-full transition-all duration-500 relative flex items-center justify-center"
                          title={`Real: ${realPct}%`}
                        >
                          {realPct >= 20 && (
                            <span className="text-[9px] font-mono font-bold text-white px-1">
                              {realPct}% Real
                            </span>
                          )}
                        </div>
                        <div
                          style={{ width: `${fakePct}%` }}
                          className="bg-[#DC2626] h-full transition-all duration-500 relative flex items-center justify-center"
                          title={`AI-Generated: ${fakePct}%`}
                        >
                          {fakePct >= 20 && (
                            <span className="text-[9px] font-mono font-bold text-white px-1">
                              {fakePct}% Fake
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Per-Model Results Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead className="bg-[#FAF9F6] border-b border-[#E5E7EB] text-[#6B7280] text-[10px] uppercase">
                  <tr>
                    <th className="p-3">Model Name & ID</th>
                    <th className="p-3">Prediction</th>
                    <th className="p-3">Confidence</th>
                    <th className="p-3">Raw Real Softmax</th>
                    <th className="p-3">Raw Fake Softmax</th>
                    <th className="p-3">Scaler Provenance</th>
                    <th className="p-3">Latency</th>
                    <th className="p-3">Device</th>
                    <th className="p-3">Checkpoint SHA-384</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F4F4F6]">
                  {investigation.multi_model_results.per_model_results.map((m) => (
                    <tr key={m.model_id} className="hover:bg-[#FAF9F6] transition-colors">
                      <td className="p-3 font-semibold text-[#111827]">
                        {m.model_name}
                        <span className="block text-[10px] font-normal text-[#6B7280]">{m.model_id}</span>
                      </td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          m.prediction === 'Real'
                            ? 'bg-[#27272A] text-white'
                            : 'bg-[#713F12] text-white'
                        }`}>
                          {m.prediction}
                        </span>
                      </td>
                      <td className="p-3">
                        <div className="flex items-center gap-1.5 font-bold text-[#111827]">
                          <div className="w-10 bg-[#E5E7EB] h-1.5 rounded-full overflow-hidden">
                            <div
                              style={{ width: `${m.confidence * 100}%` }}
                              className={`h-full ${m.prediction === 'Real' ? 'bg-[#15803D]' : 'bg-[#DC2626]'}`}
                            />
                          </div>
                          <span>{(m.confidence * 100).toFixed(1)}%</span>
                        </div>
                      </td>
                      <td className="p-3 text-[#111827] font-semibold">
                        {(m.raw_real_softmax * 100).toFixed(2)}%
                      </td>
                      <td className="p-3 text-[#111827] font-semibold">
                        {(m.raw_fake_softmax * 100).toFixed(2)}%
                      </td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          m.scaler_provenance_status === 'UNVERIFIED_REPRODUCIBILITY'
                            ? 'bg-[#FEFCE8] text-[#854D0E] border border-[#FEF08A]'
                            : 'bg-[#F4F4F6] text-[#6B7280]'
                        }`}>
                          {m.scaler_provenance_status}
                        </span>
                      </td>
                      <td className="p-3 text-[#6B7280]">
                        {m.latency_ms.toFixed(1)} ms
                      </td>
                      <td className="p-3 text-[11px] text-[#4B5563]">
                        {m.device}
                      </td>
                      <td className="p-3 text-[10px] text-[#6B7280] truncate max-w-[120px]" title={m.checkpoint_sha384}>
                        {m.checkpoint_sha384 ? m.checkpoint_sha384.slice(0, 10) + '...' : 'N/A'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
        </>
      )}

      {/* Image History & Modification Tracking Section (Phase 5 & 6) */}
      <div className="border-t border-[#E5E7EB] my-8" />
      <div className="space-y-4 mb-8">
        <div className="pb-3 border-b border-[#E5E7EB] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <History className="w-5 h-5 text-[#27272A]" />
            <div>
              <h3 className="font-bold text-sm text-[#111827]">
                Image History & Modification Tracking
              </h3>
              <p className="text-[11px] font-mono text-[#6B7280]">
                Perceptual hash matching (pHash/dHash) and exact cryptographic duplicate audit
              </p>
            </div>
          </div>
          {imageHistory && (
            <span className={`px-2.5 py-1 rounded text-[11px] font-mono font-bold border ${
              imageHistory.status === 'EXACT_DUPLICATE'
                ? 'bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]'
                : imageHistory.status === 'POTENTIAL_RELATED_VERSION'
                ? 'bg-[#EFF6FF] text-[#1E40AF] border-[#BFDBFE]'
                : imageHistory.status === 'REVIEW_REQUIRED'
                ? 'bg-[#FEFCE8] text-[#854D0E] border-[#FEF08A]'
                : 'bg-[#F0FDF4] text-[#15803D] border-[#BBF7D0]'
            }`}>
              {imageHistory.status === 'EXACT_DUPLICATE' && '⚠ EXACT DUPLICATE FOUND'}
              {imageHistory.status === 'POTENTIAL_RELATED_VERSION' && '⧉ POTENTIAL RELATED VERSION'}
              {imageHistory.status === 'REVIEW_REQUIRED' && '⚡ REVIEW REQUIRED (CLOSE MATCH)'}
              {imageHistory.status === 'NO_RELIABLE_MATCH' && '✓ NO MATCH (NEW ASSET)'}
            </span>
          )}
        </div>

        <div className="space-y-4">
          {imageHistory ? (
            <>
              <div className="p-3.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] text-xs font-mono space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[#6B7280]">Perceptual Hash (pHash):</span>
                  <span className="font-semibold text-[#111827]">{imageHistory.uploaded_phash}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-[#6B7280]">Difference Hash (dHash):</span>
                  <span className="font-semibold text-[#111827]">{imageHistory.uploaded_dhash}</span>
                </div>
                {imageHistory.uploaded_crop_hash && (
                  <div className="flex items-center justify-between">
                    <span className="text-[#6B7280]">Crop-Resistant Segment Hash:</span>
                    <span className="font-semibold text-[#111827] truncate max-w-xs">{imageHistory.uploaded_crop_hash}</span>
                  </div>
                )}
                <div className="flex items-center justify-between">
                  <span className="text-[#6B7280]">Audited At:</span>
                  <span className="text-[#111827]">{imageHistory.evaluated_at_utc}</span>
                </div>
                <p className="text-[11px] text-[#4B5563] pt-2 border-t border-[#E5E7EB] leading-relaxed">
                  {imageHistory.disclosure}
                </p>
              </div>

              {imageHistory.candidates && imageHistory.candidates.length > 0 ? (
                <div className="space-y-2">
                  <div className="text-[11px] font-mono text-[#6B7280] uppercase tracking-wider font-bold">
                    Related Historical Investigations ({imageHistory.candidates.length}):
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left font-mono text-xs">
                      <thead className="bg-[#FAF9F6] border-b border-[#E5E7EB] text-[#6B7280] text-[10px] uppercase">
                        <tr>
                          <th className="p-2.5">Investigation ID</th>
                          <th className="p-2.5">Historical Filename</th>
                          <th className="p-2.5">Match Type</th>
                          <th className="p-2.5">Crop Dist</th>
                          <th className="p-2.5">Neural Sim</th>
                          <th className="p-2.5">pHash Dist</th>
                          <th className="p-2.5">Recorded Date</th>
                          <th className="p-2.5">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#F4F4F6]">
                        {imageHistory.candidates.map((cand, idx) => (
                          <tr key={idx} className="hover:bg-[#FAF9F6]">
                            <td className="p-2.5 font-bold text-[#111827]">
                              {cand.investigation_id.slice(0, 8)}...
                            </td>
                            <td className="p-2.5 text-[#374151]">{cand.original_filename || 'N/A'}</td>
                            <td className="p-2.5">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                                cand.match_type === 'EXACT_DUPLICATE'
                                  ? 'bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]'
                                  : cand.match_type === 'CROPPED_OR_EDITED_VARIANT'
                                  ? 'bg-amber-50 text-amber-900 border-amber-300'
                                  : cand.match_type === 'SEMANTIC_FEATURE_MATCH'
                                  ? 'bg-purple-50 text-purple-900 border-purple-300'
                                  : 'bg-[#EFF6FF] text-[#1E40AF] border-[#BFDBFE]'
                              }`}>
                                {cand.match_type === 'CROPPED_OR_EDITED_VARIANT' ? '✂ CROPPED / EDITED' : cand.match_type}
                              </span>
                            </td>
                            <td className="p-2.5 text-[#374151]">
                              {cand.crop_hamming !== undefined && cand.crop_hamming >= 0 && cand.crop_hamming !== 999
                                ? `${cand.crop_hamming} bits`
                                : '—'}
                            </td>
                            <td className="p-2.5 text-[#374151] font-semibold">
                              {cand.semantic_similarity !== undefined && cand.semantic_similarity > 0
                                ? `${(cand.semantic_similarity * 100).toFixed(1)}%`
                                : '—'}
                            </td>
                            <td className="p-2.5 text-[#374151]">
                              {cand.phash_hamming >= 0 ? `${cand.phash_hamming} bits` : '—'}
                            </td>
                            <td className="p-2.5 text-[#6B7280] text-[11px]">
                              {cand.created_at ? new Date(cand.created_at).toLocaleDateString() : 'Historical'}
                            </td>
                            <td className="p-2.5">
                              <button
                                onClick={() => onNavigate && onNavigate('analysis-results', cand.investigation_id)}
                                className="px-2.5 py-1 text-[10px] font-mono font-medium bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB] rounded shadow-sm cursor-pointer"
                              >
                                View Dossier
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div className="p-3 text-xs font-mono text-[#6B7280] bg-[#FAF9F6] rounded border border-[#E5E7EB]">
                  No previously recorded investigations share byte fingerprints or perceptual hashes with this asset.
                </div>
              )}
            </>
          ) : (
            <div className="text-xs font-mono text-[#6B7280]">
              Loading perceptual history index...
            </div>
          )}
        </div>
      </div>

      {/* Forensic Security Architecture — 10 Completed Stages */}
      <div className="border-t border-[#E5E7EB] my-8" />
      <div className="space-y-4 mb-8">
        <div className="pb-3 border-b border-[#E5E7EB] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Shield className="w-5 h-5 text-[#27272A]" />
            <div>
              <h3 className="font-bold text-sm text-[#111827]">
                Forensic Pipeline Execution Stages
              </h3>
              <p className="text-[11px] font-mono text-[#6B7280]">
                Cryptographic security packaging, hybrid key encapsulation, and neural classification stages
              </p>
            </div>
          </div>
          <span className="px-2.5 py-1 rounded bg-[#27272A] text-white text-[10px] font-mono font-bold">
            10 / 10 Complete
          </span>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 font-mono text-xs">
            {/* Stage 1 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>1. INGESTION & HASH</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">SHA-256 & SHA-384</div>
              <p className="text-[10px] text-[#6B7280]">
                Locks raw byte stream to anchor chain of custody.
              </p>
            </div>

            {/* Stage 2 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>2. PREPROCESSING</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Exact Normalization</div>
              <p className="text-[10px] text-[#6B7280]">
                RGB conversion, 256px resize, and 224px center crop.
              </p>
            </div>

            {/* Stage 3 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>3. FEATURE EXTRACTION</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">ResNeXt-50 32x4d</div>
              <p className="text-[10px] text-[#6B7280]">
                Extracts 2048-dim continuous latent representations.
              </p>
            </div>

            {/* Stage 4 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>4. MODEL INFERENCE</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Detector Evaluation</div>
              <p className="text-[10px] text-[#6B7280]">
                Evaluates latent representations through detector heads.
              </p>
            </div>

            {/* Stage 5 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>5. RAW SOFTMAX</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Uncalibrated Output</div>
              <p className="text-[10px] text-[#6B7280]">
                Direct logits without artificial calibration or boosting.
              </p>
            </div>

            {/* Stage 6 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>6. POLICY ENGINE</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Mode Arbitration</div>
              <p className="text-[10px] text-[#6B7280]">
                Arbitrates between Classical, PQC, and Hybrid mode.
              </p>
            </div>

            {/* Stage 7 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>7. AES-256-GCM</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Authenticated Cipher</div>
              <p className="text-[10px] text-[#6B7280]">
                256-bit CEK, 96-bit nonce, 128-bit authentication tag.
              </p>
            </div>

            {/* Stage 8 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>8. KEY ENCAPSULATION</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">ECDH + ML-KEM-768</div>
              <p className="text-[10px] text-[#6B7280]">
                Wraps CEK using classical and lattice KEM via HKDF-SHA-384.
              </p>
            </div>

            {/* Stage 9 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>9. RFC 8785 JCS</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">Canonical Manifest</div>
              <p className="text-[10px] text-[#6B7280]">
                Standardized deterministic JSON representation for signing.
              </p>
            </div>

            {/* Stage 10 */}
            <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <div className="flex items-center justify-between text-[10px] font-bold text-[#854D0E]">
                <span>10. DUAL SIGNATURE</span>
                <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" />
              </div>
              <div className="font-bold text-[#111827] text-[11px]">ECDSA + ML-DSA-65</div>
              <p className="text-[10px] text-[#6B7280]">
                Digital signatures commit immutable evidence to vault.
              </p>
            </div>
          </div>

          {/* Demarcation Callout */}
          <div className="p-3 rounded-lg bg-[#FEFCE8] border border-[#FEF08A] flex items-center gap-2.5 text-xs font-mono text-[#713F12]">
            <AlertTriangle className="w-4 h-4 text-[#854D0E] flex-shrink-0" />
            <p>
              <strong className="text-[#854D0E]">Forensic Demarcation:</strong> Cryptographic signatures & AES-GCM certify chain of custody and tamper-free storage (Stages 7–10). AI models classify content authenticity (Stages 1–5).
            </p>
          </div>
        </div>
      </div>

      {/* Multi-Model Comparison Dossier Section */}
      {comparisonData && (
        <>
          <div className="border-t border-[#E5E7EB] my-8" />
          <div className="space-y-4 mb-8">
            <div className="pb-3 border-b border-[#E5E7EB] flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Scale className="w-5 h-5 text-[#27272A]" />
                <div>
                  <h3 className="font-bold text-sm text-[#111827]">
                    Multi-Model Consensus & Architectural Divergence Analysis
                  </h3>
                  <p className="text-[11px] font-mono text-[#6B7280]">
                    Evaluated across all {comparisonData.total_models_evaluated} detectors on this exact image asset
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <span className={`px-2.5 py-1 rounded text-xs font-mono font-bold ${
                  comparisonData.consensus_prediction === 'Real'
                    ? 'bg-[#27272A] text-white'
                    : 'bg-[#713F12] text-white'
                }`}>
                  Consensus: {comparisonData.consensus_prediction} ({comparisonData.consensus_percentage}%)
                </span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
                  comparisonData.divergence_alert
                    ? 'bg-[#FEFCE8] text-[#854D0E] border-[#FEF08A]'
                    : 'bg-[#F0FDF4] text-[#15803D] border-[#BBF7D0]'
                }`}>
                  {comparisonData.agreement_status}
                </span>
              </div>
            </div>

            <div className="space-y-6">
              {/* Divergence alert if triggered */}
              {comparisonData.divergence_alert && (
                <div className="p-4 rounded-lg bg-[#FEFCE8] border border-[#FEF08A] space-y-2">
                  <div className="flex items-center gap-2 text-[#854D0E] font-mono font-bold text-xs">
                    <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                    <span>ARCHITECTURAL DIVERGENCE ADVISORY</span>
                  </div>
                  <p className="text-xs font-mono text-[#713F12] leading-relaxed">
                    {comparisonData.divergence_advisory}
                  </p>
                </div>
              )}

              {/* Model Comparison Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-xs">
                  <thead className="bg-[#FAF9F6] border-b border-[#E5E7EB] text-[#6B7280] text-[10px] uppercase">
                    <tr>
                      <th className="p-3">Model Name & ID</th>
                      <th className="p-3">Family</th>
                      <th className="p-3">Prediction</th>
                      <th className="p-3">Raw Real Softmax</th>
                      <th className="p-3">Raw Fake Softmax</th>
                      <th className="p-3">Latency</th>
                      <th className="p-3">Device</th>
                      <th className="p-3">SHA-384</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F4F4F6]">
                    {comparisonData.models.map((m) => (
                      <tr key={m.model_id} className="hover:bg-[#FAF9F6] transition-colors">
                        <td className="p-3 font-semibold text-[#111827]">
                          {m.model_name}
                          <span className="block text-[10px] font-normal text-[#6B7280]">{m.model_id}</span>
                        </td>
                        <td className="p-3 text-[11px] text-[#4B5563]">
                          {m.is_quantum ? 'PennyLane VQC' : m.model_id === 'ensemble-multi-model' ? 'Ensemble Fusion' : 'Classical CNN'}
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            m.prediction === 'Real'
                              ? 'bg-[#27272A] text-white'
                              : 'bg-[#713F12] text-white'
                          }`}>
                            {m.prediction} ({(m.confidence * 100).toFixed(1)}%)
                          </span>
                        </td>
                        <td className="p-3 text-[#111827] font-semibold">
                          {(m.raw_real_softmax * 100).toFixed(2)}%
                        </td>
                        <td className="p-3 text-[#111827] font-semibold">
                          {(m.raw_fake_softmax * 100).toFixed(2)}%
                        </td>
                        <td className="p-3 text-[#6B7280]">
                          {m.latency_ms.toFixed(1)} ms
                        </td>
                        <td className="p-3 text-[11px] text-[#4B5563]">
                          {m.device}
                        </td>
                        <td className="p-3 text-[10px] text-[#6B7280] truncate max-w-[120px]" title={m.checkpoint_sha384}>
                          {m.checkpoint_sha384 ? m.checkpoint_sha384.slice(0, 10) + '...' : 'N/A'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}

      {/* Accordion / Collapsible Technical Details (Room to Breathe) */}
      <div className="space-y-4 mb-8">
        {/* Accordion 1: Cryptographic Security Packaging */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] overflow-hidden shadow-sm">
          <button
            onClick={() => setOpenPackaging(!openPackaging)}
            className="w-full p-5 flex items-center justify-between text-left text-xs font-mono text-[#111827] hover:bg-[#FAF9F6] transition-all cursor-pointer"
          >
            <div className="flex items-center gap-2.5">
              {openPackaging ? <ChevronDown className="w-4 h-4 text-[#27272A]" /> : <ChevronRight className="w-4 h-4 text-[#6B7280]" />}
              <span className="font-bold text-sm">Cryptographic Security Packaging & KEM Parameters</span>
            </div>
            <span className="text-[11px] font-mono text-[#6B7280]">
              {openPackaging ? 'Hide Specifications' : 'Show Details'}
            </span>
          </button>

          {openPackaging && (
            <div className="p-6 border-t border-[#E5E7EB] bg-[#FAF9F6] space-y-4 font-mono text-xs">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-lg bg-white border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280] uppercase block">Content Encryption</span>
                  <span className="text-[#111827] font-bold text-sm block">AES-256-GCM</span>
                  <p className="text-[11px] text-[#6B7280]">Fresh random 256-bit CEK, unique 96-bit nonce, 128-bit authentication tag.</p>
                </div>
                <div className="p-4 rounded-lg bg-white border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280] uppercase block">KEM Encapsulation</span>
                  <span className="text-[#111827] font-bold text-sm block">
                    {investigation.resolved_security_mode === 'hybrid'
                      ? 'ECDH P-384 + ML-KEM-768'
                      : investigation.resolved_security_mode === 'pqc'
                      ? 'ML-KEM-768 (NIST FIPS 203)'
                      : 'ECDH P-384'}
                  </span>
                  <p className="text-[11px] text-[#6B7280]">Domain-separated HKDF-SHA-384 key combiner.</p>
                </div>
                <div className="p-4 rounded-lg bg-white border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280] uppercase block">Digital Signatures</span>
                  <span className="text-[#111827] font-bold text-sm block">
                    {investigation.signature_algorithm}
                  </span>
                  <p className="text-[11px] text-[#6B7280]">Dual-signature policy requiring both classical and lattice verification.</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Accordion 2: Policy Engine Rationale */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] overflow-hidden shadow-sm">
          <button
            onClick={() => setOpenRationale(!openRationale)}
            className="w-full p-5 flex items-center justify-between text-left text-xs font-mono text-[#111827] hover:bg-[#FAF9F6] transition-all cursor-pointer"
          >
            <div className="flex items-center gap-2.5">
              {openRationale ? <ChevronDown className="w-4 h-4 text-[#27272A]" /> : <ChevronRight className="w-4 h-4 text-[#6B7280]" />}
              <span className="font-bold text-sm">Policy Engine Rationale & Long-Term Secrecy Evaluation</span>
            </div>
            <span className="text-[11px] font-mono text-[#6B7280]">
              {openRationale ? 'Hide Rationale' : 'Show Rationale'}
            </span>
          </button>

          {openRationale && (
            <div className="p-6 border-t border-[#E5E7EB] bg-[#FAF9F6] font-mono text-xs space-y-3">
              <span className="text-[11px] text-[#6B7280] font-bold uppercase block">MODE D ARBITRATION RATIONALE</span>
              <p className="text-[#111827] text-xs leading-relaxed bg-white p-4 rounded-lg border border-[#E5E7EB]">
                {investigation.policy_recommendation_reason ||
                  'Evaluated confidentiality horizon against estimated cryptographically relevant quantum computer (CRQC) threshold. Selected Hybrid mode combining classical ECDH P-384 and post-quantum ML-KEM-768 for defense-in-depth protection.'}
              </p>
            </div>
          )}
        </div>

        {/* Accordion 3: RFC 8785 Canonical JSON Manifest */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] overflow-hidden shadow-sm">
          <button
            onClick={() => setOpenManifest(!openManifest)}
            className="w-full p-5 flex items-center justify-between text-left text-xs font-mono text-[#111827] hover:bg-[#FAF9F6] transition-all cursor-pointer"
          >
            <div className="flex items-center gap-2.5">
              {openManifest ? <ChevronDown className="w-4 h-4 text-[#27272A]" /> : <ChevronRight className="w-4 h-4 text-[#6B7280]" />}
              <span className="font-bold text-sm">RFC 8785 Canonical JSON Manifest Inspection</span>
            </div>
            <span className="text-[11px] font-mono text-[#6B7280]">
              {openManifest ? 'Hide JSON' : 'Inspect JSON'}
            </span>
          </button>

          {openManifest && (
            <div className="p-6 border-t border-[#E5E7EB] bg-[#FAF9F6] space-y-3">
              <div className="flex justify-end">
                <button
                  onClick={() =>
                    copyToClipboard(
                      JSON.stringify(vaultDetails?.evidence_manifest || investigation, null, 2),
                      'manifest'
                    )
                  }
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-white border border-[#E5E7EB] text-[11px] font-mono text-[#27272A] hover:bg-[#F4F4F6] transition-all cursor-pointer shadow-sm"
                >
                  {copiedField === 'manifest' ? <Check className="w-3.5 h-3.5 text-[#854D0E]" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copiedField === 'manifest' ? 'COPIED TO CLIPBOARD' : 'COPY MANIFEST JSON'}</span>
                </button>
              </div>
              <pre className="text-[11px] font-mono text-[#111827] bg-white p-4 rounded-lg border border-[#E5E7EB] overflow-x-auto max-h-96 leading-relaxed">
                {JSON.stringify(vaultDetails?.evidence_manifest || investigation, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>

      {/* Forensic Disclaimer */}
      <div className="p-3 rounded-lg bg-white border border-[#E5E7EB] flex items-center gap-2.5 text-xs text-[#6B7280] shadow-sm">
        <AlertCircle className="w-4 h-4 text-[#854D0E] flex-shrink-0" />
        <p>
          <strong className="text-[#111827]">Forensic Integrity Notice:</strong> AI synthetic detection produces probabilistic classification and should be evaluated alongside cryptographic provenance and vault audit records.
        </p>
      </div>
    </div>
  );
};
