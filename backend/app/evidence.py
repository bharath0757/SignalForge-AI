"""Extractive evidence: published facts must be exact, traceable source spans."""

import hashlib
import re
from typing import Literal

from rank_bm25 import BM25Okapi

from app.models import Document, Evidence, Extraction
from app.providers import GeminiGateway
from app.trust import GateDecision


def stance(quote: str) -> Literal["positive", "negative", "neutral"]:
    negative = re.search(
        r"declin|fell|debt increased|costs increased|rate hike|rates increased|risk|uncertain",
        quote,
        re.I,
    )
    positive = re.search(
        r"revenue (increased|grew)|improv|profit (rose|increased)|growth", quote, re.I
    )
    return "negative" if negative else "positive" if positive else "neutral"


def verify(card: Evidence, document: Document) -> bool:
    """Exact spans guarantee quotation fidelity, not the truth of the source."""
    return (
        card.document_id == document.id
        and card.symbol in document.symbols
        and 0 <= card.start < card.end <= len(document.text)
        and document.text[card.start : card.end] == card.quote
        and card.url == str(document.url)
        and len(card.quote.strip()) >= 8
    )


def extract(
    documents: list[Document],
    decisions: dict[str, GateDecision],
    symbol: str,
    gateway: GeminiGateway | None = None,
) -> tuple[list[Evidence], int]:
    cards: list[Evidence] = []
    seen_quotes: set[str] = set()
    rejected = 0
    for document in documents:
        if symbol not in document.symbols or decisions[document.id].weight == 0:
            continue
        quotes = [
            m.group().strip()
            for m in re.finditer(r"[^.!?\n]+(?:[.!?]|$)", document.text)
            if len(m.group().strip()) >= 8
        ][:6]
        if gateway:
            response = gateway.generate(
                "research: extract verbatim financial sentences", document.text, Extraction
            )
            if response:
                quotes = response.quotes
        for quote in quotes:
            start = document.text.find(quote)
            card = Evidence(
                id="ev-" + hashlib.sha256((document.id + symbol + quote).encode()).hexdigest()[:16],
                document_id=document.id,
                symbol=symbol,
                quote=quote,
                start=start,
                end=start + len(quote),
                url=str(document.url),
                stance=stance(quote),
            )
            if verify(card, document):
                # Reposting an identical quotation cannot amplify its forecast influence.
                key = " ".join(card.quote.casefold().split())
                if key not in seen_quotes:
                    cards.append(card)
                    seen_quotes.add(key)
            else:
                rejected += 1
    return cards, rejected


def retrieve(query: str, cards: list[Evidence], limit: int = 4) -> list[Evidence]:
    if not cards:
        return []
    corpus = [re.findall(r"\w+", c.quote.lower()) for c in cards]
    terms = re.findall(r"\w+", query.lower())
    if not terms:
        return []
    scores = BM25Okapi(corpus).get_scores(terms)
    ranked = sorted(range(len(cards)), key=lambda i: float(scores[i]), reverse=True)
    return [cards[i] for i in ranked if set(terms) & set(corpus[i])][:limit]
