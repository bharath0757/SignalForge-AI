# Architecture and decisions

```mermaid
flowchart LR
  UI[Next.js research workspace] --> Proxy[Bounded same-origin proxy]
  Proxy --> API[FastAPI validation and limits]
  Source[Permitted source adapters / synthetic fixture] --> Gate[Trust Gate]
  Gate --> Evidence[Exact-span verifier]
  Evidence --> Agents[Bull / Bear / Skeptic / Judge]
  Agents -. tool-free structured calls .-> Gemini[Gemini gateway]
  Evidence --> Quant[Purged quantitative forecast]
  Prices[Aligned price snapshot] --> Quant
  Quant --> Risk[CVXPY paper allocation]
  Profile[Risk / horizon / experience] --> Risk
  Risk --> API
  API --> Ledger[Bounded DuckDB ledger]
  Shock[Isolated shock scenario] --> Gate
```

## Data and trust

`Dataset` is the snapshot boundary: explicit cutoff, provenance, retrieval time, aligned ascending prices, benchmark and bounded documents. Historical rows are never synthesized into missing live data. The seeded synthetic universe uses DEMO01–DEMO10, not real company names. The optional Yahoo importer covers ten NSE symbols across five sectors and Nifty 50, intersects available observation dates and uses adjusted closes. No raw downloaded market data is committed.

RBI RSS and NSE announcement metadata adapters are bounded, explicit operations. They do not bypass provider access controls. Full PDFs, earnings-call transcription, paid feeds and an NSE MCP client are not implemented. A validated local `dataset.json` can include permitted source text, but it is an operator-controlled trust boundary, not a public upload format.

The Trust Gate rejects suspicious instructions even inside primary-source documents. Social repost bursts are quarantined. Unauthenticated reports have zero forecast weight. Authenticated news corroboration is a lexical-overlap heuristic requiring different hosts and publishers; it does not prove semantic agreement or independence of ownership.

## Claims and agents

Published factual content is extractive: document ID + exact quote + character offsets + original URL. This guarantees traceability and quotation fidelity for tested paths, not factual truth or semantic entailment of paraphrases. Bull, Bear and Skeptic receive the same verified cards separately. The Judge receives their structured arguments. Gemini can choose evidence and assessment enums; unconstrained factual prose is not published. Offline viewpoints are deterministic rules and are labelled accordingly.

The gateway caps input/output size, calls and elapsed work; retries at most twice per request within a per-run budget. It keeps a bounded 15-minute process-local cache and reports calls, cache hits, failures and provider token counts. Dollar estimates require configured rates and are not billing statements. There is no second provider and no autonomous tool execution.

## Forecast decision logic

Target: `company[t+20] / company[t] > benchmark[t+20] / benchmark[t]`. Equal returns count as no outperformance. Features use only observations through t: 20-session momentum, return volatility, relative momentum and recent/longer volume ratio. The regularized logistic model scales features on training data only. A chronological calibration segment is separated by a 20-session purge; eligible labels end on/before the prediction cutoff. Platt calibration is used only with both classes present.

Probabilities shrink 60% toward 0.5 and are clipped to [0.35, 0.65]. Exact quoted evidence adds a heuristic ±0.5 percentage points per signed sentence, capped at ±2 points. This adjustment is not statistically calibrated. Short history or one-class training produces 0.5; no document nudge is applied without sufficient training data. Current documents never enter historical evaluation, because point-in-time fundamental histories are unavailable.

## Portfolio and shocks

The allocator uses Ledoit–Wolf covariance and CVXPY/Clarabel. Its utility proxy is `0.5 * max(probability - 0.52, 0)` and is explicitly not an expected-return estimate. Long-only positions face per-name, sector, minimum cash, annualized volatility and assumed 15% market-loss caps. Beginner and short-horizon profiles tighten limits. No usable edge or invalid solver output returns cash.

The backtest rebalances every 20 sessions, trains only on eligible historical data and charges 10 bps on turnover. Drawdown is sampled at rebalance boundaries, not daily. Cash yields zero. Slippage, taxes and real execution are excluded.

The shock service creates an isolated document and recomputes only affected company forecasts, then the portfolio. The rate hike is an authenticated **fixture in a hypothetical scenario**, never a real RBI event. Fake fraud and poisoned documents get zero weight. Custom text cannot self-assert authenticity. Results do not mutate the baseline or accumulate across runs.

## Deliberate limits

One-process deployment; no trading, distributed queue, distributed cache or tenant accounts. Language support covers reviewed-in-code educational templates in English, Hindi and Telugu; source quotations remain in their original language. Browser audio depends on installed voices. No native-speaker review has been performed. The supplied eight-page handbook is mapped to implementation and limits in HANDBOOK_ALIGNMENT.md.

## Live snapshots and typed boundaries

`MarketSnapshots` serializes refreshes, caches successful snapshots for 900 seconds and applies a 60-second cooldown after price failures. A refresh failure does not replace live prices with fabricated values. Each source is independent and returns an explicit status. Yahoo uses a worker-local temporary cache; sequential downloads avoid its SQLite first-use race. RBI timezone-less dates are parsed only as known-source IST. NSE attachment fetches accept fixed official HTTPS hosts and paths, no redirects or user-selected destinations.

`ForecastInput`, `ProbabilityEstimate`, `ForecastResult`, `EvaluationRecord`, `RiskLimits`, `DrawdownResult`, `SourceStatus` and `Baseline` make numeric and orchestration interfaces explicit. The shock service is separate from research orchestration; profile controls are separate from dashboard request state. A failed market request remembers its requested mode when retried.

Before allocation is published, `constrain_drawdown` computes equity from daily returns including initial equity, tests maximum peak-to-trough loss, and geometrically reduces exposure until within the profile cap (or all cash). This is an in-sample daily-rebalanced constraint; it cannot bound future losses. It is distinct from the 20-session buy-and-hold backtest’s rebalance-boundary drawdown.

Judge input cannot assert authentication. The URL, exact passage (at least 30 characters), affected symbols and optional timestamp must match a server-retrieved admitted document. The event still passes manipulation screening. Identical quotations are deduplicated per company so replaying an existing passage cannot amplify the evidence nudge.

RBI policy relevance requires either a known issuer name or a broad macro/monetary topic; official provenance alone does not make a bond calendar or cooperative-bank notice evidence about every company. This conservative lexical rule can miss relevant updates and is not semantic financial analysis.
