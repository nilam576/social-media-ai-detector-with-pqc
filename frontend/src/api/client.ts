/**
 * DeepQShield - Typed Frontend API Client
 * Interfaces with FastAPI backend at /api/v1
 */

const API_BASE = '/api/v1';

export interface ModelMetadata {
  model_id: string;
  name: string;
  checkpoint_path: string;
  checkpoint_sha384: string;
  architecture_type: string;
  required_preprocessing: string;
  label_mapping: Record<string, number>;
  device_compatibility: string;
  is_available: boolean;
  is_loaded: boolean;
  supported_formats: string;
  validation_f1?: number;
  validation_accuracy?: number;
  description: string;
  current_device?: string;
}

export interface DatasetSample {
  filename: string;
  size_bytes: number;
  label_hint: string;
  preview_url: string;
}

export interface PipelineProgress {
  stage: string;
  progress_pct: number;
  detail: string;
  error?: string | null;
}

export interface InvestigationRecord {
  id: string;
  filename: string;
  file_size_bytes: number;
  mime_type: string;
  sha256: string;
  sha384: string;
  source_type: string;
  source_platform: string;
  source_url?: string;
  selected_model_id: string;
  model_name?: string;
  architecture_type?: string;
  ai_prediction: 'Real' | 'AI-Generated';
  ai_confidence: number;
  raw_probabilities?: {
    real: number;
    ai_generated: number;
  };
  raw_real_softmax?: number;
  raw_fake_softmax?: number;
  calibration_status?: string;
  inference_latency_ms: number;
  inference_device?: string;
  checkpoint_sha384?: string;
  preprocessing_version?: string;
  uncertain_review_flag?: boolean;
  review_recommendation?: string;
  security_mode: string;
  resolved_security_mode: string;
  policy_recommendation_reason?: string;
  signature_algorithm: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'verification_failed';
  error_message?: string;
  is_verified: boolean;
  multi_model_results?: MultiModelResult;
  image_matching_result?: ImageMatchResult;
  created_at: string;
  completed_at?: string;
}

export interface DetectorEvaluation {
  model_id: string;
  model_name: string;
  architecture: string;
  prediction: string;
  confidence: number;
  probabilities: {
    real: number;
    ai_generated: number;
  };
  raw_real_softmax: number;
  raw_fake_softmax: number;
  latency_ms: number;
  device: string;
  checkpoint_sha384: string;
  preprocessing: string;
  calibration_status: string;
  is_quantum: boolean;
  validation_f1?: number;
  validation_accuracy?: number;
  quantum_execution?: any;
  error?: string | null;
}

export interface ModelComparisonResponse {
  filename: string;
  image_size: [number, number];
  image_sha256: string;
  image_sha384: string;
  file_size_bytes: number;
  total_models_evaluated: number;
  consensus_prediction: string;
  consensus_percentage: number;
  real_votes: number;
  ai_generated_votes: number;
  agreement_status: string;
  divergence_alert: boolean;
  divergence_advisory: string;
  models: DetectorEvaluation[];
}

export interface DigitalVsBlindComparisonRow {
  scheme: string;
  type: string;
  entities: string;
  signer_message_privacy: string;
  blinded_interaction: boolean;
  pqc_status: string;
  signature_size_bytes: number;
  sign_latency_ms: number;
  verify_latency_ms: number;
  total_protocol_ms?: number;
  security_standard: string;
}

export interface DigitalVsBlindComparisonResponse {
  category: string;
  digital_signatures: SignatureLabResult[];
  blind_protocols: {
    rfc9474: BlindSignatureResult;
    textbook: any;
  };
  comparison_matrix: DigitalVsBlindComparisonRow[];
}

export interface VaultItemSummary {
  evidence_id: string;
  filename: string;
  source_platform: string;
  model_name: string;
  prediction: string;
  confidence: number;
  image_hash_sha384: string;
  security_mode: string;
  signature_algorithms: string;
  encryption_status: string;
  verification_status: string;
  created_at: string;
}

