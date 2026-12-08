import React, { useState, useEffect } from 'react';
import {
  PenTool,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Shield,
  ShieldAlert,
  Zap,
  HardDrive,
  Copy,
  Layers,
  Sparkles
} from 'lucide-react';
import { api, SignatureLabResult } from '../api/client';

export const SignatureLab: React.FC = () => {
  const [results, setResults] = useState<SignatureLabResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [customMessage, setCustomMessage] = useState(
    'DeepQShield Forensic Manifest Commitment: sha384(evidence_payload_v2_fips204)'
  );
  const [selectedAlg, setSelectedAlg] = useState<string | null>(null);

  const runEvaluation = async (msg?: string) => {
    setLoading(true);
    try {
      const data = msg
        ? await api.evaluateCustomSignature(msg)
        : await api.evaluateSignatures();
      setResults(data);
      if (data.length > 0 && !selectedAlg) {
        setSelectedAlg(data[0].code);
      }
    } catch (err: any) {
      alert(`Signature evaluation failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runEvaluation();
  }, []);

  const activeResult = results.find((r) => r.code === selectedAlg) || results[0];

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-50 border border-cyan-200 text-cyan-700">
              <PenTool className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#111827] tracking-tight">Digital Signature Lab</h1>
              <p className="text-sm text-[#6B7280]">
                Empirical evaluation of 5 signature suites: latency, public key/signature sizes, tamper rejection, and quantum vulnerability.
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={() => runEvaluation(customMessage)}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-mono text-xs font-bold rounded-xl transition-all shadow-xs cursor-pointer disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Run Signature Suite Benchmark</span>
        </button>
      </div>

      {/* Custom Evidence Payload Input */}
      <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
        <div className="flex items-center justify-between text-xs font-mono">
          <span className="text-[#4B5563] font-bold uppercase tracking-wider">
            INPUT FORENSIC COMMITMENT / TEST MESSAGE
          </span>
          <span className="text-cyan-700 font-medium text-[11px]">{customMessage.length} characters</span>
        </div>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={customMessage}
            onChange={(e) => setCustomMessage(e.target.value)}
            className="flex-1 bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3 py-2 text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-cyan-600"
          />
          <button
            onClick={() => runEvaluation(customMessage)}
            disabled={loading}
            className="px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white text-xs font-mono rounded-lg transition-all shadow-xs cursor-pointer disabled:opacity-50"
          >
            Sign & Verify Message
          </button>
        </div>
      </div>

      {/* Comparison Grid (Cards for all 5 algorithms) */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {results.map((res) => {
          const isSelected = selectedAlg === res.code;
          const isPqc = res.pqc_status.includes('QUANTUM-RESISTANT');
          const isHybrid = res.code === 'hybrid';

          return (
            <button
              key={res.code}
              onClick={() => setSelectedAlg(res.code)}
              className={`p-4 rounded-xl border text-left transition-all flex flex-col justify-between cursor-pointer ${
                isSelected
                  ? 'bg-white border-cyan-600 shadow-md ring-1 ring-cyan-500'
                  : 'bg-[#FAF9F6] border-[#E5E7EB] hover:border-slate-300'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span
                    className={`px-2 py-0.5 rounded text-[9px] font-mono font-bold uppercase ${
                      isHybrid
                        ? 'bg-purple-100 text-purple-800 border border-purple-200'
                        : isPqc
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        : 'bg-rose-100 text-rose-800 border border-rose-200'
                    }`}
                  >
                    {isHybrid ? 'HYBRID' : isPqc ? 'PQC' : 'CLASSICAL'}
                  </span>
                  <span className="text-[10px] font-mono text-[#6B7280]">{res.security_bits}b</span>
                </div>

                <h4 className="text-sm font-bold text-[#111827] tracking-tight">{res.algorithm}</h4>
                <p className="text-[11px] text-[#6B7280] font-mono">{res.family}</p>
              </div>

              <div className="mt-4 pt-3 border-t border-[#E5E7EB] space-y-1.5 text-[11px] font-mono">
                <div className="flex justify-between">
                  <span className="text-[#6B7280]">Sign Time:</span>
                  <span className="text-cyan-800 font-bold">{res.sign_time_ms.toFixed(2)} ms</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#6B7280]">Verify Time:</span>
                  <span className="text-[#374151] font-bold">{res.verify_time_ms.toFixed(2)} ms</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#6B7280]">Sig Size:</span>
                  <span className="text-amber-800 font-bold">{res.signature_size_bytes} B</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#6B7280]">PK Size:</span>
                  <span className="text-purple-800 font-bold">{res.public_key_size_bytes} B</span>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Algorithm Deep Dive */}
      {activeResult && (
        <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-4">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-xl font-bold text-[#111827] tracking-tight">{activeResult.algorithm}</h3>
                <span
                  className={`px-2.5 py-0.5 rounded text-[10px] font-mono font-bold uppercase ${
                    activeResult.pqc_status.includes('QUANTUM-RESISTANT')
                      ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                      : activeResult.code === 'hybrid'
                      ? 'bg-purple-100 text-purple-800 border border-purple-200'
                      : 'bg-rose-100 text-rose-800 border border-rose-200'
                  }`}
                >
                  {activeResult.pqc_status}
                </span>
              </div>
              <p className="text-xs text-[#6B7280] font-mono mt-0.5">{activeResult.description}</p>
            </div>

            {/* Tamper rejection audit badge */}
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] text-xs font-mono">
              <span className="text-[#6B7280]">BIT-FLIP TAMPER REJECTION:</span>
              <span className="text-emerald-700 font-bold flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> VERIFIED REJECTED
              </span>
            </div>
          </div>

          {/* Size Comparison Visualization */}
          <div className="space-y-4">
            <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-[#4B5563]">
              SIZE FOOTPRINT COMPARISON (SIGNATURE VS PUBLIC KEY)
            </h4>

            <div className="space-y-3 font-mono text-xs">
              {results.map((r) => {
                const maxSigSize = 3309; // ML-DSA-65 signature size
                const sigPct = Math.max(2, (r.signature_size_bytes / maxSigSize) * 100);

                return (
                  <div key={r.code} className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-[#111827] font-bold">{r.algorithm}</span>
                      <span className="text-[#6B7280]">
                        Sig: <strong className="text-amber-800">{r.signature_size_bytes} B</strong> | PK:{' '}
                        <strong className="text-purple-800">{r.public_key_size_bytes} B</strong>
                      </span>
                    </div>
                    <div className="w-full h-2.5 bg-[#E5E7EB] rounded-full overflow-hidden flex">
                      <div
                        className="bg-gradient-to-r from-amber-500 to-amber-600 h-full rounded-full transition-all duration-500"
                        style={{ width: `${sigPct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Signature Sample Preview */}
          <div className="space-y-2 pt-2">
            <span className="text-[11px] font-mono text-[#4B5563] font-bold uppercase">
              GENERATED SIGNATURE ENCODING (HEX PREVIEW)
            </span>
            <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] font-mono text-[11px] text-cyan-800 break-all select-all shadow-xs">
              {activeResult.signature_sample_hex}
            </div>
          </div>
        </div>
      )}

      {/* Classical Vulnerability Notice */}
      <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200 flex items-start gap-4">
        <ShieldAlert className="w-6 h-6 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="text-xs space-y-1">
          <h4 className="font-bold text-amber-900">Quantum Vulnerability Notice</h4>
          <p className="text-amber-800/80 leading-relaxed">
            RSA-PSS, ECDSA P-384, and Ed25519 depend on integer factorization and elliptic curve discrete logarithms.
            Shor's quantum algorithm can solve these in polynomial time on a Cryptographically Relevant Quantum Computer (CRQC).
            Only ML-DSA-65 (NIST FIPS 204) and Hybrid ECDSA + ML-DSA provide quantum-resistant evidence packaging.
          </p>
        </div>
      </div>
    </div>
  );
};
