"""Research orchestration and isolated what-if runs over an immutable dataset."""

import hashlib
import threading
import time
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any

from app.agents import debate
from app.config import Settings
from app.evidence import extract, retrieve
from app.forecast import evaluate, forecast
from app.market_data import fingerprint, freshness, load_dataset
from app.models import Dataset, Evidence, ResearchRequest, ShockRequest
from app.portfolio import allocate
from app.providers import GeminiGateway
from app.result_types import SourceStatus
from app.shocks import Baseline, analyze_shock, evidence_cutoff
from app.storage import Store
from app.trust import gate

EXPLANATIONS = {
    "en": {
        "title": "Research estimate, not a recommendation",
        "summary": "The model compares a company with its benchmark over 20 trading sessions. Verified quotations support the research; uncertain or quarantined items have no forecast weight. A higher probability is not a promise of profit.",
        "risk": "This is a paper simulation. You can lose money in real markets. Review sources and uncertainty before drawing conclusions.",
    },
    "hi": {
        "title": "शोध अनुमान, निवेश की सलाह नहीं",
        "summary": "मॉडल 20 कारोबारी सत्रों में कंपनी की तुलना बेंचमार्क से करता है। सत्यापित उद्धरण शोध का आधार हैं। अपुष्ट या रोकी गई सामग्री का पूर्वानुमान पर कोई प्रभाव नहीं पड़ता। अधिक संभावना लाभ की गारंटी नहीं है।",
        "risk": "यह केवल आभासी पोर्टफोलियो है। वास्तविक बाज़ार में नुकसान हो सकता है। स्रोत और अनिश्चितता की जाँच करें।",
    },
    "te": {
        "title": "పరిశోధన అంచనా, పెట్టుబడి సలహా కాదు",
        "summary": "ఈ నమూనా 20 ట్రేడింగ్ సెషన్లలో కంపెనీని బెంచ్‌మార్క్‌తో పోలుస్తుంది. ధృవీకరించిన ఉల్లేఖనాలు పరిశోధనకు ఆధారం. నిర్ధారణ కాని లేదా నిరోధించిన సమాచారానికి అంచనాలో బరువు లేదు. అధిక సంభావ్యత లాభానికి హామీ కాదు.",
        "risk": "ఇది ఊహాత్మక పోర్ట్‌ఫోలియో మాత్రమే. నిజమైన మార్కెట్లో నష్టం రావచ్చు. మూలాలను, అనిశ్చితిని పరిశీలించండి.",
    },
}