export interface DiagnosticCheckItem {
  name: string;
  status: 'PASS' | 'FAIL' | 'NOT_APPLICABLE' | 'NOT_TESTED';
  algorithm: string;
  trusted_key_id?: string | null;
  verifiable_diagnostic_reason: string;
  timestamp_utc: string;
}

export interface IndependentVerificationReport {
  evidence_id: string;
  security_mode: string;
  canonical_digest_sha384: string;
  evaluated_at_utc: string;
  overall_passed: boolean;
  failure_reasons: string[];
  image_integrity_status: string;
  checks: {
    canonical_manifest_consistency: DiagnosticCheckItem;
    ecdsa_signature: DiagnosticCheckItem;
    ml_dsa_signature: DiagnosticCheckItem;
    signer_trust: DiagnosticCheckItem;
    aes_gcm_decryption: DiagnosticCheckItem;
    sha256_image_integrity: DiagnosticCheckItem;
    sha384_image_integrity: DiagnosticCheckItem;
    overall_verification: DiagnosticCheckItem;
    [key: string]: DiagnosticCheckItem;
  };
  signatures_evaluated?: any;
  all_signatures_valid?: boolean;
  diagnostics?: any;
  package_metadata?: {
    total_entries: number;
    file_list: string[];
    total_uncompressed_bytes: number;
    verified_offline_without_db: boolean;
  };
}

export interface TamperScenarioResult {
  scenario_id: string;
  name: string;
  description: string;
  tamper_injected: string;
  expected_outcome: 'PASS' | 'FAIL';
  actual_outcome: 'PASS' | 'FAIL';
  defense_passed: boolean;
  failure_reasons: string[];
  checks: Record<string, DiagnosticCheckItem>;
}

export interface TamperDemonstrationReport {
  evidence_id: string;
  total_scenarios_tested: number;
  all_defenses_passed: boolean;
  security_status: string;
  scenarios: TamperScenarioResult[];
  evaluated_at_utc: string;
}

export interface SubsystemProbeResult {
  id: string;
  name: string;
  category: string;
  status: 'PASSED' | 'FAILED' | 'NOT_TESTED';
  latency_ms: number;
  diagnostic_details: string;
  timestamp_utc: string;
}

export interface SystemAcceptanceReport {
  overall_status: string;
  total_probes_run: number;
  passed: number;
  failed: number;
  not_tested: number;
  total_execution_ms: number;
  timestamp_utc: string;
  results: SubsystemProbeResult[];
}

export interface SocialConnectorInfo {
  platform_id: string;
  name: string;
  status: 'connected' | 'disconnected' | 'setup_required';
  auth_type: string;
  required_credentials: string[];
  permissions: string[];
  rate_limit_remaining: number;
  rate_limit_max: number;
  supported_operations: string[];
  transformation_notes: string;
}

export interface SignatureLabResult {
  algorithm: string;
  code: string;
  family: string;
  pqc_status: string;
  security_bits: number;
  sign_time_ms: number;
  verify_time_ms: number;
  signature_size_bytes: number;
  public_key_size_bytes: number;
  verification_status: 'PASSED' | 'FAILED';
  tamper_rejection: 'VERIFIED_REJECTED' | 'VULNERABLE';
  signature_sample_hex: string;
  description: string;
}

export interface BlindSignatureResult {
  standard: string;
  authority_name: string;
  key_size_bits: number;
  hash_algorithm: string;
  stages: {
    commitment_generation_ms: number;
    client_blinding_ms: number;
    authority_signing_ms: number;
    client_unblinding_ms: number;
    verification_ms: number;
    total_latency_ms: number;
  };
  artifacts: {
    canonical_commitment_hex: string;
    blinded_message_preview: string;
    blind_signature_preview: string;
    unblinded_signature_preview: string;
    signature_length_bytes: number;
  };
  privacy_guarantee: string;
  pqc_status: string;
  verification_status: string;
  tamper_rejection: string;
}

export interface PolicyRecommendation {
  recommended_mode: 'classical' | 'pqc' | 'hybrid';
  recommended_signature: string;
  confidence_score: number;
  rationale: string;
  detailed_factors: Record<string, any>;
  security_properties: Record<string, string>;
  caveats: string[];
}

