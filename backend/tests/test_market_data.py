from datetime import timedelta

import pytest
from app.market_data import (
    demo_dataset,
    fingerprint,
    freshness,
    import_yahoo,
    load_dataset,
    validate_dataset,
)
from app.storage import Store


def test_demo_is_reproducible_and_explicit():
    data = load_dataset()
    assert fingerprint(data) == fingerprint(demo_dataset())
    assert len(data.companies) == 10
    assert all(d.synthetic for d in data.documents)
    assert data.mode == "synthetic"


def test_alignment_and_future_rejected():
    data = demo_dataset()
    data.companies[0].prices.pop()
    with pytest.raises(ValueError, match="align"):
        validate_dataset(data)
    data = demo_dataset()
    data.as_of -= timedelta(days=5)
    with pytest.raises(ValueError, match="as_of"):
        validate_dataset(data)


def test_freshness_and_permission():
    data = demo_dataset()
    assert freshness(data.as_of, data.as_of + timedelta(days=5))["stale"]
    with pytest.raises(ValueError, match="permission"):
        import_yahoo(permitted=False)


def test_store_parameterization(tmp_path):
    store = Store(tmp_path / "test.duckdb")
    store.save("'; DROP TABLE ledger;--", {"status": "safe"})
    assert store.recent() == [{"status": "safe"}]
    store.close()


def test_import_size_and_schema(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(demo_dataset().model_dump_json(), encoding="utf-8")
    assert load_dataset(path).mode == "synthetic"
