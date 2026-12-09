# Evaluation traceability

The user supplied six repository evaluation areas. Their exact scoring weights and High/Medium/Low mapping were not provided. The technical weights below are reported by the finalized shared conversation, not independently re-verified against the uploaded handbook PDFs.

| Repository criterion | Observable evidence |
|---|---|
| Problem statement alignment | Integrated research → evidence → debate → forecast → context-aware paper portfolio → shock workflow; README walkthrough and eight-group map |
| Code quality | Typed Pydantic boundaries, separate data/trust/evidence/agents/quant/risk/services, TypeScript contracts, Ruff, mypy, ESLint and formatting |
| Security | Zero-tool Gemini, forged-output rejection, input/body/concurrency limits, exact Bearer auth, public live-spending block, parameterized storage, escaped UI, dependency audits |
| Efficiency | Snapshot caching, bounded provider TTL cache and calls, cached walk-forward evaluation, affected-symbol shock recomputation, lazy chart bundle, bounded source responses and ledger retention |
| Testing | Offline unit/integration/adversarial/failure tests, no-future-leakage regression, constraint tests, Playwright workflow, axe scans, reproducible generated outputs |
| Accessibility | Semantic controls, keyboard focus/dialog, status/error regions, chart tables, reduced motion, mobile layout and multilingual explanation text |

Technical judging emphasis from the conversation: forecast/reasoning 20%, citation accuracy 20%, manipulation resistance 20%, risk management 15%, explainability/UX 15%, engineering/cost 10%. Manipulation resistance was described as the tie-breaker. No score is inferred from local checks.

## Final focused review

The 9 December 2026 final pass checked module boundaries, request validation, bounded resource use, regression coverage, existing keyboard/axe checks and alignment with the research workflow. It corrected malformed-origin handling and expired rate-limit retention, with behavioral regression tests. No new runtime dependency was added.

The six criteria above have implementation and test evidence; they are not certified full marks. The latest local suite passes 55 backend tests (98.64% combined statement/branch coverage) and 10 frontend tests. Coverage measures execution of code, not correctness of financial forecasts or an evaluator's score. See [actual verification](VERIFICATION.md) and the repository's GitHub Actions runs for build/browser results.

Remaining evaluation risks are explicit: live Gemini/data access, deployment, full-text filings/MCP, complete assistive-technology and native-language review, and real-world predictive validation. These gaps prevent an honest claim that every original requirement or a 98% judging target has been achieved.

## Ten-phase implementation record

| Phase | Deliverable | Verification / boundary |
|---|---|---|
| 1. Foundation | FastAPI, contracts, settings, Gemini gateway, offline mode, lockfile and CI | Startup/validation/provider mock tests; live key not configured |
| 2. Market intelligence | Synthetic and permitted Yahoo snapshots, RBI/NSE metadata adapters, provenance, DuckDB | Alignment, cutoff, source failure and storage tests; live access unverified |
| 3. Manipulation firewall | Instruction screening, hidden Unicode, duplicate bursts, source admission | Adversarial fixtures; no claim of universal injection detection |
| 4. Citation intelligence | Exact quotes, IDs, offsets, URLs, BM25 retrieval | Forged quotations and unsupported IDs rejected |
| 5. Multi-agent desk | Bull, Bear, Skeptic, Judge; same Gemini provider; deterministic fallback | Distinct views, structured output, invalid response tests |
| 6. Forecasting | Regularized model, purged calibration, uncertainty, Brier/reliability, ledger | Future mutation regression and walk-forward output |
| 7. Portfolio | Context constraints, covariance, CVXPY, stresses, turnover-cost backtest | All profiles, no edge, solver failures, allocation invariants |
| 8. Market Shock | Isolated rate hike/fraud/poisoned/custom event flow | API and browser evidence; zero influence from rejected fixtures |
| 9. UI/UX | Six connected views, citation dialog, exports, questions, explanations/audio | Build, type/lint/unit/browser/axe and screenshot checks |
| 10. Audit and delivery | README, architecture, security, accessibility, deployment configuration, reproducible outputs | Actual results in VERIFICATION.md; external deployment and live checks explicitly pending |

The finalized plan's external completion gate requires a verified deployment. Deployment configuration alone does not satisfy that gate. There are no fabricated completion percentages or claims that all original ambitions are fully implemented; scope gaps are listed in the README.