export interface QuantumStatus {
  status: 'ready' | 'not_installed';
  pennylane_installed: boolean;
  pennylane_version: string | null;
  quantum_details: {
    is_installed: boolean;
    name: string;
    qubits: number;
    layers: number;
    artifacts_present: {
      quantum_head: boolean;
      feature_extractor: boolean;
      scaler: boolean;
      metadata: boolean;
      metrics_csv: boolean;
    };
    artifact_hashes: Record<string, string>;
  };
  active_qubits: number;
  default_backend: string;
}

export interface QuantumCircuitSpec {
  model_id: string;
  name: string;
  qubits: number;
  variational_layers: number;
  quantum_state_space_dim: number;
  circuit_ascii: string;
  gate_breakdown: Array<{
    stage: string;
    gate: string;
    wires: any;
    params: string;
  }>;
  trained_quantum_weights?: number[][][];
  trained_classification_head?: {
    weight: number[][];
    bias: number[];
  };
  checkpoint_sha384?: string;
  parameter_summary: {
    feature_projection_parameters: number;
    quantum_variational_parameters?: number;
    quantum_circuit_parameters?: number;
    classification_head_parameters: number;
    total_trainable_parameters: number;
  };
  metadata: any;
}

export interface QuantumSimulationResult {
  qubits: number;
  input_angles_rad: number[];
  expectation_values: Record<string, number>;
  approx_excited_probabilities: Record<string, number>;
  simulation_latency_ms: number;
  device: string;
}

export interface QuantumInspectionResult {
  filename: string;
  image_size: [number, number];
  prediction: string;
  confidence: number;
  probabilities: Record<string, number>;
  total_latency_ms: number;
  quantum_breakdown: {
    qubits: number;
    variational_layers: number;
    quantum_angles_rad: number[];
    expectation_values: number[];
    quantum_latency_ms: number;
    feature_extractor_latency_ms: number;
    device: string;
  };
  artifact_provenance: {
    quantum_head_sha384: string;
    feature_extractor_sha384: string;
    feature_dimension_in: number;
    feature_dimension_projected: number;
  };
}

export interface QuantumBenchmarkRow {
  Model: string;
  Type: string;
  Accuracy: string;
  F1_Score: string;
  Precision: string;
  Recall: string;
  AUC_ROC: string;
  Avg_Latency_ms: string;
}

export interface ClassicalVsQuantumComparisonResult {
  filename: string;
  image_size: [number, number];
  agreement: boolean;
  agreement_status: string;
  shared_feature_extraction_ms: number;
  total_comparison_ms: number;
  calibration_status: string;
  classical_model: {
    model_id: string;
    name: string;
    prediction: string;
    confidence: number;
    raw_real_softmax: number;
    raw_fake_softmax: number;
    probabilities: { real: number; ai_generated: number };
    head_latency_ms: number;
    total_latency_ms: number;
    parameter_count: number;
    checkpoint_sha384: string;
    architecture: string;
  };
  quantum_model: {
    model_id: string;
    name: string;
    prediction: string;
    confidence: number;
    raw_real_softmax: number;
    raw_fake_softmax: number;
    probabilities: { real: number; ai_generated: number };
    quantum_circuit_ms: number;
    total_latency_ms: number;
    parameter_count: number;
    quantum_gate_weights_count: number;
    qubit_count: number;
    circuit_depth: number;
    circuit_ansatz: string;
    encoding: string;
    expectation_values: number[];
    projected_angles_rad: number[];
    checkpoint_sha384: string;
    architecture: string;
  };
  artifact_provenance: {
    classical_checkpoint: string;
    quantum_checkpoint: string;
    feature_extractor: string;
    scaler: string;
  };
}

// ─── Multi-Model Types ───────────────────────────────────────────────────────

