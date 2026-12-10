"""On-demand real-market snapshots, isolated from deterministic demonstration data."""

import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import httpx

from app.ingestion import fetch_source
from app.market_data import import_yahoo
from app.models import Dataset, Document
from app.result_types import SourceStatus

CACHE_SECONDS = 900
FAILURE_COOLDOWN_SECONDS = 60


class MarketUnavailable(ValueError):
    """A real source failed; callers must not substitute fabricated market data."""


def collect_documents(symbols: list[str]) -> tuple[list[Document], list[SourceStatus]]:
    """Independent source failures remain visible without discarding valid market prices."""
    documents: list[Document] = []
    statuses: list[SourceStatus] = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = {
            source: pool.submit(fetch_source, source, symbols) for source in ("rbi", "nse", "news")
        }
        for source, task in tasks.items():
            try:
                items = task.result()
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                statuses.append(
                    {
                        "source": source,
                        "status": "unavailable",
                        "documents": 0,
                        "detail": "Source unavailable or invalid. No replacement content was invented.",
                    }
                )
            else:
                documents.extend(items)
                statuses.append(
                    {
                        "source": source,
                        "status": "ok" if items else "empty",
                        "documents": len(items),
                        "detail": "Retrieved from source; admission is evaluated separately.",
                    }
                )
    return documents[:200], statuses


def load_market_snapshot() -> tuple[Dataset, list[SourceStatus]]:
    """Called only after the operator has enabled permitted market retrieval."""
    try:
        data = import_yahoo(permitted=True)
    except Exception as exc:
        # Provider failures can include remote request details; expose only a safe summary.
        raise MarketUnavailable(
            "Market prices are unavailable. Retry later or explicitly choose synthetic demo."
        ) from exc
    documents, sources = collect_documents([company.symbol for company in data.companies])
    data.documents = documents
    return data, [
        {
            "source": "Yahoo Finance / Nifty 50",
            "status": "ok",
            "documents": 0,
            "detail": f"Adjusted daily closes through {data.as_of}; not streaming quotes.",
        },
        *sources,
    ]


class MarketSnapshots:
    """One refresh at a time with bounded TTL and failure cooldown, per server instance."""

    def __init__(
        self, loader: Callable[[], tuple[Dataset, list[SourceStatus]]] = load_market_snapshot
    ) -> None:
        self._loader = loader
        self._lock = threading.Lock()
        self._snapshot: tuple[Dataset, list[SourceStatus]] | None = None
        self._expires = 0.0
        self._retry_at = 0.0

    def get(self) -> tuple[Dataset, list[SourceStatus]]:
        with self._lock:
            now = time.monotonic()
            if self._snapshot is not None and now < self._expires:
                return self._snapshot
            if now < self._retry_at:
                raise MarketUnavailable("Market source retry is cooling down. Retry in one minute.")
            try:
                snapshot = self._loader()
            except MarketUnavailable:
                self._retry_at = now + FAILURE_COOLDOWN_SECONDS
                raise
            self._snapshot = snapshot
            self._expires = time.monotonic() + CACHE_SECONDS
            return snapshot
