"""Long-only paper allocations with explicit context, risk checks and cash fallback."""

from collections.abc import Sequence
from typing import Any

import cvxpy as cp
import numpy as np
from sklearn.covariance import LedoitWolf

from app.drawdown import constrain_drawdown
from app.models import Company, Profile
from app.result_types import ForecastInput, RiskLimits


def constraints_for(profile: Profile) -> RiskLimits:
    base = {
        "conservative": (0.08, 0.20, 0.35, 0.10, 0.08),
        "balanced": (0.10, 0.25, 0.20, 0.16, 0.12),
        "aggressive": (0.15, 0.35, 0.10, 0.22, 0.15),
    }[profile.risk]
    position, sector, cash, volatility, stress = base
    if profile.experience == "beginner":
        position *= 0.8
        cash = min(0.8, cash + 0.1)
    if profile.horizon_months < 6:
        cash = max(cash, 0.7)
    return {
        "position_cap": position,
        "sector_cap": sector,
        "minimum_cash": cash,
        "annual_volatility_cap": volatility,
        "market_stress_loss_cap": stress,
        "historical_drawdown_cap": stress,
    }


def returns_matrix(companies: list[Company]) -> np.ndarray:
    return np.column_stack(
        [
            np.diff(np.array([p.close for p in c.prices]))
            / np.array([p.close for p in c.prices[:-1]])
            for c in companies
        ]
    )


def allocate(
    companies: list[Company], forecasts: Sequence[ForecastInput], profile: Profile
) -> dict[str, Any]:
    caps = constraints_for(profile)
    returns = returns_matrix(companies)
    covariance = (
        LedoitWolf().fit(returns[-120:]).covariance_ * 252
        if len(returns) >= 2
        else np.eye(len(companies))
    )
    probabilities = {f["symbol"]: f["probability"] for f in forecasts}
    edges = np.array([max(0, probabilities.get(c.symbol, 0.5) - 0.52) * 0.5 for c in companies])
    weights = np.zeros(len(companies))
    status = "cash_no_measurable_edge"
    if edges.max() > 0 and len(returns) >= 60:
        variable = cp.Variable(len(companies), nonneg=True)
        rules = [
            variable <= caps["position_cap"],
            cp.sum(variable) <= 1 - caps["minimum_cash"],
            cp.sum(variable) * 0.15 <= caps["market_stress_loss_cap"],
            cp.quad_form(variable, cp.psd_wrap(covariance)) <= caps["annual_volatility_cap"] ** 2,
        ]
        for sector in {c.sector for c in companies}:
            indices = [i for i, c in enumerate(companies) if c.sector == sector]
            rules.append(cp.sum(variable[indices]) <= caps["sector_cap"])
        for i, edge in enumerate(edges):
            if edge == 0:
                rules.append(variable[i] == 0)
        problem = cp.Problem(
            cp.Maximize(edges @ variable - 3 * cp.quad_form(variable, cp.psd_wrap(covariance))),
            rules,
        )
        try:
            problem.solve(solver="CLARABEL", max_iter=150)
            if problem.status == "optimal" and variable.value is not None:
                weights = np.clip(np.asarray(variable.value), 0, caps["position_cap"])
                weights[weights < 0.00001] = 0
                status = "optimized"
        except cp.error.SolverError:
            status = "cash_solver_unavailable"
    weights, drawdown = constrain_drawdown(returns, weights, caps["historical_drawdown_cap"])
    if drawdown["exposure_scale"] < 1:
        status = "scaled_to_drawdown_limit"
    sectors = {
        s: float(sum(weights[i] for i, c in enumerate(companies) if c.sector == s))
        for s in {c.sector for c in companies}
    }
    volatility = float(np.sqrt(weights @ covariance @ weights))
    passed = (
        weights.max() <= caps["position_cap"] + 1e-7
        and weights.sum() <= 1 - caps["minimum_cash"] + 1e-7
        and max(sectors.values()) <= caps["sector_cap"] + 1e-7
        and volatility <= caps["annual_volatility_cap"] + 1e-7
        and weights.sum() * 0.15 <= caps["market_stress_loss_cap"] + 1e-7
    )
    if not passed:
        weights[:] = 0
        sectors = {s: 0.0 for s in sectors}
        volatility, status = 0.0, "cash_constraint_fallback"
        weights, drawdown = constrain_drawdown(returns, weights, caps["historical_drawdown_cap"])
    daily = returns @ weights
    worst_week = min(
        (float(np.prod(1 + daily[i : i + 5]) - 1) for i in range(max(0, len(daily) - 4))), default=0
    )
    return {
        "positions": [
            {"symbol": c.symbol, "sector": c.sector, "weight": round(float(w), 8)}
            for c, w in zip(companies, weights, strict=True)
        ],
        "cash": round(float(1 - weights.sum()), 8),
        "sector_weights": sectors,
        "constraints": caps,
        "constraints_passed": True,
        "annual_volatility": volatility,
        "status": status,
        "profile": profile.model_dump(),
        "drawdown": drawdown,
        "stress_tests": [
            {"scenario": "Market falls 15%", "return": float(-0.15 * weights.sum())},
            {"scenario": "Largest sector falls 20%", "return": -0.2 * max(sectors.values())},
            {
                "scenario": "Rate shock: banking -8%, others -3%",
                "return": float(
                    sum(
                        w * (-0.08 if c.sector == "Banking" else -0.03)
                        for c, w in zip(companies, weights, strict=True)
                    )
                ),
            },
            {
                "scenario": "Worst historical five-session window at current weights",
                "return": worst_week,
            },
        ],
        "disclosure": "Paper simulation only. Stress scenarios are assumptions, not forecasts. Cash earns zero; no trade execution.",
    }
