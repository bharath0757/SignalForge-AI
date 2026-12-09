import pytest
from app.config import Settings
from app.main import create_app
from app.market_data import demo_dataset
from app.models import Profile, ResearchRequest, ShockRequest
from app.service import ResearchService
from app.storage import Store
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def service():
    instance = ResearchService(Settings(_env_file=None), demo_dataset(), Store())
    yield instance
    instance.store.close()


def test_end_to_end_research(service):
    result = service.research(ResearchRequest())
    assert result["data_mode"] == "synthetic"
    assert result["metrics"]["calls"] == 0
    assert len(result["debate"]["arguments"]) == 4
    assert result["portfolio"]["constraints_passed"]
    assert result["evidence"]
    assert service.answer("revenue", result)["evidence"]


@pytest.mark.parametrize("scenario", ["fake_fraud", "poisoned_document"])
def test_untrusted_shock_cannot_change_forecast_or_portfolio(service, scenario):
    result = service.shock(ShockRequest(scenario=scenario))
    assert result["gate"]["weight"] == 0
    assert all(d["delta"] == 0 for d in result["diff"])
    assert result["before_portfolio"] == result["after_portfolio"]


def test_rate_shock_changes_only_affected_companies(service):
    result = service.shock(ShockRequest(scenario="rate_hike"))
    assert result["gate"]["status"] == "trusted"
    assert any(d["delta"] < 0 for d in result["diff"])
    assert all(
        d["delta"] == 0 for d in result["diff"] if d["symbol"] not in result["affected_symbols"]
    )


def test_language_and_context(service):
    result = service.research(ResearchRequest(profile=Profile(language="hi", horizon_months=2)))
    assert "शोध" in result["explanation"]["title"]
    assert result["portfolio"]["cash"] >= 0.7


def test_api_boundary_and_exports(service):
    with TestClient(create_app(Settings(_env_file=None), service)) as client:
        assert client.get("/api/health").status_code == 200
        assert client.post("/api/research", json={"symbol": "UNKNOWN"}).status_code == 422
        assert client.post("/api/research", json={"live_ai": True}).status_code == 503
        assert (
            client.post(
                "/api/shock", json={"scenario": "custom", "authenticated_origin": True}
            ).status_code
            == 422
        )
        response = client.post("/api/export/forecasts", json={})
        assert "synthetic" in response.text
        assert response.headers["x-content-type-options"] == "nosniff"
        assert client.post("/api/export/portfolio", json={}).json()["constraints_passed"]
        assert client.post("/api/research", content="x" * 25000).status_code == 413
        assert client.get("/api/ledger").json()


def test_live_auth_fails_closed(service):
    with TestClient(
        create_app(Settings(_env_file=None, signalforge_mode="live"), service)
    ) as client:
        assert client.post("/api/research", json={}).status_code == 401
