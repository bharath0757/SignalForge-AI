from types import SimpleNamespace

import pytest
from app.config import Settings
from app.models import Extraction, Profile
from app.providers import GeminiGateway
from pydantic import ValidationError


def test_profile_validation():
    assert Profile().risk == "conservative"
    with pytest.raises(ValidationError):
        Profile(horizon_months=0)


def test_offline_and_budget():
    gateway = GeminiGateway(Settings(_env_file=None))
    assert gateway.generate("research", "data", Extraction) is None
    assert gateway.metrics()["calls"] == 0


def test_provider_cache_and_schema():
    captured = []
    response = SimpleNamespace(text='{"quotes":["Revenue rose."]}', usage_metadata=None)

    def generate_content(**kw):
        captured.append(kw["config"])
        return response

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    gateway = GeminiGateway(Settings(_env_file=None, gemini_max_calls=1), client)
    assert gateway.generate("research", "data", Extraction).quotes == ["Revenue rose."]
    assert captured[0].response_json_schema == Extraction.model_json_schema()
    assert captured[0].response_schema is None
    assert gateway.generate("research", "data", Extraction).quotes == ["Revenue rose."]
    assert gateway.generate("research", "new", Extraction) is None
    assert gateway.cache_hits == 1


def test_malformed_provider_falls_back():
    client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kw: SimpleNamespace(text="bad", usage_metadata=None)
        )
    )
    gateway = GeminiGateway(Settings(_env_file=None), client)
    assert gateway.generate("research", "data", Extraction) is None
    assert gateway.calls == gateway.failures == 2
