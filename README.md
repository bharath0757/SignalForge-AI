# SignalForge AI

**Find the signal. Follow the evidence.** An evidence-first financial research desk for first-time Indian retail investors, built by GB Solutions for *Signal in the Noise*.

SignalForge connects source admission, exact-span citations, Bull/Bear/Skeptic/Judge viewpoints, benchmark-relative probability estimates and a context-aware **paper** portfolio. The Market Shock laboratory shows what changes when a new event is admitted, unverified or quarantined.

**Live demo:** [signalforge-ai-pink.vercel.app](https://signalforge-ai-pink.vercel.app) — Next.js and a private FastAPI service on Vercel, with separate on-demand market research and reproducible synthetic demo modes.

> **Evaluator status:** This revision implements the eight requirements in the supplied **PromptWaves Participant Handbook**, pages 3–4, and the judge-feed workflow on page 6. Live retrieval requires `SIGNALFORGE_MARKET_ENABLED=true`; the local default stays offline. The public debate remains explicitly deterministic at the owner's request; no live Gemini success is claimed. Read the [requirement-by-requirement evidence](docs/HANDBOOK_ALIGNMENT.md), [actual checks](docs/VERIFICATION.md) and [limitations](#honest-limitations). No score improvement or hackathon submission is claimed.

## Chosen vertical and user context

**FinTech / Financial Research**, for a first-time Indian retail investor who needs understandable research, verifiable sources and risk boundaries. This directly addresses the handbook’s “Signal in the noise” challenge: an Indian investor research desk that is sourced, probabilistic and resistant to manipulation.

The assistant changes behavior with risk comfort, experience and horizon. A beginner receives smaller positions and more cash. A horizon under six months retains at least 70% cash. English, Hindi and Telugu educational explanations are available, with optional browser speech. No brokerage connection, personalized trade recommendation or trade execution exists.

## Quickstart — no keys, no market downloads

Prerequisites: **Python 3.12 or 3.13**, **uv**, **Node.js 24**, npm and Git. Python 3.9 is not supported. Run from the repository root unless stated otherwise.

```sh
git clone --branch main --single-branch https://github.com/bharath0757/SignalForge-AI.git
cd SignalForge-AI
uv sync --frozen --python 3.12
uv run uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal:

```sh
cd SignalForge-AI/frontend
npm ci
npm run dev
```

Open **http://localhost:3000**. API health: **http://localhost:8000/api/health**. Interactive API contract: **http://localhost:8000/docs**. A machine-readable snapshot is in [contracts/openapi.json](contracts/openapi.json).

The backend creates an ignored `runtime/ledger.duckdb`. Do not run multiple backend processes against this file. If ports are occupied, stop the earlier process or change both the server port and `API_BASE_URL` in `frontend/.env.local`. The Next.js server reads its own environment; a root `.env` is used by Python only.

For a production build smoke test: `cd frontend`, `npm run build`, `npm start`. Container setup and Render/Vercel configuration are documented in [DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Five-minute evaluator walkthrough

1. **Research overview:** note the synthetic-data label, observation cutoff and stale-data status. Choose a company, then Run research.
2. **Evidence & trust:** inspect a quotation. Its original passage is highlighted at exact character offsets. The fixture is explicitly identified as synthetic.
3. **Agent debate:** inspect three distinct viewpoints and the Judge, each referring only to verified evidence IDs. Offline output is labelled deterministic, never presented as a Gemini response.
4. **Paper portfolio:** change risk comfort, experience or horizon and apply context. Inspect position/sector limits, cash, volatility and stress tests. Export `portfolio.json`.
5. **Market Shock lab:** run all three fixtures. The hypothetical rate hike changes banking forecasts. The fake fraud allegation and poisoned document produce **zero forecast/portfolio change**. Custom feed text cannot declare itself trusted.
6. **Evaluation & costs:** inspect walk-forward Brier versus the 0.25 baseline, reliability table, token counts and provenance. Synthetic metrics demonstrate code behavior, not real investment skill.
7. Switch explanation language, optionally read it aloud, ask a source question such as “revenue”, and export `forecasts.csv`.


## Live judging walkthrough

1. Open the [deployed app](https://signalforge-ai-pink.vercel.app). With market retrieval enabled, it requests current available Indian market data. Check observation/retrieval dates and every source status before interpreting the result. For a repeatable offline review use [the synthetic demo](https://signalforge-ai-pink.vercel.app/?demo=1).
2. Inspect **Evidence & trust** and open an exact passage. Forecasts include their direction, benchmark-relative probability, horizon, numerical method and evidence IDs; historical price provenance is linked separately. No evidence is presented as proof of future performance.
3. Open **Market Shock lab**, choose **Judge feed item**, and supply an event title, original URL, exact passage and affected companies. The server re-fetches its fixed official/news feeds in market mode. It never fetches the user-entered URL directly.
4. A matching admitted source passage may influence the isolated rerun. A made-up fraud allegation remains unverified; a poisoned passage is quarantined. Review before/after probabilities, cited viewpoints and rechecked risk. An event outside the retrieved source window remains unverified even if it could be authentic.
5. Use the labelled hypothetical rate-hike fixture when demonstrating the mechanics without a current matching announcement. This is not represented as a real RBI action. The baseline is unchanged, so every judge starts from the same snapshot.

## Approach and decision logic

1. **Ingest a snapshot.** Prices must be finite, positive, ordered and exactly aligned with the benchmark. A source carries a timestamp and provenance. Documents after the evidence cutoff are excluded. Market research uses the retrieval date for evidence and the last available session for prices; historical evaluation never receives current documents. Snapshots older than four calendar days are marked stale.
2. **Admit evidence conservatively.** Primary-source provenance is assigned by server adapters. Injection patterns, hidden characters and social duplicate bursts trigger quarantine. Unverified items have zero forecast weight. Corroboration is a documented heuristic, not a truth oracle.
3. **Verify before publishing.** Research facts are verbatim quotations with document IDs, exact offsets and source URLs. Unsupported model quotes and unknown evidence IDs are rejected. Interpretations are labelled separately.
4. **Compare viewpoints.** Bull, Bear and Skeptic run separately; Judge sees their structured arguments. Gemini has no tools. Offline rules preserve the same contract. No model can directly set an allocation or execute an action.
5. **Estimate a bounded probability.** Target: outperform the benchmark over the next **20 trading sessions**. Features are momentum, volatility, relative momentum and volume. Regularized logistic regression uses chronological training and a purged calibration segment. Estimates shrink toward 0.5 and stay in [0.35, 0.65]. A transparent evidence heuristic may shift the result by at most two percentage points. Insufficient history/classes returns 0.5.
6. **Apply investor context and risk.** CVXPY with Ledoit–Wolf covariance builds a long-only paper allocation. No measurable edge, solver failure or a failed constraint check returns cash. A measured historical daily-rebalanced drawdown check reduces exposure until the profile limit is satisfied, with cash as the terminating fallback. Stress assumptions and turnover costs are explicit.
7. **Isolate shocks.** New events pass the same gate and verifier. Only affected forecasts are recomputed; the portfolio is rechecked. A scenario never mutates the baseline.

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for equations, training cutoffs, cache behavior and tradeoffs.

### Portfolio constraints

| Simulation mode | Base position cap | Sector cap | Base minimum cash | Annual volatility cap | Stress-loss / historical drawdown cap |
|---|---:|---:|---:|---:|---:|
| Conservative | 8% | 20% | 35% | 10% | 8% |
| Balanced | 10% | 25% | 20% | 16% | 12% |
| Aggressive | 15% | 35% | 10% | 22% | 15% |

Beginner mode multiplies the position cap by 0.8 and adds ten percentage points to minimum cash. Short horizons enforce at least 70% cash. These are simulation design choices, not suitability advice. The optimizer's utility proxy is not a calibrated expected return.

## Features and requirement traceability

The supplied handbook has now been read in full. Its eight mandatory capabilities and live judging instructions are traced in [HANDBOOK_ALIGNMENT.md](docs/HANDBOOK_ALIGNMENT.md). The six repository evaluation categories are distinct from the handbook’s technical judging weights; neither yields an automatically guaranteed score.

| Requirement | Implementation | Reproducible evidence |
|---|---|---|
| Market/research ingestion and provenance | `market_data.py`, `market_snapshot.py`, `ingestion.py`, `filings.py` | `test_market_data.py`, `test_alignment.py`, source-adapter cases in `test_resilience.py` |
| Manipulation resistance | `trust.py` | `test_trust.py`, poisoned/fraud end-to-end tests |
| Citation accuracy | `evidence.py` | `test_evidence.py`, forged quote rejection |
| Three viewpoints and a judge | `agents.py`, `providers.py` | `test_agents.py`, valid/malformed Gemini mocks |
| Four-week forecast and uncertainty | `forecast.py` | `test_forecast.py`, future-price mutation regression |
| Context-aware paper portfolio and risk | `portfolio.py`, `drawdown.py`, `backtest.py` | `test_portfolio.py`, `test_backtest.py`, solver failure |
| Live event input / Market Shock | `shocks.py`, `/api/shock` | Three labelled fixtures plus a judge-supplied source URL, exact passage and affected-company workflow |
| Explainability, languages and accessible UX | `frontend/components`, explanation templates | Vitest, Playwright, axe, screenshot/manual inspection |

Backend paths are under `backend/app/`; Python tests are under `backend/tests/`. [EVALUATION.md](docs/EVALUATION.md) maps the six repository evaluation areas and ten implementation phases to evidence.

## Reproducible tests and outputs

```sh
uv run pytest --cov --cov-report=term-missing --cov-fail-under=95
uv run ruff check .
uv run ruff format --check .
uv run mypy backend/app
uv run bandit -r backend/app -q
uv run python scripts/manage.py evaluate
uv run python scripts/audit_repo.py
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```

`make test` is a shortcut where Make is installed. Windows can run `./scripts/verify.ps1`. CI repeats backend, frontend, dependency and browser checks from the lockfiles. Backend coverage is an engineering metric, **not** an evaluator score.

With both servers running, execute the full browser flow:

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```

On Windows, use `$env:PLAYWRIGHT_CHANNEL='msedge'` for an installed Edge browser. The tests use an isolated profile. No signed-in session is needed. The accessibility scope and manual limitations are in [ACCESSIBILITY.md](docs/ACCESSIBILITY.md).

Generated, committed examples:

- [forecasts.csv](outputs/forecasts.csv): probability, horizon, observation date and synthetic-data label.
- [portfolio.json](outputs/portfolio.json): weights, cash, constraints and stress scenarios.
- [evaluation.json](outputs/evaluation.json): Brier/reliability observations, paper backtest and shock checks.

`uv run python scripts/manage.py evaluate` regenerates these from the fixed seed. The evaluation excludes current document evidence from historical forecasts. Portfolio backtests deduct 10 bps per unit of turnover, assume zero cash yield and sample drawdown at rebalance boundaries.

## Optional Gemini configuration

Copy `.env.example` to `.env` locally and configure `GEMINI_API_KEY` and a model available to your account. The default model name is configurable and account access is not guaranteed. Never paste the key into source code, the browser, a command argument or a public issue.

```sh
uv run python scripts/manage.py research --live-ai --output runtime/live-research
```

This explicitly requests live inference from the local CLI. To use the backend API, additionally set `SIGNALFORGE_MODE=live` and `SIGNALFORGE_API_TOKEN`; pass the token as a Bearer header from a trusted client. The public web proxy deliberately refuses paid/live AI requests. Live access has **not** been verified. The owner chose deterministic debate for this release after the deployed project was checked; no Gemini key was present in its Production configuration at that check.

Gemini is the only AI provider. The research extractor and four debate roles use schema-constrained calls. Failures fall back to deterministic verified content and are labelled. Calls, retries, payloads, output tokens and elapsed work are bounded. A 15-minute bounded cache avoids repeated successful requests. Cost estimates remain unknown until input/output rates are configured; a free-tier quota is not assumed.

## Data sources and permissions

| Source | Usage | Default/live status |
|---|---|---|
| Seeded local generator | Synthetic prices, volumes, filings and scenarios | Default; reproducible; no external facts |
| Yahoo Finance via yfinance | Adjusted historical NSE prices, Nifty 50 benchmark, latest available close | On-demand server retrieval after operator opt-in; local CLI import also supported |
| RBI official RSS | Policy text, publication dates and links | Current RSS text and publication timestamps; timezone-less RBI timestamps are interpreted as IST |
| NSE announcements API | Announcement metadata plus bounded official PDF attachments | Up to three selectable-text PDFs per refresh, eight pages each; metadata fallback when unavailable |
| Yahoo Finance news RSS | Attributed headlines and summaries; lexical sentiment | Retrieved news is not automatically trusted; unsupported news has zero forecast weight |
| Google Gemini API | Verbatim extraction and evidence-bound viewpoint selection | Optional; key required; live call unverified |

The finalized conversation permits external market data, superseding its earlier anonymized-only proposal. That does not grant redistribution rights. Check provider terms for your intended use. Do not publish restricted raw datasets through this demo.

```sh
uv run python scripts/manage.py import-market --confirm-data-permission
uv run python scripts/manage.py ingest --source rbi --confirm-data-permission
uv run python scripts/manage.py ingest --source nse --confirm-data-permission
```

The market import covers HDFC Bank, ICICI Bank, TCS, Infosys, Reliance, ONGC, Maruti Suzuki, Mahindra & Mahindra, ITC and Hindustan Unilever, benchmarked to Nifty 50. In the UI, choose **Fetch market research** after enabling `SIGNALFORGE_MARKET_ENABLED=true` on the backend. It retrieves an isolated snapshot, reused for up to 15 minutes per worker. Failed price retrieval never silently substitutes synthetic prices: use **Use synthetic demo** explicitly. Each source reports success, empty results or failure. The CLI file-import path still requires a backend restart. Imported data lives only in ignored `runtime/`. A custom `Dataset` JSON supports other symbols; imports must meet the schema and operator must establish provenance.

References: [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output), [yfinance](https://github.com/ranaroussi/yfinance), [NSE data policy](https://www.nseindia.in/static/market-data/nse-data-policy), [NSE MCP information](https://www.nseindia.in/nse-mcp). The NSE MCP interface is documented as a possible extension; no MCP integration is claimed.

## Honest limitations

- No real-market predictive accuracy, profitability or new evaluator score has been established. Synthetic Brier/backtest values must not be interpreted as investment performance.
- Live Gemini remains unverified and public debate stays deterministic. Live Yahoo prices, news and RBI text were retrieved locally on 10 December 2026; Local NSE requests timed out or returned no matching records; a later production check retrieved one announcement. Coverage varies by source and time. See dated deployment checks in [VERIFICATION.md](docs/VERIFICATION.md). Ledgers, caches and rate limits are instance-local and ephemeral.
- NSE PDF extraction is limited to selectable text, eight pages and 2 MB per attachment; scanned/encrypted/large filings fall back to the announcement description and API URL. There is no earnings-call pipeline, point-in-time fundamental dataset, streaming quote feed or NSE MCP client. Source outages may leave a company without filing evidence; missing evidence is shown rather than invented. Price updates use explicit snapshots. The dashboard shows latest available **close**, not a real-time price.
- Citation checking verifies exact spans and IDs, not semantic entailment of arbitrary paraphrases. Source credibility and sentiment are heuristics; novel misinformation or injection can evade screening.
- Evidence nudges and optimizer utility are hand-set research heuristics. They are not separately calibrated on real outcomes. The small synthetic evaluation has no statistical power to prove superiority.
- Language support covers educational explanation templates, not full translation of every UI label/source. No native-speaker certification; optional speech depends on installed voices.
- Single-process DuckDB and rate limits are suitable for a small demo. There are no user accounts, tenant isolation, distributed quotas or production service-level guarantees. Private data requires additional access control.
- Stress losses are assumed scenarios; drawdown is not guaranteed bounded in real markets. Paper backtests omit taxes, slippage, intraperiod drawdown and market impact.

## Repository discipline and disclosure

Work stays on **`main` only**. Dependency trees, builds, environments, databases, large datasets and screenshots are ignored. Lockfiles are committed. `scripts/audit_repo.py` checks tracked payload plus `.git` against **10,000,000 bytes**, local branches and high-confidence historical secret patterns. A full fresh clone is audited separately; deleting a tracked file is not treated as removing it from history.

AI coding assistance: OpenAI Codex was used to implement and review this project. Optional application AI: Google Gemini through `google-genai`, model selected by configuration. Offline runs make **zero** model calls and use deterministic rules. Dependencies retain their own licenses; repository code uses the existing MIT license.

The implementation follows the [finalized shared project conversation](https://chatgpt.com/share/6b195dda-8abc-83ec-9453-7a66be837888). The requested 98% target and 100% alignment target are aspirations; only the external evaluator can establish the next score. **No hackathon submission has been made.**
