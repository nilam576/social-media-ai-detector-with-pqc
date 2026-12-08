import React, { useState, useEffect } from 'react';
import { Shield, Cpu, Lock, RefreshCw } from 'lucide-react';
import { api } from '../api/client';

interface NavbarProps {
  activeTab: string;
}

export const Navbar: React.FC<NavbarProps> = ({ activeTab }) => {
  const [activeDevice, setActiveDevice] = useState<'cpu' | 'cuda'>('cpu');
  const [deviceLoading, setDeviceLoading] = useState(false);
  const [backendAlive, setBackendAlive] = useState(true);

  useEffect(() => {
    api.getModels()
      .then(models => {
        if (models.length > 0 && models[0].current_device) {
          setActiveDevice(models[0].current_device as any);
        }
        setBackendAlive(true);
      })
      .catch(() => setBackendAlive(false));
  }, []);

  const handleDeviceToggle = async () => {
    const nextDevice = activeDevice === 'cpu' ? 'cuda' : 'cpu';
    setDeviceLoading(true);
    try {
      await api.setDevice(nextDevice);
      setActiveDevice(nextDevice);
    } catch (e: any) {
      alert(e.message || 'Device switch failed');
    } finally {
      setDeviceLoading(false);
    }
  };

  return (
    <header className="h-16 border-b border-[#E5E7EB] bg-[#FFFFFF] px-8 flex items-center justify-between sticky top-0 z-40">
      {/* Title & Brand */}
      <div className="flex items-center gap-3.5">
        <div className="w-9 h-9 rounded-lg bg-[#27272A] flex items-center justify-center text-white shadow-sm">
          <Shield className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="flex items-center gap-2.5">
            <span className="font-bold tracking-tight text-[#111827] text-base">
              DEEPQSHIELD
            </span>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-[#F4F4F6] text-[#6B7280] border border-[#E5E7EB] uppercase">
              v2.0 PQC Secure
            </span>
          </div>
          <p className="text-[11px] text-[#6B7280] hidden sm:block font-mono">
            AI Forensic Evidence & Post-Quantum Cryptographic Packaging
          </p>
        </div>
      </div>

      {/* Status Indicators & Device Switcher */}
      <div className="flex items-center gap-3">
        {/* Backend health pill */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] text-xs font-mono">
          <div className={`w-2 h-2 rounded-full ${backendAlive ? 'bg-[#27272A]' : 'bg-[#9CA3AF]'}`} />
          <span className="text-[#374151] hidden md:inline text-[11px] font-medium">
            {backendAlive ? 'SYSTEM OPERATIONAL' : 'DISCONNECTED'}
          </span>
        </div>

        {/* Device Switcher */}
        <button
          onClick={handleDeviceToggle}
          disabled={deviceLoading}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FFFFFF] hover:bg-[#F4F4F6] border border-[#E5E7EB] text-xs font-mono transition-all text-[#374151] cursor-pointer"
          title="Toggle Hardware Execution Backend"
        >
          <Cpu className="w-3.5 h-3.5 text-[#6B7280]" />
          <span className="text-[#6B7280] text-[11px]">HW:</span>
          <span className="font-bold text-[#111827] uppercase text-[11px]">{activeDevice}</span>
          {deviceLoading && <RefreshCw className="w-3 h-3 animate-spin text-[#6B7280]" />}
        </button>

        {/* FIPS standard pill */}
        <div className="hidden lg:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] text-[#854D0E] text-[11px] font-mono font-medium">
          <Lock className="w-3.5 h-3.5 text-[#854D0E]" />
          <span>FIPS 203 / 204 ACTIVE</span>
        </div>
      </div>
    </header>
  );
};
