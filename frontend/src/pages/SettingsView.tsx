import React, { useState, useEffect } from 'react';
import {
  Settings,
  Key,
  HardDrive,
  Cpu,
  ShieldCheck,
  Copy,
  CheckCircle2,
  Lock,
  RefreshCw,
  Folder,
  Layers
} from 'lucide-react';
import { api } from '../api/client';

export const SettingsView: React.FC = () => {
  const [keys, setKeys] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [device, setDevice] = useState<'cpu' | 'cuda'>('cpu');
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const fetchKeys = async () => {
    setLoading(true);
    try {
      const data = await api.getPublicKeys();
      setKeys(data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchKeys();
    api.getModels().then((models) => {
      if (models.length > 0 && models[0].current_device) {
        setDevice(models[0].current_device as any);
      }
    });
  }, []);

  const copyKey = (val: string, label: string) => {
    navigator.clipboard.writeText(val);
    setCopiedKey(label);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const handleDeviceSwitch = async (newDevice: 'cpu' | 'cuda') => {
    try {
      await api.setDevice(newDevice);
      setDevice(newDevice);
      alert(`Hardware execution backend switched to ${newDevice.toUpperCase()}`);
    } catch (err: any) {
      alert(`Device switch failed: ${err.message}`);
    }
  };

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-50 border border-cyan-200 text-cyan-700">
              <Settings className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#111827] tracking-tight">System Settings & Cryptographic Key Store</h1>
              <p className="text-sm text-[#6B7280]">
                Persistent vault credentials, hardware accelerator control, and NIST FIPS 203/204 compliance parameters.
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={fetchKeys}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] text-xs font-mono rounded-lg transition-all cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Reload Key Store</span>
        </button>
      </div>

      {/* Hardware Execution Backend */}
      <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
          <div className="flex items-center gap-2">
            <Cpu className="w-5 h-5 text-cyan-700" />
            <h3 className="text-sm font-bold text-[#111827] tracking-tight font-mono">
              PYTORCH HARDWARE EXECUTION BACKEND
            </h3>
          </div>
          <span className="text-xs font-mono text-cyan-800 font-bold">Active: {device.toUpperCase()}</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
          <button
            onClick={() => handleDeviceSwitch('cpu')}
            className={`p-4 rounded-xl border text-left transition-all cursor-pointer ${
              device === 'cpu'
                ? 'bg-cyan-50 border-cyan-400 text-cyan-950 shadow-xs ring-1 ring-cyan-400/50'
                : 'bg-[#FAF9F6] border-[#E5E7EB] text-[#6B7280] hover:border-slate-300'
            }`}
          >
            <div className="flex justify-between items-center">
              <span className="font-bold text-sm block text-[#111827]">CPU Execution Engine</span>
              {device === 'cpu' && <CheckCircle2 className="w-4 h-4 text-cyan-700" />}
            </div>
            <p className="text-[11px] text-[#6B7280] mt-2 leading-relaxed">
              Standard deterministic CPU execution using AVX2/AVX-512 vectorization. Universally compatible with Windows 10/11 laptops and desktops.
            </p>
          </button>

          <button
            onClick={() => handleDeviceSwitch('cuda')}
            className={`p-4 rounded-xl border text-left transition-all cursor-pointer ${
              device === 'cuda'
                ? 'bg-cyan-50 border-cyan-400 text-cyan-950 shadow-xs ring-1 ring-cyan-400/50'
                : 'bg-[#FAF9F6] border-[#E5E7EB] text-[#6B7280] hover:border-slate-300'
            }`}
          >
            <div className="flex justify-between items-center">
              <span className="font-bold text-sm block text-[#111827]">NVIDIA CUDA GPU Acceleration</span>
              {device === 'cuda' && <CheckCircle2 className="w-4 h-4 text-cyan-700" />}
            </div>
            <p className="text-[11px] text-[#6B7280] mt-2 leading-relaxed">
              High-throughput GPU tensor computation via torch.cuda. Falls back cleanly to CPU if no compatible CUDA-capable GPU is detected.
            </p>
          </button>
        </div>
      </div>

      {/* Public Keys Inventory */}
      <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-6">
        <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
          <div className="flex items-center gap-2">
            <Key className="w-5 h-5 text-purple-700" />
            <h3 className="text-sm font-bold text-[#111827] tracking-tight font-mono">
              VAULT PUBLIC KEY REPOSITORY & FINGERPRINTS
            </h3>
          </div>
          <span className="text-xs font-mono text-purple-800 font-semibold">Self-Sovereign Evidence Store</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-[#6B7280] font-mono text-xs flex items-center justify-center gap-2">
            <RefreshCw className="w-4 h-4 animate-spin text-purple-700" />
            <span>Scanning key directory...</span>
          </div>
        ) : keys ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs font-mono">
            {/* Classical ECDH */}
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-[10px] text-[#6B7280] uppercase font-bold">ECDH P-384 KEM PUBLIC KEY</span>
                <button
                  onClick={() => copyKey(keys.ecdh_p384_pem || '', 'ecdh')}
                  className="text-cyan-700 hover:text-cyan-800 text-[10px] flex items-center gap-1 font-semibold cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  <span>{copiedKey === 'ecdh' ? 'COPIED' : 'COPY PEM'}</span>
                </button>
              </div>
              <p className="text-[10px] text-[#6B7280]">Curve: secp384r1 (NIST P-384) | 192-bit security</p>
              <div className="p-2 rounded bg-white border border-[#E5E7EB] text-[10px] text-[#374151] truncate shadow-xs">
                {keys.ecdh_p384_pem?.split('\n')[1] || 'MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...'}
              </div>
            </div>

            {/* Classical ECDSA */}
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-[10px] text-[#6B7280] uppercase font-bold">ECDSA P-384 SIGNATURE PUBLIC KEY</span>
                <button
                  onClick={() => copyKey(keys.ecdsa_p384_pem || '', 'ecdsa')}
                  className="text-cyan-700 hover:text-cyan-800 text-[10px] flex items-center gap-1 font-semibold cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  <span>{copiedKey === 'ecdsa' ? 'COPIED' : 'COPY PEM'}</span>
                </button>
              </div>
              <p className="text-[10px] text-[#6B7280]">FIPS 186-5 Digital Signature Standard</p>
              <div className="p-2 rounded bg-white border border-[#E5E7EB] text-[10px] text-[#374151] truncate shadow-xs">
                {keys.ecdsa_p384_pem?.split('\n')[1] || 'MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...'}
              </div>
            </div>

            {/* Post-Quantum ML-KEM-768 */}
            <div className="p-4 rounded-xl bg-purple-50/50 border border-purple-200 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-[10px] text-purple-900 uppercase font-bold">ML-KEM-768 (KYBER) PUBLIC KEY</span>
                <button
                  onClick={() => copyKey(keys.ml_kem_768_public_key_hex || '', 'mlkem')}
                  className="text-purple-800 hover:text-purple-950 text-[10px] flex items-center gap-1 font-semibold cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  <span>{copiedKey === 'mlkem' ? 'COPIED' : 'COPY HEX'}</span>
                </button>
              </div>
              <p className="text-[10px] text-[#6B7280]">NIST FIPS 203 Module-Lattice Key Encapsulation (1184 Bytes)</p>
              <div className="p-2 rounded bg-white border border-purple-200 text-[10px] text-purple-900 truncate shadow-xs">
                {keys.ml_kem_768_public_key_hex?.slice(0, 48)}...
              </div>
            </div>

            {/* Post-Quantum ML-DSA-65 */}
            <div className="p-4 rounded-xl bg-purple-50/50 border border-purple-200 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-[10px] text-purple-900 uppercase font-bold">ML-DSA-65 (DILITHIUM) PUBLIC KEY</span>
                <button
                  onClick={() => copyKey(keys.ml_dsa_65_public_key_hex || '', 'mldsa')}
                  className="text-purple-800 hover:text-purple-950 text-[10px] flex items-center gap-1 font-semibold cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  <span>{copiedKey === 'mldsa' ? 'COPIED' : 'COPY HEX'}</span>
                </button>
              </div>
              <p className="text-[10px] text-[#6B7280]">NIST FIPS 204 Module-Lattice Digital Signature (1952 Bytes)</p>
              <div className="p-2 rounded bg-white border border-purple-200 text-[10px] text-purple-900 truncate shadow-xs">
                {keys.ml_dsa_65_public_key_hex?.slice(0, 48)}...
              </div>
            </div>
          </div>
        ) : null}
      </div>

      {/* Storage and System Info */}
      <div className="p-6 rounded-2xl bg-white border border-[#E5E7EB] shadow-xs space-y-4">
        <div className="flex items-center gap-2 border-b border-[#E5E7EB] pb-3">
          <Folder className="w-5 h-5 text-[#6B7280]" />
          <h3 className="text-sm font-bold text-[#111827] tracking-tight font-mono">
            LOCAL STORAGE DIRECTORIES & ENVIRONMENT
          </h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
          <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
            <span className="text-[#6B7280] text-[10px] block font-semibold">EVIDENCE VAULT DIR</span>
            <span className="text-[#111827] font-bold block truncate" title="data/vault/">data/vault/</span>
            <span className="text-[10px] text-emerald-700 font-medium">Encrypted Payloads & CEKs</span>
          </div>
          <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
            <span className="text-[#6B7280] text-[10px] block font-semibold">SQLITE DATABASE</span>
            <span className="text-[#111827] font-bold block truncate" title="data/deepqshield.db">data/deepqshield.db</span>
            <span className="text-[10px] text-cyan-800 font-medium">WAL Mode ACID Compliant</span>
          </div>
          <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
            <span className="text-[#6B7280] text-[10px] block font-semibold">PRIVATE KEY STORE</span>
            <span className="text-[#111827] font-bold block truncate" title="data/keys/private/">data/keys/private/</span>
            <span className="text-[10px] text-rose-700 font-medium">Local OS Restrictive ACL</span>
          </div>
        </div>
      </div>
    </div>
  );
};
