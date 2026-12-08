import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import {
  LayoutDashboard,
  Search,
  Cpu,
  FileCheck2,
  Lock,
  Archive,
  CheckCircle2,
  PenTool,
  EyeOff,
  BarChart3,
  Share2,
  History,
  Settings,
  Sparkles,
  Scale,
  Activity,
  Hash
} from 'lucide-react';

interface SidebarProps {
  currentView: string;
  onNavigate: (viewId: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentView, onNavigate }) => {
  const [modelCount, setModelCount] = useState<number>(8);

  useEffect(() => {
    api.getModels().then(models => {
      if (models && models.length > 0) {
        setModelCount(models.length);
      }
    }).catch(() => {});
  }, []);

  const navSections = [
    {
      title: "INVESTIGATION & EVIDENCE",
      items: [
        { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
        { id: "new-investigation", label: "New Investigation", icon: Search, badge: "Guided" },
        { id: "analysis-results", label: "Forensic Dossier", icon: FileCheck2 },
        { id: "vault", label: "Evidence Vault", icon: Archive, badge: "Encrypted" },
        { id: "stored-hashes", label: "Stored Hashes", icon: Hash, badge: "SHA-256" },
        { id: "verify", label: "Evidence Verification", icon: CheckCircle2 },
      ]
    },
    {
      title: "RESEARCH & CRYPTOGRAPHY LABS",
      items: [
        { id: "crypto-quantum-lab", label: "Crypto & Quantum Lab", icon: Sparkles, badge: "3-in-1 Lab" },
        { id: "benchmarks", label: "Empirical Benchmarks", icon: BarChart3 },
      ]
    },
    {
      title: "CONNECTORS & CONFIGURATION",
      items: [
        { id: "social-connectors", label: "Social Connectors", icon: Share2, badge: "7 Sources" },
        { id: "settings", label: "Settings & Keys", icon: Settings },
      ]
    }
  ];

  return (
    <aside className="w-64 border-r border-[#E5E7EB] bg-[#FFFFFF] flex flex-col flex-shrink-0 min-h-[calc(100vh-4rem)]">
      <div className="p-4 flex-1 overflow-y-auto space-y-6">
        {navSections.map((sec, idx) => (
          <div key={idx} className="space-y-1">
            <h4 className="text-[10px] font-mono font-bold tracking-wider text-[#9CA3AF] uppercase px-3 mb-2">
              {sec.title}
            </h4>
            {sec.items.map(item => {
              const Icon = item.icon;
              const isActive = currentView === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onNavigate(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                    isActive
                      ? "bg-[#27272A] text-white font-semibold shadow-sm"
                      : "text-[#4B5563] hover:text-[#111827] hover:bg-[#F4F4F6] border border-transparent"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 ${isActive ? "text-white" : "text-[#6B7280]"}`} />
                    <span>{item.label}</span>
                  </div>
                  {item.badge && (
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded font-mono font-medium ${
                        isActive
                          ? "bg-[#3F3F46] text-white"
                          : "bg-[#F4F4F6] text-[#6B7280] border border-[#E5E7EB]"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        ))}
      </div>

      {/* Footer System Specs */}
      <div className="p-4 border-t border-[#E5E7EB] bg-[#FAF9F6]">
        <div className="p-3 rounded-lg bg-[#FFFFFF] border border-[#E5E7EB] text-[11px] font-mono text-[#6B7280] space-y-1.5 shadow-sm">
          <div className="flex justify-between">
            <span className="text-[#9CA3AF]">CRYPTO SUITE:</span>
            <span className="text-[#111827] font-bold">HYBRID</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[#9CA3AF]">SIGNATURE:</span>
            <span className="text-[#854D0E] font-bold">ECDSA+ML-DSA</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[#9CA3AF]">VAULT CIPHER:</span>
            <span className="text-[#111827] font-bold">AES-256-GCM</span>
          </div>
        </div>
      </div>
    </aside>
  );
};
