import React, { useState, useEffect } from 'react';
import {
  UploadCloud,
  FileImage,
  Share2,
  Cpu,
  Shield,
  Lock,
  PenTool,
  CheckCircle2,
  AlertCircle,
  Play,
  Check,
  RefreshCw,
  Sparkles,
  Info,
  Layers,
  ArrowRight,
  Scale
} from 'lucide-react';
import { api, ModelMetadata, DatasetSample, PipelineProgress } from '../api/client';

interface NewInvestigationProps {
  onComplete?: (evidenceId: string) => void;
  onNavigate?: (viewId: string, param?: string) => void;
}

export const NewInvestigation: React.FC<NewInvestigationProps> = ({ onComplete, onNavigate }) => {
  // Stepper state
  const [currentStep, setCurrentStep] = useState<number>(1);

  // Step 1: Input source
  const [sourceType, setSourceType] = useState<'upload' | 'dataset' | 'social'>('upload');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [datasetSamples, setDatasetSamples] = useState<DatasetSample[]>([]);
  const [selectedDatasetFile, setSelectedDatasetFile] = useState<string>('');
  const [socialPlatform, setSocialPlatform] = useState<string>('youtube');
  const [socialInput, setSocialInput] = useState<string>('dQw4w9WgXcQ');

  // Step 2: Model Selection
  const [models, setModels] = useState<ModelMetadata[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('auto');

  // Step 3: Security Mode
  const [securityMode, setSecurityMode] = useState<'automatic' | 'classical' | 'pqc' | 'hybrid'>('hybrid');
  const [autoRationale, setAutoRationale] = useState<string>('');

  // Step 4: Signature Policy
  const [signaturePolicy, setSignaturePolicy] = useState<string>('HYBRID_ECDSA_ML_DSA');
  const [enableBlindSig, setEnableBlindSig] = useState<boolean>(true);

  // Step 5: Execution state
  const [executing, setExecuting] = useState(false);
  const [executionProgress, setExecutionProgress] = useState<PipelineProgress | null>(null);
  const [executionError, setExecutionError] = useState<string | null>(null);

  useEffect(() => {
    // Load models
    api.getModels().then(m => {
      setModels(m);
    });

    // Load dataset samples
    api.getDatasetSamples().then(s => {
      setDatasetSamples(s);
      if (s.length > 0) {
        setSelectedDatasetFile(s[0].filename);
      }
    });

    // Check automatic recommendation
    api.recommendPolicy({
      confidentiality_years: 15,
      recipient_pqc_capable: true,
      recipient_classical_only: false,
      trust_policy: 'critical_forensics',
      package_size_critical: false,
      fips_203_204_mandated: false
    }).then(rec => {
      setAutoRationale(rec.rationale);
    });
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const f = e.target.files[0];
      setSelectedFile(f);
      setPreviewUrl(URL.createObjectURL(f));
    }
  };

  const handleDatasetSelect = (filename: string) => {
    setSelectedDatasetFile(filename);
    setPreviewUrl(`/api/v1/analysis/dataset-samples/${filename}`);
  };

  const handleRunInvestigation = async () => {
    setExecuting(true);
    setExecutionError(null);
    setCurrentStep(5);

    try {
      const formData = new FormData();
      if (sourceType === 'upload') {
        if (!selectedFile) throw new Error("Please select an image file to upload.");
        formData.append('file', selectedFile);
      } else if (sourceType === 'dataset') {
        if (!selectedDatasetFile) throw new Error("Please select a sample dataset image.");
        formData.append('dataset_filename', selectedDatasetFile);
      } else if (sourceType === 'social') {
        if (!socialInput) throw new Error("Please enter a valid social media URL or ID.");
        formData.append('social_platform', socialPlatform);
        formData.append('social_target', socialInput);
      }

      formData.append('selected_model', selectedModel);
      formData.append('selected_model_id', selectedModel);
      formData.append('security_mode', securityMode);
      formData.append('signature_algorithm', signaturePolicy);
      formData.append('enable_blind_signature', enableBlindSig ? 'true' : 'false');

      let initRes;
      if (selectedModel === 'auto') {
        initRes = await api.autoInvestigate(formData);
      } else {
        initRes = await api.startInvestigation(formData);
      }
      const investigationId = initRes.investigation_id;

      // Poll progress until completion
      const interval = setInterval(async () => {
        try {
          const prog = await api.getProgress(investigationId);
          setExecutionProgress(prog);

          if (prog.stage === 'COMPLETED' || prog.progress_pct >= 100) {
            clearInterval(interval);
            setTimeout(() => {
              if (onComplete) onComplete(investigationId);
              if (onNavigate) onNavigate('analysis-results', investigationId);
            }, 1200);
          } else if (prog.stage === 'FAILED' || prog.error) {
            clearInterval(interval);
            setExecutionError(prog.error || 'Forensic investigation pipeline failed');
            setExecuting(false);
          }
        } catch (e: any) {
          clearInterval(interval);
          setExecutionError(e.message || 'Error communicating with pipeline');
          setExecuting(false);
        }
      }, 500);

    } catch (err: any) {
      setExecutionError(err.message || 'Failed to start investigation');
      setExecuting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* STEP 1: Select Image Source */}
      {currentStep === 1 && (
        <div className="space-y-6">
          <div className="space-y-1">
            <div className="text-xs font-mono font-bold text-[#6B7280]">01/05</div>
            <h2 className="text-xl font-bold text-[#111827] flex items-center gap-2">
              <FileImage className="w-5 h-5 text-[#2563EB]" />
              <span>Select Image Input Source</span>
            </h2>
            <p className="text-xs text-[#6B7280]">
              Upload a local file, select from verified benchmark samples, or import from authorized social media.
            </p>
          </div>

          {/* Source Tabs */}
          <div className="flex gap-2 p-1 bg-[#FAF9F6] rounded-xl border border-[#E5E7EB] w-fit">
            {[
              { id: 'upload', label: 'Local File Upload', icon: UploadCloud },
              { id: 'dataset', label: 'Sample Dataset', icon: Layers },
              { id: 'social', label: 'Social Media Import', icon: Share2 },
            ].map(tab => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setSourceType(tab.id as any)}
                  className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                    sourceType === tab.id
                      ? "bg-[#27272A] text-white font-bold shadow-xs"
                      : "text-[#6B7280] hover:text-[#111827]"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* Tab 1: Local Upload */}
          {sourceType === 'upload' && (
            <div className="space-y-4">
              <label className="block border-2 border-dashed border-[#E5E7EB] hover:border-[#18181B] rounded-xl p-8 text-center cursor-pointer transition-all bg-[#FAF9F6]">
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/bmp,image/jfif"
                  className="hidden"
                  onChange={handleFileChange}
                />
                <UploadCloud className="w-12 h-12 text-[#2563EB] mx-auto mb-3 opacity-80" />
                <span className="text-sm font-semibold text-[#111827] block">
                  {selectedFile ? selectedFile.name : "Drag & drop image here or click to browse"}
                </span>
                <span className="text-xs text-[#6B7280] mt-1 block">
                  Supports JPG, PNG, WEBP, BMP, JFIF (up to 50 MB)
                </span>
              </label>

              {previewUrl && (
                <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] flex items-center gap-4">
                  <img src={previewUrl} alt="Preview" className="w-20 h-20 object-cover rounded-lg border border-[#E5E7EB]" />
                  <div>
                    <span className="text-xs font-semibold text-[#111827] block">{selectedFile?.name}</span>
                    <span className="text-[11px] text-[#6B7280] font-mono">
                      {selectedFile ? `${(selectedFile.size / 1024).toFixed(1)} KB` : ''}
                    </span>
                    <span className="text-[10px] text-[#15803D] block mt-1 font-mono">✓ Ready for analysis</span>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Tab 2: Dataset Samples */}
          {sourceType === 'dataset' && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {datasetSamples.map(sample => (
                  <div
                    key={sample.filename}
                    onClick={() => handleDatasetSelect(sample.filename)}
                    className={`p-3 rounded-xl border text-left cursor-pointer transition-all ${
                      selectedDatasetFile === sample.filename
                        ? "bg-[#EFF6FF] border-[#2563EB] shadow-xs"
                        : "bg-[#FAF9F6] border-[#E5E7EB] hover:border-[#9CA3AF]"
                    }`}
                  >
                    <img
                      src={sample.preview_url}
                      alt={sample.filename}
                      className="w-full h-24 object-cover rounded-lg mb-2 border border-[#E5E7EB]"
                    />
                    <div className="text-xs font-semibold text-[#111827] truncate">{sample.filename}</div>
                    <div className="text-[10px] text-[#6B7280] font-mono">
                      {(sample.size_bytes / 1024).toFixed(1)} KB
                    </div>
                    <div className="text-[10px] text-[#2563EB] font-medium truncate mt-0.5">
                      {sample.label_hint}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Tab 3: Social Media Import */}
          {sourceType === 'social' && (
            <div className="space-y-4 max-w-lg">
              <div>
                <label className="text-xs font-mono text-[#6B7280] block mb-1">Select Platform Connector</label>
                <select
                  value={socialPlatform}
                  onChange={(e) => setSocialPlatform(e.target.value)}
                  className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3 py-2 text-xs text-[#111827] focus:outline-none focus:border-[#18181B]"
                >
                  <option value="youtube">YouTube Video Thumbnail (Permitted CDN)</option>
                  <option value="reddit">Reddit Public Photo (i.redd.it Direct)</option>
                  <option value="instagram" disabled>Instagram (Setup Required)</option>
                  <option value="facebook" disabled>Facebook (Setup Required)</option>
                  <option value="x_twitter" disabled>X / Twitter (Setup Required)</option>
                  <option value="telegram" disabled>Telegram (Setup Required)</option>
                  <option value="whatsapp" disabled>WhatsApp Business (Setup Required)</option>
                </select>
              </div>

              <div>
                <label className="text-xs font-mono text-[#6B7280] block mb-1">
                  {socialPlatform === 'youtube' ? 'YouTube Video ID or Watch URL' : 'Image URL'}
                </label>
                <input
                  type="text"
                  value={socialInput}
                  onChange={(e) => setSocialInput(e.target.value)}
                  placeholder={socialPlatform === 'youtube' ? 'e.g. dQw4w9WgXcQ or full URL' : 'https://i.redd.it/...'}
                  className="w-full bg-[#FAF9F6] border border-[#E5E7EB] rounded-lg px-3 py-2 text-xs text-[#111827] font-mono focus:outline-none focus:border-[#18181B]"
                />
              </div>

              <div className="p-3.5 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] text-xs text-[#1E40AF] flex items-start gap-2">
                <Info className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <p>
                  Official CDN and permitted public ingestion preserves exact retrieved bytes, hashes, and platform-specific
                  transformation records without bypassing access limits.
                </p>
              </div>
            </div>
          )}

          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-4 border-t border-[#E5E7EB]">
            <div className="text-xs font-mono text-[#6B7280]">
              Runs 6 independent detectors in parallel, computes top-3 consensus, and indexes perceptual hashes.
            </div>

            <div className="flex items-center gap-2.5 w-full sm:w-auto">
              <button
                onClick={() => setCurrentStep(2)}
                className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#FAF9F6] hover:bg-[#F3F4F6] border border-[#E5E7EB] text-[#374151] font-mono text-xs transition-all cursor-pointer shadow-xs"
              >
                <span>Advanced Options</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>

              <button
                disabled={executing || (sourceType === 'upload' && !selectedFile) || (sourceType === 'dataset' && !selectedDatasetFile) || (sourceType === 'social' && !socialInput)}
                onClick={() => {
                  setSelectedModel('auto');
                  handleRunInvestigation();
                }}
                className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] disabled:opacity-50 text-white font-bold font-mono text-xs transition-all cursor-pointer shadow-xs"
              >
                <Play className="w-3.5 h-3.5 fill-white" />
                <span>Run Full Multi-Model Forensics</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 2: Select AI Model */}
      {currentStep === 2 && (
        <div className="space-y-6">
          <div className="space-y-1">
            <div className="text-xs font-mono font-bold text-[#6B7280]">02/05</div>
            <h2 className="text-xl font-bold text-[#111827] flex items-center gap-2">
              <Cpu className="w-5 h-5 text-[#2563EB]" />
              <span>Select AI Image-Detection Model</span>
            </h2>
            <p className="text-xs text-[#6B7280]">
              Choose automatic consensus (all detectors) or target an individual model.
            </p>
          </div>

          <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Scale className="w-4 h-4 text-[#2563EB] flex-shrink-0" />
              <span className="text-xs text-[#4B5563] font-mono">
                Compare across all models simultaneously in the sandbox?
              </span>
            </div>
            <button
              type="button"
              onClick={() => onNavigate && onNavigate('model-comparison', selectedDatasetFile || undefined)}
              className="px-3 py-1.5 rounded-lg bg-[#27272A] hover:bg-[#18181B] text-white font-mono text-[11px] font-bold cursor-pointer transition-all flex items-center justify-center gap-1.5 whitespace-nowrap shadow-xs"
            >
              <span>Launch Compare All Lab</span>
              <ArrowRight className="w-3 h-3" />
            </button>
          </div>

          {/* Primary Automatic Multi-Model Mode Card */}
          <div
            onClick={() => setSelectedModel('auto')}
            className={`p-5 rounded-xl border transition-all space-y-2.5 relative cursor-pointer ${
              selectedModel === 'auto'
                ? "bg-[#F0FDF4] border-2 border-[#16A34A] shadow-xs"
                : "bg-[#FAF9F6] border border-[#E5E7EB] hover:border-[#9CA3AF]"
            }`}
          >
            <div className="flex flex-wrap items-center gap-1.5 justify-between">
              <div className="flex items-center gap-2.5">
                <div className={`w-4 h-4 rounded-full border flex items-center justify-center ${selectedModel === 'auto' ? "border-[#16A34A] bg-[#16A34A]" : "border-[#9CA3AF]"}`}>
                  {selectedModel === 'auto' && <div className="w-2 h-2 rounded-full bg-white" />}
                </div>
                <span className="text-base font-bold text-[#111827] flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-[#16A34A]" />
                  <span>Automatic Multi-Model Forensics & Top-3 Fusion</span>
                </span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-mono font-bold bg-[#DCFCE7] text-[#15803D] border border-[#BBF7D0] px-2 py-0.5 rounded-full">
                  Recommended Default
                </span>
                <span className="text-[10px] font-mono font-bold bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] px-2 py-0.5 rounded-full">
                  All Detectors + Hash Match
                </span>
              </div>
            </div>

            <p className="text-xs text-[#4B5563]">
              Executes all independent trained detectors, fuses the top-3 validated models into a consensus verdict, and checks historical duplicate/edit hashes.
            </p>

            <div className="pt-2 border-t border-[#E5E7EB] flex flex-wrap items-center gap-3 text-[11px] font-mono text-[#6B7280]">
              <span className="text-[#15803D] font-semibold">• DeepQShield 2026</span>
              <span>• ResNet-50</span>
              <span>• EfficientNet-B4</span>
              <span>• ViT-B/16</span>
              <span>• Classical CNN</span>
              <span>• PennyLane Hybrid Quantum</span>
            </div>
          </div>

          <div className="text-xs font-mono text-[#6B7280] uppercase tracking-wider pt-2 flex items-center gap-2">
            <span>Or select an individual detector for targeted research:</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {models.map(m => {
              const isSelected = selectedModel === m.model_id;
              const isPrimary = m.model_id === 'deepqshield-tuned-v2';
              const isQuantum = m.model_id.includes('quantum') || m.model_id.includes('pennylane');
              const isAvailable = m.is_available !== false;

              return (
                <div
                  key={m.model_id}
                  onClick={() => {
                    if (isAvailable) setSelectedModel(m.model_id);
                  }}
                  className={`p-4 rounded-xl border transition-all space-y-2.5 relative ${
                    !isAvailable
                      ? "bg-[#FAF9F6] border-[#E5E7EB] opacity-60 cursor-not-allowed"
                      : isSelected
                      ? "bg-[#EFF6FF] border-2 border-[#2563EB] shadow-xs cursor-pointer"
                      : "bg-[#FAF9F6] border border-[#E5E7EB] hover:border-[#9CA3AF] cursor-pointer"
                  }`}
                >
                  <div className="absolute top-3 right-3 flex items-center gap-1.5">
                    {!isAvailable && (
                      <span className="text-[10px] font-mono font-bold bg-[#FEFCE8] text-[#854D0E] border border-[#FEF08A] px-2 py-0.5 rounded-full">
                        Not Installed
                      </span>
                    )}
                    {isPrimary && (
                      <span className="text-[10px] font-mono font-bold bg-[#DCFCE7] text-[#15803D] border border-[#BBF7D0] px-2 py-0.5 rounded-full">
                        Primary Model
                      </span>
                    )}
                    {isQuantum && (
                      <span className="text-[10px] font-mono font-bold bg-[#FAF5FF] text-[#7E22CE] border border-[#E9D5FF] px-2 py-0.5 rounded-full">
                        Experimental
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <div className={`w-3.5 h-3.5 rounded-full border flex items-center justify-center ${isSelected ? "border-[#2563EB] bg-[#2563EB]" : "border-[#9CA3AF]"}`}>
                      {isSelected && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                    </div>
                    <span className="text-sm font-bold text-[#111827]">{m.name}</span>
                  </div>

                  <p className="text-xs text-[#6B7280] line-clamp-2">{m.description}</p>

                  <div className="pt-2 border-t border-[#E5E7EB] flex items-center justify-between text-[11px] font-mono">
                    <span className="text-[#6B7280]">{m.architecture_type}</span>
                    <span className="text-[#15803D] font-semibold">
                      F1: {((m.validation_f1 || 0.96) * 100).toFixed(1)}%
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex justify-between pt-4 border-t border-[#E5E7EB]">
            <button
              onClick={() => setCurrentStep(1)}
              className="px-4 py-2 rounded-xl bg-white border border-[#E5E7EB] text-[#4B5563] text-xs font-semibold hover:bg-[#F4F4F6] transition-all cursor-pointer shadow-xs"
            >
              Back
            </button>
            <button
              onClick={() => setCurrentStep(3)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold text-xs transition-all cursor-pointer shadow-xs"
            >
              <span>Continue to Security Policy</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 3: Select Security Mode */}
      {currentStep === 3 && (
        <div className="space-y-6">
          <div className="space-y-1">
            <div className="text-xs font-mono font-bold text-[#6B7280]">03/05</div>
            <h2 className="text-xl font-bold text-[#111827] flex items-center gap-2">
              <Shield className="w-5 h-5 text-[#7E22CE]" />
              <span>Select Cryptographic Security Mode</span>
            </h2>
            <p className="text-xs text-[#6B7280]">
              Configure content key encapsulation, image AES-256-GCM encryption, and quantum resistance.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {[
              {
                id: 'hybrid',
                name: 'Mode C — Hybrid Protection (Recommended)',
                desc: 'ECDH P-384 + NIST ML-KEM-768 with dual ECDSA + ML-DSA signatures. Long-term defense-in-depth.',
                badge: 'Recommended',
                badgeColor: 'bg-[#F3E8FF] text-[#7E22CE] border border-[#D8B4FE]'
              },
              {
                id: 'pqc',
                name: 'Mode B — Post-Quantum Only',
                desc: 'Pure NIST FIPS 203 (ML-KEM-768) and FIPS 204 (ML-DSA-65) lattice cryptography.',
                badge: 'FIPS 203/204',
                badgeColor: 'bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]'
              },
              {
                id: 'classical',
                name: 'Mode A — Classical Suite',
                desc: 'ECDH P-384 and ECDSA P-384 with SHA-384 and AES-256-GCM for legacy verifier compatibility.',
                badge: 'Legacy / Fast',
                badgeColor: 'bg-[#F4F4F6] text-[#4B5563] border border-[#E5E7EB]'
              },
              {
                id: 'automatic',
                name: 'Mode D — Automatic Policy Recommendation',
                desc: 'Dynamically selects optimal cryptographic mode based on confidentiality horizon and recipient capabilities.',
                badge: 'Intelligent',
                badgeColor: 'bg-[#DCFCE7] text-[#15803D] border border-[#BBF7D0]'
              },
            ].map(sec => {
              const isSelected = securityMode === sec.id;
              return (
                <div
                  key={sec.id}
                  onClick={() => setSecurityMode(sec.id as any)}
                  className={`p-4 rounded-xl border cursor-pointer transition-all space-y-2 relative ${
                    isSelected
                      ? "bg-[#FAF5FF] border-2 border-[#9333EA] shadow-xs"
                      : "bg-[#FAF9F6] border border-[#E5E7EB] hover:border-[#9CA3AF]"
                  }`}
                >
                  <span className={`absolute top-3 right-3 text-[10px] font-mono font-bold px-2 py-0.5 rounded-full ${sec.badgeColor}`}>
                    {sec.badge}
                  </span>
                  <div className="flex items-center gap-2">
                    <div className={`w-3.5 h-3.5 rounded-full border flex items-center justify-center ${isSelected ? "border-[#9333EA] bg-[#9333EA]" : "border-[#9CA3AF]"}`}>
                      {isSelected && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                    </div>
                    <span className="text-sm font-bold text-[#111827]">{sec.name}</span>
                  </div>
                  <p className="text-xs text-[#6B7280]">{sec.desc}</p>
                </div>
              );
            })}
          </div>

          {/* Policy Rationale Preview */}
          {autoRationale && (
            <div className="p-3.5 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] space-y-1">
              <span className="text-xs font-mono font-bold text-[#111827] uppercase tracking-wider flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-[#2563EB]" />
                <span>Security Engine Assessment</span>
              </span>
              <p className="text-xs text-[#4B5563] font-sans">{autoRationale}</p>
            </div>
          )}

          <div className="flex justify-between pt-4 border-t border-[#E5E7EB]">
            <button
              onClick={() => setCurrentStep(2)}
              className="px-4 py-2 rounded-xl bg-white border border-[#E5E7EB] text-[#4B5563] text-xs font-semibold hover:bg-[#F4F4F6] transition-all cursor-pointer shadow-xs"
            >
              Back
            </button>
            <button
              onClick={() => setCurrentStep(4)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold text-xs transition-all cursor-pointer shadow-xs"
            >
              <span>Continue to Signature Policy</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* STEP 4: Select Signature Policy */}
      {currentStep === 4 && (
        <div className="space-y-6">
          <div className="space-y-1">
            <div className="text-xs font-mono font-bold text-[#6B7280]">04/05</div>
            <h2 className="text-xl font-bold text-[#111827] flex items-center gap-2">
              <PenTool className="w-5 h-5 text-[#2563EB]" />
              <span>Digital Signature & Blind Certification Policy</span>
            </h2>
            <p className="text-xs text-[#6B7280]">
              Select the digital signature algorithm applied over the RFC 8785 canonical manifest.
            </p>
          </div>

          <div className="space-y-3">
            {[
              { id: 'HYBRID_ECDSA_ML_DSA', name: 'Dual Hybrid (ECDSA P-384 + ML-DSA-65)', desc: 'Dual-signature: verifies both classical and post-quantum keys.' },
              { id: 'ML_DSA_65', name: 'ML-DSA-65 (Dilithium3, FIPS 204)', desc: 'NIST standardized post-quantum module-lattice signature.' },
              { id: 'ECDSA_P384', name: 'ECDSA P-384 / SHA-384', desc: 'Compact NIST elliptic curve signature.' },
              { id: 'RSA_PSS_SHA384', name: 'RSA-PSS 3072 / SHA-384', desc: 'Probabilistic signature scheme with legal precedent.' },
              { id: 'ED25519', name: 'Ed25519 (RFC 8032)', desc: 'High-speed Edwards curve digital signature.' },
            ].map(algo => {
              const isSelected = signaturePolicy === algo.id;
              return (
                <div
                  key={algo.id}
                  onClick={() => setSignaturePolicy(algo.id)}
                  className={`p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between ${
                    isSelected
                      ? "bg-[#EFF6FF] border-2 border-[#2563EB] shadow-xs"
                      : "bg-[#FAF9F6] border border-[#E5E7EB] hover:border-[#9CA3AF]"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <div className={`w-3.5 h-3.5 rounded-full border flex items-center justify-center ${isSelected ? "border-[#2563EB] bg-[#2563EB]" : "border-[#9CA3AF]"}`}>
                      {isSelected && <div className="w-1.5 h-1.5 rounded-full bg-white" />}
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#111827]">{algo.name}</div>
                      <div className="text-[11px] text-[#6B7280]">{algo.desc}</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Blind Signature Option */}
          <div className="p-4 rounded-xl bg-[#FAF9F6] border border-[#E5E7EB] flex items-start gap-3">
            <input
              type="checkbox"
              id="blind-sig-chk"
              checked={enableBlindSig}
              onChange={(e) => setEnableBlindSig(e.target.checked)}
              className="mt-0.5 rounded border-[#E5E7EB] text-[#2563EB] focus:ring-[#2563EB]"
            />
            <div>
              <label htmlFor="blind-sig-chk" className="text-xs font-bold text-[#111827] block cursor-pointer">
                Attach RFC 9474 Blind Notary Certification (RSABSSA-SHA384-PSS)
              </label>
              <p className="text-[11px] text-[#6B7280] mt-0.5">
                Anonymous notary: Authority certifies the blinded hash commitment without seeing the underlying image.
              </p>
            </div>
          </div>

          <div className="flex justify-between pt-4 border-t border-[#E5E7EB]">
            <button
              onClick={() => setCurrentStep(3)}
              className="px-4 py-2 rounded-xl bg-white border border-[#E5E7EB] text-[#4B5563] text-xs font-semibold hover:bg-[#F4F4F6] transition-all cursor-pointer shadow-xs"
            >
              Back
            </button>
            <button
              onClick={handleRunInvestigation}
              className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-[#27272A] hover:bg-[#18181B] text-white font-bold text-xs shadow-xs transition-all cursor-pointer"
            >
              <Play className="w-4 h-4 fill-white" />
              <span>Execute End-to-End Investigation</span>
            </button>
          </div>
        </div>
      )}

      {/* STEP 5: Live Pipeline Execution Stepper */}
      {currentStep === 5 && (
        <div className="space-y-6">
          <div className="space-y-1">
            <div className="text-xs font-mono font-bold text-[#6B7280]">05/05</div>
            <h2 className="text-xl font-bold text-[#111827] flex items-center gap-2">
              <RefreshCw className="w-5 h-5 animate-spin text-[#18181B]" />
              <span>Automated Forensic Pipeline Executing</span>
            </h2>
            <p className="text-xs text-[#6B7280]">
              {executionProgress?.detail || "Initializing cryptographic primitives and model parameters..."}
            </p>
          </div>

          {/* Progress Bar */}
          <div className="space-y-2 max-w-lg mx-auto">
            <div className="flex justify-between text-xs font-mono text-[#6B7280]">
              <span>{executionProgress?.stage || "INITIALIZING"}</span>
              <span className="text-[#2563EB] font-bold">{executionProgress?.progress_pct || 0}%</span>
            </div>
            <div className="w-full h-2.5 bg-[#F4F4F6] rounded-full overflow-hidden border border-[#E5E7EB]">
              <div
                className="h-full bg-gradient-to-r from-[#2563EB] via-[#7C3AED] to-[#15803D] transition-all duration-300"
                style={{ width: `${executionProgress?.progress_pct || 5}%` }}
              />
            </div>
          </div>

          <div className="border-t border-[#E5E7EB] pt-4" />

          {/* 12-Stage Visual Steps */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 max-w-3xl mx-auto text-[11px] font-mono">
            {[
              { id: "SOURCE_VALIDATION", label: "1. Source Validation" },
              { id: "PRESERVE_AND_HASH", label: "2. SHA-256 & 384" },
              { id: "METADATA_EXTRACTION", label: "3. EXIF Extraction" },
              { id: "AI_INFERENCE", label: "4. Neural Inference" },
              { id: "POLICY_RESOLUTION", label: "5. Policy Engine" },
              { id: "IMAGE_ENCRYPTION", label: "6. AES-256-GCM" },
              { id: "MANIFEST_GENERATION", label: "7. RFC 8785 JCS" },
              { id: "DIGITAL_SIGNING", label: "8. Digital Signatures" },
              { id: "BLIND_SIGNATURE", label: "9. Blind Notary" },
              { id: "VAULT_STORAGE", label: "10. Vault Persistence" },
              { id: "VERIFICATION", label: "11. Post-Decryption Check" },
              { id: "COMPLETED", label: "12. Evidence Ready" },
            ].map((st, i) => {
              const currentPct = executionProgress?.progress_pct || 0;
              const threshold = (i + 1) * 8.3;
              const isPassed = currentPct >= threshold;
              return (
                <div
                  key={st.id}
                  className={`p-2 rounded-lg border text-center transition-all ${
                    isPassed
                      ? "bg-[#DCFCE7] border-[#86EFAC] text-[#15803D] font-bold"
                      : "bg-[#FAF9F6] border-[#E5E7EB] text-[#9CA3AF]"
                  }`}
                >
                  <span>{st.label}</span>
                </div>
              );
            })}
          </div>

          {executionError && (
            <div className="p-4 rounded-xl bg-[#FEF2F2] border border-[#FCA5A5] text-[#991B1B] text-xs flex items-center gap-3 max-w-lg mx-auto">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <span>{executionError}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
