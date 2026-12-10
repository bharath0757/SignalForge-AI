"""Handbook acceptance tests: live sources, judge feed, provenance and drawdown."""

import io
from types import SimpleNamespace

import httpx
import numpy as np
import pytest
from app.config import Settings
from app.drawdown import constrain_drawdown, maximum_drawdown
from app.evidence import extract
from app.filings import filing_passages
from app.ingestion import fetch_source, policy_symbols
from app.main import create_app
from app.market_data import demo_dataset
from app.market_snapshot import (
    MarketSnapshots,
    MarketUnavailable,
    collect_documents,
    load_market_snapshot,
)
from app.models import ShockRequest
from app.service import ResearchService
from app.shocks import build_event
from app.storage import Store
from app.trust import gate
from fastapi.testclient import TestClient
from pydantic import HttpUrl, ValidationError
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def pdf_bytes(text="Revenue increased 8 percent."):
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 10 100 Td ({text}) Tj ET".encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    result = io.BytesIO()
    writer.write(result)
    return result.getvalue()


def client_for(content, status=200):
    return httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(status, content=content))
    )


def test_official_pdf_is_real_text_with_page_provenance():
    text = filing_passages(
        "https://nsearchives.nseindia.com/corporate/results.pdf", client_for(pdf_bytes())
    )
    assert "[PDF page 1]" in text and "Revenue increased 8 percent." in text


@pytest.mark.parametrize(
    "url",
    [
        "http://nsearchives.nseindia.com/corporate/a.pdf",
        "https://127.0.0.1/a.pdf",
        "https://nsearchives.nseindia.com.evil.test/corporate/a.pdf",
        "https://user@nsearchives.nseindia.com/corporate/a.pdf",
        "https://nsearchives.nseindia.com:8443/corporate/a.pdf",
        "https://nsearchives.nseindia.com/elsewhere/a.pdf",
    ],
)
def test_filing_fetch_rejects_untrusted_destinations(url):
    with pytest.raises(ValueError, match="official"):
        filing_passages(url, client_for(b"unused"))


@pytest.mark.parametrize(
    "payload,message",
    [
        (b"x" * 2_000_001, "2 MB"),
        (b"<html>error</html>", "not a PDF"),
        (pdf_bytes(""), "No selectable"),
    ],
)
def test_filing_limits_and_empty_content(payload, message):
    with pytest.raises(ValueError, match=message):
        filing_passages("https://nsearchives.nseindia.com/corporate/a.pdf", client_for(payload))


def test_drawdown_includes_first_loss_and_scales_risk():
    returns = np.array([[-0.1], [-0.1], [0.01]])
    assert maximum_drawdown(returns[:, 0]) == pytest.approx(0.19)
    weights, result = constrain_drawdown(returns, np.array([0.8]), 0.05)
    assert 0 < weights[0] < 0.8
    assert result["max_drawdown"] <= 0.05 and result["passed"]
    assert maximum_drawdown(np.array([])) == 0


