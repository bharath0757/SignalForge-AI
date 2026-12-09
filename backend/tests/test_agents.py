from types import SimpleNamespace

from app.agents import debate
from app.evidence import extract
from app.market_data import demo_dataset
from app.models import Argument, DebateOutput
from app.trust import gate


def test_distinct_viewpoints_and_grounded_judge():
    data = demo_dataset()
    cards, _ = extract(data.documents, gate(data.documents, data.as_of), "DEMO01")
    result = debate(cards)
    assert [a["viewpoint"] for a in result["arguments"]] == ["bull", "bear", "skeptic", "judge"]
    assert result["disagreement"]
    assert result["mode"] == "deterministic"
    assert all(i in {c.id for c in cards} for a in result["arguments"] for i in a["evidence_ids"])


def test_bad_model_evidence_is_rejected():
    data = demo_dataset()
    cards, _ = extract(data.documents, gate(data.documents, data.as_of), "DEMO01")
    bad = DebateOutput(
        arguments=[
            Argument(
                viewpoint="bull",
                evidence_ids=["invented"],
                assessment="support",
                uncertainty="market_risk",
            )
        ]
    )
    result = debate(cards, SimpleNamespace(generate=lambda *args: bad))
    assert result["rejected_arguments"] == 4
    assert result["mode"] == "deterministic"


def test_empty_evidence_has_no_factual_arguments():
    assert all(a["assessment"] == "uncertain" for a in debate([])["arguments"])
