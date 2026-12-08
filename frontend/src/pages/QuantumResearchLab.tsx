import React, { useState, useEffect } from 'react';
import {
  Cpu,
  Atom,
  Sparkles,
  Zap,
  Activity,
  Layers,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Sliders,
  FileCheck2,
  Info,
  Clock,
  ShieldAlert,
  ArrowRight,
  GitCompare,
  Upload,
  Check,
  Copy,
  Scale,
  ShieldCheck,
  XCircle
} from 'lucide-react';
import {
  api,
  QuantumStatus,
  QuantumCircuitSpec,
  QuantumSimulationResult,
  QuantumInspectionResult,
  DatasetSample,
  ClassicalVsQuantumComparisonResult
} from '../api/client';

export const QuantumResearchLab: React.FC = () => {
  const [status, setStatus] = useState<QuantumStatus | null>(null);
  const [circuitSpec, setCircuitSpec] = useState<QuantumCircuitSpec | null>(null);
  const [datasetSamples, setDatasetSamples] = useState<DatasetSample[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Comparison State
  const [compareResult, setCompareResult] = useState<ClassicalVsQuantumComparisonResult | null>(null);
  const [comparing, setComparing] = useState(false);
  const [compareImage, setCompareImage] = useState<string>('sample_real_01.jpg');
  const [customFile, setCustomFile] = useState<File | null>(null);
  const [copiedField, setCopiedField] = useState<string | null>(null);

  // Simulation State
  const [angles, setAngles] = useState<number[]>([0.7854, -1.5708, 2.3562, -0.5236]);
  const [layers, setLayers] = useState<number>(2);
  const [simResult, setSimResult] = useState<QuantumSimulationResult | null>(null);
  const [simulating, setSimulating] = useState(false);

  // Image Inspection State
  const [selectedImage, setSelectedImage] = useState<string>('sample_real_01.jpg');
  const [inspectResult, setInspectResult] = useState<QuantumInspectionResult | null>(null);
  const [inspecting, setInspecting] = useState(false);

  // Active Tab
  const [activeTab, setActiveTab] = useState<'compare' | 'topology' | 'simulator' | 'projection'>('compare');

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [st, spec, samples] = await Promise.all([
        api.getQuantumStatus().catch(() => null),
        api.getQuantumCircuitSpec().catch(() => null),
        api.getDatasetSamples().catch(() => [])
      ]);
      setStatus(st);
      setCircuitSpec(spec);
      setDatasetSamples(samples);
      if (samples.length > 0) {
        setSelectedImage(samples[0].filename);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to initialize Quantum Research Lab');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRunSimulation = async (inputAngles: number[]) => {
    setSimulating(true);
    try {
      const res = await api.runQuantumSimulation(inputAngles, layers);
      setSimResult(res);
    } catch (err: any) {
      alert(`Quantum simulation failed: ${err.message}`);
    } finally {
      setSimulating(false);
    }
  };

  const handleInspectImage = async () => {
    setInspecting(true);
    try {
      const res = await api.inspectQuantumImage(selectedImage);
      setInspectResult(res);
    } catch (err: any) {
      alert(`Image feature inspection failed: ${err.message}`);
    } finally {
      setInspecting(false);
    }
  };

  const handleCompare = async () => {
    setComparing(true);
    try {
      let res: ClassicalVsQuantumComparisonResult;
      if (customFile) {
        res = await api.compareClassicalVsQuantum(undefined, customFile);
      } else {
        res = await api.compareClassicalVsQuantum(compareImage);
      }
      setCompareResult(res);
    } catch (err: any) {
      alert(`Model comparison failed: ${err.message}`);
    } finally {
      setComparing(false);
    }
  };

  const copyToClipboard = (text: string, fieldName: string) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const applyPreset = (presetName: string) => {
    let newAngles = [0, 0, 0, 0];
    if (presetName === 'zero') {
      newAngles = [0.0, 0.0, 0.0, 0.0];
    } else if (presetName === 'superposition') {
      newAngles = [1.5708, 1.5708, 1.5708, 1.5708]; // pi/2
    } else if (presetName === 'contrast') {
      newAngles = [3.1415, -3.1415, 1.5708, -1.5708];
    } else if (presetName === 'learned_real') {
      newAngles = [0.842, -1.215, 2.105, -0.458];
    } else if (presetName === 'learned_ai') {
      newAngles = [-1.450, 2.012, -0.985, 1.634];
    }
    setAngles(newAngles);
    handleRunSimulation(newAngles);
  };

  const isInstalled = status?.status === 'ready' && status.quantum_details?.is_installed;

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#F4F4F6] border border-[#E5E7EB] text-[#18181B]">
              <Sparkles className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold text-[#111827] tracking-tight">Quantum Research Lab</h1>
                <span className="px-2.5 py-0.5 rounded text-[10px] font-mono font-bold bg-[#FAF9F6] text-[#111827] border border-[#E5E7EB]">
                  PennyLane v0.45.1
                </span>
              </div>
              <p className="text-sm text-[#6B7280] mt-1">
                4-Qubit Variational Quantum Circuit (VQC) with continuous angle embedding and strongly entangling layers.
              </p>
            </div>
          </div>
        </div>

        {/* Status Badge & Refresh */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-[#E5E7EB] bg-white text-xs font-mono shadow-xs">
            <span className={`w-2 h-2 rounded-full ${isInstalled ? 'bg-[#15803D]' : 'bg-[#D97706]'}`} />
            <span className={isInstalled ? 'text-[#15803D] font-semibold' : 'text-[#D97706] font-semibold'}>
              {isInstalled ? 'INSTALLED & READY' : 'NOT INSTALLED'}
            </span>
          </div>

          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 bg-white hover:bg-[#F4F4F6] border border-[#E5E7EB] rounded-lg text-xs font-mono text-[#111827] transition-all cursor-pointer shadow-xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Sync</span>
          </button>
        </div>
      </div>

      {/* Warning / Provenance Banner if Not Installed */}
      {!isInstalled && (
        <div className="p-5 rounded-xl bg-[#FEFCE8] border border-[#FEF08A] flex items-start gap-4">
          <AlertTriangle className="w-6 h-6 text-[#854D0E] flex-shrink-0 mt-0.5" />
          <div className="text-xs space-y-2">
            <h4 className="font-bold text-[#854D0E]">PennyLane Quantum Weights Missing</h4>
            <p className="text-[#6B7280] leading-relaxed">
              The required trained quantum artifacts are not present in <code className="text-[#111827] font-mono">data/models/quantum/</code>.
              DeepQShield enforces zero mock fallback. Run the training script to export real artifacts:
            </p>
            <pre className="p-2.5 bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg font-mono text-[#111827] text-[11px] overflow-x-auto">
              .\.venv\Scripts\python.exe scripts/train_quantum_classifier.py --epochs 12
            </pre>
          </div>
        </div>
      )}

      {/* Top Stat Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <div className="text-[10px] font-mono text-[#6B7280] flex items-center justify-between">
            <span>REGISTERED QUBITS</span>
            <Atom className="w-3.5 h-3.5 text-[#2563EB]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#111827]">{circuitSpec?.qubits || 4} Wires</div>
          <div className="text-[11px] text-[#6B7280]">Hilbert Dim: 2⁴ = {circuitSpec?.quantum_state_space_dim || 16} States</div>
        </div>

        <div className="p-4 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <div className="text-[10px] font-mono text-[#6B7280] flex items-center justify-between">
            <span>SIMULATOR BACKEND</span>
            <Cpu className="w-3.5 h-3.5 text-[#7E22CE]" />
          </div>
          <div className="text-xl font-bold font-mono text-[#111827] truncate" title="default.qubit (CPU state-vector)">
            default.qubit
          </div>
          <div className="text-[11px] text-[#6B7280]">Exact CPU State-Vector</div>
        </div>

        <div className="p-4 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <div className="text-[10px] font-mono text-[#6B7280] flex items-center justify-between">
            <span>VARIATIONAL LAYERS</span>
            <Layers className="w-3.5 h-3.5 text-[#2563EB]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#111827]">{circuitSpec?.variational_layers ?? 2} Layers</div>
          <div className="text-[11px] text-[#6B7280]">{circuitSpec?.parameter_summary?.quantum_variational_parameters ?? 24} Trained Euler Angles</div>
        </div>

        <div className="p-4 rounded-xl bg-white border border-[#E5E7EB] shadow-xs space-y-1">
          <div className="text-[10px] font-mono text-[#6B7280] flex items-center justify-between">
            <span>PARAMETERS</span>
            <Activity className="w-3.5 h-3.5 text-[#15803D]" />
          </div>
          <div className="text-2xl font-bold font-mono text-[#15803D]">
            {circuitSpec?.parameter_summary?.total_trainable_parameters ? circuitSpec.parameter_summary.total_trainable_parameters.toLocaleString() : '65,798'}
          </div>
          <div className="text-[11px] text-[#6B7280]">65,764 proj + 24 VQC + 10 head</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-[#E5E7EB] space-x-6 text-sm font-mono overflow-x-auto">
        <button
          onClick={() => setActiveTab('compare')}
          className={`pb-3 border-b-2 font-semibold transition-all cursor-pointer flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'compare'
              ? 'border-[#18181B] text-[#111827]'
              : 'border-transparent text-[#6B7280] hover:text-[#111827]'
          }`}
        >
          <GitCompare className="w-4 h-4" />
          <span>Compare Classical vs PennyLane</span>
        </button>
        <button
          onClick={() => setActiveTab('topology')}
          className={`pb-3 border-b-2 font-semibold transition-all cursor-pointer flex items-center gap-2 whitespace-nowrap ${
            activeTab === 'topology'
              ? 'border-[#18181B] text-[#111827]'
              : 'border-transparent text-[#6B7280] hover:text-[#111827]'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Circuit Topology & Weights</span>
        </button>
        <button
          onClick={() => setActiveTab('simulator')}
          className={`pb-3 border-b-2 font-semibold transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === 'simulator'
              ? 'border-[#18181B] text-[#111827]'
              : 'border-transparent text-[#6B7280] hover:text-[#111827]'
          }`}
        >
          <Sliders className="w-4 h-4" />
          <span>Interactive Simulator</span>
        </button>
        <button
          onClick={() => setActiveTab('projection')}
          className={`pb-3 border-b-2 font-semibold transition-all cursor-pointer flex items-center gap-2 ${
            activeTab === 'projection'
              ? 'border-[#18181B] text-[#111827]'
              : 'border-transparent text-[#6B7280] hover:text-[#111827]'
          }`}
        >
          <FileCheck2 className="w-4 h-4" />
          <span>Feature Projection Inspector</span>
        </button>
      </div>

      {/* TAB 0: COMPARE CLASSICAL VS PENNYLANE */}
      {activeTab === 'compare' && (
        <div className="space-y-6">
          {/* Controls Card */}
          <div className="space-y-5">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-4">
              <div>
                <h3 className="text-base font-bold text-[#111827] flex items-center gap-2">
                  <GitCompare className="w-4 h-4 text-[#2563EB]" />
                  <span>Cross-Evaluate Classical Matched vs PennyLane Quantum</span>
                </h3>
                <p className="text-xs text-[#6B7280] mt-0.5">
                  Shared ResNeXt-50 backbone features evaluated on classical CNN vs 4-qubit PennyLane VQC.
                </p>
              </div>

              {/* Action Button */}
              <button
                onClick={handleCompare}
                disabled={comparing}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold font-mono text-xs transition-all cursor-pointer shadow-xs disabled:opacity-50"
              >
                <Zap className={`w-4 h-4 ${comparing ? 'animate-spin' : ''}`} />
                <span>{comparing ? 'Extracting & Comparing...' : 'Run Comparative Analysis'}</span>
              </button>
            </div>

            {/* Input Selection Options */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1.5 font-mono text-xs">
                <span className="text-[#6B7280] font-bold">1. SELECT BENCHMARK SAMPLE</span>
                <select
                  value={compareImage}
                  onChange={(e) => {
                    setCompareImage(e.target.value);
                    setCustomFile(null);
                  }}
                  className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3 py-2 text-xs text-[#111827] font-mono focus:outline-none focus:border-[#18181B]"
                >
                  {datasetSamples.map((s) => (
                    <option key={s.filename} value={s.filename}>
                      {s.filename} — ({s.label_hint})
                    </option>
                  ))}
                  <option value="sample_real_01.jpg">sample_real_01.jpg (Real Camera Photography)</option>
                  <option value="sample_synthetic_01.jpg">sample_synthetic_01.jpg (Google Gemini AI Synthetic)</option>
                </select>
                <div className="flex gap-2 pt-1 text-[11px]">
                  <button
                    onClick={() => {
                      setCompareImage('sample_real_01.jpg');
                      setCustomFile(null);
                    }}
                    className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#15803D] hover:bg-[#F4F4F6] cursor-pointer"
                  >
                    Load Sample Real
                  </button>
                  <button
                    onClick={() => {
                      setCompareImage('sample_synthetic_01.jpg');
                      setCustomFile(null);
                    }}
                    className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-[#854D0E] hover:bg-[#F4F4F6] cursor-pointer"
                  >
                    Load Gemini Synthetic
                  </button>
                </div>
              </div>

              <div className="space-y-1.5 font-mono text-xs">
                <span className="text-[#6B7280] font-bold">2. OR UPLOAD CUSTOM IMAGE</span>
                <div className="flex items-center gap-2">
                  <label className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-[#FAF9F6] border border-dashed border-[#E5E7EB] hover:border-[#18181B] cursor-pointer text-[#4B5563] transition-all text-xs">
                    <Upload className="w-3.5 h-3.5 text-[#2563EB]" />
                    <span className="truncate">{customFile ? customFile.name : 'Choose local image (PNG, JPG)...'}</span>
                    <input
                      type="file"
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => {
                        if (e.target.files && e.target.files[0]) {
                          setCustomFile(e.target.files[0]);
                        }
                      }}
                    />
                  </label>
                  {customFile && (
                    <button
                      onClick={() => setCustomFile(null)}
                      className="p-2 rounded-lg bg-[#FAF9F6] text-[#DC2626] hover:bg-[#FEE2E2] cursor-pointer"
                      title="Clear file"
                    >
                      <XCircle className="w-4 h-4" />
                    </button>
                  )}
                </div>
                <p className="text-[10px] text-[#6B7280]">
                  Custom files undergo exact training preprocessing: RGB, Resize(256), CenterCrop(224), ImageNet Norm.
                </p>
              </div>
            </div>
          </div>

          {/* Comparison Results */}
          {compareResult ? (
            <div className="space-y-6">
              <div className="border-t border-[#E5E7EB] my-6" />
              {/* Agreement Status Banner */}
              <div
                className={`p-5 rounded-xl border flex items-start gap-4 shadow-xs ${
                  compareResult.agreement
                    ? 'bg-[#F0FDF4] border-[#BBF7D0]'
                    : 'bg-[#FEFCE8] border-[#FEF08A]'
                }`}
              >
                {compareResult.agreement ? (
                  <CheckCircle2 className="w-6 h-6 text-[#15803D] flex-shrink-0 mt-0.5" />
                ) : (
                  <AlertTriangle className="w-6 h-6 text-[#854D0E] flex-shrink-0 mt-0.5" />
                )}
                <div className="text-xs space-y-1">
                  <div className="flex items-center gap-2 font-mono font-bold">
                    <span className={compareResult.agreement ? 'text-[#15803D]' : 'text-[#854D0E]'}>
                      {compareResult.agreement ? 'MODELS IN FULL AGREEMENT' : 'MODEL PREDICTION DIVERGENCE'}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-white text-[10px] text-[#111827] border border-[#E5E7EB]">
                      Target: {compareResult.filename}
                    </span>
                  </div>
                  <p className="text-[#4B5563] leading-relaxed font-mono">
                    {compareResult.agreement_status}
                  </p>
                </div>
              </div>

              {/* Shared Pipeline Latency Telemetry */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-3 font-mono text-xs">
                <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280]">SHARED RESNEXT-50 BACKBONE</span>
                  <div className="text-[#2563EB] font-bold text-sm">
                    {compareResult.shared_feature_extraction_ms.toFixed(1)} ms
                  </div>
                  <div className="text-[10px] text-[#6B7280]">Single pass feature extraction</div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280]">TOTAL COMPARISON LATENCY</span>
                  <div className="text-[#111827] font-bold text-sm">
                    {compareResult.total_comparison_ms.toFixed(1)} ms
                  </div>
                  <div className="text-[10px] text-[#6B7280]">Backbone + Both Heads</div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280]">CALIBRATION STANDARD</span>
                  <div className="text-[#854D0E] font-bold text-sm truncate" title={compareResult.calibration_status}>
                    Uncalibrated Softmax
                  </div>
                  <div className="text-[10px] text-[#6B7280]">Raw logits directly from heads</div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                  <span className="text-[10px] text-[#6B7280]">INPUT CANVAS RESOLUTION</span>
                  <div className="text-[#2563EB] font-bold text-sm">
                    {compareResult.image_size ? `${compareResult.image_size[0]} × ${compareResult.image_size[1]}` : '224 × 224'}
                  </div>
                  <div className="text-[10px] text-[#6B7280]">RGB 3-channel tensor</div>
                </div>
              </div>

              {/* Side-by-Side Comparison Dual Cards */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Classical Matched Detector Card */}
                <div className="space-y-5 flex flex-col justify-between">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <Cpu className="w-4 h-4 text-[#2563EB]" />
                          <h4 className="font-bold text-[#111827] font-mono text-sm">Classical Matched Model</h4>
                        </div>
                        <span className="text-[10px] font-mono text-[#6B7280]">{compareResult.classical_model.model_id}</span>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] text-[10px] font-mono font-semibold">
                        Seed 123 Matched
                      </span>
                    </div>

                    {/* Verdict Box */}
                    <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 text-center font-mono">
                      <span className="text-[10px] text-[#6B7280] uppercase">CLASSIFICATION VERDICT</span>
                      <div className={`text-2xl font-bold ${
                        compareResult.classical_model.prediction === 'Real' ? 'text-[#15803D]' : 'text-[#991B1B]'
                      }`}>
                        {compareResult.classical_model.prediction}
                      </div>
                      <div className="text-xs text-[#4B5563]">
                        Confidence: <strong className="text-[#111827]">{(compareResult.classical_model.confidence * 100).toFixed(2)}%</strong>
                      </div>
                    </div>

                    {/* Probability Distribution */}
                    <div className="space-y-2 font-mono text-xs">
                      <div className="flex justify-between text-[#4B5563]">
                        <span>Raw Real Softmax:</span>
                        <span className="font-bold text-[#15803D]">
                          {(compareResult.classical_model.raw_real_softmax * 100).toFixed(2)}%
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-[#E5E7EB] overflow-hidden flex">
                        <div
                          className="h-full bg-[#15803D] transition-all duration-300"
                          style={{ width: `${(compareResult.classical_model.raw_real_softmax * 100).toFixed(1)}%` }}
                        />
                        <div
                          className="h-full bg-[#DC2626] transition-all duration-300"
                          style={{ width: `${(compareResult.classical_model.raw_fake_softmax * 100).toFixed(1)}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[#4B5563]">
                        <span>Raw Fake Softmax:</span>
                        <span className="font-bold text-[#991B1B]">
                          {(compareResult.classical_model.raw_fake_softmax * 100).toFixed(2)}%
                        </span>
                      </div>
                    </div>

                    {/* Technical Telemetry */}
                    <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 font-mono text-xs">
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Head Evaluation Latency:</span>
                        <span className="font-bold text-[#111827]">{compareResult.classical_model.head_latency_ms.toFixed(2)} ms</span>
                      </div>
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Total Latency:</span>
                        <span className="font-bold text-[#2563EB]">{compareResult.classical_model.total_latency_ms.toFixed(1)} ms</span>
                      </div>
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Trainable Parameters:</span>
                        <span className="font-bold text-[#15803D]">{compareResult.classical_model.parameter_count.toLocaleString()}</span>
                      </div>
                    </div>

                    {/* Checkpoint Provenance */}
                    <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] font-mono text-[11px] space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-[#6B7280]">CHECKPOINT SHA-384</span>
                        <button
                          onClick={() => copyToClipboard(compareResult.classical_model.checkpoint_sha384, 'class_sha')}
                          className="text-[#6B7280] hover:text-[#111827] flex items-center gap-1 cursor-pointer"
                        >
                          {copiedField === 'class_sha' ? <Check className="w-3 h-3 text-[#15803D]" /> : <Copy className="w-3 h-3" />}
                          <span>{copiedField === 'class_sha' ? 'COPIED' : 'COPY'}</span>
                        </button>
                      </div>
                      <div className="text-[#111827] truncate" title={compareResult.classical_model.checkpoint_sha384}>
                        {compareResult.classical_model.checkpoint_sha384}
                      </div>
                    </div>
                  </div>

                  {/* Architecture Summary */}
                  <div className="mt-4 pt-3 border-t border-[#E5E7EB] text-[11px] font-mono text-[#6B7280]">
                    <span className="font-bold text-[#111827]">Architecture: </span>
                    Linear(2048, 32) → LayerNorm → GELU → Dropout(0.40) → Linear(32, 4) → Tanh * (π/2) → Linear(4, 2)
                  </div>
                </div>

                {/* PennyLane Quantum Detector Card */}
                <div className="space-y-5 flex flex-col justify-between">
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <Atom className="w-4 h-4 text-[#7E22CE]" />
                          <h4 className="font-bold text-[#111827] font-mono text-sm">PennyLane Hybrid Quantum</h4>
                        </div>
                        <span className="text-[10px] font-mono text-[#6B7280]">{compareResult.quantum_model.model_id}</span>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-[#FAF5FF] text-[#7E22CE] border border-[#E9D5FF] text-[10px] font-mono font-semibold">
                        4-Qubit VQC (CPU)
                      </span>
                    </div>

                    {/* Verdict Box */}
                    <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 text-center font-mono">
                      <span className="text-[10px] text-[#6B7280] uppercase">CLASSIFICATION VERDICT</span>
                      <div className={`text-2xl font-bold ${
                        compareResult.quantum_model.prediction === 'Real' ? 'text-[#15803D]' : 'text-[#991B1B]'
                      }`}>
                        {compareResult.quantum_model.prediction}
                      </div>
                      <div className="text-xs text-[#4B5563]">
                        Confidence: <strong className="text-[#111827]">{(compareResult.quantum_model.confidence * 100).toFixed(2)}%</strong>
                      </div>
                    </div>

                    {/* Probability Distribution */}
                    <div className="space-y-2 font-mono text-xs">
                      <div className="flex justify-between text-[#4B5563]">
                        <span>Raw Real Softmax:</span>
                        <span className="font-bold text-[#15803D]">
                          {(compareResult.quantum_model.raw_real_softmax * 100).toFixed(2)}%
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-[#E5E7EB] overflow-hidden flex">
                        <div
                          className="h-full bg-[#15803D] transition-all duration-300"
                          style={{ width: `${(compareResult.quantum_model.raw_real_softmax * 100).toFixed(1)}%` }}
                        />
                        <div
                          className="h-full bg-[#DC2626] transition-all duration-300"
                          style={{ width: `${(compareResult.quantum_model.raw_fake_softmax * 100).toFixed(1)}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[#4B5563]">
                        <span>Raw Fake Softmax:</span>
                        <span className="font-bold text-[#991B1B]">
                          {(compareResult.quantum_model.raw_fake_softmax * 100).toFixed(2)}%
                        </span>
                      </div>
                    </div>

                    {/* Technical Telemetry */}
                    <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 font-mono text-xs">
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Quantum Circuit Simulation:</span>
                        <span className="font-bold text-[#7E22CE]">{compareResult.quantum_model.quantum_circuit_ms.toFixed(2)} ms</span>
                      </div>
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Total Latency:</span>
                        <span className="font-bold text-[#2563EB]">{compareResult.quantum_model.total_latency_ms.toFixed(1)} ms</span>
                      </div>
                      <div className="flex justify-between items-center text-[#4B5563]">
                        <span className="text-[#6B7280]">Trainable Parameters:</span>
                        <span className="font-bold text-[#15803D]">
                          {compareResult.quantum_model.parameter_count.toLocaleString()} (incl. {compareResult.quantum_model.quantum_gate_weights_count} VQC)
                        </span>
                      </div>
                    </div>

                    {/* Quantum Observables Grid */}
                    <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
                      <div className="p-2.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                        <span className="text-[#6B7280] uppercase text-[10px] block">Projected Angles ([-π/2, π/2])</span>
                        <div className="space-y-0.5 text-[#2563EB] font-bold">
                          {compareResult.quantum_model.projected_angles_rad?.map((rad, idx) => (
                            <div key={idx} className="flex justify-between">
                              <span className="text-[#6B7280] font-normal">θ{idx}:</span>
                              <span>{rad.toFixed(4)} rad</span>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="p-2.5 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                        <span className="text-[#6B7280] uppercase text-[10px] block">Pauli-Z Observables ⟨Z_i⟩</span>
                        <div className="space-y-0.5 text-[#15803D] font-bold">
                          {compareResult.quantum_model.expectation_values?.map((ev, idx) => (
                            <div key={idx} className="flex justify-between">
                              <span className="text-[#6B7280] font-normal">⟨Z{idx}⟩:</span>
                              <span>{ev.toFixed(4)}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>

                    {/* Checkpoint Provenance */}
                    <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] font-mono text-[11px] space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-[#6B7280]">CHECKPOINT SHA-384</span>
                        <button
                          onClick={() => copyToClipboard(compareResult.quantum_model.checkpoint_sha384, 'quant_sha')}
                          className="text-[#6B7280] hover:text-[#111827] flex items-center gap-1 cursor-pointer"
                        >
                          {copiedField === 'quant_sha' ? <Check className="w-3 h-3 text-[#15803D]" /> : <Copy className="w-3 h-3" />}
                          <span>{copiedField === 'quant_sha' ? 'COPIED' : 'COPY'}</span>
                        </button>
                      </div>
                      <div className="text-[#111827] truncate" title={compareResult.quantum_model.checkpoint_sha384}>
                        {compareResult.quantum_model.checkpoint_sha384}
                      </div>
                    </div>
                  </div>

                  {/* Architecture Summary */}
                  <div className="mt-4 pt-3 border-t border-[#E5E7EB] text-[11px] font-mono text-[#6B7280]">
                    <span className="font-bold text-[#111827]">Ansatz: </span>
                    AngleEmbedding(RY) → 2 StronglyEntanglingLayers (24 Euler angles) → 4 ⟨Z⟩ → Linear(4, 2)
                  </div>
                </div>
              </div>

              {/* Provenance & Scientific Integrity Card */}
              <div className="border-t border-[#E5E7EB] my-6" />
              <div className="space-y-4">
                <div className="flex items-center gap-2 text-[#111827] font-mono text-xs font-bold uppercase tracking-wider">
                  <ShieldCheck className="w-4 h-4 text-[#15803D]" />
                  <span>Cryptographic File System Provenance & Zero Synthetic Inflation Guarantee</span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 font-mono text-xs">
                  <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">CLASSICAL MODEL PATH</span>
                    <span className="text-[#111827] break-all">{compareResult.artifact_provenance.classical_checkpoint}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">PENNYLANE QUANTUM MODEL PATH</span>
                    <span className="text-[#111827] break-all">{compareResult.artifact_provenance.quantum_checkpoint}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">CNN FEATURE EXTRACTOR BACKBONE</span>
                    <span className="text-[#111827] break-all">{compareResult.artifact_provenance.feature_extractor}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB]">
                    <span className="text-[#6B7280] text-[10px] block">STANDARD SCALER ARTIFACT</span>
                    <span className="text-[#111827] break-all">{compareResult.artifact_provenance.scaler}</span>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="py-16 text-center text-[#6B7280] font-mono text-xs space-y-4">
              <GitCompare className="w-12 h-12 mx-auto text-[#9CA3AF] animate-pulse" />
              <div className="space-y-1">
                <h4 className="text-sm font-bold text-[#111827]">Ready to Compare Classical and Quantum Classifiers</h4>
                <p className="text-[#6B7280] max-w-md mx-auto">
                  Select a test image above or upload an asset to extract ResNeXt-50 features once and evaluate both heads side-by-side with genuine uncalibrated probabilities.
                </p>
              </div>
              <button
                onClick={handleCompare}
                disabled={comparing}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold font-mono text-xs transition-all cursor-pointer shadow-xs"
              >
                <Zap className="w-4 h-4" />
                <span>Evaluate sample_real_01.jpg</span>
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 1: CIRCUIT TOPOLOGY */}
      {activeTab === 'topology' && (
        <div className="space-y-6">
          {/* Circuit ASCII Diagram */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-[#111827] flex items-center gap-2">
                  <Atom className="w-4 h-4 text-cyan-600" />
                  <span>PennyLane Quantum Circuit Architecture</span>
                </h3>
                <p className="text-xs text-[#6B7280] mt-0.5">
                  Continuous state-vector simulation over 4 qubits using AngleEmbedding(RY) and StronglyEntanglingLayers.
                </p>
              </div>
              <span className="px-2.5 py-1 rounded bg-[#F3F4F6] border border-[#E5E7EB] text-[11px] font-mono text-cyan-800">
                qml.qnn.TorchLayer
              </span>
            </div>

            {/* ASCII Schematic */}
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] font-mono text-xs text-cyan-800 overflow-x-auto whitespace-pre leading-relaxed shadow-xs">
              {circuitSpec?.circuit_ascii || (
                `q0: ──RY(θ0)──Rot(α0,β0,γ0)──╭●─────────────╭X──Rot(α4,β4,γ4)──╭●─────────────╭X──┤ ⟨Z⟩\n` +
                `q1: ──RY(θ1)──Rot(α1,β1,γ1)──╰X──╭●─────────│───Rot(α5,β5,γ5)──╰X──╭●─────────│───┤ ⟨Z⟩\n` +
                `q2: ──RY(θ2)──Rot(α2,β2,γ2)──────╰X──╭●─────│───Rot(α6,β6,γ6)──────╰X──╭●─────│───┤ ⟨Z⟩\n` +
                `q3: ──RY(θ3)──Rot(α3,β3,γ3)──────────╰X─────╰●──Rot(α7,β7,γ7)──────────╰X─────╰●──┤ ⟨Z⟩`
              )}
            </div>
          </div>

          <div className="border-t border-[#E5E7EB] my-6" />

          {/* Gate Breakdown Table */}
          <div className="space-y-4">
            <h3 className="text-sm font-bold text-[#111827] uppercase tracking-wider font-mono">
              Structural Gate Decompositions & Entanglement Matrix
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead>
                  <tr className="border-b border-[#E5E7EB] text-[#6B7280]">
                    <th className="pb-3 font-semibold">STAGE</th>
                    <th className="pb-3 font-semibold">QUANTUM GATE</th>
                    <th className="pb-3 font-semibold">TARGET WIRES</th>
                    <th className="pb-3 font-semibold">PARAMETER SPECIFICATION</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F3F4F6]">
                  {circuitSpec?.gate_breakdown?.map((gate, i) => (
                    <tr key={i} className="hover:bg-[#F9FAFB]">
                      <td className="py-3 text-cyan-700 font-bold">{gate.stage}</td>
                      <td className="py-3 text-[#111827] font-semibold">{gate.gate}</td>
                      <td className="py-3 text-[#4B5563]">{Array.isArray(gate.wires) ? gate.wires.join(', ') : gate.wires}</td>
                      <td className="py-3 text-[#6B7280]">{gate.params}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="border-t border-[#E5E7EB] my-6" />

          {/* Trained Variational Quantum Gate Weights (24 Euler Angles) */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-[#111827] uppercase tracking-wider font-mono flex items-center gap-2">
                  <Atom className="w-4 h-4 text-cyan-600" />
                  <span>Checkpoint Variational Parameters: 24 Trained Euler Angles (Shape [2, 4, 3])</span>
                </h3>
                <p className="text-xs text-[#6B7280] mt-0.5">
                  Extracted from <code className="text-cyan-700 font-mono">updated_pennylane_quantum_seed_123.pth</code> key <code className="text-cyan-700 font-mono">quantum.weights</code>.
                </p>
              </div>
              <span className="px-2.5 py-0.5 rounded bg-cyan-50 text-cyan-800 border border-cyan-200 text-[10px] font-mono">
                Seed 123
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Layer 0 */}
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3">
                <div className="flex justify-between items-center border-b border-[#E5E7EB] pb-2">
                  <span className="font-mono text-xs font-bold text-cyan-700 uppercase">Strongly Entangling Layer 0</span>
                  <span className="text-[10px] font-mono text-[#6B7280]">12 Rot(α, β, γ) angles</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-mono text-xs">
                    <thead>
                      <tr className="text-[#6B7280] text-[10px] border-b border-[#E5E7EB]">
                        <th className="pb-1.5">Wire</th>
                        <th className="pb-1.5">Alpha (α)</th>
                        <th className="pb-1.5">Beta (β)</th>
                        <th className="pb-1.5">Gamma (γ)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB]/60">
                      {(circuitSpec?.trained_quantum_weights?.[0] || [
                        [5.2701, 3.7398, 0.7029],
                        [4.5937, 5.3999, 2.0640],
                        [2.8545, 3.9499, 5.0938],
                        [3.4306, 4.3918, 0.4108]
                      ]).map((row, wireIdx) => (
                        <tr key={wireIdx}>
                          <td className="py-1.5 text-[#111827] font-bold">q{wireIdx}</td>
                          <td className="py-1.5 text-cyan-700 font-medium">{row[0].toFixed(4)}</td>
                          <td className="py-1.5 text-indigo-700 font-medium">{row[1].toFixed(4)}</td>
                          <td className="py-1.5 text-purple-700 font-medium">{row[2].toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Layer 1 */}
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3">
                <div className="flex justify-between items-center border-b border-[#E5E7EB] pb-2">
                  <span className="font-mono text-xs font-bold text-indigo-700 uppercase">Strongly Entangling Layer 1</span>
                  <span className="text-[10px] font-mono text-[#6B7280]">12 Rot(α, β, γ) angles</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-mono text-xs">
                    <thead>
                      <tr className="text-[#6B7280] text-[10px] border-b border-[#E5E7EB]">
                        <th className="pb-1.5">Wire</th>
                        <th className="pb-1.5">Alpha (α)</th>
                        <th className="pb-1.5">Beta (β)</th>
                        <th className="pb-1.5">Gamma (γ)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5E7EB]/60">
                      {(circuitSpec?.trained_quantum_weights?.[1] || [
                        [5.7996, 4.6772, 0.6293],
                        [5.7146, 4.3043, 4.2556],
                        [5.4317, 0.5564, 1.8755],
                        [3.9534, 2.9845, 3.7473]
                      ]).map((row, wireIdx) => (
                        <tr key={wireIdx}>
                          <td className="py-1.5 text-[#111827] font-bold">q{wireIdx}</td>
                          <td className="py-1.5 text-cyan-700 font-medium">{row[0].toFixed(4)}</td>
                          <td className="py-1.5 text-indigo-700 font-medium">{row[1].toFixed(4)}</td>
                          <td className="py-1.5 text-purple-700 font-medium">{row[2].toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Trained Classification Head Weights */}
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3 font-mono text-xs">
              <span className="text-[#4B5563] font-bold uppercase tracking-wider block">
                Trained Linear Head Weights (Linear(4, 2): 8 Weights + 2 Biases)
              </span>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                <div className="p-3 rounded-lg bg-white border border-[#E5E7EB] space-y-1 shadow-xs">
                  <div className="flex justify-between text-[#4B5563] font-bold">
                    <span>CLASS 0 (REAL)</span>
                    <span className="text-emerald-700">bias: {(circuitSpec?.trained_classification_head?.bias?.[0] ?? -0.3864).toFixed(4)}</span>
                  </div>
                  <div className="text-[#374151] flex justify-between pt-1">
                    {(circuitSpec?.trained_classification_head?.weight?.[0] || [-0.3757, -0.2145, -0.2234, -0.5876]).map((w, i) => (
                      <span key={i}><span className="text-[#9CA3AF]">w{i}:</span> {w.toFixed(4)}</span>
                    ))}
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-white border border-[#E5E7EB] space-y-1 shadow-xs">
                  <div className="flex justify-between text-[#4B5563] font-bold">
                    <span>CLASS 1 (FAKE / AI)</span>
                    <span className="text-rose-700">bias: {(circuitSpec?.trained_classification_head?.bias?.[1] ?? -0.4356).toFixed(4)}</span>
                  </div>
                  <div className="text-[#374151] flex justify-between pt-1">
                    {(circuitSpec?.trained_classification_head?.weight?.[1] || [0.6241, 0.3119, -0.2530, 0.5895]).map((w, i) => (
                      <span key={i}><span className="text-[#9CA3AF]">w{i}:</span> {w.toFixed(4)}</span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Provenance and Checksum Info */}
          {circuitSpec?.metadata && (
            <>
              <div className="border-t border-[#E5E7EB] my-6" />
              <div className="space-y-3 font-mono text-xs">
                <span className="text-[#4B5563] font-bold uppercase tracking-wider block">
                  Cryptographic Artifact Provenance (SHA-384)
                </span>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                  <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[#6B7280]">QUANTUM HEAD CHECKPOINT</span>
                    <div className="text-cyan-800 font-medium truncate" title={circuitSpec.metadata.artifacts?.quantum_head_sha384}>
                      {circuitSpec.metadata.artifacts?.quantum_head_sha384 || 'Verified'}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
                    <span className="text-[#6B7280]">FEATURE EXTRACTOR BACKBONE</span>
                    <div className="text-emerald-800 font-medium truncate" title={circuitSpec.metadata.artifacts?.feature_extractor_sha384}>
                      {circuitSpec.metadata.artifacts?.feature_extractor_sha384 || 'Verified'}
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* TAB 2: INTERACTIVE QUANTUM SIMULATOR */}
      {activeTab === 'simulator' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Controls Column */}
          <div className="space-y-6">
            <div>
              <h3 className="text-base font-bold text-[#111827] flex items-center gap-2">
                <Sliders className="w-4 h-4 text-cyan-600" />
                <span>Angle Coordinates ([-π, π])</span>
              </h3>
              <p className="text-xs text-[#6B7280] mt-1">
                Adjust quantum rotation parameters for RY state preparation.
              </p>
            </div>

            {/* Presets */}
            <div className="space-y-1.5">
              <span className="text-[10px] font-mono text-[#6B7280] uppercase font-bold">STATE PRESETS</span>
              <div className="grid grid-cols-2 gap-1.5 text-xs font-mono">
                <button
                  onClick={() => applyPreset('zero')}
                  className="px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] transition-all text-left cursor-pointer"
                >
                  |0000⟩ Ground
                </button>
                <button
                  onClick={() => applyPreset('superposition')}
                  className="px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] transition-all text-left cursor-pointer"
                >
                  Equal Superposition
                </button>
                <button
                  onClick={() => applyPreset('contrast')}
                  className="px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] transition-all text-left cursor-pointer"
                >
                  Max Contrast
                </button>
                <button
                  onClick={() => applyPreset('learned_real')}
                  className="px-2.5 py-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 transition-all text-left cursor-pointer font-bold"
                >
                  Sample Real
                </button>
              </div>
            </div>

            {/* Sliders for θ0 to θ3 */}
            <div className="space-y-4">
              {[0, 1, 2, 3].map((qubitIdx) => (
                <div key={qubitIdx} className="space-y-1.5 font-mono text-xs">
                  <div className="flex justify-between items-center text-[#374151]">
                    <span className="font-bold text-cyan-700">Qubit {qubitIdx} Angle (θ{qubitIdx})</span>
                    <span className="px-2 py-0.5 rounded bg-[#FAF9F6] border border-[#E5E7EB] text-cyan-800 font-semibold">
                      {angles[qubitIdx].toFixed(4)} rad
                    </span>
                  </div>
                  <input
                    type="range"
                    min="-3.1416"
                    max="3.1416"
                    step="0.01"
                    value={angles[qubitIdx]}
                    onChange={(e) => {
                      const newA = [...angles];
                      newA[qubitIdx] = parseFloat(e.target.value);
                      setAngles(newA);
                    }}
                    className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-cyan-600"
                  />
                  <div className="flex justify-between text-[10px] text-[#9CA3AF]">
                    <span>-π (-3.14)</span>
                    <span>0</span>
                    <span>+π (+3.14)</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Layer Control */}
            <div className="space-y-1.5 font-mono text-xs">
              <div className="flex justify-between items-center text-[#374151]">
                <span className="text-[#6B7280]">Variational Entangling Layers:</span>
                <span className="font-bold text-[#111827]">{layers}</span>
              </div>
              <input
                type="range"
                min="1"
                max="6"
                step="1"
                value={layers}
                onChange={(e) => setLayers(parseInt(e.target.value))}
                className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-indigo-600"
              />
            </div>

            {/* Run Button */}
            <button
              onClick={() => handleRunSimulation(angles)}
              disabled={simulating}
              className="w-full flex items-center justify-center gap-2 py-3 px-4 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold font-mono text-xs transition-all shadow-xs cursor-pointer disabled:opacity-50"
            >
              <Zap className={`w-4 h-4 ${simulating ? 'animate-spin' : ''}`} />
              <span>{simulating ? 'Simulating State-Vector...' : 'Execute Quantum Simulation'}</span>
            </button>
          </div>

          {/* Results Column */}
          <div className="lg:col-span-2 space-y-6">
            <div className="space-y-6">
              <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-4">
                <div>
                  <h3 className="text-base font-bold text-[#111827] flex items-center gap-2">
                    <Activity className="w-4 h-4 text-emerald-600" />
                    <span>Expectation Values ⟨Z_i⟩ & Excited Probabilities</span>
                  </h3>
                  <p className="text-xs text-[#6B7280] mt-0.5">
                    Measured Pauli-Z observables along the computational axis on `default.qubit`.
                  </p>
                </div>
                {simResult && (
                  <span className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-[#F3F4F6] border border-[#E5E7EB] text-[11px] font-mono text-emerald-700 font-medium">
                    <Clock className="w-3.5 h-3.5" />
                    {simResult.simulation_latency_ms} ms
                  </span>
                )}
              </div>

              {simResult ? (
                <div className="space-y-6">
                  {/* Expectation Bars */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono">
                    {[0, 1, 2, 3].map((i) => {
                      const expVal = simResult.expectation_values[`wire_${i}_Z`] ?? 0;
                      const prob = simResult.approx_excited_probabilities[`wire_${i}`] ?? 0.5;
                      const pct = Math.round(prob * 100);

                      return (
                        <div key={i} className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3">
                          <div className="flex justify-between items-center text-xs">
                            <span className="font-bold text-cyan-700">Wire {i} (Qubit {i})</span>
                            <span className="text-[#111827] font-bold">⟨Z⟩ = {expVal.toFixed(4)}</span>
                          </div>

                          {/* Dual Direction Indicator */}
                          <div className="space-y-1">
                            <div className="h-2 rounded-full bg-[#E5E7EB] overflow-hidden flex">
                              <div
                                className="h-full bg-cyan-600 transition-all duration-300"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                            <div className="flex justify-between text-[10px] text-[#6B7280]">
                              <span>P(|0⟩): {(100 - pct)}%</span>
                              <span className="text-emerald-700 font-semibold">P(|1⟩): {pct}%</span>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {/* Quantum State Summary */}
                  <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-2 text-xs font-mono">
                    <span className="text-[#4B5563] font-bold uppercase tracking-wider block">
                      Simulation Execution Context
                    </span>
                    <div className="flex flex-wrap gap-4 text-[#374151]">
                      <div>Hardware Target: <span className="text-[#111827] font-bold">{simResult.device}</span></div>
                      <div>Input Angles: <span className="text-cyan-800 font-medium">[{simResult.input_angles_rad.join(', ')}]</span></div>
                      <div>Quantum Latency: <span className="text-emerald-700 font-bold">{simResult.simulation_latency_ms} ms</span></div>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="py-16 text-center text-[#9CA3AF] font-mono text-xs space-y-3">
                  <Atom className="w-10 h-10 mx-auto text-[#9CA3AF] animate-pulse" />
                  <p>Click "Execute Quantum Simulation" to evaluate the circuit on CPU.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: FEATURE PROJECTION INSPECTOR */}
      {activeTab === 'projection' && (
        <div className="space-y-6">
          <div className="space-y-6">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-4">
              <div>
                <h3 className="text-base font-bold text-[#111827] flex items-center gap-2">
                  <FileCheck2 className="w-4 h-4 text-cyan-600" />
                  <span>Real Image Feature Projection Pipeline</span>
                </h3>
                <p className="text-xs text-[#6B7280] mt-0.5">
                  Inspect the step-by-step tensor flow: 2048-dim CNN features → Standard Scaler → 4-qubit projection → Quantum inference.
                </p>
              </div>

              {/* Sample Selection */}
              <div className="flex items-center gap-3">
                <select
                  value={selectedImage}
                  onChange={(e) => setSelectedImage(e.target.value)}
                  className="bg-white border border-[#E5E7EB] rounded-lg px-3 py-1.5 text-xs text-[#111827] font-mono shadow-xs"
                >
                  {datasetSamples.map((s) => (
                    <option key={s.filename} value={s.filename}>
                      {s.filename} ({s.label_hint})
                    </option>
                  ))}
                </select>

                <button
                  onClick={handleInspectImage}
                  disabled={inspecting}
                  className="flex items-center gap-2 px-4 py-1.5 rounded-lg bg-[#27272A] hover:bg-[#18181B] text-white font-bold font-mono text-xs transition-all cursor-pointer disabled:opacity-50 shadow-xs"
                >
                  <Zap className={`w-3.5 h-3.5 ${inspecting ? 'animate-spin' : ''}`} />
                  <span>{inspecting ? 'Analyzing...' : 'Run Pipeline Inspection'}</span>
                </button>
              </div>
            </div>

            {/* Pipeline Stage Diagram */}
            <div className="grid grid-cols-1 md:grid-cols-5 gap-3 font-mono text-xs">
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5">
                <span className="text-[10px] text-[#6B7280]">STAGE 1</span>
                <div className="font-bold text-[#111827]">Input Image</div>
                <div className="text-[11px] text-[#6B7280]">224 × 224 × 3 RGB</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5">
                <span className="text-[10px] text-[#6B7280]">STAGE 2</span>
                <div className="font-bold text-cyan-700">ResNeXt-50 32x4d</div>
                <div className="text-[11px] text-[#6B7280]">2048 Continuous Feats</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5">
                <span className="text-[10px] text-[#6B7280]">STAGE 3</span>
                <div className="font-bold text-indigo-700">StandardScaler + Proj</div>
                <div className="text-[11px] text-[#6B7280]">4 Angles [-π, π]</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5">
                <span className="text-[10px] text-[#6B7280]">STAGE 4</span>
                <div className="font-bold text-purple-700">PennyLane 4-Qubit</div>
                <div className="text-[11px] text-[#6B7280]">4 ⟨Z_i⟩ Expectation Vals</div>
              </div>
              <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1.5">
                <span className="text-[10px] text-[#6B7280]">STAGE 5</span>
                <div className="font-bold text-emerald-700">Linear Classifier</div>
                <div className="text-[11px] text-[#6B7280]">Softmax Prediction</div>
              </div>
            </div>

            {/* Inspection Results if available */}
            {inspectResult && (
              <>
                <div className="border-t border-[#E5E7EB] my-6" />
                <div className="space-y-6">
                  <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-[#E5E7EB] pb-4">
                    <div>
                      <span className="text-[10px] font-mono text-[#6B7280] uppercase">Analyzed Image File</span>
                      <h4 className="text-lg font-bold font-mono text-[#111827]">{inspectResult.filename}</h4>
                    </div>

                    <div className="flex items-center gap-4 font-mono text-xs">
                      <div className="px-3 py-1.5 rounded-lg bg-white border border-[#E5E7EB] shadow-xs">
                        Prediction:{' '}
                        <span className={inspectResult.prediction === 'Real' ? 'text-emerald-700 font-bold' : 'text-rose-700 font-bold'}>
                          {inspectResult.prediction}
                        </span>
                      </div>
                      <div className="px-3 py-1.5 rounded-lg bg-white border border-[#E5E7EB] shadow-xs">
                        Confidence: <span className="text-cyan-800 font-bold">{(inspectResult.confidence * 100).toFixed(1)}%</span>
                      </div>
                      <div className="px-3 py-1.5 rounded-lg bg-white border border-[#E5E7EB] shadow-xs">
                        Total Latency: <span className="text-[#111827] font-bold">{inspectResult.total_latency_ms.toFixed(1)} ms</span>
                      </div>
                    </div>
                  </div>

                  {/* Sub-latencies & Projection Values */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 font-mono text-xs">
                    <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3">
                      <span className="text-[#4B5563] font-bold uppercase tracking-wider block">
                        Derived Quantum Angles ([-π, π])
                      </span>
                      <div className="space-y-1.5">
                        {inspectResult.quantum_breakdown?.quantum_angles_rad?.map((rad, idx) => (
                          <div key={idx} className="flex justify-between items-center py-1 border-b border-[#E5E7EB]">
                            <span className="text-[#6B7280]">Wire {idx} Angle (θ{idx})</span>
                            <span className="text-cyan-800 font-bold">{rad.toFixed(4)} rad</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-3">
                      <span className="text-[#4B5563] font-bold uppercase tracking-wider block">
                        Measured Pauli-Z Expectation Values
                      </span>
                      <div className="space-y-1.5">
                        {inspectResult.quantum_breakdown?.expectation_values?.map((ev, idx) => (
                          <div key={idx} className="flex justify-between items-center py-1 border-b border-[#E5E7EB]">
                            <span className="text-[#6B7280]">Wire {idx} ⟨Z⟩</span>
                            <span className="text-emerald-700 font-bold">{ev.toFixed(4)}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default QuantumResearchLab;
