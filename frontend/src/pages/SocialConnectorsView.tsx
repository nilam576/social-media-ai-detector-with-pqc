import React, { useState, useEffect } from 'react';
import {
  Share2,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
  RefreshCw,
  Sliders,
  ShieldCheck,
  ArrowRight,
  Download,
  AlertTriangle,
  Layers,
  UploadCloud
} from 'lucide-react';
import { api, SocialConnectorInfo } from '../api/client';

interface SocialConnectorsViewProps {
  onNavigate?: (viewId: string, param?: string) => void;
}

export const SocialConnectorsView: React.FC<SocialConnectorsViewProps> = ({ onNavigate }) => {
  const [connectors, setConnectors] = useState<SocialConnectorInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedConnector, setSelectedConnector] = useState<SocialConnectorInfo | null>(null);
  const [testUrl, setTestUrl] = useState('');
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<any | null>(null);

  const fetchConnectors = async () => {
    setLoading(true);
    try {
      const data = await api.getSocialConnectors();
      setConnectors(data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConnectors();
  }, []);

  const handleTestImport = async (platformId: string) => {
    setImporting(true);
    setImportResult(null);
    try {
      const res = await api.testSocialImport(platformId, testUrl);
      setImportResult(res);
    } catch (err: any) {
      alert(`Media import failed: ${err.message}`);
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-50 border border-cyan-200 text-cyan-700">
              <Share2 className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#111827] tracking-tight">Social Media Connectors</h1>
              <p className="text-sm text-[#6B7280]">
                Authorized ingestion adapters tracking platform-specific transformations, compression profiles, and provenance.
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={fetchConnectors}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] text-xs font-mono rounded-lg transition-all cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Sync Status</span>
        </button>
      </div>

      {/* Compliance Notice */}
      <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] flex items-start gap-3 text-xs text-[#6B7280] shadow-xs">
        <ShieldCheck className="w-5 h-5 text-cyan-700 flex-shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-[#111827]">Strict Compliance Standard:</strong> DeepQShield operates exclusively via official
          developer APIs and authorized webhooks. We never bypass platform authentication, user consent, paywalls, or privacy
          controls. Platform transformations (lossy WebP/JPEG recompression, metadata stripping, aspect downscaling) are
          recorded as empirical forensic provenance.
        </p>
      </div>

      {/* Connectors Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {connectors.map((c) => {
          const isConnected = c.status === 'connected';

          return (
            <div
              key={c.platform_id}
              className={`p-6 rounded-2xl border transition-all flex flex-col justify-between shadow-xs ${
                isConnected
                  ? 'bg-white border-cyan-400/80 ring-1 ring-cyan-400/30'
                  : 'bg-white border-[#E5E7EB] hover:border-slate-300'
              }`}
            >
              <div className="space-y-4">
                {/* Header */}
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-[10px] font-mono font-bold text-cyan-700 uppercase tracking-wider block">
                      {c.auth_type}
                    </span>
                    <h3 className="text-lg font-bold text-[#111827] tracking-tight">{c.name}</h3>
                  </div>

                  <span
                    className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold uppercase ${
                      isConnected
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        : 'bg-amber-100 text-amber-800 border border-amber-200'
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${isConnected ? 'bg-emerald-600 animate-pulse' : 'bg-amber-600'}`} />
                    {isConnected ? 'Active API' : 'Setup Required'}
                  </span>
                </div>

                {/* Operations & Permissions */}
                <div className="space-y-2 text-xs font-mono">
                  <span className="text-[#6B7280] text-[10px] uppercase block">SUPPORTED MEDIA OPERATIONS:</span>
                  <div className="flex flex-wrap gap-1.5">
                    {c.supported_operations.map((op, i) => (
                      <span key={i} className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#374151] text-[10px]">
                        {op}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Transformation Notes */}
                <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1 text-xs font-mono">
                  <span className="text-[#6B7280] text-[10px] block font-semibold">KNOWN PLATFORM TRANSFORM:</span>
                  <p className="text-[#374151] text-[11px] leading-tight">{c.transformation_notes}</p>
                </div>

                {/* Rate Limits */}
                <div className="flex justify-between items-center text-xs font-mono pt-1 text-[#6B7280]">
                  <span>API Quota:</span>
                  <span className="text-cyan-800 font-bold">
                    {c.rate_limit_remaining} / {c.rate_limit_max} calls
                  </span>
                </div>
              </div>

              {/* Action */}
              <div className="mt-6 pt-4 border-t border-[#E5E7EB] flex items-center justify-between">
                <button
                  onClick={() => {
                    setSelectedConnector(c);
                    setTestUrl(
                      c.platform_id === 'youtube'
                        ? 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
                        : c.platform_id === 'reddit'
                        ? 'https://www.reddit.com/r/pics/comments/sample_image'
                        : ''
                    );
                  }}
                  className="px-3 py-1.5 bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] text-xs font-mono rounded-lg transition-all cursor-pointer"
                >
                  Configure / Test Import
                </button>

                <button
                  onClick={() => onNavigate && onNavigate('new-investigation')}
                  className="text-cyan-700 hover:text-cyan-800 text-xs font-mono flex items-center gap-1 font-semibold cursor-pointer"
                >
                  <span>Manual Ingest</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Test Import Modal */}
      {selectedConnector && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white border border-[#E5E7EB] rounded-2xl max-w-xl w-full p-6 space-y-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-4">
              <div className="flex items-center gap-2">
                <Share2 className="w-5 h-5 text-cyan-700" />
                <h3 className="text-lg font-bold text-[#111827] tracking-tight">
                  Test Import: {selectedConnector.name}
                </h3>
              </div>
              <button
                onClick={() => setSelectedConnector(null)}
                className="text-[#6B7280] hover:text-[#111827] cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 text-xs font-mono">
              <div className="space-y-1">
                <label className="text-[#374151] block font-medium">Permitted Source URL or Content ID:</label>
                <input
                  type="text"
                  value={testUrl}
                  onChange={(e) => setTestUrl(e.target.value)}
                  placeholder="Paste authorized post URL, media ID, or webhook payload..."
                  className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg p-2.5 text-[#111827] focus:outline-none focus:border-cyan-600"
                />
              </div>

              {selectedConnector.status !== 'connected' && (
                <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 space-y-1">
                  <span className="font-bold block">Authorization Credentials Required:</span>
                  <p className="text-[11px] leading-tight text-amber-800/80">
                    This platform connector requires valid developer credentials ({selectedConnector.required_credentials.join(', ')}).
                    You can either configure API keys in environment variables or upload the downloaded media manually.
                  </p>
                </div>
              )}

              {importResult && (
                <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 space-y-2">
                  <div className="flex items-center gap-2 text-emerald-800 font-bold">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Media Successfully Ingested</span>
                  </div>
                  <div className="space-y-1 text-[11px] text-[#374151]">
                    <div>Filename: <strong>{importResult.filename}</strong></div>
                    <div>SHA-256: <code>{importResult.sha256?.slice(0, 24)}...</code></div>
                    <div>Source: {importResult.platform}</div>
                  </div>
                </div>
              )}
            </div>

            <div className="flex items-center justify-end gap-3 pt-4 border-t border-[#E5E7EB]">
              <button
                onClick={() => setSelectedConnector(null)}
                className="px-4 py-2 bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] font-mono text-xs rounded-lg cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={() => handleTestImport(selectedConnector.platform_id)}
                disabled={importing || !testUrl.trim()}
                className="px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-bold font-mono text-xs rounded-xl flex items-center gap-2 cursor-pointer disabled:opacity-50"
              >
                {importing && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                <span>Fetch & Ingest Media</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
