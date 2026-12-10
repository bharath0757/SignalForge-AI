"""Historical drawdown circuit breaker for daily-rebalanced paper exposure.

This is an observed-sample constraint, never a guarantee about future market loss.
"""

import numpy as np
from numpy.typing import NDArray

from app.result_types import DrawdownResult


def maximum_drawdown(daily_returns: NDArray[np.float64]) -> float:
    """Include starting equity so a loss on the first observation is not hidden."""
    equity = np.concatenate(([1.0], np.cumprod(1 + daily_returns)))
    peaks = np.maximum.accumulate(equity)
    return float(np.max(1 - equity / peaks))


def constrain_drawdown(
    returns: NDArray[np.float64], weights: NDArray[np.float64], limit: float
) -> tuple[NDArray[np.float64], DrawdownResult]:
    """Reduce exposure geometrically, verifying each candidate; all-cash always terminates."""
    scale = 1.0
    candidate = weights.copy()
    for _ in range(80):
        measured = maximum_drawdown(returns @ candidate)
        if measured <= limit + 1e-9:
            break
        scale *= 0.9
        candidate = weights * scale
    else:
        candidate = np.zeros_like(weights)
        scale, measured = 0.0, 0.0
    return candidate, {
        "max_drawdown": measured,
        "limit": limit,
        "passed": measured <= limit + 1e-9,
        "exposure_scale": scale,
        "observations": len(returns),
        "method": "Historical daily-rebalanced exposure including initial equity; future losses can exceed this limit.",
    }
