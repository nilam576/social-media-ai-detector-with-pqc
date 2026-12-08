import React, { useState } from 'react';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './pages/Dashboard';
import { NewInvestigation } from './pages/NewInvestigation';
import { AnalysisResults } from './pages/AnalysisResults';
import { EvidenceVaultView } from './pages/EvidenceVaultView';
import { EvidenceVerification } from './pages/EvidenceVerification';
import { CryptoQuantumLab } from './pages/CryptoQuantumLab';
import { BenchmarksView } from './pages/BenchmarksView';
import { SocialConnectorsView } from './pages/SocialConnectorsView';
import { SettingsView } from './pages/SettingsView';
import { StoredHashesView } from './pages/StoredHashesView';

export const App: React.FC = () => {
  const [currentView, setCurrentView] = useState<string>('dashboard');
  const [activeParam, setActiveParam] = useState<string | undefined>(undefined);

  const handleNavigate = (viewId: string, param?: string) => {
    setCurrentView(viewId);
    setActiveParam(param);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const renderActiveView = () => {
    switch (currentView) {
      case 'dashboard':
        return <Dashboard onNavigate={handleNavigate} />;
      case 'new-investigation':
        return <NewInvestigation onNavigate={handleNavigate} />;
      case 'analysis-results':
        return <AnalysisResults investigationId={activeParam} onNavigate={handleNavigate} />;
      case 'vault':
        return <EvidenceVaultView onNavigate={handleNavigate} />;
      case 'stored-hashes':
        return <StoredHashesView onNavigate={handleNavigate} />;
      case 'verify':
        return <EvidenceVerification initialEvidenceId={activeParam} onNavigate={handleNavigate} />;
      case 'history':
        return <EvidenceVaultView onNavigate={handleNavigate} />;
      case 'crypto-quantum-lab':
        return <CryptoQuantumLab />;
      case 'quantum-lab':
        return <CryptoQuantumLab initialTab="quantum" />;
      case 'signature-lab':
        return <CryptoQuantumLab initialTab="signatures" />;
      case 'blind-signature':
        return <CryptoQuantumLab initialTab="blind" />;
      case 'benchmarks':
        return <BenchmarksView />;
      case 'social-connectors':
        return <SocialConnectorsView onNavigate={handleNavigate} />;
      case 'settings':
        return <SettingsView />;
      default:
        return <Dashboard onNavigate={handleNavigate} />;
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F4F6] text-[#111827] flex flex-col font-sans">
      {/* Top Navbar */}
      <Navbar activeTab={currentView} />

      {/* Main Body with Sidebar & Content */}
      <div className="flex flex-1">
        <Sidebar currentView={currentView} onNavigate={handleNavigate} />
        <main className="flex-1 overflow-y-auto min-h-[calc(100vh-4rem)] bg-[#F4F4F6]">
          {renderActiveView()}
        </main>
      </div>
    </div>
  );
};

export default App;
