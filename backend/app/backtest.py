"""Chronological paper-portfolio backtest with turnover costs and no document leakage."""

from typing import Any

import numpy as np

from app.forecast import probability_at
from app.models import Dataset, Profile
from app.portfolio import allocate
from app.result_types import ForecastInput


def backtest(data: Dataset, profile: Profile) -> dict[str, Any]:
    wealth, benchmark_wealth = 1.0, 1.0
    peak, drawdown = 1.0, 0.0
    prior = np.zeros(len(data.companies))
    periods = []
    for cutoff in range(180, len(data.benchmark) - 20, 20):
        companies = [
            c.model_copy(update={"prices": c.prices[: cutoff + 1]}) for c in data.companies
        ]
        estimates: list[ForecastInput] = [
            {
                "symbol": c.symbol,
                "probability": probability_at(c, data.benchmark, cutoff)["probability"],
            }
            for c in companies
        ]
        portfolio = allocate(companies, estimates, profile)
        weights = np.array([p["weight"] for p in portfolio["positions"]])
        # Buy-and-hold inside each 20-session period; 10 bps per unit of turnover.
        asset_returns = np.array(
            [c.prices[cutoff + 20].close / c.prices[cutoff].close - 1 for c in data.companies]
        )
        turnover = float(np.abs(weights - prior).sum())
        net_return = float(weights @ asset_returns - turnover * 0.001)
        benchmark_return = data.benchmark[cutoff + 20].close / data.benchmark[cutoff].close - 1
        wealth *= 1 + net_return
        benchmark_wealth *= 1 + benchmark_return
        peak = max(peak, wealth)
        drawdown = min(drawdown, wealth / peak - 1)
        prior = weights * (1 + asset_returns) / max(1e-12, 1 + net_return)
        periods.append(
            {
                "date": data.benchmark[cutoff].date.isoformat(),
                "net_return": net_return,
                "turnover": turnover,
                "cash": portfolio["cash"],
            }
        )
    values = np.array([p["net_return"] for p in periods])
    volatility = float(np.std(values, ddof=1)) if len(values) > 1 else 0
    return {
        "periods": periods,
        "total_return": wealth - 1,
        "benchmark_total_return": benchmark_wealth - 1,
        "max_rebalance_drawdown": drawdown,
        "annualized_sharpe": float(np.mean(values) / volatility * np.sqrt(252 / 20))
        if volatility > 0
        else None,
        "cost_bps": 10,
        "data_mode": data.mode,
        "note": "20-session rebalancing; drawdown sampled at rebalance boundaries, zero cash yield, no slippage or taxes. Synthetic results do not show real investment skill.",
    }