class ResearchService:
    def __init__(
        self, settings: Settings, data: Dataset | None = None, store: Store | None = None
    ) -> None:
        self.settings = settings
        path = settings.signalforge_data_dir / "dataset.json"
        self.data = data or load_dataset(path if path.exists() else None)
        self.store = store or Store(settings.signalforge_data_dir / "ledger.duckdb")
        self.lock = threading.RLock()
        self._baseline: Baseline | None = None
        self._evaluations: dict[str, dict[str, Any]] = {}
        self.provider_cache: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self.provider_lock = threading.Lock()
        self.source_status: list[SourceStatus] = []

    def baseline(self) -> Baseline:
        with self.lock:
            if self._baseline is None:
                decisions = gate(self.data.documents, evidence_cutoff(self.data))
                evidence = {
                    c.symbol: extract(self.data.documents, decisions, c.symbol)[0]
                    for c in self.data.companies
                }
                forecasts = [
                    forecast(c, self.data.benchmark, evidence[c.symbol])
                    for c in self.data.companies
                ]
                self._baseline = {
                    "decisions": decisions,
                    "evidence": evidence,
                    "forecasts": forecasts,
                }
            return self._baseline

    def research(self, request: ResearchRequest) -> dict[str, Any]:
        started = time.perf_counter()
        company = next((c for c in self.data.companies if c.symbol == request.symbol), None)
        if company is None:
            raise ValueError("Unknown company symbol")
        base = self.baseline()
        cards = base["evidence"][request.symbol]
        gateway = (
            GeminiGateway(self.settings, cache=self.provider_cache, lock=self.provider_lock)
            if request.live_ai
            else None
        )
        rejected = 0
        if gateway:
            cards, rejected = extract(
                self.data.documents, base["decisions"], request.symbol, gateway
            )
        discussion = debate(cards, gateway)
        estimates = [
            forecast(company, self.data.benchmark, cards)
            if f["symbol"] == request.symbol and gateway
            else f
            for f in base["forecasts"]
        ]
        with self.lock:
            key = "eval-" + request.symbol
            if key not in self._evaluations:
                self._evaluations[key] = evaluate(company, self.data.benchmark)
            evaluation = self._evaluations[key]
        portfolio = allocate(self.data.companies, estimates, request.profile)
        digest = hashlib.sha256(
            (fingerprint(self.data) + request.model_dump_json()).encode()
        ).hexdigest()[:20]
        result = {
            "run_id": digest,
            "as_of": self.data.as_of.isoformat(),
            "generated_at": datetime.now(UTC).isoformat(),
            "data_mode": self.data.mode,
            "data_source": self.data.source,
            "source_status": self.source_status,
            "evidence_cutoff": evidence_cutoff(self.data).isoformat(),
            "price_sources": [
                {
                    "symbol": c.symbol,
                    "url": f"https://finance.yahoo.com/quote/{c.symbol}/history/",
                    "as_of": c.prices[-1].date.isoformat(),
                    "field": "Adjusted daily close",
                }
                for c in self.data.companies
            ]
            if self.data.mode == "imported"
            else [],
            "retrieved_at": self.data.retrieved_at.isoformat(),
            "freshness": freshness(self.data.as_of),
            "selected_symbol": request.symbol,
            "companies": [
                {
                    "symbol": c.symbol,
                    "name": c.name,
                    "sector": c.sector,
                    "latest_close": c.prices[-1].close,
                }
                for c in self.data.companies
            ],
            "prices": [
                {
                    "date": p.date.isoformat(),
                    "company": p.close / company.prices[0].close * 100,
                    "benchmark": b.close / self.data.benchmark[0].close * 100,
                }
                for p, b in zip(company.prices, self.data.benchmark, strict=True)
            ][::5],
            "forecasts": estimates,
            "portfolio": portfolio,
            "evidence": [c.model_dump() for c in cards],
            "documents": [
                d.model_dump(mode="json")
                for d in self.data.documents
                if request.symbol in d.symbols
            ],
            "trust": [v.model_dump() for v in base["decisions"].values()],
            "debate": discussion,
            "evaluation": evaluation,
            "explanation": EXPLANATIONS[request.profile.language],
            "language": request.profile.language,
            "rejected_claims": rejected,
            "metrics": gateway.metrics()
            if gateway
            else {
                "calls": 0,
                "cache_hits": 0,
                "failures": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "estimated_usd": 0,
                "cost_note": "Offline run; no provider calls",
            },
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        }
        self.store.save(
            digest,
            {
                "run_id": digest,
                "as_of": result["as_of"],
                "data_mode": self.data.mode,
                "forecasts": estimates,
                "portfolio": portfolio,
            },
        )
        return result

    def shock(self, request: ShockRequest) -> dict[str, Any]:
        return analyze_shock(self.data, self.baseline(), request)

    def answer(self, question: str, result: dict[str, Any]) -> dict[str, Any]:
        selected = retrieve(question, [Evidence.model_validate(c) for c in result["evidence"]])
        return {
            "answer": "Relevant verified source quotations follow. They are source claims, not independently established facts."
            if selected
            else "No supporting passage found. Try a question about revenue, costs, debt or risks, or add permitted source material.",
            "evidence": [c.model_dump() for c in selected],
            "mode": "extractive_retrieval",
        }
