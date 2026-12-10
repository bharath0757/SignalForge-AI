"""Bounded source ingestion. No user URL fetching, redirects, script execution or LLM tools."""

import hashlib
import re
from datetime import UTC, datetime
from typing import Literal
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import feedparser
import httpx
from bs4 import BeautifulSoup
from pydantic import HttpUrl
from pypdf.errors import PdfReadError

from app.filings import filing_passages
from app.market_data import UNIVERSE
from app.models import Document

# Fixed sources, never taken from user feed text or model output.
FEEDS: dict[str, tuple[str, str, Literal["policy", "filing", "news"]]] = {
    "rbi": ("https://www.rbi.org.in/pressreleases_rss.xml", "Reserve Bank of India", "policy"),
    "nse": ("https://www.nseindia.in/api/corporate-announcements?index=equities", "NSE", "filing"),
    "news": (
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=HDFCBANK.NS,ICICIBANK.NS,TCS.NS,INFY.NS,RELIANCE.NS,ONGC.NS,MARUTI.NS,ITC.NS,HINDUNILVR.NS&region=IN&lang=en-IN",
        "Yahoo Finance news feed",
        "news",
    ),
}


def policy_symbols(title: str, text: str, symbols: list[str]) -> list[str]:
    """Conservative relevance rules: issuer mentions or broad macro/monetary policy.

    An authentic RBI notice is not automatically evidence about every listed company.
    This excludes unrelated bond-redemption calendars and cooperative-bank notices.
    """
    content = title + " " + text
    if re.search(
        r"monetary policy|policy (?:repo )?rates?|repo rate|inflation|cash reserve ratio|liquidity|balance of payments|gross domestic product",
        content,
        re.I,
    ):
        return symbols
    return [
        symbol
        for symbol, name, _ in UNIVERSE
        if symbol in symbols and re.search(r"\b" + re.escape(name) + r"\b", content, re.I)
    ]


def fetch_source(
    source: str, symbols: list[str], client: httpx.Client | None = None
) -> list[Document]:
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
    documents: list[Document] = []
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
            attachment = str(row.get("attchmntFile", ""))
            document_url = url
            if attachment and len(documents) < 3:
                try:
                    with httpx.Client(timeout=6, follow_redirects=False) as pdf_client:
                        text = filing_passages(attachment, pdf_client)
                    document_url = attachment
                except (httpx.HTTPError, ValueError, OSError, PdfReadError):
                    # Metadata remains useful, but is never presented as the filing body.
                    pass
            documents.append(
                Document(
                    id="nse-" + hashlib.sha256(str(row).encode()).hexdigest()[:20],
                    title=str(row.get("desc", "Announcement"))[:240],
                    text=text,
                    url=HttpUrl(document_url),
                    publisher=publisher,
                    published_at=published,
                    symbols=[symbol],
                    kind="filing",
                    authenticated_origin=True,
                )
            )
    else:
        parsed = feedparser.parse(bytes(body))
        if not parsed.version or (parsed.bozo and not parsed.entries):
            raise ValueError("Source feed is malformed")
        for entry in parsed.entries[:30]:
            link = entry.get("link", "")
            if source == "rbi" and urlparse(link).hostname not in {"www.rbi.org.in", "rbi.org.in"}:
                continue
            if urlparse(link).scheme != "https":
                continue
            stamp = entry.get("published_parsed")
            if stamp is not None:
                published = datetime(
                    stamp[0], stamp[1], stamp[2], stamp[3], stamp[4], stamp[5], tzinfo=UTC
                )
            elif source == "rbi":
                # RBI also publishes timezone-less local dates, which feedparser
                # deliberately does not guess. Interpret only this known source as IST.
                try:
                    published = datetime.strptime(
                        str(entry.get("published", "")), "%a, %d %b %Y %H:%M:%S"
                    ).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
                except ValueError:
                    continue
            else:
                continue
            text = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)[
                :12000
            ]
            if source == "news":
                text = (entry.get("title", "") + ". " + text).strip()
            relevant = (
                policy_symbols(entry.get("title", ""), text, symbols)
                if source == "rbi"
                else symbols
            )
            if text and relevant:
                documents.append(
                    Document(
                        id=source + "-" + hashlib.sha256(link.encode()).hexdigest()[:20],
                        title=entry.get("title", "Policy update")[:240],
                        text=text,
                        url=HttpUrl(link),
                        publisher=publisher,
                        published_at=published,
                        symbols=relevant,
                        kind=kind,
                        authenticated_origin=source == "rbi",
                    )
                )
    return documents