export interface ModelRunResult {
  model_id: string;
  model_name: string;
  prediction: string;
  raw_real_softmax: number;
  raw_fake_softmax: number;
  confidence: number;
  latency_ms: number;
  device: string;
  checkpoint_sha384: string;
  preprocessing_version: string;
  is_quantum: boolean;
  validation_accuracy: number;
  validation_f1: number;
  scaler_provenance_status: string;
  error?: string | null;
  status: 'OK' | 'FAILED';
  quantum_execution?: any;
}

export interface EnsembleResult {
  final_prediction: string;
  combined_real_score: number;
  combined_fake_score: number;
  calibration_status: string;
  validation_status: string;
  selected_models: string[];
  selection_rationale: string;
  fusion_algorithm: string;
  agreement_count: number;
  total_selected: number;
  agreement_status: string;
  divergence_alert: boolean;
  divergence_reason: string;
  display_label: string;
}

export interface EnsembleConfig {
  version: string;
  status: string;
  top_three_model_ids: string[];
  selection_basis: string;
  fusion_algorithm: string;
  weights: Record<string, number>;
}

export interface MultiModelResult {
  filename: string;
  image_sha256: string;
  image_sha384: string;
  image_size: [number, number];
  total_models_run: number;
  successful_models: number;
  failed_models: number;
  per_model_results: ModelRunResult[];
  ensemble: EnsembleResult;
  ensemble_config: EnsembleConfig;
}

export interface MatchCandidate {
  investigation_id: string;
  sha256: string;
  sha384: string;
  original_filename: string;
  phash_hamming: number;
  dhash_hamming: number;
  crop_hamming?: number;
  semantic_similarity?: number;
  match_type: string;
  created_at: string;
}

export interface DirectComparisonResult {
  name_a: string;
  name_b: string;
  size_a: [number, number];
  size_b: [number, number];
  sha256_a: string;
  sha256_b: string;
  exact_byte_match: boolean;
  phash_distance: number | null;
  dhash_distance: number | null;
  crop_resistant_distance: number | null;
  feature_cosine_similarity: number;
  feature_similarity_pct: number;
  match_detected: boolean;
  verdict: 'EXACT_DUPLICATE' | 'CROPPED_OR_EDITED_VARIANT' | 'PERCEPTUAL_VARIANT' | 'DISTINCT_IMAGES';
  summary: string;
}

export interface ImageMatchResult {
  status: 'EXACT_DUPLICATE' | 'POTENTIAL_RELATED_VERSION' | 'NO_RELIABLE_MATCH' | 'REVIEW_REQUIRED';
  match_found: boolean;
  candidates: MatchCandidate[];
  uploaded_sha256: string;
  uploaded_sha384: string;
  uploaded_phash: string;
  uploaded_dhash: string;
  uploaded_crop_hash?: string;
  phash_available: boolean;
  ssim_available: boolean;
  evaluated_at_utc: string;
  disclosure: string;
}

export interface ModelStatusEntry {
  model_id: string;
  name: string;
  architecture_type: string;
  is_independent_detector: boolean;
  scaler_provenance_status: string;
  is_available: boolean;
  is_loaded: boolean;
  current_device: string;
  checkpoint_path: string;
  checkpoint_exists_on_disk: boolean;
  checkpoint_sha384: string;
  validation_accuracy?: number;
  validation_f1?: number;
  required_preprocessing: string;
  device_compatibility: string;
}

export interface AutoInvestigationResponse {
  investigation_id: string;
  status: string;
  message: string;
  progress_endpoint: string;
  multi_model_results: MultiModelResult;
}

