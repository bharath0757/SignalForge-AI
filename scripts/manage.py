"""Cross-platform offline evaluation, exports, permitted imports and API contracts."""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main() -> None:
    from app.backtest import backtest
    from app.config import Settings
    from app.ingestion import fetch_source
    from app.main import create_app
    from app.market_data import import_yahoo, load_dataset
    from app.models import Profile, ResearchRequest, ShockRequest
    from app.service import ResearchService
    from app.storage import Store

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=["evaluate", "export", "import-market", "ingest", "contracts", "research"],
    )
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    parser.add_argument("--source", choices=["rbi", "nse"], default="rbi")
    parser.add_argument("--confirm-data-permission", action="store_true")
    parser.add_argument("--live-ai", action="store_true")
    parser.add_argument("--symbol")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "import-market":
        data = import_yahoo(permitted=args.confirm_data_permission)
        settings.signalforge_data_dir.mkdir(parents=True, exist_ok=True)
        (settings.signalforge_data_dir / "dataset.json").write_text(
            data.model_dump_json(), encoding="utf-8"
        )
        print(
            f"Imported {len(data.companies)} companies through {data.as_of}. Restart the backend to load the snapshot."
        )
        return
    if args.command == "ingest":
        if not args.confirm_data_permission:
            parser.error("Verify source terms, then supply --confirm-data-permission")
        path = settings.signalforge_data_dir / "dataset.json"
        data = load_dataset(path)
        docs = fetch_source(args.source, [c.symbol for c in data.companies])
        known = {d.id: d for d in data.documents}
        known.update({d.id: d for d in docs})
        data.documents = list(known.values())[-200:]
        path.write_text(data.model_dump_json(), encoding="utf-8")
        print(f"Stored {len(docs)} source items. Restart the backend to reload.")
        return
    args.output.mkdir(parents=True, exist_ok=True)
    if args.command == "contracts":
        (args.output / "openapi.json").write_text(
            json.dumps(create_app().openapi(), indent=2), encoding="utf-8"
        )
        print("Wrote the API schema")
        return
    if args.live_ai and not settings.gemini_api_key.get_secret_value():
        parser.error("Configure GEMINI_API_KEY locally first; never put it on the command line")
    service = ResearchService(settings, store=Store())
    result = service.research(
        ResearchRequest(
            symbol=args.symbol or service.data.companies[0].symbol, live_ai=args.live_ai
        )
    )
    if args.command in {"export", "evaluate"}:
        with (args.output / "forecasts.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["symbol", "as_of", "horizon_sessions", "probability", "data_mode"])
            for row in result["forecasts"]:
                writer.writerow(
                    [row["symbol"], result["as_of"], 20, row["probability"], result["data_mode"]]
                )
        (args.output / "portfolio.json").write_text(
            json.dumps(
                {"data_mode": result["data_mode"], "as_of": result["as_of"], **result["portfolio"]},
                indent=2,
            ),
            encoding="utf-8",
        )
    if args.command == "evaluate":
        shocks = {
            s: service.shock(ShockRequest(scenario=s, symbol=result["selected_symbol"]))
            for s in ["rate_hike", "fake_fraud", "poisoned_document"]
        }
        report = {
            "data_mode": result["data_mode"],
            "forecast_evaluation": result["evaluation"],
            "portfolio_backtest": backtest(service.data, Profile()),
            "shock_checks": {
                name: {
                    "gate": value["gate"]["status"],
                    "changed_symbols": [d["symbol"] for d in value["diff"] if d["delta"]],
                }
                for name, value in shocks.items()
            },
            "verified_spans": len(result["evidence"]),
            "rejected_claims": result["rejected_claims"],
            "provider_calls": result["metrics"]["calls"],
        }
        (args.output / "evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.command == "research":
        (args.output / "research.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    service.store.close()
    print(
        f"Completed {args.command}; {result['data_mode']} data; {result['metrics']['calls']} provider calls. Results: {args.output}"
    )


if __name__ == "__main__":
    main()
