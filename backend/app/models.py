"""Shared contracts: reject unknown fields, oversized input and non-finite values."""

from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl, field_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Profile(Contract):
    risk: Literal["conservative", "balanced", "aggressive"] = "conservative"
    horizon_months: int = Field(default=12, ge=1, le=120)
    experience: Literal["beginner", "experienced"] = "beginner"
    language: Literal["en", "hi", "te"] = "en"


class Price(Contract):
    date: date
    close: float = Field(gt=0, le=10_000_000)
    volume: float = Field(ge=0, le=1e15)


class Company(Contract):
    symbol: str = Field(pattern=r"^[A-Z0-9&^.\-]{1,24}$")
    name: str = Field(min_length=1, max_length=100)
    sector: str = Field(min_length=1, max_length=60)
    prices: list[Price] = Field(min_length=1, max_length=3000)

    @field_validator("prices")
    @classmethod
    def ordered(cls, rows: list[Price]) -> list[Price]:
        if any(a.date >= b.date for a, b in zip(rows, rows[1:], strict=False)):
            raise ValueError("Prices must have unique ascending dates")
        return rows


class Document(Contract):
    id: str = Field(pattern=r"^[A-Za-z0-9_\-]{1,80}$")
    title: str = Field(min_length=1, max_length=240)
    text: str = Field(min_length=1, max_length=12000)
    url: HttpUrl
    publisher: str = Field(min_length=1, max_length=80)
    published_at: AwareDatetime
    symbols: list[str] = Field(min_length=1, max_length=20)
    kind: Literal["filing", "policy", "news", "social"] = "news"
    # Set only by server-side adapters. Public feed input has no such field.
    authenticated_origin: bool = False
    synthetic: bool = False


class Dataset(Contract):
    as_of: date
    mode: Literal["synthetic", "imported"]
    source: str
    retrieved_at: datetime
    companies: list[Company] = Field(min_length=1, max_length=50)
    benchmark: list[Price] = Field(min_length=1, max_length=3000)
    documents: list[Document] = Field(default_factory=list, max_length=200)


class Evidence(Contract):
    id: str
    document_id: str
    symbol: str
    quote: str
    start: int
    end: int
    url: str
    stance: Literal["positive", "negative", "neutral"]


class Argument(Contract):
    viewpoint: Literal["bull", "bear", "skeptic", "judge"]
    evidence_ids: list[str] = Field(max_length=6)
    assessment: Literal["support", "challenge", "uncertain"]
    # No unconstrained factual prose is published from a model.
    uncertainty: Literal["limited_history", "conflicting_evidence", "source_risk", "market_risk"]


class DebateOutput(Contract):
    arguments: list[Argument] = Field(min_length=1, max_length=4)


class Extraction(Contract):
    quotes: list[str] = Field(max_length=6)


class ResearchRequest(Contract):
    profile: Profile = Field(default_factory=Profile)
    symbol: str = Field(default="DEMO01", pattern=r"^[A-Z0-9&^.\-]{1,24}$")
    live_ai: bool = False
    data_source: Literal["synthetic", "market"] = "synthetic"


class ShockRequest(ResearchRequest):
    scenario: Literal["rate_hike", "fake_fraud", "poisoned_document", "custom"]
    title: str = Field(default="User-supplied event", min_length=1, max_length=240)
    text: str = Field(default="", max_length=12000)
    source_url: HttpUrl | None = None
    published_at: AwareDatetime | None = None
    affected_symbols: list[str] = Field(default_factory=list, max_length=20)
    # Evidence verification happens server-side; no trusted flag is accepted.
    source_kind: Literal["filing", "policy", "news", "social"] = "news"


class QuestionRequest(ResearchRequest):
    question: str = Field(min_length=3, max_length=500)
