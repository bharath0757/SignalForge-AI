"""Independent viewpoints and a judge; models select verified evidence, never invent facts."""

import json
from typing import Any

from app.models import Argument, DebateOutput, Evidence
from app.providers import GeminiGateway

ROLE_INTENT = {
    "bull": "Find the strongest growth case and cite supporting evidence IDs.",
    "bear": "Find downside risks and cite evidence IDs that challenge the growth case.",
    "skeptic": "Challenge evidence quality, missing context and contradictions; stay uncertain.",
    "judge": "Balance the supplied viewpoints; do not treat confidence as evidence.",
}


def debate(cards: list[Evidence], gateway: GeminiGateway | None = None) -> dict[str, Any]:
    by_id = {c.id: c for c in cards}
    positive = [c.id for c in cards if c.stance == "positive"][:3]
    negative = [c.id for c in cards if c.stance == "negative"][:3]
    defaults = [
        Argument(
            viewpoint="bull",
            evidence_ids=positive,
            assessment="support" if positive else "uncertain",
            uncertainty="market_risk",
        ),
        Argument(
            viewpoint="bear",
            evidence_ids=negative,
            assessment="challenge" if negative else "uncertain",
            uncertainty="market_risk",
        ),
        Argument(
            viewpoint="skeptic",
            evidence_ids=(positive + negative)[:4],
            assessment="uncertain",
            uncertainty="source_risk",
        ),
        Argument(
            viewpoint="judge",
            evidence_ids=(positive + negative)[:6],
            assessment="uncertain",
            uncertainty="conflicting_evidence" if positive and negative else "limited_history",
        ),
    ]
    arguments: list[Argument] = []
    live_roles: list[str] = []
    rejected = 0
    payload = json.dumps([c.model_dump() for c in cards[:16]])
    for default in defaults:
        chosen = default
        if gateway and cards:
            context = payload
            if default.viewpoint == "judge":
                context += "\nVIEWPOINTS:\n" + json.dumps([a.model_dump() for a in arguments])
            result = gateway.generate(
                default.viewpoint + ": " + ROLE_INTENT[default.viewpoint], context, DebateOutput
            )
            if result:
                candidate = result.arguments[0]
                valid = (
                    len(result.arguments) == 1
                    and candidate.viewpoint == default.viewpoint
                    and all(i in by_id for i in candidate.evidence_ids)
                    and (candidate.assessment == "uncertain" or bool(candidate.evidence_ids))
                )
                if valid:
                    chosen = candidate
                    live_roles.append(default.viewpoint)
                else:
                    rejected += 1
        arguments.append(chosen)
    return {
        "arguments": [a.model_dump() for a in arguments],
        "live_roles": live_roles,
        "mode": "gemini" if len(live_roles) == 4 else "mixed" if live_roles else "deterministic",
        "rejected_arguments": rejected,
        "disagreement": bool(positive and negative),
        "judgment": "Mixed evidence; retain a cautious probability."
        if positive and negative
        else "Evidence remains limited; retain uncertainty.",
        "change_our_mind": "New authenticated results, independently corroborated reporting, or sustained benchmark-relative price changes.",
    }
