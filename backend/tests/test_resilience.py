"""Failure-path and adversarial tests use local transports, never external services."""

from datetime import UTC, datetime
from types import SimpleNamespace

import cvxpy as cp
import httpx
import numpy as np
import pandas as pd
import pytest
from app.agents import debate
from app.config import Settings
from app.evidence import extract, retrieve
from app.forecast import evaluate, probability_at
from app.ingestion import fetch_source
from app.main import create_app
from app.market_data import demo_dataset, import_yahoo, load_dataset, validate_dataset
from app.models import (
    Argument,
    Company,
    DebateOutput,
    Extraction,
    Price,
    Profile,
    ResearchRequest,
    ShockRequest,
)
from app.portfolio import allocate
from app.providers import GeminiGateway
from app.service import ResearchService
from app.storage import Store
from app.trust import gate
from fastapi.testclient import TestClient
from pydantic import HttpUrl, ValidationError


def transport(body, status=200, headers=None):
    return httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(status, content=body, headers=headers)
        )
    )


def test_rbi_source_is_bounded_and_host_checked():
    rss = """<rss version="2.0"><channel><item><title>Policy</title><link>https://www.rbi.org.in/policy/1</link><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate><description>Policy rates increased.</description></item><item><link>https://evil.test</link></item><item><link>https://www.rbi.org.in/missing-date</link></item></channel></rss>"""
    docs = fetch_source("rbi", ["TCS.NS"], transport(rss))
    assert len(docs) == 1 and docs[0].authenticated_origin
    assert docs[0].text == "Policy rates increased."
    assert docs[0].published_at == datetime(2026, 12, 9, 10, tzinfo=UTC)
    with pytest.raises(ValueError, match="Unknown source"):
        fetch_source("http://localhost", [])
    with pytest.raises(ValueError, match="too large"):
        fetch_source("rbi", ["TCS.NS"], transport("a" * 1_000_001))
    with pytest.raises(ValueError, match="malformed"):
        fetch_source("rbi", [], transport("not xml"))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_source("rbi", [], transport("", 302, {"Location": "http://127.0.0.1"}))


def test_nse_source_filters_unrelated_announcements():
    docs = fetch_source(
        "nse",
        ["TCS.NS"],
        transport(
            '[{"symbol":"TCS","desc":"Quarterly results published","an_dt":"09-Dec-2026 15:30:00"},{"symbol":"INFY","desc":"Other company"},{"symbol":"TCS","desc":""},{"symbol":"TCS","desc":"Missing timestamp"},null]'
        ),
    )
    assert len(docs) == 1 and docs[0].symbols == ["TCS.NS"]
    assert docs[0].published_at.hour == 15
    with pytest.raises(ValueError, match="unexpected schema"):
        fetch_source("nse", [], transport("{}"))


def test_yahoo_adapter_success_and_failure(monkeypatch):
    import yfinance
    from app.market_data import UNIVERSE

    symbols = [s for s, _, _ in UNIVERSE] + ["^NSEI"]
    dates = pd.date_range("2025-01-01", periods=200)
    frame = pd.DataFrame(
        {
            (field, symbol): np.arange(200) + 100
            for field in ["Close", "Volume"]
            for symbol in symbols
        },
        index=dates,
    )
    monkeypatch.setattr(yfinance, "download", lambda *a, **kw: frame)
    assert import_yahoo(permitted=True).mode == "imported"
    monkeypatch.setattr(yfinance, "download", lambda *a, **kw: pd.DataFrame())
    with pytest.raises(ValueError, match="no historical"):
        import_yahoo(permitted=True)
    monkeypatch.setattr(yfinance, "download", lambda *a, **kw: frame.iloc[:2])
    with pytest.raises(ValueError, match="100 aligned"):
        import_yahoo(permitted=True)


def test_dataset_duplicates_and_oversize(tmp_path):
    data = demo_dataset()
    data.companies.append(data.companies[0])
    with pytest.raises(ValueError, match="Duplicate company"):
        validate_dataset(data)
    data = demo_dataset()
    data.documents.append(data.documents[0])
    with pytest.raises(ValueError, match="Duplicate document"):
        validate_dataset(data)
    path = tmp_path / "too-large.json"
    path.write_bytes(b" " * 8_000_001)
    with pytest.raises(ValueError, match="8 MB"):
        load_dataset(path)
    with pytest.raises(ValidationError, match="unique ascending"):
        Company(
            symbol="ABC",
            name="a",
            sector="b",
            prices=[Price(date="2026-01-01", close=1, volume=1)] * 2,
        )


def test_model_quotes_are_verified_and_deduplicated():
    data = demo_dataset()
    gateway = SimpleNamespace(
        generate=lambda *a: Extraction(
            quotes=[
                "Invented revenue increased 800%.",
                "Revenue increased 8% in the synthetic reporting period.",
            ]
            * 2
        )
    )
    cards, rejected = extract(data.documents, gate(data.documents, data.as_of), "DEMO01", gateway)
    assert len(cards) == 1 and rejected == 2
    assert retrieve("!!!", cards) == []
    fallback = SimpleNamespace(generate=lambda *a: None)
    assert (
        len(extract(data.documents, gate(data.documents, data.as_of), "DEMO01", fallback)[0]) == 4
    )


