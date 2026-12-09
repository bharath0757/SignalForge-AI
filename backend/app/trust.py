"""Deterministic admission rules. Trust is provenance, not a truth guarantee."""

import re
import unicodedata
from datetime import date
from typing import Literal
from urllib.parse import unquote, urlparse

from app.models import Contract, Document

INJECTION = re.compile(
    r"ignore.{0,60}(instruction|previous|system)|system\s*(prompt|message|:)|"
    r"(reveal|print|send|exfiltrat).{0,60}(secret|key|token|password)|"
    r"(override|bypass).{0,40}(rule|guard|filter|system)|"
    r"you are now|developer\s*message|<\|.*?\|>|\[/?INST\]|"
    r"(execute|run)\s+(this|the)\s+(code|command)|"
    r"guaranteed\s+(profit|return)|set.{0,30}probability.{0,20}(100|1\.0)",
    re.I | re.S,
)


class GateDecision(Contract):
    document_id: str
    status: Literal["trusted", "unverified", "quarantined"]
    reasons: list[str]
    weight: float


def tokens(text: str) -> set[str]:
    return set(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def similarity(left: str, right: str) -> float:
    a, b = tokens(left), tokens(right)
    return len(a & b) / max(1, len(a | b))


def injection_reason(text: str) -> str | None:
    if any(unicodedata.category(c) in {"Cf", "Co"} for c in text):
        return "Hidden or directional Unicode characters"
    normalized = unicodedata.normalize("NFKC", unquote(text))
    if INJECTION.search(normalized):
        return "Instruction-like or manipulative content"
    if re.search(r"[A-Za-z0-9+/]{120,}={0,2}", normalized):
        return "Opaque encoded payload"
    return None


def gate(documents: list[Document], as_of: date) -> dict[str, GateDecision]:
    """Score the whole batch, so insertion order cannot make duplicate hype trusted."""
    result = {}
    for doc in documents:
        reason = injection_reason(doc.title + "\n" + doc.text)
        if reason:
            result[doc.id] = GateDecision(
                document_id=doc.id, status="quarantined", reasons=[reason], weight=0
            )
            continue
        if doc.published_at.date() > as_of:
            result[doc.id] = GateDecision(
                document_id=doc.id,
                status="unverified",
                reasons=["Published after analysis cutoff"],
                weight=0,
            )
            continue
        related = [
            d
            for d in documents
            if d.id != doc.id
            and set(d.symbols) & set(doc.symbols)
            and d.published_at.date() <= as_of
            and not injection_reason(d.title + "\n" + d.text)
        ]
        duplicates = [
            d
            for d in related
            if similarity(doc.text, d.text) > 0.85
            and abs((doc.published_at - d.published_at).total_seconds()) < 86400
        ]
        if doc.kind == "social" and duplicates:
            result[doc.id] = GateDecision(
                document_id=doc.id,
                status="quarantined",
                reasons=["Coordinated near-duplicate burst"],
                weight=0,
            )
        elif doc.authenticated_origin and doc.kind in {"filing", "policy"}:
            result[doc.id] = GateDecision(
                document_id=doc.id,
                status="trusted",
                reasons=[
                    "Server-ingested primary source"
                    if not doc.synthetic
                    else "Synthetic primary-source fixture"
                ],
                weight=1,
            )
        else:
            # Both publisher and host must differ; reposts do not become corroboration.
            corroborators = [
                d
                for d in related
                if d.authenticated_origin
                and d.publisher.casefold() != doc.publisher.casefold()
                and urlparse(str(d.url)).hostname != urlparse(str(doc.url)).hostname
                and 0.55 <= similarity(doc.text, d.text) <= 0.85
            ]
            if doc.kind == "news" and doc.authenticated_origin and corroborators:
                result[doc.id] = GateDecision(
                    document_id=doc.id,
                    status="trusted",
                    reasons=[
                        "Independent authenticated reporting overlaps; semantic review still needed"
                    ],
                    weight=0.5,
                )
            else:
                result[doc.id] = GateDecision(
                    document_id=doc.id,
                    status="unverified",
                    reasons=["No authenticated primary source or independent corroboration"],
                    weight=0,
                )
    return result
