"""Bounded source ingestion. No user URL fetching, redirects, script execution or LLM tools."""

import hashlib
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import feedparser
import httpx
from bs4 import BeautifulSoup
from pydantic import HttpUrl

from app.models import Document

# Fixed sources, never taken from user feed text or model output.
FEEDS = {
    "rbi": ("https://www.rbi.org.in/pressreleases_rss.xml", "Reserve Bank of India", "policy"),
    "nse": ("https://www.nseindia.com/api/corporate-announcements?index=equities", "NSE", "filing"),
}


def fetch_source(source: str, symbols: list[str], client: Any = None) -> list[Document]:
    """Retrieve a bounded RSS/JSON source; a source outage is explicit, not fabricated."""
    if source not in FEEDS:
        raise ValueError("Unknown source")
    url, publisher, kind = FEEDS[source]
    with client or httpx.Client(timeout=12, follow_redirects=False) as session:
        with session.stream(
            "GET", url, headers={"User-Agent": "SignalForgeResearch/1.0"}
        ) as response:
            response.raise_for_status()
            if response.status_code != 200:
                raise ValueError("Source redirect or unavailable response rejected")
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 1_000_000:
                    raise ValueError("Source response too large")
    documents = []
    if source == "nse":
        import json

        rows = json.loads(body)
        if not isinstance(rows, list):
            raise ValueError("Announcement source returned an unexpected schema")
        for row in rows[:100]:
            if not isinstance(row, dict):
                continue
            symbol = row.get("symbol", "") + ".NS"
            if symbol not in symbols:
                continue
            text = str(row.get("desc", ""))[:12000]
            if not text:
                continue
            try:
                published = datetime.strptime(
                    str(row.get("an_dt", "")), "%d-%b-%Y %H:%M:%S"
                ).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
            except ValueError:
                # Retrieval time is never substituted for the actual publication time.
                continue
            # Announcement metadata, not the filing body; never claim full-document analysis.
            documents.append(
                Document(
                    id="nse-" + hashlib.sha256(str(row).encode()).hexdigest()[:20],
                    title=text[:240],
                    text=text,
                    url=HttpUrl(url),
                    publisher=publisher,
                    published_at=published,
                    symbols=[symbol],
                    kind="filing",
                    authenticated_origin=True,
                )
            )
    else:
        parsed = feedparser.parse(bytes(body))
        if parsed.bozo and not parsed.entries:
            raise ValueError("Source feed is malformed")
        for entry in parsed.entries[:30]:
            link = entry.get("link", "")
            if urlparse(link).hostname not in {"www.rbi.org.in", "rbi.org.in"}:
                continue
            stamp = entry.get("published_parsed")
            if stamp is None:
                continue
            text = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)[
                :12000
            ]
            if text:
                documents.append(
                    Document(
                        id="rbi-" + hashlib.sha256(link.encode()).hexdigest()[:20],
                        title=entry.get("title", "Policy update")[:240],
                        text=text,
                        url=HttpUrl(link),
                        publisher=publisher,
                        published_at=datetime(
                            stamp[0], stamp[1], stamp[2], stamp[3], stamp[4], stamp[5], tzinfo=UTC
                        ),
                        symbols=symbols,
                        kind="policy",
                        authenticated_origin=True,
                    )
                )
    return documents
