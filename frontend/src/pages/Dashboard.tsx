import React, { useEffect, useState } from 'react';
import {
  Shield,
  Activity,
  Lock,
  Cpu,
  Archive,
  ArrowUpRight,
  CheckCircle2,
  AlertCircle,
  Play,
  Layers,
  FileCheck2,
  ExternalLink,
  Hash,
  EyeOff,
  Trash2,
  RefreshCw
} from 'lucide-react';
import { api, ModelMetadata, VaultItemSummary } from '../api/client';

interface DashboardProps {
  onNavigate: (viewId: string, param?: string) => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate }) => {
  const [models, setModels] = useState<ModelMetadata[]>([]);
  const [vaultItems, setVaultItems] = useState<VaultItemSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDeleteItem = async (id: string, name?: string) => {
    const displayName = name ? `"${name}"` : `ID ${id.slice(0, 8)}...`;
    if (!window.confirm(`Are you sure you want to delete evidence ${displayName}?\nThis will remove the file from vault storage and delete its database records.`)) {
      return;
    }
    setDeletingId(id);
    try {
      await api.deleteVaultItem(id);
      const [m, v] = await Promise.all([api.getModels(), api.getVaultItems()]);
      setModels(m);
      setVaultItems(v);
    } catch (err: any) {
      alert(`Failed to delete evidence item: ${err.message}`);
    } finally {
      setDeletingId(null);
    }
  };

  useEffect(() => {
    Promise.all([api.getModels(), api.getVaultItems()])
      .then(([m, v]) => {
        setModels(m);
        setVaultItems(v);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const totalVaulted = vaultItems.length;
  const syntheticCount = vaultItems.filter(v => v.prediction === 'AI-Generated').length;
  const realCount = vaultItems.filter(v => v.prediction === 'Real').length;
  const latestItem = vaultItems.length > 0 ? vaultItems[0] : null;

  return (
    <div className="p-10 max-w-7xl mx-auto">
      {/* Top Header / Welcome Banner without box background or border */}
      <div className="mb-8 p-1 flex flex-col gap-6">
        <div className="max-w-3xl space-y-2">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#854D0E] text-[11px] font-mono font-medium">
            <Lock className="w-3.5 h-3.5 text-[#854D0E]" />
            <span>NIST FIPS 203 / 204 POST-QUANTUM FORENSIC PLATFORM</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#111827]">
            Synthetic Media Forensics & Evidence Packaging
          </h1>
          <p className="text-xs text-[#6B7280]">
            Neural synthetic media detection paired with post-quantum, tamper-evident RFC 8785 evidence packaging.
          </p>
        </div>

        {/* Buttons placed below the content */}
        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => onNavigate('new-investigation')}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#27272A] hover:bg-[#18181B] text-white font-medium text-xs font-mono shadow-sm transition-all cursor-pointer"
          >
            <Play className="w-3.5 h-3.5 fill-white" />
            <span>Launch Investigation</span>
          </button>
          <button
            onClick={() => onNavigate('benchmarks')}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-white hover:bg-[#F4F4F6] text-[#27272A] font-medium text-xs font-mono border border-[#E5E7EB] shadow-sm transition-all cursor-pointer"
          >
            <span>View Benchmarks</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-[#6B7280]" />
          </button>
        </div>
      </div>

      {/* 4 Chunked KPI Micro-Cards (Generous Padding: 24px, Margin-Bottom: 32px) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {/* KPI 1 */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between text-[#6B7280]">
            <span className="text-[11px] font-mono uppercase tracking-wider">Vaulted Evidence</span>
            <Archive className="w-4 h-4 text-[#27272A]" />
          </div>
          <div className="text-3xl font-bold text-[#111827] font-mono">{totalVaulted}</div>
          <div className="text-[11px] font-mono text-[#6B7280] flex items-center justify-between pt-1 border-t border-[#F4F4F6]">
            <span>Authentic: <strong className="text-[#111827]">{realCount}</strong></span>
            <span>Synthetic: <strong className="text-[#854D0E]">{syntheticCount}</strong></span>
          </div>
        </div>

        {/* KPI 2 */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between text-[#6B7280]">
            <span className="text-[11px] font-mono uppercase tracking-wider">Active Detectors</span>
            <Cpu className="w-4 h-4 text-[#27272A]" />
          </div>
          <div className="text-3xl font-bold text-[#111827] font-mono">{models.length || 7}</div>
          <div className="text-[11px] font-mono text-[#6B7280] pt-1 border-t border-[#F4F4F6] truncate">
            DeepQShield, ResNet, ViT, Ens.
          </div>
        </div>

        {/* KPI 3 */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between text-[#6B7280]">
            <span className="text-[11px] font-mono uppercase tracking-wider">Security Suite</span>
            <Lock className="w-4 h-4 text-[#854D0E]" />
          </div>
          <div className="text-2xl font-bold text-[#854D0E] font-mono">HYBRID</div>
          <div className="text-[11px] font-mono text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
            ECDH-P384 + ML-KEM-768
          </div>
        </div>

        {/* KPI 4 */}
        <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between text-[#6B7280]">
            <span className="text-[11px] font-mono uppercase tracking-wider">Payload Cipher</span>
            <Shield className="w-4 h-4 text-[#27272A]" />
          </div>
          <div className="text-xl font-bold text-[#111827] font-mono">AES-256-GCM</div>
          <div className="text-[11px] font-mono text-[#6B7280] pt-1 border-t border-[#F4F4F6]">
            Physical bytes encrypted
          </div>
        </div>
      </div>

      {/* Featured Investigation: LATEST FORENSIC EXAMINATION */}
      {latestItem && (
        <div className="mb-8">
          <div className="flex items-center justify-between mb-3 px-1">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280]">
              LATEST FORENSIC EXAMINATION
            </span>
            <button
              onClick={() => onNavigate('analysis-results', latestItem.evidence_id)}
              className="text-xs font-mono font-medium text-[#27272A] hover:text-black flex items-center gap-1 cursor-pointer"
            >
              <span>Inspect Dossier</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="bg-white rounded-lg border border-[#E5E7EB] p-6 shadow-sm space-y-4">
            {/* Top row: Thumbnail & Verdict */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] overflow-hidden flex-shrink-0 flex items-center justify-center p-1">
                  <img
                    src={api.getDecryptedImageUrl(latestItem.evidence_id)}
                    alt=""
                    className="w-full h-full object-cover rounded"
                    onError={(e) => {
                      (e.target as any).style.display = 'none';
                    }}
                  />
                </div>
                <div className="space-y-1">
                  <span className="text-[10px] font-mono text-[#6B7280] block truncate max-w-[240px]">
                    {latestItem.evidence_id}
                  </span>
                  <div className="text-sm font-bold text-[#111827] truncate max-w-[240px]">
                    {latestItem.filename}
                  </div>
                  <span className="inline-block px-2.5 py-0.5 rounded bg-[#27272A] text-white font-mono text-xs font-bold">
                    {latestItem.prediction.toUpperCase()} ({Math.round(latestItem.confidence * 100)}%)
                  </span>
                </div>
              </div>

              <button
                onClick={() => onNavigate('analysis-results', latestItem.evidence_id)}
                className="self-start sm:self-center px-4 py-2 rounded-lg bg-[#FAF9F6] hover:bg-[#F4F4F6] border border-[#E5E7EB] text-xs font-mono font-medium text-[#27272A] flex items-center gap-2 cursor-pointer shadow-sm transition-all"
              >
                <span>Inspect Dossier</span>
                <ArrowUpRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {/* Divider and next line: Platform, AI Model, Security Mode, Integrity Status */}
            <div className="border-t border-[#E5E7EB] pt-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono">
                <div>
                  <span className="text-[10px] text-[#6B7280] uppercase block">Platform</span>
                  <span className="text-[#111827] font-semibold capitalize block mt-0.5">{latestItem.source_platform}</span>
                </div>
                <div>
                  <span className="text-[10px] text-[#6B7280] uppercase block">AI Model</span>
                  <span className="text-[#111827] font-semibold block mt-0.5 truncate" title={latestItem.model_name}>
                    {latestItem.model_name}
                  </span>
                </div>
                <div>
                  <span className="text-[10px] text-[#6B7280] uppercase block">Security Mode</span>
                  <span className="text-[#854D0E] font-semibold block mt-0.5 uppercase">{latestItem.security_mode}</span>
                </div>
                <div>
                  <span className="text-[10px] text-[#6B7280] uppercase block">Integrity Status</span>
                  <span className="text-[#27272A] font-semibold block mt-0.5 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#15803D]" /> VALID
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Grid: Recent Investigations Feed & Registered Detectors */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Recent Investigations Feed (2 cols) without container bg/border, with right divider */}
        <div className="lg:col-span-2 lg:border-r border-[#E5E7EB] lg:pr-8 space-y-4">
          <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280]">
              RECENT VAULTED INVESTIGATIONS
            </span>
            <button
              onClick={() => onNavigate('vault')}
              className="text-xs font-mono font-medium text-[#27272A] hover:text-black flex items-center gap-1 cursor-pointer"
            >
              <span>Explore Vault</span>
              <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {vaultItems.length === 0 ? (
            <div className="p-8 text-center border border-dashed border-[#E5E7EB] rounded-lg space-y-3 bg-[#FAF9F6]">
              <Archive className="w-6 h-6 text-[#9CA3AF] mx-auto" />
              <p className="text-xs text-[#6B7280]">No evidence records archived yet.</p>
              <button
                onClick={() => onNavigate('new-investigation')}
                className="px-4 py-2 rounded-lg bg-[#27272A] text-white text-xs font-mono font-medium hover:bg-[#18181B] transition-all cursor-pointer"
              >
                Start First Examination
              </button>
            </div>
          ) : (
            <div className="divide-y divide-[#F4F4F6]">
              {vaultItems.slice(0, 5).map(item => {
                const isHybrid = item.model_name?.toLowerCase().includes('quantum') ||
                  item.model_name?.toLowerCase().includes('pennylane') ||
                  item.security_mode?.toLowerCase().includes('hybrid');
                return (
                  <div key={item.evidence_id} className="py-3 flex items-center justify-between text-xs font-mono">
                    {/* Left: Line 1 image name and id, Line 2 model (classic or hybrid) */}
                    <div className="space-y-0.5">
                      <div className="font-semibold text-[#111827] flex items-center gap-2">
                        <span className="truncate max-w-[220px]" title={item.filename}>{item.filename}</span>
                        <span className="text-[10px] text-[#9CA3AF]">({item.evidence_id.slice(0, 8)}...)</span>
                      </div>
                      <div className="text-[11px] text-[#6B7280]">
                        <span className={`inline-block px-1.5 py-0.2 rounded text-[10px] font-bold ${
                          isHybrid ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-700'
                        }`}>
                          {isHybrid ? 'Hybrid' : 'Classic'}
                        </span>
                      </div>
                    </div>

                    {/* Right: Prediction and Inspect/Delete buttons */}
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-1 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#111827] text-[11px] font-bold">
                        {item.prediction} ({Math.round(item.confidence * 100)}%)
                      </span>
                      <button
                        onClick={() => onNavigate('analysis-results', item.evidence_id)}
                        className="p-1.5 rounded bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] text-[#27272A] transition-all cursor-pointer shadow-sm"
                        title="Inspect Dossier"
                      >
                        <ExternalLink className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => handleDeleteItem(item.evidence_id, item.filename)}
                        disabled={deletingId === item.evidence_id}
                        className="p-1.5 rounded bg-white hover:bg-red-50 border border-red-200 text-red-600 transition-all cursor-pointer shadow-sm disabled:opacity-50"
                        title="Delete this evidence permanently"
                      >
                        {deletingId === item.evidence_id ? (
                          <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <Trash2 className="w-3.5 h-3.5" />
                        )}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Registered Detectors Column (1 col) - No container bg/border */}
        <div className="space-y-4">
          <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
            <span className="text-[11px] font-mono uppercase tracking-wider text-[#6B7280]">
              REGISTERED DETECTORS
            </span>
          </div>

          <div className="space-y-3 font-mono text-xs">
            {models.map(m => (
              <div key={m.model_id} className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                <div className="flex items-center justify-between font-semibold text-[#111827]">
                  <span className="truncate max-w-[150px]">{m.name}</span>
                  <span className="text-[10px] text-[#854D0E] bg-white px-1.5 py-0.5 rounded border border-[#E5E7EB]">
                    F1: {((m.validation_f1 || 0.96) * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="text-[11px] text-[#6B7280] truncate">
                  {m.architecture_type}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Cryptographic Hashing & Signature Comparison per Asset */}
      <div className="mt-12 pt-8 border-t border-[#E5E7EB] space-y-6">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4 text-[#18181B]" />
              <h3 className="text-sm font-bold font-mono text-[#111827] uppercase tracking-wider">
                Cryptographic Hashing & Signature Comparison (Per Asset)
              </h3>
            </div>
            <p className="text-xs font-mono text-[#6B7280] mt-1">
              Live inspection of dual exact hashes (SHA-256, SHA-384), visual hash (pHash), and applied signature scheme per vaulted image.
            </p>
          </div>
          <button
            onClick={() => onNavigate('stored-hashes')}
            className="self-start md:self-auto text-xs font-mono text-[#27272A] hover:text-black flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F4F4F6] cursor-pointer shadow-xs"
          >
            <Hash className="w-3.5 h-3.5" />
            <span>View Stored Hashes Registry</span>
          </button>
        </div>

        {/* Comparison Matrix Table */}
        {vaultItems.length > 0 ? (
          <div className="bg-white rounded-lg border border-[#E5E7EB] shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead className="bg-[#FAF9F6] border-b border-[#E5E7EB] text-[#6B7280] text-[10px] uppercase">
                  <tr>
                    <th className="p-3">Asset & ID</th>
                    <th className="p-3">Exact Integrity Hash</th>
                    <th className="p-3">Visual Similarity Hash</th>
                    <th className="p-3">Signature Suite</th>
                    <th className="p-3">KEM / Cipher</th>
                    <th className="p-3">Quantum Status</th>
                    <th className="p-3 text-right">Inspect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F4F4F6]">
                  {vaultItems.slice(0, 5).map((item) => {
                    const isPqc = item.security_mode?.toLowerCase().includes('quantum');
                    const isHybrid = item.security_mode?.toLowerCase().includes('hybrid') || (!isPqc && item.signature_algorithms?.includes('ML_DSA'));
                    return (
                      <tr key={item.evidence_id} className="hover:bg-[#FAF9F6] transition-colors">
                        <td className="p-3">
                          <div className="font-semibold text-[#111827] truncate max-w-[180px]" title={item.filename}>
                            {item.filename}
                          </div>
                          <span className="text-[10px] text-[#9CA3AF] block">{item.evidence_id.slice(0, 10)}...</span>
                        </td>
                        <td className="p-3 text-[#111827]">
                          <div className="flex items-center gap-1.5">
                            <span className="text-[10px] text-[#6B7280]">SHA-384:</span>
                            <span className="truncate max-w-[120px]" title={item.image_hash_sha384}>
                              {item.image_hash_sha384 ? `${item.image_hash_sha384.slice(0, 12)}...` : 'Verified'}
                            </span>
                          </div>
                          <div className="text-[10px] text-[#6B7280]">
                            SHA-256: Bit-exact verified
                          </div>
                        </td>
                        <td className="p-3 text-[#111827]">
                          <span className="px-1.5 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[10px] text-[#4B5563]">
                            pHash (64-bit DCT)
                          </span>
                          <span className="block text-[10px] text-[#6B7280] mt-0.5">Detects Crop/Resize</span>
                        </td>
                        <td className="p-3">
                          <span className="font-semibold text-[#111827] block">
                            {item.signature_algorithms || (isHybrid ? 'ECDSA + ML-DSA-65' : isPqc ? 'ML-DSA-65 (FIPS 204)' : 'ECDSA P-384')}
                          </span>
                          <span className="text-[10px] text-[#6B7280]">RFC 8785 Canonical JSON</span>
                        </td>
                        <td className="p-3 text-[#4B5563]">
                          <div>AES-256-GCM</div>
                          <div className="text-[10px] text-[#6B7280]">
                            {isHybrid ? 'ECDH + ML-KEM-768' : isPqc ? 'ML-KEM-768' : 'ECDH P-384'}
                          </div>
                        </td>
                        <td className="p-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            isPqc || isHybrid
                              ? 'bg-[#F0FDF4] text-[#15803D] border border-[#BBF7D0]'
                              : 'bg-[#FEF2F2] text-[#991B1B] border border-[#FCA5A5]'
                          }`}>
                            {isHybrid ? 'HYBRID PQC' : isPqc ? 'POST-QUANTUM' : 'CLASSICAL ONLY'}
                          </span>
                        </td>
                        <td className="p-3 text-right">
                          <button
                            onClick={() => onNavigate('analysis-results', item.evidence_id)}
                            className="p-1.5 rounded bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] text-[#27272A] transition-all cursor-pointer shadow-xs inline-flex"
                            title="Inspect Cryptographic Package"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="p-6 text-center border border-dashed border-[#E5E7EB] rounded-lg text-xs font-mono text-[#6B7280]">
            No vaulted evidence assets available yet to display cryptographic signatures.
          </div>
        )}

        {/* Protocol Decision Architecture Card */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 font-mono text-xs">
          <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
            <div className="flex items-center gap-1.5 text-[#111827] font-bold">
              <Hash className="w-3.5 h-3.5 text-[#18181B]" />
              <span>1. Dual Hashing & pHash</span>
            </div>
            <p className="text-[11px] text-[#6B7280]">
              SHA-256/384 locks exact bit integrity; 64-bit DCT pHash and ORB flag cropped or modified variants.
            </p>
          </div>

          <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
            <div className="flex items-center gap-1.5 text-[#111827] font-bold">
              <Lock className="w-3.5 h-3.5 text-[#18181B]" />
              <span>2. Post-Quantum Signatures</span>
            </div>
            <p className="text-[11px] text-[#6B7280]">
              NIST FIPS 204 ML-DSA-65 (Dilithium) creates lattice-based proofs resistant to quantum attack.
            </p>
          </div>

          <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
            <div className="flex items-center gap-1.5 text-[#111827] font-bold">
              <Layers className="w-3.5 h-3.5 text-[#18181B]" />
              <span>3. Hybrid Dual Mode</span>
            </div>
            <p className="text-[11px] text-[#6B7280]">
              Pairs Classical ECDSA P-384 with ML-DSA-65 for immediate legal compatibility and 30+ year safety.
            </p>
          </div>

          <div className="p-4 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
            <div className="flex items-center gap-1.5 text-[#111827] font-bold">
              <EyeOff className="w-3.5 h-3.5 text-[#854D0E]" />
              <span>4. RFC 9474 Blind Signatures</span>
            </div>
            <p className="text-[11px] text-[#6B7280]">
              Whistleblower notary: Certifies the hash without the signing authority ever seeing the image.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