// API methods
export const api = {
  // Models
  getModels: async (): Promise<ModelMetadata[]> => {
    const res = await fetch(`${API_BASE}/models`);
    if (!res.ok) throw new Error('Failed to fetch models');
    return res.json();
  },
  loadModel: async (modelId: string) => {
    const res = await fetch(`${API_BASE}/models/${modelId}/load`, { method: 'POST' });
    if (!res.ok) throw new Error((await res.json()).detail || 'Failed to load model');
    return res.json();
  },
  unloadModel: async (modelId: string) => {
    const res = await fetch(`${API_BASE}/models/${modelId}/unload`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to unload model');
    return res.json();
  },
  setDevice: async (device: 'cpu' | 'cuda') => {
    const res = await fetch(`${API_BASE}/models/set-device`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device }),
    });
    if (!res.ok) throw new Error((await res.json()).detail || 'Failed to set device');
    return res.json();
  },
  getModelStatus: async (): Promise<ModelStatusEntry[]> => {
    const res = await fetch(`${API_BASE}/models/status`);
    if (!res.ok) throw new Error('Failed to fetch model status');
    return res.json();
  },

  // Analysis & Pipeline
  getDatasetSamples: async (): Promise<DatasetSample[]> => {
    const res = await fetch(`${API_BASE}/analysis/dataset-samples`);
    if (!res.ok) throw new Error('Failed to fetch dataset samples');
    return res.json();
  },
  startInvestigation: async (formData: FormData): Promise<{ investigation_id: string }> => {
    const res = await fetch(`${API_BASE}/analysis/investigate`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to start investigation');
    }
    return res.json();
  },
  getProgress: async (id: string): Promise<PipelineProgress> => {
    const res = await fetch(`${API_BASE}/analysis/${id}/progress`);
    if (!res.ok) throw new Error('Failed to fetch progress');
    return res.json();
  },
  getInvestigation: async (id: string): Promise<InvestigationRecord> => {
    const res = await fetch(`${API_BASE}/analysis/${id}`);
    if (!res.ok) throw new Error('Failed to fetch investigation');
    return res.json();
  },
  compareAllModels: async (params: {
    file?: File;
    dataset_filename?: string;
    investigation_id?: string;
  }): Promise<ModelComparisonResponse> => {
    const formData = new FormData();
    if (params.file) formData.append('file', params.file);
    if (params.dataset_filename) formData.append('dataset_filename', params.dataset_filename);
    if (params.investigation_id) formData.append('investigation_id', params.investigation_id);

    const res = await fetch(`${API_BASE}/analysis/compare-all`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Comparison failed' }));
      throw new Error(err.detail || 'Multi-model comparison failed');
    }
    return res.json();
  },
  autoInvestigate: async (formData: FormData): Promise<AutoInvestigationResponse> => {
    const res = await fetch(`${API_BASE}/analysis/auto`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Auto investigation failed' }));
      throw new Error(err.detail || 'Auto investigation failed');
    }
    return res.json();
  },
  getImageHistory: async (evidenceId: string): Promise<ImageMatchResult> => {
    const res = await fetch(`${API_BASE}/analysis/image-history/${evidenceId}`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to fetch image history' }));
      throw new Error(err.detail || 'Failed to fetch image history');
    }
    return res.json();
  },
  compareImages: async (fileA: File, fileB: File): Promise<DirectComparisonResult> => {
    const formData = new FormData();
    formData.append('file_a', fileA);
    formData.append('file_b', fileB);
    const res = await fetch(`${API_BASE}/analysis/compare-images`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Comparison failed' }));
      throw new Error(err.detail || 'Image comparison failed');
    }
    return res.json();
  },
  auditImage: async (file: File): Promise<ImageMatchResult> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/analysis/audit-image`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Vault audit failed' }));
      throw new Error(err.detail || 'Image audit failed');
    }
    return res.json();
  },

  // Vault
  getVaultItems: async (): Promise<VaultItemSummary[]> => {
    const res = await fetch(`${API_BASE}/vault`);
    if (!res.ok) throw new Error('Failed to fetch vault items');
    return res.json();
  },
  getVaultItem: async (id: string) => {
    const res = await fetch(`${API_BASE}/vault/${id}`);
    if (!res.ok) throw new Error('Failed to fetch vault item details');
    return res.json();
  },
  verifyVaultItem: async (id: string): Promise<IndependentVerificationReport> => {
    const res = await fetch(`${API_BASE}/vault/${id}/verify`);
    if (!res.ok) throw new Error('Failed to verify evidence');
    return res.json();
  },
  verifyVaultPackage: async (file: File): Promise<IndependentVerificationReport> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${API_BASE}/vault/verify-package`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Package verification failed');
    }
    return res.json();
  },
  runTamperDemonstration: async (id: string): Promise<TamperDemonstrationReport> => {
    const res = await fetch(`${API_BASE}/vault/${id}/tamper-demo`, {
      method: 'POST',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Tamper demonstration failed');
    }
    return res.json();
  },
  getSystemAcceptanceTests: async (): Promise<SystemAcceptanceReport> => {
    const res = await fetch(`${API_BASE}/system/acceptance-tests`);
    if (!res.ok) throw new Error('Failed to run system acceptance tests');
    return res.json();
  },
  getDecryptedImageUrl: (id: string) => `${API_BASE}/vault/${id}/image`,
  getExportPackageUrl: (id: string) => `${API_BASE}/vault/${id}/export`,
  deleteVaultItem: async (id: string): Promise<{ success: boolean; deleted_id: string; message: string }> => {
    const res = await fetch(`${API_BASE}/vault/${id}`, {
      method: 'DELETE',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to delete vault item');
    }
    return res.json();
  },
  clearAllVaultItems: async (): Promise<{ success: boolean; message: string; purged_vault_items: number; purged_investigations: number }> => {
    const res = await fetch(`${API_BASE}/vault`, {
      method: 'DELETE',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to clear evidence vault');
    }
    return res.json();
  },

  // Cryptographic Policy
  recommendPolicy: async (params: {
    confidentiality_years: number;
    recipient_pqc_capable: boolean;
    recipient_classical_only: boolean;
    trust_policy: string;
    package_size_critical: boolean;
    fips_203_204_mandated: boolean;
  }): Promise<PolicyRecommendation> => {
    const res = await fetch(`${API_BASE}/crypto/recommend`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) throw new Error('Failed to evaluate policy');
    return res.json();
  },
  getPublicKeys: async () => {
    const res = await fetch(`${API_BASE}/crypto/keys`);
    if (!res.ok) throw new Error('Failed to fetch public keys');
    return res.json();
  },

  // Signature Lab
  evaluateSignatures: async (): Promise<SignatureLabResult[]> => {
    const res = await fetch(`${API_BASE}/signature-lab/evaluate`);
    if (!res.ok) throw new Error('Failed to evaluate signatures');
    return res.json();
  },
  evaluateCustomSignature: async (message: string): Promise<SignatureLabResult[]> => {
    const res = await fetch(`${API_BASE}/signature-lab/evaluate-custom`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });
    if (!res.ok) throw new Error('Failed to evaluate custom signature');
    return res.json();
  },

  // Blind Signatures
  executeBlindSignature: async (commitment_text: string): Promise<BlindSignatureResult> => {
    const res = await fetch(`${API_BASE}/blind-signatures/execute`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ commitment_text }),
    });
    if (!res.ok) throw new Error('Failed to execute blind signature');
    return res.json();
  },
  executeTextbookBlindSignature: async (commitment_text: string) => {
    const res = await fetch(`${API_BASE}/blind-signatures/textbook-baseline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ commitment_text }),
    });
    if (!res.ok) throw new Error('Failed to execute textbook baseline');
    return res.json();
  },
  getAuthorityInfo: async () => {
    const res = await fetch(`${API_BASE}/blind-signatures/authority-info`);
    if (!res.ok) throw new Error('Failed to fetch authority info');
    return res.json();
  },

  // Social Connectors
  getSocialConnectors: async (): Promise<SocialConnectorInfo[]> => {
    const res = await fetch(`${API_BASE}/social/connectors`);
    if (!res.ok) throw new Error('Failed to fetch connectors');
    return res.json();
  },
  testSocialImport: async (platform: string, target_url_or_id: string) => {
    const res = await fetch(`${API_BASE}/social/test-import`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ platform, target_url_or_id }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Social media import failed');
    }
    return res.json();
  },

  // Benchmarks
  getAiBenchmarks: async (trials = 3, warmup = 1, force_recompute = false) => {
    const res = await fetch(`${API_BASE}/benchmarks/ai?trials=${trials}&warmup=${warmup}&force_recompute=${force_recompute}`);
    if (!res.ok) throw new Error('Failed to run AI benchmarks');
    return res.json();
  },
  getCryptoBenchmarks: async (trials = 5, warmup = 1, force_recompute = false) => {
    const res = await fetch(`${API_BASE}/benchmarks/crypto?trials=${trials}&warmup=${warmup}&force_recompute=${force_recompute}`);
    if (!res.ok) throw new Error('Failed to run crypto benchmarks');
    return res.json();
  },
  getSignatureBenchmarks: async (force_recompute = false) => {
    const res = await fetch(`${API_BASE}/benchmarks/signatures?force_recompute=${force_recompute}`);
    if (!res.ok) throw new Error('Failed to run signature benchmarks');
    return res.json();
  },
  getSignaturesVsBlindBenchmarks: async (force_recompute = false): Promise<DigitalVsBlindComparisonResponse> => {
    const res = await fetch(`${API_BASE}/benchmarks/signatures-vs-blind?force_recompute=${force_recompute}`);
    if (!res.ok) throw new Error('Failed to run digital vs blind signature benchmarks');
    return res.json();
  },
  getPayloadScalingBenchmarks: async (force_recompute = false) => {
    const res = await fetch(`${API_BASE}/benchmarks/payload-scaling?force_recompute=${force_recompute}`);
    if (!res.ok) throw new Error('Failed to run payload scaling benchmarks');
    return res.json();
  },

  // Quantum Research Lab
  getQuantumStatus: async (): Promise<QuantumStatus> => {
    const res = await fetch(`${API_BASE}/quantum/status`);
    if (!res.ok) throw new Error('Failed to fetch quantum status');
    return res.json();
  },
  getQuantumCircuitSpec: async (): Promise<QuantumCircuitSpec> => {
    const res = await fetch(`${API_BASE}/quantum/circuit-spec`);
    if (!res.ok) throw new Error('Failed to fetch quantum circuit specification');
    return res.json();
  },
  runQuantumSimulation: async (input_angles: number[], layers: number = 3): Promise<QuantumSimulationResult> => {
    const res = await fetch(`${API_BASE}/quantum/simulate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ input_angles, layers }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Quantum simulation failed');
    }
    return res.json();
  },
  inspectQuantumImage: async (dataset_filename?: string): Promise<QuantumInspectionResult> => {
    const res = await fetch(`${API_BASE}/quantum/inspect-image`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dataset_filename }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Quantum image inspection failed');
    }
    return res.json();
  },
  getQuantumBenchmarks: async (): Promise<QuantumBenchmarkRow[]> => {
    const res = await fetch(`${API_BASE}/quantum/benchmarks`);
    if (!res.ok) throw new Error('Failed to fetch quantum benchmarks');
    return res.json();
  },
  compareClassicalVsQuantum: async (dataset_filename?: string, file?: File): Promise<ClassicalVsQuantumComparisonResult> => {
    const formData = new FormData();
    if (file) {
      formData.append('file', file);
    }
    if (dataset_filename) {
      formData.append('dataset_filename', dataset_filename);
    }
    const res = await fetch(`${API_BASE}/quantum/compare-models`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to compare Classical vs PennyLane models');
    }
    return res.json();
  },

  // Stored Hashes Registry
  getStoredHashes: async (): Promise<StoredHashRecord[]> => {
    const res = await fetch(`${API_BASE}/analysis/stored-hashes`);
    if (!res.ok) throw new Error('Failed to fetch stored hashes');
    return res.json();
  },

  // Reports
  getReportJsonUrl: (id: string) => `${API_BASE}/reports/${id}/json`,
  getReportHtmlUrl: (id: string) => `${API_BASE}/reports/${id}/html`,
  getReportPdfUrl: (id: string) => `${API_BASE}/reports/${id}/pdf`,
};

export interface StoredHashRecord {
  investigation_id: string;
  filename: string;
  file_size_bytes: number;
  sha256: string;
  sha384: string;
  phash: string;
  dhash: string;
  ai_prediction: string;
  ai_confidence: number;
  security_mode: string;
  signature_algorithm: string;
  is_verified: boolean;
  created_at: string | null;
}

