# Evaluation traceability

The user supplied six repository evaluation areas. Their exact scoring weights and High/Medium/Low mapping were not provided. The technical weights below have been checked against page 4 of the supplied handbook.

| Repository criterion | Observable evidence |
|---|---|
| Problem statement alignment | Integrated research → evidence → debate → forecast → context-aware paper portfolio → shock workflow; README walkthrough and eight-group map |
| Code quality | Typed Pydantic boundaries, separate data/trust/evidence/agents/quant/risk/services, TypeScript contracts, Ruff, mypy, ESLint and formatting |
| Security | Zero-tool Gemini, forged-output rejection, input/body/concurrency limits, exact Bearer auth, public live-spending block, parameterized storage, escaped UI, dependency audits |
| Efficiency | Snapshot caching, bounded provider TTL cache and calls, cached walk-forward evaluation, affected-symbol shock recomputation, lazy chart bundle, bounded source responses and ledger retention |
| Testing | Offline unit/integration/adversarial/failure tests, no-future-leakage regression, constraint tests, Playwright workflow, axe scans, reproducible generated outputs |
| Accessibility | Semantic controls, keyboard focus/dialog, status/error regions, chart tables, reduced motion, mobile layout and multilingual explanation text |

Technical judging emphasis from handbook page 4: forecast/reasoning 20%, citation accuracy 20%, manipulation resistance 20%, risk management 15%, explainability/UX 15%, engineering/cost 10%. Manipulation resistance is the tie-breaker. No score is inferred from local checks.

## Alignment and maintainability revision — 10 December 2026

The supplied handbook was read in full; [HANDBOOK_ALIGNMENT.md](HANDBOOK_ALIGNMENT.md) maps its exact eight capabilities, judge-input requirement and weights to code, acceptance evidence and honest gaps. This revision adds on-demand market snapshots, bounded official PDF extraction, real RBI timestamp support, a verifiable judge-feed workflow and a historical drawdown circuit breaker. It separates shock analysis from research orchestration, gives numerical results explicit typed interfaces, and separates profile controls from dashboard request handling.

The local test and deployment results are recorded in [VERIFICATION.md](VERIFICATION.md). No score is inferred from test coverage. Gemini remains optional and public debate remains deterministic at the owner's request. Real-world predictive validation, comprehensive source coverage and a full assistive-technology audit remain open.

## Ten-phase implementation record

| Phase | Deliverable | Verification / boundary |
|---|---|---|
| 1. Foundation | FastAPI, contracts, settings, Gemini gateway, offline mode, lockfile and CI | Startup/validation/provider mock tests; live key not configured |
| 2. Market intelligence | Synthetic and permitted Yahoo snapshots, RBI/news text and NSE metadata/PDF adapters, provenance, DuckDB | Alignment, cutoff, source failure and storage tests; live-source results in VERIFICATION.md |
| 3. Manipulation firewall | Instruction screening, hidden Unicode, duplicate bursts, source admission | Adversarial fixtures; no claim of universal injection detection |
| 4. Citation intelligence | Exact quotes, IDs, offsets, URLs, BM25 retrieval | Forged quotations and unsupported IDs rejected |
| 5. Multi-agent desk | Bull, Bear, Skeptic, Judge; same Gemini provider; deterministic fallback | Distinct views, structured output, invalid response tests |
| 6. Forecasting | Regularized model, purged calibration, uncertainty, Brier/reliability, ledger | Future mutation regression and walk-forward output |
| 7. Portfolio | Context constraints, covariance, CVXPY, measured historical drawdown, stresses, turnover-cost backtest | All profiles, no edge, solver failures, allocation invariants |
| 8. Market Shock | Isolated rate hike/fraud/poisoned/custom event flow | API and browser evidence; zero influence from rejected fixtures |
| 9. UI/UX | Six connected views, citation dialog, exports, questions, explanations/audio | Build, type/lint/unit/browser/axe and screenshot checks |
| 10. Audit and delivery | README, architecture, security, accessibility, Vercel deployment, reproducible outputs | Public synthetic HTTPS workflow passed all three browser tests; live-provider checks remain pending |

The synthetic app is deployed and browser-verified on Vercel. This does not establish live-data or model performance. There are no fabricated completion percentages or claims that all original ambitions are fully implemented; scope gaps are listed in the README.