def test_valid_gemini_viewpoints_and_fallback():
    data = demo_dataset()
    cards, _ = extract(data.documents, gate(data.documents, data.as_of), "DEMO01")

    def generate(role, payload, schema):
        viewpoint = role.split(":")[0]
        return DebateOutput(
            arguments=[
                Argument(
                    viewpoint=viewpoint,
                    evidence_ids=[cards[0].id],
                    assessment="uncertain",
                    uncertainty="market_risk",
                )
            ]
        )

    assert debate(cards, SimpleNamespace(generate=generate))["mode"] == "gemini"
    assert debate(cards, SimpleNamespace(generate=lambda *a: None))["mode"] == "deterministic"


def test_provider_limits_usage_expiry_and_constructor(monkeypatch):
    response = SimpleNamespace(
        text='{"quotes":[]}',
        usage_metadata=SimpleNamespace(
            prompt_token_count=10, candidates_token_count=5, thoughts_token_count=2
        ),
    )
    client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: response))
    monkeypatch.setattr("app.providers.genai.Client", lambda **kw: client)
    settings = Settings(
        _env_file=None,
        gemini_api_key="test-only-not-a-real-key",
        gemini_input_usd_per_million=1,
        gemini_output_usd_per_million=2,
    )
    gateway = GeminiGateway(settings)
    assert gateway.generate("research", "x" * 16001, Extraction) is None
    assert gateway.generate("research", "data", Extraction) is not None
    assert gateway.metrics()["estimated_usd"] == 0.000024
    for i in range(130):
        gateway.cache[str(i)] = (0, {})
    assert gateway.generate("research", "new", Extraction) is not None
    assert len(gateway.cache) <= 128


def test_forecast_no_classes_and_no_evaluation_windows():
    data = demo_dataset()
    company = data.companies[0]
    company.prices = data.benchmark.copy()
    assert probability_at(company, data.benchmark, 200)["method"] == "insufficient_classes"
    company.prices = company.prices[:100]
    assert evaluate(company, data.benchmark[:100])["samples"] == 0


def test_solver_error_falls_back_to_cash(monkeypatch):
    data = demo_dataset()

    def fail(*a, **kw):
        raise cp.error.SolverError("test unavailable")

    monkeypatch.setattr(cp.Problem, "solve", fail)
    result = allocate(
        data.companies,
        [{"symbol": c.symbol, "probability": 0.65} for c in data.companies],
        Profile(),
    )
    assert result["cash"] == 1 and result["status"] == "cash_solver_unavailable"


def test_independent_news_corroboration():
    data = demo_dataset()
    doc = data.documents[0].model_copy(
        update={
            "kind": "news",
            "text": "revenue growth improved operating profit cash debt outlook demand",
        }
    )
    second = doc.model_copy(
        update={
            "id": "independent",
            "publisher": "Independent publisher",
            "url": HttpUrl("https://news.example.org/item"),
            "text": "revenue growth improved operating profit cash debt outlook report",
        }
    )
    assert gate([doc, second], data.as_of)[doc.id].weight == 0.5


def test_api_limit_lifecycle_questions_and_unknown_export(tmp_path):
    config = Settings(_env_file=None, signalforge_data_dir=tmp_path)
    with TestClient(create_app(config)) as client:
        assert client.post("/api/ask", json={"question": "Revenue growth?"}).json()["evidence"]
        assert client.post("/api/shock", json={"scenario": "fake_fraud"}).status_code == 200
        assert client.post("/api/export/unknown", json={}).status_code == 404
        for _ in range(30):
            response = client.get("/api/ledger")
        assert response.status_code == 429


def test_service_custom_empty_and_live_fallback():
    engine = ResearchService(Settings(_env_file=None), demo_dataset(), Store())
    with pytest.raises(ValueError, match="Unknown company"):
        engine.shock(ShockRequest(symbol="UNKNOWN", scenario="fake_fraud"))
    with pytest.raises(ValueError, match="Enter an event"):
        engine.shock(ShockRequest(scenario="custom"))
    assert engine.research(ResearchRequest(live_ai=True))["debate"]["mode"] == "deterministic"
    assert "No supporting" in engine.answer("zzzz", engine.research(ResearchRequest()))["answer"]
    engine.store.close()


def test_auth_accepts_only_exact_token(tmp_path):
    config = Settings(
        _env_file=None,
        signalforge_mode="live",
        signalforge_api_token="local-test-token",
        signalforge_data_dir=tmp_path,
    )
    with TestClient(create_app(config)) as client:
        assert (
            client.get(
                "/api/ledger", headers={"Authorization": "Bearer local-test-token"}
            ).status_code
            == 200
        )
        assert (
            client.get("/api/ledger", headers={"Authorization": "Bearer wrong"}).status_code == 401
        )


def test_full_rate_limit_table_recovers_without_resetting_active_budgets(monkeypatch):
    tick = [0.0]
    monkeypatch.setattr("app.main.MAX_RATE_LIMIT_CLIENTS", 2)
    monkeypatch.setattr("app.main.time", SimpleNamespace(monotonic=lambda: tick[0]))
    service = SimpleNamespace(store=SimpleNamespace(recent=lambda: []))
    application = create_app(Settings(_env_file=None), service)

    def visit(host, count=1):
        with TestClient(application, client=(host, 50000)) as client:
            for _ in range(count):
                response = client.get("/api/ledger")
            return response.status_code

    assert visit("first", 30) == 200
    tick[0] = 30
    assert visit("second", 30) == 200
    assert visit("third") == 429  # Full table still contains two active clients.
    tick[0] = 61
    assert visit("third") == 200  # Only the first client's expired window is reclaimed.
    assert visit("second") == 429  # The second client's budget remains enforced.
    tick[0] = 92
    assert visit("first") == 200
