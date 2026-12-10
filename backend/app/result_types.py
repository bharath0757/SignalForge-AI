"""Typed numerical results shared by forecasting, risk, orchestration and API schemas."""

from typing import NotRequired, TypedDict


class ProbabilityEstimate(TypedDict):
    probability: float
    method: str
    training_samples: int
    last_label_index: int | None
    calibration_samples: NotRequired[int]
    purge_observations: NotRequired[int]


class ForecastResult(ProbabilityEstimate):
    symbol: str
    quant_probability: float
    evidence_nudge: float
    horizon_sessions: int
    target: str
    features: dict[str, float]
    uncertainty: str
    evidence_count: int
    direction: str
    evidence_ids: list[str]


class RiskLimits(TypedDict):
    position_cap: float
    sector_cap: float
    minimum_cash: float
    annual_volatility_cap: float
    market_stress_loss_cap: float
    historical_drawdown_cap: float


class ForecastInput(TypedDict):
    symbol: str
    probability: float


class EvaluationRecord(TypedDict):
    date: str
    probability: float
    outcome: int
    training_label_cutoff: str


class DrawdownResult(TypedDict):
    max_drawdown: float
    limit: float
    passed: bool
    exposure_scale: float
    observations: int
    method: str


class SourceStatus(TypedDict):
    source: str
    status: str
    documents: int
    detail: str
