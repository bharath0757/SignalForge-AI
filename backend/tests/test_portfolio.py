import pytest
from app.market_data import demo_dataset
from app.models import Profile
from app.portfolio import allocate, constraints_for


@pytest.mark.parametrize("risk", ["conservative", "balanced", "aggressive"])
def test_allocation_respects_context_and_risk(risk):
    data = demo_dataset()
    profile = Profile(risk=risk)
    result = allocate(
        data.companies, [{"symbol": c.symbol, "probability": 0.64} for c in data.companies], profile
    )
    caps = constraints_for(profile)
    assert result["constraints_passed"]
    assert abs(sum(p["weight"] for p in result["positions"]) + result["cash"] - 1) < 1e-6
    assert result["cash"] >= caps["minimum_cash"] - 1e-6
    assert max(p["weight"] for p in result["positions"]) <= caps["position_cap"] + 1e-6
    assert max(result["sector_weights"].values()) <= caps["sector_cap"] + 1e-6
    assert result["annual_volatility"] <= caps["annual_volatility_cap"] + 1e-6


def test_no_edge_holds_cash_and_short_horizon_changes_behavior():
    data = demo_dataset()
    assert allocate(data.companies, [], Profile())["cash"] == 1
    assert constraints_for(Profile(horizon_months=2))["minimum_cash"] >= 0.7
    assert (
        constraints_for(Profile(experience="beginner"))["position_cap"]
        < constraints_for(Profile(experience="experienced"))["position_cap"]
    )
