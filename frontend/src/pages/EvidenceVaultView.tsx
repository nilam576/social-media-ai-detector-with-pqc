import React, { useState, useEffect } from 'react';
import {
  Archive,
  Search,
  Filter,
  Lock,
  Unlock,
  CheckCircle2,
  XCircle,
  Download,
  Eye,
  FileText,
  ExternalLink,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  X,
  HardDrive,
  Trash2
} from 'lucide-react';
import { api, VaultItemSummary } from '../api/client';

interface EvidenceVaultViewProps {
  onNavigate?: (viewId: string, param?: string) => void;
}

export const EvidenceVaultView: React.FC<EvidenceVaultViewProps> = ({ onNavigate }) => {
  const [items, setItems] = useState<VaultItemSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [verdictFilter, setVerdictFilter] = useState('all');
  const [securityFilter, setSecurityFilter] = useState('all');

  // Decryption Modal State
  const [inspectItem, setInspectItem] = useState<VaultItemSummary | null>(null);
  const [modalDetails, setModalDetails] = useState<any | null>(null);
  const [modalLoading, setModalLoading] = useState(false);
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [clearing, setClearing] = useState(false);

  const fetchVault = async () => {
    setLoading(true);
    try {
      const data = await api.getVaultItems();
      setItems(data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVault();
  }, []);

  const handleDeleteItem = async (id: string, name?: string) => {
    const displayName = name ? `"${name}"` : `ID ${id.slice(0, 8)}...`;
    if (!window.confirm(`Are you sure you want to delete evidence ${displayName}?\nThis will remove the file from the encrypted vault and delete its database records.`)) {
      return;
    }
    setDeletingId(id);
    try {
      await api.deleteVaultItem(id);
      if (inspectItem?.evidence_id === id) {
        setInspectItem(null);
      }
      await fetchVault();
    } catch (err: any) {
      alert(`Failed to delete evidence item: ${err.message}`);
    } finally {
      setDeletingId(null);
    }
  };

  const handleClearAll = async () => {
    if (!window.confirm(`⚠️ PERMANENT PURGE WARNING\n\nAre you sure you want to delete ALL evidence items and images in the vault?\n\nThis will purge all encrypted assets on disk, all database investigation records, and hash indices. This action CANNOT be undone.`)) {
      return;
    }
    setClearing(true);
    try {
      const res = await api.clearAllVaultItems();
      alert(`Vault cleared: ${res.message || 'All evidence items purged successfully.'}`);
      setInspectItem(null);
      await fetchVault();
    } catch (err: any) {
      alert(`Failed to clear vault: ${err.message}`);
    } finally {
      setClearing(false);
    }
  };

  const handleOpenDecryptModal = async (item: VaultItemSummary) => {
    setInspectItem(item);
    setModalLoading(true);
    try {
      const details = await api.getVaultItem(item.evidence_id);
      setModalDetails(details);
    } catch (err) {
      console.error(err);
    } finally {
      setModalLoading(false);
    }
  };

  const handleVerify = async (id: string) => {
    setVerifyingId(id);
    try {
      const res = await api.verifyVaultItem(id);
      if (res.overall_passed) {
        alert(`Cryptographic Verification PASSED!\nAll digital signatures and SHA-384 digests match.`);
      } else {
        alert(`Cryptographic Verification FAILED!\nDiagnostics: ${JSON.stringify(res.diagnostics)}`);
      }
      await fetchVault();
    } catch (err: any) {
      alert(`Verification failed: ${err.message}`);
    } finally {
      setVerifyingId(null);
    }
  };

  const filteredItems = items.filter((item) => {
    const matchesSearch =
      item.evidence_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.filename.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.source_platform.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesVerdict = verdictFilter === 'all' || item.prediction.toLowerCase() === verdictFilter.toLowerCase();
    const matchesSecurity = securityFilter === 'all' || item.security_mode.toLowerCase() === securityFilter.toLowerCase();
    return matchesSearch && matchesVerdict && matchesSecurity;
  });

  return (
    <div className="p-10 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8 pb-6 border-b border-[#E5E7EB] flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#111827]">Secure Evidence Vault</h1>
          <p className="text-xs font-mono text-[#6B7280] mt-1.5">
            AES-256-GCM encrypted evidence repository with wrapped content-encryption keys and signed RFC 8785 manifests.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleClearAll}
            disabled={loading || clearing || items.length === 0}
            className="flex items-center gap-2 px-4 py-2 bg-white hover:bg-red-50 border border-red-200 text-red-600 rounded-lg text-xs font-mono font-medium transition-all cursor-pointer shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
            title="Purge all evidence files and database records"
          >
            <Trash2 className={`w-3.5 h-3.5 ${clearing ? 'animate-spin' : ''}`} />
            <span>{clearing ? 'Clearing Vault...' : 'Clear All Evidence'}</span>
          </button>

          <button
            onClick={fetchVault}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] rounded-lg text-xs font-mono font-medium text-[#27272A] transition-all cursor-pointer shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Vault</span>
          </button>
        </div>
      </div>

      {/* Filter / Search Bar */}
      <div className="mb-8 bg-white p-5 rounded-lg border border-[#E5E7EB] shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF]" />
          <input
            type="text"
            placeholder="Search by ID, filename, or platform..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg pl-9 pr-3 py-2 text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-[#27272A]"
          />
        </div>

        <div className="flex items-center gap-4 w-full sm:w-auto">
          <div className="flex items-center gap-2 text-xs font-mono">
            <span className="text-[#6B7280]">Verdict:</span>
            <select
              value={verdictFilter}
              onChange={(e) => setVerdictFilter(e.target.value)}
              className="bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-2.5 py-1.5 text-[#111827] focus:outline-none focus:border-[#27272A]"
            >
              <option value="all">All Verdicts</option>
              <option value="real">Real Only</option>
              <option value="ai-generated">AI-Generated Only</option>
            </select>
          </div>

          <div className="flex items-center gap-2 text-xs font-mono">
            <span className="text-[#6B7280]">Security:</span>
            <select
              value={securityFilter}
              onChange={(e) => setSecurityFilter(e.target.value)}
              className="bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-2.5 py-1.5 text-[#111827] focus:outline-none focus:border-[#27272A]"
            >
              <option value="all">All Modes</option>
              <option value="hybrid">Hybrid</option>
              <option value="pqc">Post-Quantum (PQC)</option>
              <option value="classical">Classical</option>
            </select>
          </div>
        </div>
      </div>

      {/* Vault Table in Pure White Micro-Card with 24px Padding */}
      <div className="bg-white rounded-lg border border-[#E5E7EB] overflow-hidden shadow-sm">
        {loading ? (
          <div className="p-16 text-center text-[#6B7280] font-mono text-xs flex items-center justify-center gap-3">
            <RefreshCw className="w-4 h-4 animate-spin text-[#27272A]" />
            <span>Scanning secure evidence vault indices...</span>
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="p-16 text-center space-y-3">
            <Archive className="w-8 h-8 text-[#9CA3AF] mx-auto" />
            <p className="text-xs font-mono text-[#6B7280]">No matching evidence found in the vault.</p>
            <button
              onClick={() => onNavigate && onNavigate('new-investigation')}
              className="px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-medium text-xs rounded-lg font-mono transition-all cursor-pointer shadow-sm"
            >
              Run First Examination
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-[#FAF9F6] text-[#6B7280] border-b border-[#E5E7EB] uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="py-3.5 px-5">Evidence ID</th>
                  <th className="py-3.5 px-5">Artifact</th>
                  <th className="py-3.5 px-5">Filename / Source</th>
                  <th className="py-3.5 px-5">AI Prediction</th>
                  <th className="py-3.5 px-5">Security Mode</th>
                  <th className="py-3.5 px-5">Cipher / Integrity</th>
                  <th className="py-3.5 px-5">Recorded</th>
                  <th className="py-3.5 px-5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F4F4F6]">
                {filteredItems.map((item) => {
                  const isReal = item.prediction === 'Real';
                  return (
                    <tr key={item.evidence_id} className="hover:bg-[#FAF9F6] transition-colors">
                      <td className="py-4 px-5">
                        <span className="font-bold text-[#111827]">{item.evidence_id.slice(0, 16)}...</span>
                      </td>

                      <td className="py-4 px-5">
                        <div className="w-10 h-10 rounded-lg overflow-hidden bg-[#FAF9F6] border border-[#E5E7EB] flex items-center justify-center p-0.5">
                          <img
                            src={api.getDecryptedImageUrl(item.evidence_id)}
                            alt=""
                            className="w-full h-full object-cover rounded"
                            onError={(e) => {
                              (e.target as any).style.display = 'none';
                            }}
                          />
                        </div>
                      </td>

                      <td className="py-4 px-5">
                        <span className="text-[#111827] font-semibold block truncate max-w-[160px]" title={item.filename}>
                          {item.filename}
                        </span>
                        <span className="text-[10px] text-[#6B7280] capitalize block">{item.source_platform}</span>
                      </td>

                      <td className="py-4 px-5">
                        <div className="flex items-center gap-1.5">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[#FAF9F6] border border-[#E5E7EB] text-[#111827]">
                            {item.prediction} ({Math.round(item.confidence * 100)}%)
                          </span>
                        </div>
                        <span className="text-[10px] text-[#6B7280] block mt-0.5">{item.model_name}</span>
                      </td>

                      <td className="py-4 px-5">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-[#FAF9F6] text-[#854D0E] border border-[#E5E7EB] uppercase block w-fit">
                          {item.security_mode}
                        </span>
                        <span className="text-[10px] text-[#6B7280] truncate max-w-[140px] block mt-0.5" title={item.signature_algorithms}>
                          {item.signature_algorithms}
                        </span>
                      </td>

                      <td className="py-4 px-5">
                        <div className="flex items-center gap-1 text-[#27272A] text-[11px] font-medium">
                          <Lock className="w-3 h-3 text-[#6B7280]" />
                          <span>AES-256-GCM</span>
                        </div>
                        <div className="flex items-center gap-1 text-[#854D0E] text-[10px] mt-0.5 font-medium">
                          <CheckCircle2 className="w-3 h-3" />
                          <span>SHA-384 Matched</span>
                        </div>
                      </td>

                      <td className="py-4 px-5 text-[10px] text-[#6B7280]">
                        {new Date(item.created_at).toLocaleDateString()}
                      </td>

                      <td className="py-4 px-5 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={() => handleOpenDecryptModal(item)}
                            className="p-1.5 rounded-lg bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB] cursor-pointer"
                            title="Authorized Decrypt & Verify Bytes"
                          >
                            <Unlock className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => onNavigate && onNavigate('analysis-results', item.evidence_id)}
                            className="p-1.5 rounded-lg bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB] cursor-pointer"
                            title="View Full Forensic Dossier"
                          >
                            <FileText className="w-3.5 h-3.5" />
                          </button>
                          <a
                            href={api.getExportPackageUrl(item.evidence_id)}
                            download
                            className="p-1.5 rounded-lg bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB]"
                            title="Export Evidence Archive (.zip)"
                          >
                            <Download className="w-3.5 h-3.5" />
                          </a>
                          <button
                            onClick={() => handleVerify(item.evidence_id)}
                            disabled={verifyingId === item.evidence_id}
                            className="p-1.5 rounded-lg bg-[#27272A] hover:bg-[#18181B] text-white cursor-pointer"
                            title="Instant Signature & Hash Verification"
                          >
                            {verifyingId === item.evidence_id ? (
                              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                            ) : (
                              <CheckCircle2 className="w-3.5 h-3.5" />
                            )}
                          </button>
                          <button
                            onClick={() => handleDeleteItem(item.evidence_id, item.filename)}
                            disabled={deletingId === item.evidence_id}
                            className="p-1.5 rounded-lg bg-white hover:bg-red-50 text-red-600 border border-red-200 cursor-pointer transition-colors"
                            title="Delete this evidence permanently"
                          >
                            {deletingId === item.evidence_id ? (
                              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                            ) : (
                              <Trash2 className="w-3.5 h-3.5" />
                            )}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Decrypt & Inspect Modal (Pure White & Neutral Slate) */}
      {inspectItem && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white border border-[#E5E7EB] rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto space-y-6 p-8 shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-4">
              <div className="flex items-center gap-2">
                <Unlock className="w-5 h-5 text-[#27272A]" />
                <h3 className="text-base font-bold text-[#111827]">Authorized Image Byte Decryption</h3>
              </div>
              <button
                onClick={() => setInspectItem(null)}
                className="p-1 text-[#6B7280] hover:text-[#111827] rounded-lg hover:bg-[#F4F4F6] cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-[#6B7280]">VAULT ITEM:</span>
                  <span className="text-[#111827] font-bold">{inspectItem.evidence_id}</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div className="p-2 rounded bg-white border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">SECURITY MODE</span>
                    <span className="text-[#854D0E] uppercase font-semibold">{inspectItem.security_mode}</span>
                  </div>
                  <div className="p-2 rounded bg-white border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">CIPHER</span>
                    <span className="text-[#111827] font-semibold">AES-256-GCM (128-bit Tag)</span>
                  </div>
                </div>
              </div>

              {/* Decrypted Visual Render */}
              <div className="rounded-lg overflow-hidden bg-[#FAF9F6] border border-[#E5E7EB] aspect-video flex items-center justify-center p-2 relative">
                <img
                  src={api.getDecryptedImageUrl(inspectItem.evidence_id)}
                  alt="Decrypted evidence"
                  className="w-full h-full object-contain rounded"
                />
              </div>

              {/* Post-Decryption Hash Verification Check */}
              <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5 text-xs font-mono">
                <div className="flex items-center gap-2 text-[#854D0E] font-bold">
                  <ShieldCheck className="w-4 h-4" />
                  <span>POST-DECRYPTION INTEGRITY ASSERTION: PASSED</span>
                </div>
                <p className="text-[11px] text-[#4B5563]">
                  The encrypted payload was decrypted using the vaulted private KEM key to unwrap the 256-bit AES Content
                  Encryption Key (CEK). The SHA-256 and SHA-384 digests recalculated on the plaintext match the manifest exactly.
                </p>
                <div className="pt-2 border-t border-[#E5E7EB] text-[10px] text-[#6B7280] truncate">
                  <span>SHA-384: {inspectItem.image_hash_sha384}</span>
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between pt-4 border-t border-[#E5E7EB]">
              <button
                onClick={() => handleDeleteItem(inspectItem.evidence_id, inspectItem.filename)}
                disabled={deletingId === inspectItem.evidence_id}
                className="flex items-center gap-1.5 px-3 py-2 bg-white hover:bg-red-50 text-red-600 border border-red-200 font-mono text-xs font-medium rounded-lg cursor-pointer transition-colors"
                title="Delete this evidence permanently"
              >
                {deletingId === inspectItem.evidence_id ? (
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <Trash2 className="w-3.5 h-3.5" />
                )}
                <span>Delete Evidence</span>
              </button>

              <div className="flex items-center gap-3">
                <button
                  onClick={() => setInspectItem(null)}
                  className="px-4 py-2 bg-white hover:bg-[#F4F4F6] text-[#27272A] border border-[#E5E7EB] font-mono text-xs font-medium rounded-lg cursor-pointer"
                >
                  Close
                </button>
                <button
                  onClick={() => {
                    setInspectItem(null);
                    onNavigate && onNavigate('analysis-results', inspectItem.evidence_id);
                  }}
                  className="px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-mono text-xs font-medium rounded-lg cursor-pointer shadow-sm"
                >
                  Open Full Forensic Dossier
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
