"""
DeepQShield - Benchmarking & Empirical Comparison Router
"""

from fastapi import APIRouter
from typing import Dict, Any, List

from backend.app.benchmarks.bench_service import (
    benchmark_ai_detectors,
    benchmark_cryptographic_suites,
    benchmark_all_signatures,
    benchmark_payload_encryption_scaling,
    benchmark_digital_vs_blind_signatures
)

router = APIRouter(prefix="/benchmarks", tags=["Empirical Benchmarking"])


@router.get("/ai", response_model=Dict[str, Any])
def run_ai_benchmarks(trials: int = 3, warmup: int = 1, force_recompute: bool = False):
    """Measures real inference latency across all registered AI detector models (cached by default)."""
    return benchmark_ai_detectors(trials=trials, warmup=warmup, force_recompute=force_recompute)


@router.get("/crypto", response_model=Dict[str, Any])
def run_crypto_benchmarks(trials: int = 5, warmup: int = 1, force_recompute: bool = False):
    """Measures Classical, Post-Quantum, and Hybrid cryptographic suites (cached by default)."""
    return benchmark_cryptographic_suites(trials=trials, warmup=warmup, force_recompute=force_recompute)


@router.get("/signatures", response_model=List[Dict[str, Any]])
def run_signature_benchmarks(force_recompute: bool = False):
    """Evaluates all 5 signature algorithms with latency, signature size, and tamper resistance."""
    return benchmark_all_signatures(force_recompute=force_recompute)


@router.get("/signatures-vs-blind", response_model=Dict[str, Any])
def run_signatures_vs_blind_benchmarks(force_recompute: bool = False):
    """Compares standard digital signatures against RFC 9474 blind signature protocol."""
    return benchmark_digital_vs_blind_signatures(force_recompute=force_recompute)


@router.get("/payload-scaling", response_model=List[Dict[str, Any]])
def run_payload_scaling_benchmarks(force_recompute: bool = False):
    """Measures AES-256-GCM encryption latency across payload sizes (100KB to 5MB)."""
    return benchmark_payload_encryption_scaling(force_recompute=force_recompute)