def test_market_cache_and_failure_cooldown(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr("app.market_snapshot.time", SimpleNamespace(monotonic=lambda: clock[0]))
    calls = []

    def load():
        calls.append(1)
        if len(calls) == 2:
            raise MarketUnavailable("unavailable")
        return demo_dataset(), []

    cache = MarketSnapshots(load)
    first = cache.get()
    assert cache.get() is first and len(calls) == 1
    clock[0] = 901
    with pytest.raises(MarketUnavailable, match="unavailable"):
        cache.get()
    with pytest.raises(MarketUnavailable, match="cooling"):
        cache.get()
    assert len(calls) == 2
    clock[0] = 962
    assert cache.get() is not first


def test_market_sources_report_partial_failures_and_never_fabricate(monkeypatch):
    def source(name, symbols):
        if name == "rbi":
            raise ValueError("malformed")
        return demo_dataset().documents[:1] if name == "nse" else []

    monkeypatch.setattr("app.market_snapshot.fetch_source", source)
    documents, statuses = collect_documents(["DEMO01"])
    assert len(documents) == 1
    assert {item["status"] for item in statuses} == {"ok", "empty", "unavailable"}
    monkeypatch.setattr("app.market_snapshot.import_yahoo", lambda **_: demo_dataset())
    data, sources = load_market_snapshot()
    assert data.documents and len(sources) == 4
    monkeypatch.setattr(
        "app.market_snapshot.import_yahoo",
        lambda **_: (_ for _ in ()).throw(ValueError("secret remote detail")),
    )
    with pytest.raises(MarketUnavailable, match="Market prices are unavailable") as error:
        load_market_snapshot()
    assert "secret" not in str(error.value)


def test_judge_feed_verifies_passage_not_claimed_authority():
    data = demo_dataset()
    source = data.documents[0]
    request = ShockRequest(scenario="custom", text=source.text, source_url=source.url)
    event, detail = build_event(data, request)
    assert event.authenticated_origin and "Exact passage" in detail
    event, _ = build_event(
        data,
        request.model_copy(update={"text": "Invented profit rose 99 percent. Unsupported claim."}),
    )
    assert not event.authenticated_origin
    event, _ = build_event(
        data,
        request.model_copy(update={"source_url": HttpUrl("https://evil.test/claimed-official")}),
    )
    assert not event.authenticated_origin
    with pytest.raises(ValidationError):
        ShockRequest(scenario="custom", authenticated_origin=True)
    with pytest.raises(ValueError, match="affected symbols"):
        build_event(data, request.model_copy(update={"affected_symbols": ["UNKNOWN"]}))


def test_duplicate_quote_does_not_amplify_forecast():
    data = demo_dataset()
    docs = [data.documents[0], data.documents[0].model_copy(update={"id": "repost"})]
    cards, _ = extract(docs, gate(docs, data.as_of), "DEMO01")
    assert len(cards) == 4


def test_news_ingestion_is_attributed_but_not_automatically_trusted():
    rss = '<rss version="2.0"><channel><item><title>Company results</title><link>https://finance.yahoo.com/news/item</link><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate><description>Reported earnings increased.</description></item></channel></rss>'
    docs = fetch_source("news", ["TCS.NS"], client_for(rss))
    assert len(docs) == 1 and docs[0].kind == "news" and not docs[0].authenticated_origin
    assert "Company results" in docs[0].text


def test_market_api_is_opt_in_and_keeps_demo_separate(monkeypatch):
    data = demo_dataset()
    imported = data.model_copy(deep=True)
    imported.mode = "imported"
    store = Store()
    service = ResearchService(Settings(_env_file=None), data, store)
    monkeypatch.setattr("app.main.MarketSnapshots.get", lambda self: (imported, []))
    with TestClient(create_app(Settings(_env_file=None), service)) as client:
        assert client.post("/api/research", json={"data_source": "market"}).status_code == 503
    with TestClient(
        create_app(Settings(_env_file=None, signalforge_market_enabled=True), service)
    ) as client:
        assert client.get("/api/health").json()["market_enabled"]
        for _ in range(2):
            assert (
                client.post("/api/research", json={"data_source": "market"}).json()["data_mode"]
                == "imported"
            )
        assert client.post("/api/research", json={}).json()["data_mode"] == "synthetic"
    store.close()


def test_rbi_local_timestamp_is_ist_and_invalid_dates_are_skipped():
    rss = '<rss version="2.0"><channel><item><title>Policy</title><link>https://www.rbi.org.in/policy/1</link><pubDate>Thu, 10 Dec 2026 18:00:00</pubDate><description>Policy rates increased.</description></item></channel></rss>'
    doc = fetch_source("rbi", ["HDFCBANK.NS"], client_for(rss))[0]
    assert doc.published_at.utcoffset().total_seconds() == 19800
    assert doc.published_at.hour == 18
    assert (
        fetch_source(
            "rbi", ["HDFCBANK.NS"], client_for(rss.replace("Thu, 10 Dec 2026 18:00:00", "invalid"))
        )
        == []
    )


def test_verified_fresh_judge_feed_changes_only_affected_forecast(monkeypatch):
    data = demo_dataset().model_copy(update={"mode": "imported"})
    source = data.documents[0].model_copy(
        update={
            "id": "fresh-policy",
            "kind": "policy",
            "text": "Policy rates increased 0.50 percentage points. Financing costs increased.",
            "url": HttpUrl("https://www.rbi.org.in/policy/new"),
            "synthetic": False,
        }
    )
    monkeypatch.setattr("app.market_snapshot.collect_documents", lambda _: ([source], []))
    store = Store()
    service = ResearchService(Settings(_env_file=None), data, store)
    baseline = service.baseline()["forecasts"]
    result = service.shock(
        ShockRequest(
            scenario="custom", text=source.text, source_url=source.url, affected_symbols=["DEMO01"]
        )
    )
    assert result["gate"]["weight"] == 1
    assert result["diff"][0]["delta"] < 0
    assert all(row["delta"] == 0 for row in result["diff"][1:])
    assert result["after_portfolio"]["drawdown"]["passed"]
    assert {a["viewpoint"] for a in result["debate"]["arguments"]} == {
        "bull",
        "bear",
        "skeptic",
        "judge",
    }
    assert any(card["quote"] in source.text for card in result["evidence"])
    assert service.baseline()["forecasts"] == baseline
    store.close()


def test_market_api_reports_provider_failure_without_synthetic_success(monkeypatch):
    def fail(self):
        raise MarketUnavailable("Market prices are unavailable.")

    monkeypatch.setattr("app.main.MarketSnapshots.get", fail)
    store = Store()
    service = ResearchService(Settings(_env_file=None), demo_dataset(), store)
    with TestClient(
        create_app(Settings(_env_file=None, signalforge_market_enabled=True), service)
    ) as client:
        response = client.post("/api/research", json={"data_source": "market"})
        assert response.status_code == 503
        assert "data_mode" not in response.json()
        assert client.post("/api/research", json={}).json()["data_mode"] == "synthetic"
    store.close()


def test_official_policy_requires_company_or_macro_relevance():
    symbols = ["HDFCBANK.NS", "TCS.NS"]
    assert (
        policy_symbols("Gold bond redemption", "The next redemption date is December 11.", symbols)
        == []
    )
    assert policy_symbols("Rural cooperative banks", "Updated concentration limits.", symbols) == []
    assert policy_symbols("Policy rate decision", "The repo rate increased.", symbols) == symbols
    assert policy_symbols("HDFC Bank disclosure", "A company-specific notice.", symbols) == [
        "HDFCBANK.NS"
    ]
