"""Purged chronological forecasting. No current documents are used in historical evaluation."""

from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.models import Company, Evidence, Price
from app.result_types import EvaluationRecord, ForecastResult, ProbabilityEstimate

HORIZON = 20


def feature_matrix(company: Company, benchmark: list[Price]) -> np.ndarray:
    close = np.array([p.close for p in company.prices])
    index = np.array([p.close for p in benchmark])
    volume = np.array([p.volume for p in company.prices])
    returns = np.diff(np.log(close))
    features = np.zeros((len(close), 4))
    for t in range(20, len(close)):
        momentum = close[t] / close[t - 20] - 1
        relative = momentum - (index[t] / index[t - 20] - 1)
        features[t] = [
            momentum,
            np.std(returns[t - 20 : t]),
            relative,
            np.mean(volume[t - 4 : t + 1]) / max(1, np.mean(volume[t - 19 : t + 1])) - 1,
        ]
    return features


def probability_at(
    company: Company, benchmark: list[Price], cutoff: int, features: np.ndarray | None = None
) -> ProbabilityEstimate:
    """At time t, only labels ending on/before t are eligible; calibration is separately purged."""
    if cutoff < 140:
        return {
            "probability": 0.5,
            "method": "insufficient_history",
            "training_samples": 0,
            "last_label_index": None,
        }
    matrix = features if features is not None else feature_matrix(company, benchmark)
    close = np.array([p.close for p in company.prices])
    index = np.array([p.close for p in benchmark])
    eligible = np.arange(20, cutoff - HORIZON + 1)
    labels = (
        close[eligible + HORIZON] / close[eligible] > index[eligible + HORIZON] / index[eligible]
    ).astype(int)
    calibration_start = len(eligible) - 30
    train_end = calibration_start - HORIZON
    if train_end < 40 or len(np.unique(labels[:train_end])) < 2:
        return {
            "probability": 0.5,
            "method": "insufficient_classes",
            "training_samples": int(max(0, train_end)),
            "last_label_index": cutoff,
        }
    model = make_pipeline(
        StandardScaler(), LogisticRegression(C=0.2, max_iter=300, random_state=17)
    )
    model.fit(matrix[eligible[:train_end]], labels[:train_end])
    raw = float(model.predict_proba(matrix[cutoff : cutoff + 1])[0, 1])
    method = "regularized_logistic_shrunk"
    calibration_labels = labels[calibration_start:]
    if len(np.unique(calibration_labels)) == 2:
        scores = model.decision_function(matrix[eligible[calibration_start:]]).reshape(-1, 1)
        calibrator = LogisticRegression(C=0.1, random_state=17)
        calibrator.fit(scores, calibration_labels)
        raw = float(
            calibrator.predict_proba(
                model.decision_function(matrix[cutoff : cutoff + 1]).reshape(-1, 1)
            )[0, 1]
        )
        method = "purged_platt_shrunk"
    return {
        "probability": float(np.clip(0.5 + 0.4 * (raw - 0.5), 0.35, 0.65)),
        "method": method,
        "training_samples": train_end,
        "calibration_samples": 30,
        "purge_observations": HORIZON,
        "last_label_index": int(eligible[-1] + HORIZON),
    }


def forecast(company: Company, benchmark: list[Price], cards: list[Evidence]) -> ForecastResult:
    matrix = feature_matrix(company, benchmark)
    result = probability_at(company, benchmark, len(company.prices) - 1, matrix)
    signed = sum(
        1 if c.stance == "positive" else -1 if c.stance == "negative" else 0 for c in cards
    )
    nudge = float(np.clip(signed * 0.005, -0.02, 0.02)) if result["training_samples"] else 0.0
    probability = round(float(np.clip(result["probability"] + nudge, 0.35, 0.65)), 6)
    return {
        **result,
        "symbol": company.symbol,
        "quant_probability": result["probability"],
        "evidence_nudge": nudge,
        "probability": probability,
        "direction": "outperform"
        if probability > 0.5
        else "underperform"
        if probability < 0.5
        else "uncertain",
        "evidence_ids": [card.id for card in cards],
        "horizon_sessions": HORIZON,
        "target": "Outperform benchmark over the next 20 trading sessions",
        "features": dict(
            zip(
                ["momentum_20", "volatility_20", "relative_momentum_20", "volume_ratio"],
                matrix[-1].tolist(),
                strict=True,
            )
        ),
        "uncertainty": "Unvalidated on future live outcomes; probability is a model estimate, not a guarantee.",
        "evidence_count": len(cards),
    }


def brier(probabilities: list[float], outcomes: list[int]) -> float:
    if not probabilities or len(probabilities) != len(outcomes):
        raise ValueError("Provide equal nonempty probability and outcome arrays")
    if any(not np.isfinite(p) or not 0 <= p <= 1 for p in probabilities) or any(
        y not in (0, 1) for y in outcomes
    ):
        raise ValueError("Invalid probability or binary outcome")
    return float(np.mean((np.asarray(probabilities) - np.asarray(outcomes)) ** 2))


def evaluate(company: Company, benchmark: list[Price]) -> dict[str, Any]:
    matrix = feature_matrix(company, benchmark)
    records: list[EvaluationRecord] = []
    for cutoff in range(180, len(company.prices) - HORIZON, HORIZON):
        estimate = probability_at(company, benchmark, cutoff, matrix)
        outcome = int(
            company.prices[cutoff + HORIZON].close / company.prices[cutoff].close
            > benchmark[cutoff + HORIZON].close / benchmark[cutoff].close
        )
        records.append(
            {
                "date": company.prices[cutoff].date.isoformat(),
                "probability": estimate["probability"],
                "outcome": outcome,
                "training_label_cutoff": company.prices[
                    estimate["last_label_index"] or cutoff
                ].date.isoformat(),
            }
        )
    if not records:
        return {
            "samples": 0,
            "brier": None,
            "baseline_brier": None,
            "reliability": [],
            "records": [],
        }
    bins = []
    for lower, upper in [(0, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 1.01)]:
        group = [r for r in records if lower <= r["probability"] < upper]
        if group:
            bins.append(
                {
                    "range": f"{lower:.1f}–{min(upper, 1):.1f}",
                    "count": len(group),
                    "mean_probability": float(np.mean([r["probability"] for r in group])),
                    "observed_frequency": float(np.mean([r["outcome"] for r in group])),
                }
            )
    return {
        "samples": len(records),
        "brier": brier([r["probability"] for r in records], [r["outcome"] for r in records]),
        "baseline_brier": 0.25,
        "reliability": bins,
        "records": records,
        "note": "Non-overlapping 20-session evaluation windows; current document evidence excluded. Small sample, not investment performance.",
    }
