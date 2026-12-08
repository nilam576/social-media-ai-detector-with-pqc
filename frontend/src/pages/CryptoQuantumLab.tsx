import React, { useState } from 'react';
import { Sparkles, PenTool, EyeOff, Layers } from 'lucide-react';
import { QuantumResearchLab } from './QuantumResearchLab';
import { SignatureLab } from './SignatureLab';
import { BlindSignatureLab } from './BlindSignatureLab';

interface CryptoQuantumLabProps {
  initialTab?: 'quantum' | 'signatures' | 'blind';
}

export const CryptoQuantumLab: React.FC<CryptoQuantumLabProps> = ({ initialTab = 'quantum' }) => {
  const [activeSubTab, setActiveSubTab] = useState<'quantum' | 'signatures' | 'blind'>(initialTab);

  return (
    <div className="space-y-6">
      {/* Top Combined Lab Header & Sub-Navigation */}
      <div className="bg-white border-b border-[#E5E7EB] px-8 pt-6 pb-0">
        <div className="max-w-7xl mx-auto space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h1 className="text-xl font-bold text-[#111827] flex items-center gap-2.5">
                <Layers className="w-5 h-5 text-[#2563EB]" />
                <span>Cryptographic & Quantum Research Lab</span>
              </h1>
              <p className="text-xs text-[#6B7280] mt-0.5">
                Unified experimental sandbox: Quantum machine learning circuits, NIST FIPS 204 lattice signatures, and RFC 9474 blind certifications.
              </p>
            </div>
            <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#4B5563] self-start sm:self-auto">
              RESEARCH SANDBOX
            </span>
          </div>

          {/* Clean Sub-tab Navigation */}
          <div className="flex items-center gap-6 border-t border-[#F4F4F6] pt-2">
            <button
              onClick={() => setActiveSubTab('quantum')}
              className={`pb-3 text-xs font-mono font-bold flex items-center gap-2 cursor-pointer transition-all border-b-2 -mb-px ${
                activeSubTab === 'quantum'
                  ? 'border-[#2563EB] text-[#2563EB]'
                  : 'border-transparent text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Quantum VQC Lab</span>
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#FAF9F6] border border-[#E5E7EB] font-normal text-[#6B7280]">
                PennyLane
              </span>
            </button>

            <button
              onClick={() => setActiveSubTab('signatures')}
              className={`pb-3 text-xs font-mono font-bold flex items-center gap-2 cursor-pointer transition-all border-b-2 -mb-px ${
                activeSubTab === 'signatures'
                  ? 'border-[#2563EB] text-[#2563EB]'
                  : 'border-transparent text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <PenTool className="w-3.5 h-3.5" />
              <span>Digital Signatures Lab</span>
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#FAF9F6] border border-[#E5E7EB] font-normal text-[#6B7280]">
                FIPS 204
              </span>
            </button>

            <button
              onClick={() => setActiveSubTab('blind')}
              className={`pb-3 text-xs font-mono font-bold flex items-center gap-2 cursor-pointer transition-all border-b-2 -mb-px ${
                activeSubTab === 'blind'
                  ? 'border-[#2563EB] text-[#2563EB]'
                  : 'border-transparent text-[#6B7280] hover:text-[#111827]'
              }`}
            >
              <EyeOff className="w-3.5 h-3.5" />
              <span>Blind Signature Lab</span>
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#FAF9F6] border border-[#E5E7EB] font-normal text-[#6B7280]">
                RFC 9474
              </span>
            </button>
          </div>
        </div>
      </div>

      {/* Render Active Lab */}
      <div>
        {activeSubTab === 'quantum' && <QuantumResearchLab />}
        {activeSubTab === 'signatures' && <SignatureLab />}
        {activeSubTab === 'blind' && <BlindSignatureLab />}
      </div>
    </div>
  );
};
