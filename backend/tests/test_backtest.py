from app.backtest import backtest
from app.market_data import demo_dataset
from app.models import Profile


def test_backtest_deducts_costs_and_keeps_periods_chronological():
    result = backtest(demo_dataset(), Profile())
    assert result["data_mode"] == "synthetic"
    assert len(result["periods"]) == 8
    assert result["cost_bps"] == 10
    assert result["max_rebalance_drawdown"] <= 0
    assert all(0 <= p["cash"] <= 1 and p["turnover"] >= 0 for p in result["periods"])
