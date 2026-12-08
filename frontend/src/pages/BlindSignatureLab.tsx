import React, { useState } from 'react';
import {
  EyeOff,
  CheckCircle2,
  XCircle,
  Shield,
  ShieldAlert,
  ArrowRight,
  RefreshCw,
  Lock,
  Unlock,
  Key,
  Copy,
  Info,
  Clock
} from 'lucide-react';
import { api, BlindSignatureResult } from '../api/client';

export const BlindSignatureLab: React.FC = () => {
  const [commitmentText, setCommitmentText] = useState(
    'DeepQShield Anonymous Forensic Report: sha384(manifest_id_20261015_091)'
  );
  const [result, setResult] = useState<BlindSignatureResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<'rfc9474' | 'textbook'>('rfc9474');

  const executeBlindSignature = async (selectedMode: 'rfc9474' | 'textbook') => {
    setLoading(true);
    setMode(selectedMode);
    try {
      if (selectedMode === 'rfc9474') {
        const data = await api.executeBlindSignature(commitmentText);
        setResult(data);
      } else {
        const data = await api.executeTextbookBlindSignature(commitmentText);
        setResult(data as any);
      }
    } catch (err: any) {
      alert(`Blind signature execution failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-50 border border-cyan-200 text-cyan-700">
              <EyeOff className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold text-[#111827] tracking-tight">RFC 9474 Blind Signature Lab</h1>
                <span className="px-2.5 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-100 text-cyan-800 border border-cyan-200">
                  RSABSSA-SHA384-PSS
                </span>
              </div>
              <p className="text-sm text-[#6B7280]">
                Cryptographic zero-knowledge certification: Third-party signing authority certifies forensic commitment without learning its contents.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => executeBlindSignature('textbook')}
            disabled={loading}
            className="px-3 py-2 bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] text-xs font-mono rounded-lg transition-all cursor-pointer"
            title="Run textbook educational baseline"
          >
            Educational Baseline
          </button>
          <button
            onClick={() => executeBlindSignature('rfc9474')}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-mono text-xs font-bold rounded-xl transition-all shadow-xs cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Execute RFC 9474 Workflow</span>
          </button>
        </div>
      </div>

      {/* Input Form */}
      <div className="p-5 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-3">
        <div className="flex items-center justify-between text-xs font-mono">
          <span className="text-[#4B5563] font-bold uppercase tracking-wider">
            ANONYMOUS EVIDENCE COMMITMENT STRING
          </span>
          <span className="text-cyan-700 font-medium">{commitmentText.length} characters</span>
        </div>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={commitmentText}
            onChange={(e) => setCommitmentText(e.target.value)}
            className="flex-1 bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3 py-2 text-xs font-mono text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-cyan-600"
          />
          <button
            onClick={() => executeBlindSignature('rfc9474')}
            disabled={loading}
            className="px-5 py-2 bg-[#27272A] hover:bg-[#18181B] text-white font-bold text-xs font-mono rounded-lg transition-all shadow-xs cursor-pointer disabled:opacity-50"
          >
            Execute Workflow
          </button>
        </div>
      </div>

      {/* 5-Stage Interactive Pipeline Stepper */}
      <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-6">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-[#111827] tracking-tight font-mono uppercase">
            5-STAGE PROTOCOL WORKFLOW: CLIENT & AUTHORITY SEPARATION
          </h3>
          {result && (
            <span className="text-xs font-mono text-cyan-800">
              Total Execution Time: <strong className="text-[#111827]">{result.stages?.total_latency_ms?.toFixed(2) || '0.00'} ms</strong>
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 font-mono text-xs">
          {/* Stage 1 */}
          <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[#6B7280] text-[10px]">STAGE 1: CLIENT</span>
              <span className="text-cyan-700 font-bold">
                {result?.stages?.commitment_generation_ms?.toFixed(2) || '0.00'} ms
              </span>
            </div>
            <h4 className="font-bold text-[#111827]">Commitment</h4>
            <p className="text-[11px] text-[#6B7280] leading-tight">
              Calculates deterministic SHA-384 digest over canonical manifest.
            </p>
          </div>

          {/* Stage 2 */}
          <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[#6B7280] text-[10px]">STAGE 2: CLIENT</span>
              <span className="text-cyan-700 font-bold">
                {result?.stages?.client_blinding_ms?.toFixed(2) || '0.00'} ms
              </span>
            </div>
            <h4 className="font-bold text-[#111827]">Blinding</h4>
            <p className="text-[11px] text-[#6B7280] leading-tight">
              Generates random scalar r coprime to N and blinds commitment integer.
            </p>
          </div>

          {/* Stage 3 */}
          <div className="p-4 rounded-xl bg-purple-50 border border-purple-200 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-purple-800 text-[10px]">STAGE 3: AUTHORITY</span>
              <span className="text-purple-800 font-bold">
                {result?.stages?.authority_signing_ms?.toFixed(2) || '0.00'} ms
              </span>
            </div>
            <h4 className="font-bold text-purple-950">Blind Sign</h4>
            <p className="text-[11px] text-purple-900/70 leading-tight">
              Authority signs blinded bytes with private key without seeing plaintext.
            </p>
          </div>

          {/* Stage 4 */}
          <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[#6B7280] text-[10px]">STAGE 4: CLIENT</span>
              <span className="text-cyan-700 font-bold">
                {result?.stages?.client_unblinding_ms?.toFixed(2) || '0.00'} ms
              </span>
            </div>
            <h4 className="font-bold text-[#111827]">Unblinding</h4>
            <p className="text-[11px] text-[#6B7280] leading-tight">
              Multiplies by r^(-1) mod N to obtain valid standard RSA-PSS signature.
            </p>
          </div>

          {/* Stage 5 */}
          <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-emerald-800 text-[10px]">STAGE 5: PUBLIC</span>
              <span className="text-emerald-800 font-bold">
                {result?.stages?.verification_ms?.toFixed(2) || '0.00'} ms
              </span>
            </div>
            <h4 className="font-bold text-emerald-950">Verification</h4>
            <p className="text-[11px] text-emerald-900/70 leading-tight">
              Anyone verifies unblinded signature using Authority's public key (e, N).
            </p>
          </div>
        </div>
      </div>

      {/* Result Artifacts Display */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Artifacts Details */}
          <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-[#4B5563]">
                CRYPTOGRAPHIC PROTOCOL ARTIFACTS
              </h4>
              <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                {result.verification_status}
              </span>
            </div>

            <div className="space-y-3 font-mono text-xs">
              <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                <span className="text-[10px] text-[#6B7280] block">CANONICAL COMMITMENT (SHA-384):</span>
                <p className="text-cyan-800 text-[11px] break-all font-medium">{result.artifacts?.canonical_commitment_hex}</p>
              </div>

              <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                <span className="text-[10px] text-[#6B7280] block">BLINDED MESSAGE (SEEN BY AUTHORITY):</span>
                <p className="text-[#374151] text-[11px] break-all">{result.artifacts?.blinded_message_preview}</p>
              </div>

              <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                <span className="text-[10px] text-[#6B7280] block">FINAL UNBLINDED RSA SIGNATURE:</span>
                <p className="text-purple-800 text-[11px] break-all font-medium">{result.artifacts?.unblinded_signature_preview}</p>
              </div>

              <div className="flex justify-between items-center text-[11px] pt-1">
                <span className="text-[#6B7280]">SIGNATURE LENGTH:</span>
                <span className="text-[#111827] font-bold">{result.artifacts?.signature_length_bytes} Bytes</span>
              </div>
            </div>
          </div>

          {/* Privacy & Security Analysis */}
          <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
            <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
              <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-[#4B5563]">
                MATHEMATICAL PRIVACY GUARANTEE
              </h4>
              <span className="text-[10px] font-mono text-[#6B7280]">RFC 9474 Clause 4.2</span>
            </div>

            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-200 space-y-2 text-xs font-mono">
              <span className="text-indigo-900 font-bold block">Authority Blindness Property:</span>
              <p className="text-indigo-800/80 leading-relaxed text-[11px]">
                The random scalar r uniformly masks the commitment over the multiplicative group of integers modulo N.
                Because r is chosen uniformly at random by the client, the authority's view m&apos; is statistically
                independent of the evidence plaintext m. Even with infinite computing power, the signing authority
                cannot link the unblinded signature back to the signing session.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 text-xs font-mono">
              <div className="flex justify-between text-[11px]">
                <span className="text-[#6B7280]">SIGNING AUTHORITY:</span>
                <span className="text-[#111827] font-bold">{result.authority_name}</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-[#6B7280]">RSA MODULUS SIZE:</span>
                <span className="text-cyan-800 font-bold">{result.key_size_bits} Bits</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-[#6B7280]">TAMPER REJECTION TEST:</span>
                <span className="text-emerald-700 font-bold">{result.tamper_rejection}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Post-Quantum Disclosure Notice */}
      <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200 flex items-start gap-4">
        <ShieldAlert className="w-6 h-6 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="text-xs space-y-1">
          <h4 className="font-bold text-amber-900">Post-Quantum Disclosure for Blind Signatures</h4>
          <p className="text-amber-800/80 leading-relaxed">
            Blind RSA signatures compliant with RFC 9474 provide mathematical unlinkability and anonymity against classical
            inspectors. However, RSA-based blind signatures are <strong>not post-quantum secure</strong> because Shor&apos;s
            algorithm solves integer factorization on quantum architectures. For quantum-resistant non-repudiation,
            use DeepQShield&apos;s Mode B (ML-DSA-65) or Mode C (Hybrid Dual-Signatures).
          </p>
        </div>
      </div>
    </div>
  );
};
