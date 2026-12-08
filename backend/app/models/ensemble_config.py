"""
DeepQShield — Ensemble Configuration and Top-3 Model Fusion
Defines selection metadata, fusion weights, and honest validation disclosures.
"""

from typing import Dict, List, Any
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Static ensemble configuration (v1.0)
# Top-3 selection is based on registry-claimed validation figures.
# These figures have NOT been independently validated on a separate clean
# holdout set.  Until such validation is performed the ensemble carries the
# status NOT_INDEPENDENTLY_VALIDATED and results are labelled accordingly.
# ---------------------------------------------------------------------------

ENSEMBLE_SELECTION_CONFIG: Dict[str, Any] = {
    "version": "v1.0-registry-claimed",
    "status": "NOT_INDEPENDENTLY_VALIDATED",
    "top_three_model_ids": [
        "deepqshield-tuned-v2",
        "resnet50-tuned",
        "vit-b16-optimized",
    ],
    "selection_basis": (
        "Registry validation scores (validation dataset not independently "
        "verified on a clean holdout set)."
    ),
    "fusion_algorithm": "equal_weight_average",
    "weights": {
        "deepqshield-tuned-v2": 0.333,
        "resnet50-tuned": 0.333,
        "vit-b16-optimized": 0.334,
    },
    "last_updated": "2026-10-17",
    "validation_dataset": "NOT_SPECIFIED",
    "calibration_status": "UNCALIBRATED",
}


@dataclass
class ModelResult:
    model_id: str
    model_name: str
    prediction: str
    raw_real_softmax: float
    raw_fake_softmax: float
    confidence: float
    latency_ms: float
    device: str
    checkpoint_sha384: str
    preprocessing_version: str
    is_quantum: bool
    validation_accuracy: float
    validation_f1: float
    scaler_provenance_status: str = "NOT_APPLICABLE"
    error: str | None = None
    status: str = "OK"
    quantum_execution: Any = None


@dataclass
class EnsembleResult:
    final_prediction: str
    combined_real_score: float
    combined_fake_score: float
    calibration_status: str
    validation_status: str
    selected_models: List[str]
    selection_rationale: str
    fusion_algorithm: str
    agreement_count: int
    total_selected: int
    agreement_status: str
    divergence_alert: bool
    divergence_reason: str
    display_label: str


def compute_ensemble_result(model_results: List[ModelResult]) -> EnsembleResult:
    """
    Computes a weighted-average fusion ensemble result from the top-3 selected
    models.  If the validation status is NOT_INDEPENDENTLY_VALIDATED the
    display_label clearly states the limitation.

    Only models whose status is "OK" contribute to the fusion score.
    """
    cfg = ENSEMBLE_SELECTION_CONFIG
    selected_ids = cfg["top_three_model_ids"]
    weights = cfg["weights"]
    validation_status = cfg["status"]
    fusion_algo = cfg["fusion_algorithm"]

    selected_results = [
        r for r in model_results
        if r.model_id in selected_ids and r.status == "OK"
    ]

    if not selected_results:
        return EnsembleResult(
            final_prediction="Unavailable",
            combined_real_score=0.0,
            combined_fake_score=0.0,
            calibration_status="UNCALIBRATED",
            validation_status=validation_status,
            selected_models=[],
            selection_rationale="No selected models produced valid results.",
            fusion_algorithm=fusion_algo,
            agreement_count=0,
            total_selected=0,
            agreement_status="No Results",
            divergence_alert=False,
            divergence_reason="",
            display_label="Final ensemble not validated — individual predictions available",
        )

    # Weighted average
    total_weight = 0.0
    weighted_real = 0.0
    weighted_fake = 0.0
    for r in selected_results:
        w = weights.get(r.model_id, 1.0 / len(selected_results))
        weighted_real += r.raw_real_softmax * w
        weighted_fake += r.raw_fake_softmax * w
        total_weight += w

    if total_weight > 0:
        combined_real = round(weighted_real / total_weight, 4)
        combined_fake = round(weighted_fake / total_weight, 4)
    else:
        combined_real = 0.5
        combined_fake = 0.5

    final_pred = "Real" if combined_real >= combined_fake else "AI-Generated"

    # Agreement analysis
    real_votes = sum(1 for r in selected_results if r.prediction == "Real")
    fake_votes = sum(1 for r in selected_results if r.prediction == "AI-Generated")
    total_sel = len(selected_results)

    if real_votes == total_sel or fake_votes == total_sel:
        agreement_status = "Unanimous Agreement"
    elif max(real_votes, fake_votes) > total_sel / 2:
        agreement_status = "Majority Agreement"
    else:
        agreement_status = "Split Decision"

    divergence_alert = (real_votes > 0 and fake_votes > 0)
    divergence_reason = (
        f"{real_votes} model(s) predict Real, {fake_votes} model(s) predict AI-Generated "
        f"among the top-3 selected models."
    ) if divergence_alert else ""

    if validation_status == "NOT_INDEPENDENTLY_VALIDATED":
        display_label = "Final ensemble not validated — individual predictions available"
    else:
        display_label = f"Top-3 Ensemble: {final_pred} (validated)"

    return EnsembleResult(
        final_prediction=final_pred,
        combined_real_score=combined_real,
        combined_fake_score=combined_fake,
        calibration_status="UNCALIBRATED",
        validation_status=validation_status,
        selected_models=[r.model_id for r in selected_results],
        selection_rationale=cfg["selection_basis"],
        fusion_algorithm=fusion_algo,
        agreement_count=max(real_votes, fake_votes),
        total_selected=total_sel,
        agreement_status=agreement_status,
        divergence_alert=divergence_alert,
        divergence_reason=divergence_reason,
        display_label=display_label,
    )
