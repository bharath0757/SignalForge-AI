import pytest
from app.forecast import brier, evaluate, forecast, probability_at
from app.market_data import demo_dataset


def test_brier_known_answers_and_validation():
    assert brier([0.5, 0.5], [0, 1]) == 0.25
    assert brier([0, 1], [0, 1]) == 0
    for p, y in [([], []), ([1.1], [1]), ([0.5], [2]), ([float("nan")], [1])]:
        with pytest.raises(ValueError):
            brier(p, y)


def test_forecast_is_bounded_and_short_history_abstains():
    data = demo_dataset()
    result = forecast(data.companies[0], data.benchmark, [])
    assert 0.35 <= result["probability"] <= 0.65
    assert probability_at(data.companies[0], data.benchmark, 80)["probability"] == 0.5


def test_future_prices_cannot_change_past_prediction():
    data = demo_dataset()
    company = data.companies[0]
    before = probability_at(company, data.benchmark, 220)
    for row in company.prices[221:]:
        row.close *= 10
    after = probability_at(company, data.benchmark, 220)
    assert before == after
    assert before["last_label_index"] <= 220


def test_walk_forward_evaluation():
    data = demo_dataset()
    result = evaluate(data.companies[0], data.benchmark)
    assert result["samples"] >= 7
    assert result["baseline_brier"] == 0.25
    assert all(r["training_label_cutoff"] <= r["date"] for r in result["records"])
