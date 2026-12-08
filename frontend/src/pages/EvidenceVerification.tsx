import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  XCircle,
  ShieldCheck,
  Search,
  Lock,
  Key,
  FileCheck2,
  AlertTriangle,
  RefreshCw,
  Cpu,
  Layers,
  ArrowRight,
  Upload,
  FileArchive,
  Fingerprint,
  FileCode,
  ShieldAlert,
  Play,
  Check,
  Crosshair,
  Info
} from 'lucide-react';
import {
  api,
  VaultItemSummary,
  IndependentVerificationReport,
  TamperDemonstrationReport,
  DiagnosticCheckItem
} from '../api/client';

interface EvidenceVerificationProps {
  initialEvidenceId?: string;
  onNavigate?: (viewId: string, param?: string) => void;
}

export const EvidenceVerification: React.FC<EvidenceVerificationProps> = ({
  initialEvidenceId,
  onNavigate,
}) => {
  const [activeTab, setActiveTab] = useState<'inspect' | 'upload' | 'tamper'>('inspect');
  const [evidenceId, setEvidenceId] = useState(initialEvidenceId || '');
  const [recentItems, setRecentItems] = useState<VaultItemSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<IndependentVerificationReport | null>(null);
  const [tamperReport, setTamperReport] = useState<TamperDemonstrationReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Upload state
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadLoading, setUploadLoading] = useState(false);

  useEffect(() => {
    api.getVaultItems()
      .then((items) => {
        setRecentItems(items.slice(0, 5));
        if (!evidenceId && items.length > 0) {
          setEvidenceId(items[0].evidence_id);
        }
      })
      .catch(console.error);
  }, []);

  const handleRunVerification = async (targetId?: string) => {
    const idToVerify = targetId || evidenceId;
    if (!idToVerify.trim()) {
      alert('Please enter or select an Evidence ID to verify');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await api.verifyVaultItem(idToVerify.trim());
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Verification execution failed');
    } finally {
      setLoading(false);
    }
  };

  const handleUploadPackage = async (file: File) => {
    setUploadLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await api.verifyVaultPackage(file);
      setResult(data);
      if (data.evidence_id) {
        setEvidenceId(data.evidence_id);
      }
    } catch (err: any) {
      setError(err.message || 'Package verification failed');
    } finally {
      setUploadLoading(false);
    }
  };

  const handleRunTamperDemo = async (targetId?: string) => {
    const idToTest = targetId || evidenceId;
    if (!idToTest.trim()) {
      alert('Please enter or select an Evidence ID for tamper testing');
      return;
    }

    setLoading(true);
    setError(null);
    setTamperReport(null);

    try {
      const data = await api.runTamperDemonstration(idToTest.trim());
      setTamperReport(data);
    } catch (err: any) {
      setError(err.message || 'Tamper demonstration execution failed');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'PASS':
        return (
          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#F0FDF4] text-[#15803D] border border-[#BBF7D0]">
            PASS
          </span>
        );
      case 'FAIL':
        return (
          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#FEF2F2] text-[#991B1B] border border-[#FCA5A5]">
            FAIL
          </span>
        );
      case 'NOT_APPLICABLE':
        return (
          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#F4F4F6] text-[#6B7280] border border-[#E5E7EB]">
            NOT APPLICABLE
          </span>
        );
      default:
        return (
          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#FEFCE8] text-[#854D0E] border border-[#FEF08A]">
            NOT TESTED
          </span>
        );
    }
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-[#F4F4F6] border border-[#E5E7EB] text-[#18181B]">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-[#111827] tracking-tight">Cryptographic Evidence Verification Station</h1>
            <p className="text-xs text-[#6B7280]">
              Fail-closed verification: 8-pillar cryptographic audit, offline package validation, and tamper testing.
            </p>
          </div>
        </div>

        {/* Tab Navigation - Simple text with bottom divider */}
        <div className="flex items-center gap-6 pt-2 border-b border-[#E5E7EB]">
          <button
            onClick={() => setActiveTab('inspect')}
            className={`pb-3 text-xs font-mono font-bold transition-all flex items-center gap-2 cursor-pointer border-b-2 -mb-px ${
              activeTab === 'inspect'
                ? 'border-[#111827] text-[#111827]'
                : 'border-transparent text-[#6B7280] hover:text-[#111827]'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Vault Record Audit</span>
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            className={`pb-3 text-xs font-mono font-bold transition-all flex items-center gap-2 cursor-pointer border-b-2 -mb-px ${
              activeTab === 'upload'
                ? 'border-[#111827] text-[#111827]'
                : 'border-transparent text-[#6B7280] hover:text-[#111827]'
            }`}
          >
            <Upload className="w-3.5 h-3.5" />
            <span>Verify Offline Package (.ZIP)</span>
          </button>
          <button
            onClick={() => setActiveTab('tamper')}
            className={`pb-3 text-xs font-mono font-bold transition-all flex items-center gap-2 cursor-pointer border-b-2 -mb-px ${
              activeTab === 'tamper'
                ? 'border-[#DC2626] text-[#DC2626]'
                : 'border-transparent text-[#6B7280] hover:text-[#111827]'
            }`}
          >
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Live Tamper Testing</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-[#FEF2F2] border border-[#FCA5A5] text-[#991B1B] text-sm flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* TAB 1: VAULT RECORD AUDIT */}
      {activeTab === 'inspect' && (
        <div className="space-y-6">
          <div className="p-6 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
            <span className="text-xs font-mono text-[#6B7280] block font-bold uppercase tracking-wider">
              SELECT EVIDENCE RECORD FOR CRYPTOGRAPHIC AUDIT
            </span>

            <div className="flex flex-col sm:flex-row items-center gap-3">
              <div className="relative flex-1 w-full">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF]" />
                <input
                  type="text"
                  placeholder="Enter Evidence ID (e.g., 409e3592-1eba-4817-a45a-...)"
                  value={evidenceId}
                  onChange={(e) => setEvidenceId(e.target.value)}
                  className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg pl-9 pr-3 py-2 text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-[#18181B]"
                />
              </div>

              <button
                onClick={() => handleRunVerification()}
                disabled={loading || !evidenceId.trim()}
                className="w-full sm:w-auto px-6 py-2 bg-[#27272A] hover:bg-[#18181B] disabled:bg-[#E5E7EB] text-white disabled:text-[#9CA3AF] font-mono text-xs font-bold rounded-lg transition-all shadow-xs flex items-center justify-center gap-2 cursor-pointer"
              >
                {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
                <span>Run 8-Check Independent Audit</span>
              </button>
            </div>

            {/* Quick select */}
            {recentItems.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#E5E7EB] text-xs font-mono">
                <span className="text-[#6B7280] text-[11px]">RECENT EVIDENCE:</span>
                {recentItems.map((item) => (
                  <button
                    key={item.evidence_id}
                    onClick={() => {
                      setEvidenceId(item.evidence_id);
                      handleRunVerification(item.evidence_id);
                    }}
                    className={`px-2.5 py-1 rounded text-[11px] transition-all cursor-pointer ${
                      evidenceId === item.evidence_id
                        ? 'bg-[#27272A] text-white shadow-xs'
                        : 'bg-[#FAF9F6] text-[#4B5563] hover:text-[#111827] border border-[#E5E7EB]'
                    }`}
                  >
                    {item.evidence_id.slice(0, 16)}... ({item.prediction})
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: STANDALONE ZIP PACKAGE VERIFICATION */}
      {activeTab === 'upload' && (
        <div className="space-y-6">
          <div className="p-8 rounded-xl bg-white border-2 border-dashed border-[#E5E7EB] hover:border-[#18181B] transition-all text-center space-y-4 shadow-xs">
            <div className="w-14 h-14 rounded-2xl bg-[#F4F4F6] border border-[#E5E7EB] text-[#18181B] flex items-center justify-center mx-auto">
              <FileArchive className="w-7 h-7" />
            </div>
            <div>
              <h3 className="text-base font-bold text-[#111827]">Standalone Offline Package Verification</h3>
              <p className="text-xs text-[#6B7280] max-w-lg mx-auto mt-1">
                Upload any exported DeepQShield evidence package (.zip). Verification runs completely in-memory without consulting the local SQLite database.
              </p>
            </div>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
              <label className="px-5 py-2.5 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono font-bold rounded-lg cursor-pointer border border-[#27272A] flex items-center gap-2 transition-all shadow-xs">
                <Upload className="w-3.5 h-3.5" />
                <span>Select .ZIP Evidence Package</span>
                <input
                  type="file"
                  accept=".zip"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      setUploadFile(file);
                      handleUploadPackage(file);
                    }
                  }}
                />
              </label>

              {uploadFile && (
                <span className="text-xs font-mono text-[#2563EB]">
                  {uploadFile.name} ({(uploadFile.size / 1024).toFixed(1)} KB)
                </span>
              )}
            </div>

            {uploadLoading && (
              <div className="flex items-center justify-center gap-2 text-[#2563EB] font-mono text-xs pt-2">
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Unpacking, validating canonical commitments, and verifying digital signatures...</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: LIVE TAMPER REJECTION SUITE */}
      {activeTab === 'tamper' && (
        <div className="space-y-6">
          <div className="p-6 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="text-xs font-mono text-[#991B1B] block font-bold uppercase tracking-wider">
                  SAFE IN-MEMORY TAMPER REJECTION DEMONSTRATION
                </span>
                <p className="text-xs text-[#6B7280] mt-1">
                  Executes 7 distinct tampering scenarios on in-memory disposable copies. Proves mathematically that any modification to ciphertext, manifest, signatures, or keys is instantly rejected. Modifies zero records on disk or database.
                </p>
              </div>

              <button
                onClick={() => handleRunTamperDemo()}
                disabled={loading || !evidenceId.trim()}
                className="px-6 py-2.5 bg-[#DC2626] hover:bg-[#B91C1C] disabled:bg-[#E5E7EB] text-white disabled:text-[#9CA3AF] font-mono text-xs font-bold rounded-lg transition-all shadow-xs flex items-center gap-2 flex-shrink-0 cursor-pointer"
              >
                {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                <span>Run Live Tamper Suite</span>
              </button>
            </div>

            {recentItems.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#E5E7EB] text-xs font-mono">
                <span className="text-[#6B7280] text-[11px]">TARGET ARTIFACT:</span>
                {recentItems.map((item) => (
                  <button
                    key={item.evidence_id}
                    onClick={() => {
                      setEvidenceId(item.evidence_id);
                      handleRunTamperDemo(item.evidence_id);
                    }}
                    className={`px-2.5 py-1 rounded text-[11px] transition-all cursor-pointer ${
                      evidenceId === item.evidence_id
                        ? 'bg-[#FEF2F2] text-[#991B1B] border border-[#FCA5A5]'
                        : 'bg-[#FAF9F6] text-[#4B5563] hover:text-[#111827] border border-[#E5E7EB]'
                    }`}
                  >
                    {item.evidence_id.slice(0, 16)}...
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Tamper Suite Results */}
          {tamperReport && (
            <div className="space-y-6">
              {/* Summary Banner */}
              <div
                className={`p-6 rounded-xl border flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-xs ${
                  tamperReport.all_defenses_passed
                    ? 'bg-[#F0FDF4] border-[#BBF7D0]'
                    : 'bg-[#FEF2F2] border-[#FCA5A5]'
                }`}
              >
                <div className="flex items-center gap-4">
                  <div
                    className={`w-12 h-12 rounded-xl flex items-center justify-center border ${
                      tamperReport.all_defenses_passed
                        ? 'bg-[#DCFCE7] border-[#86EFAC] text-[#15803D]'
                        : 'bg-[#FEE2E2] border-[#FCA5A5] text-[#991B1B]'
                    }`}
                  >
                    {tamperReport.all_defenses_passed ? <CheckCircle2 className="w-7 h-7" /> : <XCircle className="w-7 h-7" />}
                  </div>
                  <div>
                    <span className="text-[10px] font-mono font-bold tracking-wider uppercase text-[#6B7280]">
                      CRYPTOGRAPHIC TAMPER REJECTION SUITE VERDICT
                    </span>
                    <h2
                      className={`text-xl font-extrabold tracking-tight ${
                        tamperReport.all_defenses_passed ? 'text-[#15803D]' : 'text-[#991B1B]'
                      }`}
                    >
                      {tamperReport.all_defenses_passed
                        ? '100% OF TAMPER ATTEMPTS DETECTED & REJECTED'
                        : 'DEFENSE REGRESSION DETECTED IN ONE OR MORE SCENARIOS'}
                    </h2>
                    <p className="text-xs font-mono text-[#6B7280] mt-0.5">
                      Target: {tamperReport.evidence_id} | Total Scenarios Evaluated: {tamperReport.total_scenarios_tested}
                    </p>
                  </div>
                </div>
              </div>

              {/* Scenarios Grid */}
              <div className="grid grid-cols-1 gap-4">
                {tamperReport.scenarios.map((sc, idx) => (
                  <div
                    key={sc.scenario_id}
                    className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#E5E7EB] pb-3">
                      <div className="flex items-center gap-3">
                        <span className="w-6 h-6 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] flex items-center justify-center font-mono text-xs font-bold text-[#111827]">
                          {idx + 1}
                        </span>
                        <div>
                          <h4 className="text-sm font-bold text-[#111827] font-mono">{sc.name}</h4>
                          <p className="text-xs text-[#6B7280]">{sc.description}</p>
                        </div>
                      </div>

                      <div className="flex items-center gap-2 self-start sm:self-auto">
                        <span
                          className={`px-2.5 py-1 rounded text-xs font-mono font-bold flex items-center gap-1.5 ${
                            sc.defense_passed
                              ? 'bg-[#F0FDF4] text-[#15803D] border border-[#BBF7D0]'
                              : 'bg-[#FEF2F2] text-[#991B1B] border border-[#FCA5A5]'
                          }`}
                        >
                          {sc.defense_passed ? <Check className="w-3.5 h-3.5" /> : <XCircle className="w-3.5 h-3.5" />}
                          <span>{sc.defense_passed ? 'DEFENSE SUCCESSFUL' : 'DEFENSE FAILED'}</span>
                        </span>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
                      <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB]">
                        <span className="text-[#6B7280] block text-[10px] uppercase font-bold">TAMPER INJECTED:</span>
                        <span className="text-[#991B1B]">{sc.tamper_injected}</span>
                      </div>
                      <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB]">
                        <span className="text-[#6B7280] block text-[10px] uppercase font-bold">EXPECTED VS ACTUAL:</span>
                        <span className="text-[#111827]">
                          Expected <span className="font-bold text-[#2563EB]">{sc.expected_outcome}</span> | Actual <span className="font-bold text-[#D97706]">{sc.actual_outcome}</span>
                        </span>
                      </div>
                      <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB]">
                        <span className="text-[#6B7280] block text-[10px] uppercase font-bold">FAIL-CLOSED OUTCOME:</span>
                        <span className={sc.defense_passed ? 'text-[#15803D] font-bold' : 'text-[#991B1B] font-bold'}>
                          {sc.actual_outcome === 'FAIL' ? 'REJECTED (Fail-Closed)' : 'ACCEPTED (Authentic)'}
                        </span>
                      </div>
                    </div>

                    {sc.failure_reasons && sc.failure_reasons.length > 0 && (
                      <div className="p-3 rounded-lg bg-[#FEF2F2] border border-[#FCA5A5] text-xs font-mono text-[#991B1B] space-y-1">
                        <span className="text-[10px] text-[#991B1B] font-bold uppercase tracking-wider block">
                          DIAGNOSTIC REJECTION REASON:
                        </span>
                        {sc.failure_reasons.map((r, i) => (
                          <div key={i} className="flex items-start gap-1.5">
                            <span className="text-[#DC2626]">•</span>
                            <span>{r}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* VERIFICATION REPORT RENDER (TABS 1 & 2) */}
      {result && (activeTab === 'inspect' || activeTab === 'upload') && (
        <div className="space-y-6">
          {/* Grand Banner */}
          <div
            className={`p-6 rounded-xl border flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-xs transition-all ${
              result.overall_passed
                ? 'bg-[#F0FDF4] border-[#BBF7D0]'
                : 'bg-[#FEF2F2] border-[#FCA5A5]'
            }`}
          >
            <div className="flex items-center gap-4">
              <div
                className={`w-12 h-12 rounded-xl flex items-center justify-center border ${
                  result.overall_passed
                    ? 'bg-[#DCFCE7] border-[#86EFAC] text-[#15803D]'
                    : 'bg-[#FEE2E2] border-[#FCA5A5] text-[#991B1B]'
                }`}
              >
                {result.overall_passed ? <CheckCircle2 className="w-7 h-7" /> : <XCircle className="w-7 h-7" />}
              </div>
              <div>
                <span className="text-[10px] font-mono font-bold tracking-wider uppercase text-[#6B7280]">
                  INDEPENDENT CRYPTOGRAPHIC INTEGRITY VERDICT
                </span>
                <h2
                  className={`text-2xl font-extrabold tracking-tight ${
                    result.overall_passed ? 'text-[#15803D]' : 'text-[#991B1B]'
                  }`}
                >
                  {result.overall_passed ? 'EVIDENCE FULLY VERIFIED & AUTHENTIC' : 'VERIFICATION FAILED / TAMPER DETECTED'}
                </h2>
                <p className="text-xs font-mono text-[#6B7280] mt-0.5">
                  Evidence ID: {result.evidence_id} | Security Mode: {result.security_mode?.toUpperCase()} | Policy: Strict Fail-Closed
                </p>
              </div>
            </div>

            {result.evidence_id && onNavigate && (
              <button
                onClick={() => onNavigate('analysis-results', result.evidence_id)}
                className="px-4 py-2 bg-white hover:bg-[#F4F4F6] text-[#111827] text-xs font-mono rounded-lg border border-[#E5E7EB] shadow-xs flex items-center gap-2 self-end md:self-auto cursor-pointer"
              >
                <span>View Full Analysis</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Package Metadata if verified via ZIP upload */}
          {result.package_metadata && (
            <div className="p-4 rounded-xl bg-[#EFF6FF] border border-[#BFDBFE] text-xs font-mono space-y-2">
              <div className="flex items-center justify-between text-[#1D4ED8] font-bold">
                <span className="flex items-center gap-2">
                  <FileArchive className="w-4 h-4" />
                  <span>STANDALONE ZIP PACKAGE VERIFICATION AUDIT</span>
                </span>
                <span>Entries: {result.package_metadata.total_entries} files ({result.package_metadata.total_uncompressed_bytes} bytes uncompressed)</span>
              </div>
              <div className="text-[#6B7280] text-[11px] flex flex-wrap gap-2 pt-1 border-t border-[#BFDBFE]">
                <span>Verified Files:</span>
                {result.package_metadata.file_list.map((f, i) => (
                  <span key={i} className="px-1.5 py-0.5 bg-white rounded text-[#2563EB] border border-[#BFDBFE]">
                    {f}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* 8-Check Diagnostic Grid */}
          <div className="space-y-3">
            <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-[#6B7280]">
              INDEPENDENT 8-CHECK VERIFICATION MATRIX
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Check 1: Canonical Manifest Consistency */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">1. RFC 8785 JCS</span>
                  {getStatusBadge(result.checks?.canonical_manifest_consistency?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Canonical Manifest Consistency</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.canonical_manifest_consistency?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.canonical_manifest_consistency?.algorithm}
                </div>
              </div>

              {/* Check 2: ECDSA Signature */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">2. ECDSA P-384</span>
                  {getStatusBadge(result.checks?.ecdsa_signature?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">ECDSA Signature Verification</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.ecdsa_signature?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280] flex justify-between">
                  <span>{result.checks?.ecdsa_signature?.algorithm}</span>
                  {result.checks?.ecdsa_signature?.trusted_key_id && (
                    <span className="text-[#2563EB]">KID: {result.checks?.ecdsa_signature?.trusted_key_id}</span>
                  )}
                </div>
              </div>

              {/* Check 3: ML-DSA-65 Signature */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">3. ML-DSA-65</span>
                  {getStatusBadge(result.checks?.ml_dsa_signature?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Post-Quantum Lattice Signature</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.ml_dsa_signature?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280] flex justify-between">
                  <span>{result.checks?.ml_dsa_signature?.algorithm}</span>
                  {result.checks?.ml_dsa_signature?.trusted_key_id && (
                    <span className="text-[#7E22CE]">KID: {result.checks?.ml_dsa_signature?.trusted_key_id}</span>
                  )}
                </div>
              </div>

              {/* Check 4: Signer Trust Identity */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">4. SIGNER TRUST</span>
                  {getStatusBadge(result.checks?.signer_trust?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Signer Keystore Identity Trust</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.signer_trust?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.signer_trust?.algorithm}
                </div>
              </div>

              {/* Check 5: AES-256-GCM AEAD Decryption */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">5. AES-256-GCM</span>
                  {getStatusBadge(result.checks?.aes_gcm_decryption?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">AEAD Ciphertext Authentication</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.aes_gcm_decryption?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.aes_gcm_decryption?.algorithm}
                </div>
              </div>

              {/* Check 6: SHA-256 Image Integrity */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">6. SHA-256 HASH</span>
                  {getStatusBadge(result.checks?.sha256_image_integrity?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Image Byte SHA-256 Integrity</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.sha256_image_integrity?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.sha256_image_integrity?.algorithm}
                </div>
              </div>

              {/* Check 7: SHA-384 Image Integrity */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">7. SHA-384 HASH</span>
                  {getStatusBadge(result.checks?.sha384_image_integrity?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Image Byte SHA-384 Integrity</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.sha384_image_integrity?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.sha384_image_integrity?.algorithm}
                </div>
              </div>

              {/* Check 8: Overall Fail-Closed Verification */}
              <div className="p-5 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-[#6B7280] uppercase">8. OVERALL VERDICT</span>
                  {getStatusBadge(result.checks?.overall_verification?.status)}
                </div>
                <h4 className="text-xs font-bold text-[#111827] font-mono">Overall Fail-Closed Outcome</h4>
                <p className="text-[11px] text-[#4B5563] font-mono leading-relaxed">
                  {result.checks?.overall_verification?.verifiable_diagnostic_reason}
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] font-mono text-[#6B7280]">
                  {result.checks?.overall_verification?.algorithm}
                </div>
              </div>
            </div>
          </div>

          {/* Audit Log / Provenance Trace */}
          <div className="p-6 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
            <h3 className="text-xs font-bold text-[#111827] tracking-tight font-mono uppercase">
              CRYPTOGRAPHIC TRACE & CANONICAL DIGEST
            </h3>
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] font-mono text-xs text-[#111827] space-y-2">
              <div className="flex flex-col sm:flex-row sm:justify-between gap-1">
                <span className="text-[#6B7280]">CANONICAL MANIFEST SHA-384:</span>
                <span className="text-[#2563EB] text-[11px] break-all">{result.canonical_digest_sha384}</span>
              </div>
              <div className="flex flex-col sm:flex-row sm:justify-between gap-1">
                <span className="text-[#6B7280]">EVALUATION TIMESTAMP:</span>
                <span className="text-[#111827] text-[11px]">{result.evaluated_at_utc}</span>
              </div>
              <div className="flex flex-col sm:flex-row sm:justify-between gap-1">
                <span className="text-[#6B7280]">FAILURES RECORDED:</span>
                <span className={result.failure_reasons && result.failure_reasons.length > 0 ? 'text-[#DC2626] font-bold' : 'text-[#15803D] font-bold'}>
                  {result.failure_reasons?.length || 0}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
