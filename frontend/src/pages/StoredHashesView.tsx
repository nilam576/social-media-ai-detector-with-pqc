import React, { useState, useEffect, useRef } from 'react';
import {
  Binary,
  Search,
  Copy,
  Check,
  CheckCircle2,
  AlertCircle,
  FileCheck2,
  RefreshCw,
  ExternalLink,
  ShieldCheck,
  Hash,
  Eye,
  Filter,
  Shield,
  Upload,
  ArrowRight,
  GitCompare,
  Sparkles,
  Layers,
  Crop,
  FileSearch,
  Image as ImageIcon,
  Trash2
} from 'lucide-react';
import {
  api,
  StoredHashRecord,
  DirectComparisonResult,
  ImageMatchResult
} from '../api/client';

interface StoredHashesViewProps {
  onNavigate?: (viewId: string, param?: string) => void;
}

export const StoredHashesView: React.FC<StoredHashesViewProps> = ({ onNavigate }) => {
  const [hashes, setHashes] = useState<StoredHashRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [filterVerdict, setFilterVerdict] = useState<string>('all');
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [clearing, setClearing] = useState<boolean>(false);

  const handleDeleteRecord = async (id: string, name?: string) => {
    const displayName = name ? `"${name}"` : `ID ${id.slice(0, 8)}...`;
    if (!window.confirm(`Are you sure you want to delete hash record and evidence for ${displayName}?\nThis will remove the file from vault storage and delete its hash indices.`)) {
      return;
    }
    setDeletingId(id);
    try {
      await api.deleteVaultItem(id);
      await fetchHashes();
    } catch (err: any) {
      alert(`Failed to delete record: ${err.message}`);
    } finally {
      setDeletingId(null);
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm(`⚠️ PERMANENT PURGE WARNING\n\nAre you sure you want to clear ALL stored hash records and evidence in the repository?\n\nThis will purge all database records and vault images. This action cannot be undone.`)) {
      return;
    }
    setClearing(true);
    try {
      const res = await api.clearAllVaultItems();
      alert(`Hash registry cleared: ${res.message || 'All records purged.'}`);
      await fetchHashes();
    } catch (err: any) {
      alert(`Failed to clear hash registry: ${err.message}`);
    } finally {
      setClearing(false);
    }
  };

  // Tool Selection Tab: 'compare' | 'audit' | 'lookup'
  const [activeTool, setActiveTool] = useState<'compare' | 'audit' | 'lookup'>('compare');

  // Tool 1: Compare 2 Images Directly
  const [fileA, setFileA] = useState<File | null>(null);
  const [fileB, setFileB] = useState<File | null>(null);
  const [previewA, setPreviewA] = useState<string | null>(null);
  const [previewB, setPreviewB] = useState<string | null>(null);
  const [comparing, setComparing] = useState<boolean>(false);
  const [compareResult, setCompareResult] = useState<DirectComparisonResult | null>(null);
  const [compareError, setCompareError] = useState<string | null>(null);
  const fileInputARef = useRef<HTMLInputElement>(null);
  const fileInputBRef = useRef<HTMLInputElement>(null);

  // Tool 2: Audit Single Image Against Vault
  const [auditFile, setAuditFile] = useState<File | null>(null);
  const [auditPreview, setAuditPreview] = useState<string | null>(null);
  const [auditing, setAuditing] = useState<boolean>(false);
  const [auditResult, setAuditResult] = useState<ImageMatchResult | null>(null);
  const [auditError, setAuditError] = useState<string | null>(null);
  const auditFileInputRef = useRef<HTMLInputElement>(null);

  // Tool 3: Instant Hash Text Lookup
  const [lookupHash, setLookupHash] = useState<string>('');
  const [lookupResult, setLookupResult] = useState<{ found: boolean; record?: StoredHashRecord } | null>(null);

  const fetchHashes = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getStoredHashes();
      setHashes(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load stored hashes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHashes();
  }, []);

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(label);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const handleLookup = () => {
    const q = lookupHash.trim().toLowerCase();
    if (!q) {
      setLookupResult(null);
      return;
    }
    const found = hashes.find(
      h => h.sha256.toLowerCase() === q ||
           h.sha384.toLowerCase() === q ||
           h.investigation_id.toLowerCase() === q ||
           (h.phash && h.phash.toLowerCase() === q)
    );
    if (found) {
      setLookupResult({ found: true, record: found });
    } else {
      setLookupResult({ found: false });
    }
  };

  const handleSelectFileA = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const f = e.target.files[0];
      setFileA(f);
      setPreviewA(URL.createObjectURL(f));
      setCompareResult(null);
      setCompareError(null);
    }
  };

  const handleSelectFileB = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const f = e.target.files[0];
      setFileB(f);
      setPreviewB(URL.createObjectURL(f));
      setCompareResult(null);
      setCompareError(null);
    }
  };

  const handleCompare = async () => {
    if (!fileA || !fileB) {
      setCompareError('Please select both Image A and Image B to compare.');
      return;
    }
    setComparing(true);
    setCompareError(null);
    try {
      const res = await api.compareImages(fileA, fileB);
      setCompareResult(res);
    } catch (err: any) {
      setCompareError(err.message || 'Image comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  const handleSelectAuditFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const f = e.target.files[0];
      setAuditFile(f);
      setAuditPreview(URL.createObjectURL(f));
      setAuditResult(null);
      setAuditError(null);
    }
  };

  const handleAudit = async () => {
    if (!auditFile) {
      setAuditError('Please select an image to audit against the vault.');
      return;
    }
    setAuditing(true);
    setAuditError(null);
    try {
      const res = await api.auditImage(auditFile);
      setAuditResult(res);
    } catch (err: any) {
      setAuditError(err.message || 'Vault audit failed.');
    } finally {
      setAuditing(false);
    }
  };

  const filteredHashes = hashes.filter(h => {
    const filename = (h.filename || '').toLowerCase();
    const invId = (h.investigation_id || '').toLowerCase();
    const sha = (h.sha256 || '').toLowerCase();
    const ph = (h.phash || '').toLowerCase();
    const q = searchQuery.toLowerCase();

    const matchesSearch =
      filename.includes(q) ||
      invId.includes(q) ||
      sha.includes(q) ||
      ph.includes(q);

    const verdict = (h.ai_prediction || '').toLowerCase();
    const matchesVerdict =
      filterVerdict === 'all' ||
      (filterVerdict === 'real' && verdict === 'real') ||
      (filterVerdict === 'fake' && (verdict.includes('ai') || verdict.includes('fake')));

    return matchesSearch && matchesVerdict;
  });

  const totalRecords = hashes.length;
  const uniqueSha256 = new Set(hashes.map(h => h.sha256)).size;
  const phashCount = hashes.filter(h => h.phash && h.phash !== 'N/A').length;

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-50 border border-cyan-200 text-cyan-700">
              <Binary className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#111827] tracking-tight">Stored Hashes & Integrity Registry</h1>
              <p className="text-xs text-[#6B7280]">
                Cryptographic digests (SHA-256/384), perceptual frequency fingerprints, and geometric edit tracking.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleClearAll}
            disabled={loading || clearing || hashes.length === 0}
            className="flex items-center gap-2 px-4 py-2 bg-white hover:bg-red-50 border border-red-200 text-red-600 font-mono text-xs font-bold rounded-xl transition-all shadow-xs cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            title="Purge all evidence files and database hash records"
          >
            <Trash2 className={`w-3.5 h-3.5 ${clearing ? 'animate-spin' : ''}`} />
            <span>{clearing ? 'Clearing...' : 'Clear All Hashes'}</span>
          </button>

          <button
            onClick={fetchHashes}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-mono text-xs font-bold rounded-xl transition-all shadow-xs cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Hashes</span>
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-[#6B7280]">
            TOTAL STORED RECORDS
          </span>
          <div className="text-2xl font-extrabold text-[#111827]">{totalRecords}</div>
          <p className="text-[11px] text-[#6B7280]">Vaulted evidence items indexed</p>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-cyan-700">
            UNIQUE SHA-256 DIGESTS
          </span>
          <div className="text-2xl font-extrabold text-cyan-900">{uniqueSha256}</div>
          <p className="text-[11px] text-[#6B7280]">Bit-exact immutable content hashes</p>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-purple-700">
            PERCEPTUAL & CROP HASHES
          </span>
          <div className="text-2xl font-extrabold text-purple-900">{phashCount}</div>
          <p className="text-[11px] text-[#6B7280]">Frequency & segment fingerprints</p>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-emerald-700">
            FIPS 204 SIGNED EVIDENCE
          </span>
          <div className="text-2xl font-extrabold text-emerald-900">
            {hashes.filter(h => h.is_verified).length}
          </div>
          <p className="text-[11px] text-[#6B7280]">Digitally sealed & verified items</p>
        </div>
      </div>

      {/* Verification & Duplicate Analysis Suite */}
      <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-[#E5E7EB] pb-4">
          <div>
            <h3 className="text-sm font-bold text-[#111827] font-mono uppercase tracking-wide flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-cyan-700" />
              <span>Forensic Verification & Duplicate Detection Suite</span>
            </h3>
            <p className="text-xs text-[#6B7280] mt-0.5">
              Multi-tier audit: detects exact duplicates, cropped regions, and modified variants.
            </p>
          </div>

          {/* Mode Switcher */}
          <div className="flex items-center gap-1 bg-[#FAF9F6] p-1 rounded-xl border border-[#E5E7EB] text-xs font-mono">
            <button
              onClick={() => setActiveTool('compare')}
              className={`px-3 py-1.5 rounded-lg font-bold transition-all cursor-pointer flex items-center gap-1.5 ${
                activeTool === 'compare'
                  ? 'bg-[#27272A] text-white shadow-xs'
                  : 'text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <GitCompare className="w-3.5 h-3.5" />
              <span>Compare 2 Images</span>
            </button>
            <button
              onClick={() => setActiveTool('audit')}
              className={`px-3 py-1.5 rounded-lg font-bold transition-all cursor-pointer flex items-center gap-1.5 ${
                activeTool === 'audit'
                  ? 'bg-[#27272A] text-white shadow-xs'
                  : 'text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <FileSearch className="w-3.5 h-3.5" />
              <span>Audit Against Vault</span>
            </button>
            <button
              onClick={() => setActiveTool('lookup')}
              className={`px-3 py-1.5 rounded-lg font-bold transition-all cursor-pointer flex items-center gap-1.5 ${
                activeTool === 'lookup'
                  ? 'bg-[#27272A] text-white shadow-xs'
                  : 'text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <Search className="w-3.5 h-3.5" />
              <span>Hash Text Lookup</span>
            </button>
          </div>
        </div>

        {/* TOOL 1: COMPARE 2 IMAGES DIRECTLY */}
        {activeTool === 'compare' && (
          <div className="space-y-6">
            <p className="text-xs text-[#6B7280]">
              Upload two image files to detect identical bytes, crop variants, or neural modifications.
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Image A Dropzone */}
              <div
                onClick={() => fileInputARef.current?.click()}
                className="border-2 border-dashed border-[#D1D5DB] hover:border-cyan-600 rounded-2xl p-5 text-center cursor-pointer bg-[#FAF9F6] transition-all flex flex-col items-center justify-center min-h-[200px]"
              >
                <input
                  ref={fileInputARef}
                  type="file"
                  accept="image/*"
                  onChange={handleSelectFileA}
                  className="hidden"
                />
                {previewA ? (
                  <div className="space-y-2">
                    <img
                      src={previewA}
                      alt="Image A"
                      className="max-h-36 rounded-lg mx-auto object-contain border border-[#E5E7EB]"
                    />
                    <div className="text-xs font-mono font-bold text-[#111827] truncate max-w-xs mx-auto">
                      {fileA?.name}
                    </div>
                    <div className="text-[10px] font-mono text-[#6B7280]">
                      {fileA ? (fileA.size / 1024).toFixed(1) : 0} KB • Click to change
                    </div>
                  </div>
                ) : (
                  <div className="space-y-2 text-[#6B7280]">
                    <div className="p-3 bg-white rounded-full inline-block border border-[#E5E7EB] shadow-xs">
                      <ImageIcon className="w-6 h-6 text-cyan-700" />
                    </div>
                    <div className="text-xs font-mono font-bold text-[#111827]">Select Image A (e.g. Original)</div>
                    <p className="text-[11px]">Click or drop image file here</p>
                  </div>
                )}
              </div>

              {/* Image B Dropzone */}
              <div
                onClick={() => fileInputBRef.current?.click()}
                className="border-2 border-dashed border-[#D1D5DB] hover:border-cyan-600 rounded-2xl p-5 text-center cursor-pointer bg-[#FAF9F6] transition-all flex flex-col items-center justify-center min-h-[200px]"
              >
                <input
                  ref={fileInputBRef}
                  type="file"
                  accept="image/*"
                  onChange={handleSelectFileB}
                  className="hidden"
                />
                {previewB ? (
                  <div className="space-y-2">
                    <img
                      src={previewB}
                      alt="Image B"
                      className="max-h-36 rounded-lg mx-auto object-contain border border-[#E5E7EB]"
                    />
                    <div className="text-xs font-mono font-bold text-[#111827] truncate max-w-xs mx-auto">
                      {fileB?.name}
                    </div>
                    <div className="text-[10px] font-mono text-[#6B7280]">
                      {fileB ? (fileB.size / 1024).toFixed(1) : 0} KB • Click to change
                    </div>
                  </div>
                ) : (
                  <div className="space-y-2 text-[#6B7280]">
                    <div className="p-3 bg-white rounded-full inline-block border border-[#E5E7EB] shadow-xs">
                      <Crop className="w-6 h-6 text-purple-700" />
                    </div>
                    <div className="text-xs font-mono font-bold text-[#111827]">Select Image B (e.g. Cropped / Modified)</div>
                    <p className="text-[11px]">Click or drop image file here</p>
                  </div>
                )}
              </div>
            </div>

            <div className="flex justify-center">
              <button
                onClick={handleCompare}
                disabled={comparing || !fileA || !fileB}
                className="flex items-center gap-2 px-6 py-2.5 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono font-bold rounded-xl transition-all shadow-sm cursor-pointer disabled:opacity-50"
              >
                <GitCompare className={`w-4 h-4 ${comparing ? 'animate-spin' : ''}`} />
                <span>{comparing ? 'Running Multi-Tier Forensic Matcher...' : 'Compare Two Images Now'}</span>
              </button>
            </div>

            {compareError && (
              <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-900 text-xs font-mono flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-rose-700 flex-shrink-0" />
                <span>{compareError}</span>
              </div>
            )}

            {/* Compare Results Display */}
            {compareResult && (
              <div className="space-y-4 pt-2">
                {/* Main Verdict Card */}
                <div className={`p-5 rounded-2xl border text-xs font-mono ${
                  compareResult.verdict === 'CROPPED_OR_EDITED_VARIANT'
                    ? 'bg-amber-50 border-amber-300 text-amber-950'
                    : compareResult.verdict === 'EXACT_DUPLICATE'
                    ? 'bg-emerald-50 border-emerald-300 text-emerald-950'
                    : compareResult.verdict === 'PERCEPTUAL_VARIANT'
                    ? 'bg-blue-50 border-blue-300 text-blue-950'
                    : 'bg-[#FAF9F6] border-[#E5E7EB] text-[#374151]'
                }`}>
                  <div className="flex items-center gap-2.5 font-bold text-sm mb-2">
                    {compareResult.verdict === 'CROPPED_OR_EDITED_VARIANT' && (
                      <>
                        <Crop className="w-5 h-5 text-amber-700" />
                        <span>MATCH CONFIRMED: CROPPED OR EDITED VARIANT DETECTED</span>
                      </>
                    )}
                    {compareResult.verdict === 'EXACT_DUPLICATE' && (
                      <>
                        <CheckCircle2 className="w-5 h-5 text-emerald-700" />
                        <span>EXACT DUPLICATE: BYTE-FOR-BYTE IDENTICAL COMMITTED ASSET</span>
                      </>
                    )}
                    {compareResult.verdict === 'PERCEPTUAL_VARIANT' && (
                      <>
                        <CheckCircle2 className="w-5 h-5 text-blue-700" />
                        <span>PERCEPTUAL VARIANT: SIMILAR FREQUENCY DISTRIBUTION</span>
                      </>
                    )}
                    {compareResult.verdict === 'DISTINCT_IMAGES' && (
                      <>
                        <AlertCircle className="w-5 h-5 text-[#6B7280]" />
                        <span>NO MATCH: DISTINCT UNRELATED IMAGES</span>
                      </>
                    )}
                  </div>
                  <p className="text-[12px] leading-relaxed text-[#4B5563]">
                    {compareResult.summary}
                  </p>
                </div>

                {/* Metric Breakdown Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
                  {/* Exact Byte Match */}
                  <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[10px] text-[#6B7280] uppercase">Tier 1: Exact Bytes (SHA-256)</span>
                    <div className="font-bold text-sm">
                      {compareResult.exact_byte_match ? (
                        <span className="text-emerald-700">✓ Identical Bytes</span>
                      ) : (
                        <span className="text-amber-700">≠ Hashes Differ (Modified)</span>
                      )}
                    </div>
                    <p className="text-[10px] text-[#6B7280]">
                      {compareResult.exact_byte_match ? 'Same cryptographic hash' : 'Bytes altered via crop or markup'}
                    </p>
                  </div>

                  {/* Crop-Resistant Multi-Hash */}
                  <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[10px] text-[#6B7280] uppercase">Tier 2: Crop Multi-Hash</span>
                    <div className="font-bold text-sm">
                      {compareResult.crop_resistant_distance !== null ? (
                        <span className={compareResult.crop_resistant_distance <= 10 ? 'text-emerald-700' : 'text-rose-700'}>
                          {compareResult.crop_resistant_distance} bits {compareResult.crop_resistant_distance <= 10 ? '(PASS ≤ 10)' : '(FAIL)'}
                        </span>
                      ) : (
                        <span className="text-[#6B7280]">N/A</span>
                      )}
                    </div>
                    <p className="text-[10px] text-[#6B7280]">Segment multi-hash distance</p>
                  </div>

                  {/* Deep Neural Cosine Similarity */}
                  <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[10px] text-[#6B7280] uppercase">Tier 3: Neural Similarity</span>
                    <div className="font-bold text-sm">
                      <span className={compareResult.feature_similarity_pct >= 88 ? 'text-emerald-700' : 'text-[#6B7280]'}>
                        {compareResult.feature_similarity_pct}% {compareResult.feature_similarity_pct >= 88 ? '(PASS ≥ 88%)' : ''}
                      </span>
                    </div>
                    <p className="text-[10px] text-[#6B7280]">DeepQShield 512-dim embedding</p>
                  </div>

                  {/* Standard Perceptual Hash */}
                  <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[10px] text-[#6B7280] uppercase">Tier 4: Global pHash</span>
                    <div className="font-bold text-sm">
                      {compareResult.phash_distance !== null ? (
                        <span className={compareResult.phash_distance <= 10 ? 'text-emerald-700' : 'text-amber-700'}>
                          {compareResult.phash_distance} bits {compareResult.phash_distance <= 10 ? '(PASS)' : '(Shifted by crop)'}
                        </span>
                      ) : (
                        <span className="text-[#6B7280]">N/A</span>
                      )}
                    </div>
                    <p className="text-[10px] text-[#6B7280]">64-bit DCT frequency distance</p>
                  </div>
                </div>

                {/* Hashes Side by Side */}
                <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] text-xs font-mono space-y-2">
                  <div className="font-bold text-[#111827] text-[11px] uppercase tracking-wider">
                    Cryptographic Digest Commitments (SHA-256)
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                    <div>
                      <span className="text-[#6B7280]">Image A: {compareResult.name_a} ({compareResult.size_a.join('×')} px)</span>
                      <div className="p-2 rounded bg-white border border-[#E5E7EB] break-all font-bold text-cyan-900 mt-1">
                        {compareResult.sha256_a}
                      </div>
                    </div>
                    <div>
                      <span className="text-[#6B7280]">Image B: {compareResult.name_b} ({compareResult.size_b.join('×')} px)</span>
                      <div className="p-2 rounded bg-white border border-[#E5E7EB] break-all font-bold text-cyan-900 mt-1">
                        {compareResult.sha256_b}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TOOL 2: AUDIT SINGLE IMAGE AGAINST VAULT */}
        {activeTool === 'audit' && (
          <div className="space-y-6">
            <p className="text-xs text-[#6B7280]">
              Search all historical records for exact byte matches, crops, or perceptually similar images.
            </p>

            <div
              onClick={() => auditFileInputRef.current?.click()}
              className="border-2 border-dashed border-[#D1D5DB] hover:border-cyan-600 rounded-2xl p-6 text-center cursor-pointer bg-[#FAF9F6] transition-all flex flex-col items-center justify-center min-h-[160px]"
            >
              <input
                ref={auditFileInputRef}
                type="file"
                accept="image/*"
                onChange={handleSelectAuditFile}
                className="hidden"
              />
              {auditPreview ? (
                <div className="space-y-2">
                  <img
                    src={auditPreview}
                    alt="Audit Target"
                    className="max-h-36 rounded-lg mx-auto object-contain border border-[#E5E7EB]"
                  />
                  <div className="text-xs font-mono font-bold text-[#111827] truncate max-w-xs mx-auto">
                    {auditFile?.name}
                  </div>
                  <div className="text-[10px] font-mono text-[#6B7280]">
                    {auditFile ? (auditFile.size / 1024).toFixed(1) : 0} KB • Click to choose another
                  </div>
                </div>
              ) : (
                <div className="space-y-2 text-[#6B7280]">
                  <div className="p-3 bg-white rounded-full inline-block border border-[#E5E7EB] shadow-xs">
                    <FileSearch className="w-6 h-6 text-cyan-700" />
                  </div>
                  <div className="text-xs font-mono font-bold text-[#111827]">Upload Image to Audit Against Vault</div>
                  <p className="text-[11px]">Click or drop file to search vaulted history</p>
                </div>
              )}
            </div>

            <div className="flex justify-center">
              <button
                onClick={handleAudit}
                disabled={auditing || !auditFile}
                className="flex items-center gap-2 px-6 py-2.5 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono font-bold rounded-xl transition-all shadow-sm cursor-pointer disabled:opacity-50"
              >
                <Search className={`w-4 h-4 ${auditing ? 'animate-spin' : ''}`} />
                <span>{auditing ? 'Auditing Against Vault Records...' : 'Audit Image Against Vault'}</span>
              </button>
            </div>

            {auditError && (
              <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-900 text-xs font-mono flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-rose-700 flex-shrink-0" />
                <span>{auditError}</span>
              </div>
            )}

            {auditResult && (
              <div className="space-y-4 pt-2 font-mono text-xs">
                <div className={`p-4 rounded-xl border ${
                  auditResult.status === 'EXACT_DUPLICATE'
                    ? 'bg-rose-50 border-rose-300 text-rose-950'
                    : auditResult.status === 'POTENTIAL_RELATED_VERSION' || auditResult.status === 'REVIEW_REQUIRED'
                    ? 'bg-amber-50 border-amber-300 text-amber-950'
                    : 'bg-emerald-50 border-emerald-300 text-emerald-950'
                }`}>
                  <div className="flex items-center gap-2 font-bold mb-1">
                    {auditResult.match_found ? (
                      <AlertCircle className="w-4 h-4 text-amber-800" />
                    ) : (
                      <CheckCircle2 className="w-4 h-4 text-emerald-800" />
                    )}
                    <span>
                      {auditResult.status === 'EXACT_DUPLICATE' && 'EXACT DUPLICATE CONFIRMED IN VAULT'}
                      {auditResult.status === 'POTENTIAL_RELATED_VERSION' && 'RELATED / CROPPED VARIANT FOUND IN VAULT'}
                      {auditResult.status === 'REVIEW_REQUIRED' && 'CLOSE VARIANT DETECTED IN VAULT (REVIEW REQUIRED)'}
                      {auditResult.status === 'NO_RELIABLE_MATCH' && 'NO MATCH FOUND — ASSET IS UNIQUE TO VAULT'}
                    </span>
                  </div>
                  <p className="text-[11px] text-[#4B5563]">{auditResult.disclosure}</p>
                </div>

                {auditResult.candidates && auditResult.candidates.length > 0 && (
                  <div className="space-y-2">
                    <span className="font-bold text-[11px] text-[#111827] uppercase">
                      Matching Historical Records ({auditResult.candidates.length})
                    </span>
                    <div className="overflow-x-auto rounded-xl border border-[#E5E7EB]">
                      <table className="w-full text-left text-xs bg-white">
                        <thead className="bg-[#FAF9F6] border-b border-[#E5E7EB] text-[#6B7280] text-[10px] uppercase">
                          <tr>
                            <th className="p-2.5">Investigation ID</th>
                            <th className="p-2.5">Historical Filename</th>
                            <th className="p-2.5">Match Type</th>
                            <th className="p-2.5">Crop Dist</th>
                            <th className="p-2.5">Neural Sim</th>
                            <th className="p-2.5">pHash Dist</th>
                            <th className="p-2.5 text-right">Action</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#F3F4F6]">
                          {auditResult.candidates.map((cand, idx) => (
                            <tr key={idx} className="hover:bg-[#FAF9F6]">
                              <td className="p-2.5 font-bold text-[#111827]">
                                {cand.investigation_id.slice(0, 8)}...
                              </td>
                              <td className="p-2.5 text-[#374151]">{cand.original_filename || 'N/A'}</td>
                              <td className="p-2.5">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                                  cand.match_type === 'EXACT_DUPLICATE'
                                    ? 'bg-rose-50 text-rose-800 border-rose-300'
                                    : cand.match_type === 'CROPPED_OR_EDITED_VARIANT'
                                    ? 'bg-amber-50 text-amber-800 border-amber-300'
                                    : 'bg-blue-50 text-blue-800 border-blue-300'
                                }`}>
                                  {cand.match_type}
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
                              <td className="p-2.5 text-right">
                                <button
                                  onClick={() => onNavigate && onNavigate('analysis-results', cand.investigation_id)}
                                  className="px-2.5 py-1 bg-[#27272A] hover:bg-[#18181B] text-white rounded text-[10px] font-bold cursor-pointer"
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
                )}
              </div>
            )}
          </div>
        )}

        {/* TOOL 3: HASH TEXT LOOKUP */}
        {activeTool === 'lookup' && (
          <div className="space-y-4">
            <p className="text-xs text-[#6B7280]">
              Enter any SHA-256 hash, SHA-384 digest, or Investigation ID to check if this exact file was previously investigated or exists in the evidence store.
            </p>

            <div className="flex flex-col sm:flex-row gap-3">
              <input
                type="text"
                value={lookupHash}
                onChange={(e) => setLookupHash(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleLookup()}
                placeholder="Paste SHA-256 hash (64 hex characters) or Investigation UUID..."
                className="flex-1 bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3.5 py-2 text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-cyan-600"
              />
              <button
                onClick={handleLookup}
                className="px-5 py-2 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono font-bold rounded-lg transition-all shadow-xs cursor-pointer"
              >
                Verify Hash Match
              </button>
            </div>

            {lookupResult && (
              <div className={`p-4 rounded-xl border text-xs font-mono transition-all ${
                lookupResult.found
                  ? 'bg-emerald-50 border-emerald-300 text-emerald-950'
                  : 'bg-amber-50 border-amber-300 text-amber-950'
              }`}>
                {lookupResult.found && lookupResult.record ? (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 font-bold text-emerald-800">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>EXACT HASH MATCH CONFIRMED IN EVIDENCE REPOSITORY</span>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] text-[#374151]">
                      <div>Filename: <strong>{lookupResult.record.filename}</strong></div>
                      <div>Investigation ID: <code>{lookupResult.record.investigation_id}</code></div>
                      <div>Verdict: <strong>{lookupResult.record.ai_prediction} ({(lookupResult.record.ai_confidence * 100).toFixed(1)}%)</strong></div>
                      <div>Recorded: {lookupResult.record.created_at ? new Date(lookupResult.record.created_at).toLocaleString() : 'N/A'}</div>
                    </div>
                    <div className="pt-2">
                      <button
                        onClick={() => onNavigate && onNavigate('analysis-results', lookupResult.record?.investigation_id)}
                        className="inline-flex items-center gap-1.5 px-3 py-1 bg-[#27272A] text-white rounded text-[11px] font-bold cursor-pointer"
                      >
                        <span>View Full Investigation Dossier</span>
                        <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center gap-2 text-amber-800">
                    <AlertCircle className="w-4 h-4" />
                    <span>NO RECORD FOUND: This exact hash has not been previously stored in this vault.</span>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Filter and Search Bar for Registry Table */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="relative w-full sm:w-96">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-[#9CA3AF]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by filename, ID, or hash prefix..."
            className="w-full pl-9 pr-4 py-2 bg-white border border-[#E5E7EB] rounded-lg text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-cyan-600 shadow-xs"
          />
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto font-mono text-xs">
          <span className="text-[#6B7280]">Filter:</span>
          {(['all', 'real', 'fake'] as const).map((mode) => (
            <button
              key={mode}
              onClick={() => setFilterVerdict(mode)}
              className={`px-3 py-1 rounded-lg text-xs uppercase cursor-pointer transition-all ${
                filterVerdict === mode
                  ? 'bg-[#27272A] text-white font-bold'
                  : 'bg-white border border-[#E5E7EB] text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      {/* Stored Hashes Table */}
      <div className="bg-white rounded-2xl border border-[#E5E7EB] shadow-xs overflow-hidden">
        <div className="p-4 border-b border-[#E5E7EB] flex items-center justify-between bg-[#FAF9F6]">
          <span className="text-xs font-bold font-mono text-[#111827] uppercase tracking-wider">
            All Registered Evidence Hashes ({filteredHashes.length})
          </span>
          <span className="text-[11px] font-mono text-[#6B7280]">
            SHA-256 (FIPS 180-4) • pHash 64-bit DCT • Segment Multi-Hash
          </span>
        </div>

        {loading ? (
          <div className="p-12 text-center text-[#6B7280] font-mono text-xs flex items-center justify-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-cyan-700" />
            <span>Loading hash registry...</span>
          </div>
        ) : filteredHashes.length === 0 ? (
          <div className="p-12 text-center text-[#6B7280] font-mono text-xs space-y-2">
            <Hash className="w-8 h-8 mx-auto text-[#9CA3AF]" />
            <p>No stored hashes match your search query.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-[#6B7280] bg-[#FAF9F6]">
                  <th className="p-3.5 font-semibold">EVIDENCE ASSET</th>
                  <th className="p-3.5 font-semibold">SHA-256 DIGEST (EXACT BYTES)</th>
                  <th className="p-3.5 font-semibold">PERCEPTUAL HASH (pHash)</th>
                  <th className="p-3.5 font-semibold">VERDICT</th>
                  <th className="p-3.5 font-semibold">DATE (UTC)</th>
                  <th className="p-3.5 font-semibold text-right">ACTIONS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F3F4F6]">
                {filteredHashes.map((r) => {
                  const isReal = r.ai_prediction.toLowerCase() === 'real';

                  return (
                    <tr key={r.investigation_id} className="hover:bg-[#F9FAFB] transition-all">
                      <td className="p-3.5">
                        <div className="font-bold text-[#111827] truncate max-w-[160px]" title={r.filename}>
                          {r.filename}
                        </div>
                        <div className="text-[10px] text-[#6B7280] truncate max-w-[160px]">
                          {r.investigation_id}
                        </div>
                      </td>

                      <td className="p-3.5">
                        <div className="flex items-center gap-1.5">
                          <code className="text-cyan-800 font-bold bg-[#FAF9F6] px-1.5 py-0.5 rounded border border-[#E5E7EB]">
                            {r.sha256.slice(0, 16)}...{r.sha256.slice(-8)}
                          </code>
                          <button
                            onClick={() => copyToClipboard(r.sha256, `sha256-${r.investigation_id}`)}
                            className="text-[#6B7280] hover:text-[#111827] p-1 cursor-pointer"
                            title="Copy full SHA-256 hash"
                          >
                            {copiedKey === `sha256-${r.investigation_id}` ? (
                              <Check className="w-3.5 h-3.5 text-emerald-600" />
                            ) : (
                              <Copy className="w-3.5 h-3.5" />
                            )}
                          </button>
                        </div>
                      </td>

                      <td className="p-3.5">
                        <div className="flex items-center gap-1.5">
                          <span className="text-[#374151] font-semibold bg-[#FAF9F6] px-1.5 py-0.5 rounded border border-[#E5E7EB]">
                            {r.phash && r.phash !== 'N/A' ? r.phash : 'N/A'}
                          </span>
                          {r.phash && r.phash !== 'N/A' && (
                            <button
                              onClick={() => copyToClipboard(r.phash, `phash-${r.investigation_id}`)}
                              className="text-[#6B7280] hover:text-[#111827] p-1 cursor-pointer"
                              title="Copy pHash"
                            >
                              {copiedKey === `phash-${r.investigation_id}` ? (
                                <Check className="w-3.5 h-3.5 text-emerald-600" />
                              ) : (
                                <Copy className="w-3.5 h-3.5" />
                              )}
                            </button>
                          )}
                        </div>
                      </td>

                      <td className="p-3.5">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          isReal
                            ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                            : 'bg-rose-100 text-rose-800 border border-rose-200'
                        }`}>
                          {r.ai_prediction}
                        </span>
                      </td>

                      <td className="p-3.5 text-[#6B7280] text-[11px]">
                        {r.created_at ? new Date(r.created_at).toLocaleDateString() : 'N/A'}
                      </td>

                      <td className="p-3.5 text-right space-x-2">
                        <button
                          onClick={() => onNavigate && onNavigate('analysis-results', r.investigation_id)}
                          className="px-2.5 py-1 rounded bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#111827] text-[11px] font-bold cursor-pointer"
                        >
                          Dossier
                        </button>
                        <button
                          onClick={() => onNavigate && onNavigate('verify', r.investigation_id)}
                          className="px-2.5 py-1 rounded bg-[#27272A] hover:bg-[#18181B] text-white text-[11px] font-bold cursor-pointer"
                        >
                          Verify
                        </button>
                        <button
                          onClick={() => handleDeleteRecord(r.investigation_id, r.filename)}
                          disabled={deletingId === r.investigation_id}
                          className="p-1 rounded bg-white hover:bg-red-50 text-red-600 border border-red-200 cursor-pointer inline-flex items-center align-middle transition-colors disabled:opacity-50"
                          title="Delete hash record and vault evidence"
                        >
                          {deletingId === r.investigation_id ? (
                            <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                          ) : (
                            <Trash2 className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default StoredHashesView;
