"""Reproducible synthetic fixtures and explicit, permission-gated market imports."""

import hashlib
import os
import tempfile
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import HttpUrl

from app.models import Company, Dataset, Document, Price

UNIVERSE = [
    ("HDFCBANK.NS", "HDFC Bank", "Banking"),
    ("ICICIBANK.NS", "ICICI Bank", "Banking"),
    ("TCS.NS", "TCS", "Technology"),
    ("INFY.NS", "Infosys", "Technology"),
    ("RELIANCE.NS", "Reliance Industries", "Energy"),
    ("ONGC.NS", "ONGC", "Energy"),
    ("MARUTI.NS", "Maruti Suzuki", "Automobile"),
    ("M&M.NS", "Mahindra & Mahindra", "Automobile"),
    ("ITC.NS", "ITC", "Consumer"),
    ("HINDUNILVR.NS", "Hindustan Unilever", "Consumer"),
]


def demo_dataset() -> Dataset:
    """All prices, names and documents are fabricated, seeded test data, never real quotes."""
    rng = np.random.default_rng(20261209)
    dates = [date(2025, 7, 1) + timedelta(days=i) for i in range(518)]
    dates = [d for d in dates if d.weekday() < 5][:360]
    benchmark_returns = rng.normal(0.0003, 0.009, len(dates))

    def series(returns: Any, start: float) -> list[Price]:
        prices = start * np.exp(np.cumsum(returns))
        return [
            Price(date=d, close=round(float(p), 4), volume=float(rng.integers(100000, 900000)))
            for d, p in zip(dates, prices, strict=True)
        ]

    companies, documents = [], []
    for i, (_, _, sector) in enumerate(UNIVERSE):
        symbol = f"DEMO{i + 1:02d}"
        companies.append(
            Company(
                symbol=symbol,
                name=f"Example {sector} {i % 2 + 1}",
                sector=sector,
                prices=series(
                    benchmark_returns + rng.normal((i - 4) * 0.00009, 0.008, len(dates)),
                    100 + i * 30,
                ),
            )
        )
        text = (
            (
                "Revenue increased 8% in the synthetic reporting period. Operating margin improved 2 percentage points. "
                "Debt increased 4%. Demand uncertainty remains a risk."
            )
            if i % 2 == 0
            else (
                "Revenue declined 3% in the synthetic reporting period. Operating costs increased 6%. "
                "Cash reserves improved 5%. Demand uncertainty remains a risk."
            )
        )
        documents.append(
            Document(
                id=f"demo-filing-{i}",
                title=f"{symbol} synthetic results",
                text=text,
                url=HttpUrl(f"https://example.com/fixtures/{symbol}"),
                publisher="Synthetic fixture",
                published_at=datetime.combine(dates[-1], datetime.min.time(), UTC),
                symbols=[symbol],
                kind="filing",
                authenticated_origin=True,
                synthetic=True,
            )
        )
    return Dataset(
        as_of=dates[-1],
        mode="synthetic",
        source="Seeded synthetic generator v1; no real market facts",
        retrieved_at=datetime(2026, 12, 9, tzinfo=UTC),
        companies=companies,
        benchmark=series(benchmark_returns, 20000),
        documents=documents,
    )


def validate_dataset(data: Dataset) -> Dataset:
    """Enforce alignment and an explicit observation cutoff before any calculation."""
    benchmark_dates = [p.date for p in data.benchmark]
    if benchmark_dates != sorted(set(benchmark_dates)) or benchmark_dates[-1] > data.as_of:
        raise ValueError("Benchmark must have unique ordered dates at or before as_of")
    if len({c.symbol for c in data.companies}) != len(data.companies):
        raise ValueError("Duplicate company symbols")
    for company in data.companies:
        if [p.date for p in company.prices] != benchmark_dates:
            raise ValueError("Company and benchmark dates must align exactly")
    if len({d.id for d in data.documents}) != len(data.documents):
        raise ValueError("Duplicate document identifiers")
    return data


def load_dataset(path: Path | None = None) -> Dataset:
    if path is None:
        return validate_dataset(demo_dataset())
    if path.stat().st_size > 8_000_000:
        raise ValueError("Dataset exceeds 8 MB import limit")
    return validate_dataset(Dataset.model_validate_json(path.read_text(encoding="utf-8")))


def fingerprint(data: Dataset) -> str:
    return hashlib.sha256(data.model_dump_json().encode()).hexdigest()


def freshness(as_of: date, today: date | None = None) -> dict[str, Any]:
    age = max(0, ((today or datetime.now(UTC).date()) - as_of).days)
    return {"age_days": age, "stale": age > 4, "policy": "Older than 4 calendar days is stale"}


def import_yahoo(*, permitted: bool, period: str = "2y") -> Dataset:
    """Local personal research only: operator must verify provider terms before import."""
    if not permitted:
        raise ValueError("Confirm permission to use this data before importing")
    import yfinance as yf

    # Serverless homes may be read-only. Isolate the provider's SQLite cookie/timezone
    # cache by worker; sequential ticker retrieval avoids first-use cache races.
    yf.set_tz_cache_location(str(Path(tempfile.gettempdir()) / f"signalforge-yf-{os.getpid()}"))
    symbols = [u[0] for u in UNIVERSE] + ["^NSEI"]
    raw = yf.download(
        symbols, period=period, auto_adjust=True, progress=False, threads=False, timeout=10
    )
    if raw.empty:
        raise ValueError("Provider returned no historical prices")
    close = raw["Close"].dropna()
    volume = raw["Volume"].reindex(close.index).fillna(0)
    if len(close) < 100:
        raise ValueError("Fewer than 100 aligned observations; import rejected")

    def rows(symbol: str) -> list[Price]:
        return [
            Price(
                date=t.date(),
                close=float(close.loc[t, symbol]),
                volume=float(volume.loc[t, symbol]),
            )
            for t in close.index
        ]

    return validate_dataset(
        Dataset(
            as_of=close.index[-1].date(),
            mode="imported",
            source="Yahoo Finance via yfinance; adjusted daily closes; local personal research only",
            retrieved_at=datetime.now(UTC),
            companies=[
                Company(symbol=s, name=n, sector=sector, prices=rows(s))
                for s, n, sector in UNIVERSE
            ],
            benchmark=rows("^NSEI"),
        )
    )
