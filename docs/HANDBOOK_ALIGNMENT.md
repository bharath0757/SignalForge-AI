# PromptWaves handbook alignment

Source: user-supplied **PromptWaves Participant Handbook_1.pdf**, eight pages, read in full on 10 December 2026. Pages 3–4 define “Signal in the noise”; page 6 requires a judge to add a feed item and rerun live. This table records implemented behavior and remaining limits. It does not certify a score.

| Handbook requirement | User-visible behavior and code | Reproducible acceptance evidence | Boundary |
|---|---|---|---|
| 1. Research filings, prices, news and sentiment (p4) | Market selector; ten NSE companies plus Nifty 50; RBI policy text; NSE metadata and bounded official PDF extraction; attributed news and lexical stance. `market_snapshot.py`, `market_data.py`, `ingestion.py`, `filings.py`, `evidence.py` | `test_market_data.py`, `test_alignment.py`, adapter cases in `test_resilience.py`; source statuses and dates in the UI | Daily observations, not streaming quotes. Providers can fail or return no relevant filing. News is not automatically trusted. PDF extraction is partial, not a full financial-statement parser. |
| 2. Three distinct agents plus judge (p4) | Bull, Bear, Skeptic and Judge show different evidence selections; Judge sees the earlier arguments. `agents.py`, `providers.py` | `test_agents.py`; valid/invalid provider-output cases in `test_resilience.py`; Agent debate screen | Public release uses labelled deterministic roles as requested. Optional Gemini structured inference is available through authenticated backend/CLI but not live-verified. |
| 3. Direction and probability (p4) | Outperform/underperform/uncertain direction, probability of beating Nifty 50 over 20 trading sessions, training metadata and uncertainty. `forecast.py` | `test_forecast.py`, future-price mutation test, Brier/reliability output | Probabilities and evidence nudges are research estimates. No real-world forecast skill or profitable result established. |
| 4. Document and passage for every claim (p4) | Exact quotations with document ID, URL, offsets and highlighted passage; derived estimates show numerical method and evidence IDs; historical price links identify observations | `test_evidence.py`, forged-output rejection, browser citation dialog and focus restoration | Citation fidelity is not factual truth. Numeric predictions are model outputs, not quotations. No unconstrained factual prose from a model is accepted. |
| 5. Reject manipulation (p4) | Unverified rumours get zero influence; hidden/instruction-like text and coordinated duplicate bursts are quarantined. Duplicate exact quotes cannot amplify a forecast | `test_trust.py`; forged-source, duplicate-quote and custom judge tests; three fixture scenarios | Heuristic screening is not universal misinformation or injection detection. Source ownership independence is not independently established. |
| 6. Paper portfolio with position, sector and drawdown limits, stressed (p4) | Profile-specific caps, historical daily-rebalanced drawdown circuit breaker, cash fallback, market/sector/rate/historical stresses. `portfolio.py`, `drawdown.py` | `test_portfolio.py`, `test_backtest.py`, drawdown initial-loss/scaling test and solver-failure cases | In-sample drawdown constraint cannot guarantee future losses. Backtest drawdown is separately measured at rebalance boundaries. |
| 7. Beginner explanation, optional language/voice (p4) | Plain-language interpretation, uncertainty, English/Hindi/Telugu explanations, optional browser speech, source dialog, chart tables | Frontend unit tests; Playwright/axe checks, keyboard and viewport review | Templates are not full UI/source translation. No native-speaker or full assistive-technology certification. |
| 8. Education, disclosures, paper only (p4) | Persistent education/no-guarantee disclosures, paper allocation only, no broker credentials, order route or trade execution | Service/portfolio tests; visible header/footer disclosures; security review | Not financial advice or a suitability assessment. |

## Surprise Market Shock and judge feed (pages 4 and 6)

The judge can supply a title, exact passage, original source URL and affected companies in **Market Shock lab → Judge feed item**. `ShockRequest` rejects extra authority fields. Market mode refreshes the fixed feed adapters and matches the URL, passage, affected symbols and optional timestamp to admitted source content. The submitted URL is an identifier, never an arbitrary fetch target. A minimum 30-character exact passage is required to establish a match. An already-present quote is deduplicated.

A successful match passes through the same trust gate and quote verifier, then recomputes affected forecasts and the complete constrained portfolio. The result contains before/after probabilities, evidence, updated four-role debate, risk checks and verification explanation. The baseline is unchanged. `test_verified_fresh_judge_feed_changes_only_affected_forecast` proves a newly retrieved authenticated rate event changes only the affected forecast. Forged or poisoned input remains zero weight. The browser suite exercises arbitrary fake and poisoned judge text, not only preset scenarios.

The three preset scenarios are explicitly **hypothetical fixtures**. They permit deterministic rehearsal when no matching current announcement is available. An authentic event outside the limited source window cannot be independently verified by this prototype and remains unverified; manual trust overrides are not exposed.

## Official technical judging weights (page 4)

| Area | Weight | Review evidence |
|---|---:|---|
| Forecast and reasoning | 20% | Forecast method, causal time cutoffs, probability/uncertainty, four viewpoints, walk-forward Brier |
| Citation accuracy | 20% | Exact span verification and user-openable original passages |
| Manipulation resistance | 20% | Trust Gate, forged quote/ID rejection, shock non-influence tests |
| Risk management | 15% | Allocation invariants, measured drawdown cap, stress and cash fallback |
| Explainability and UX | 15% | Beginner copy, multilingual templates, keyboard/mobile/axe checks |
| Engineering and cost | 10% | Module boundaries, typed interfaces, CI, bounded work and provider usage |

The handbook uses manipulation resistance as its tie-breaker. These weights are distinct from the screenshot's six repository categories. The supplied screenshot reports 94.51/100 overall, code quality 88 and problem alignment 93 for the earlier submission; those are historical user-provided results, not results for this revision. No next-submission score is predicted or claimed.

## Scope and delivery

The finalized shared project conversation remains the implementation plan; the supplied handbook clarifies the actual judging requirements. Source code stays on `main`, with source plus Git history under 10 MB. Dependencies, datasets, screenshots and runtime databases are excluded. AI coding assistance and optional application-model use are disclosed in the README. The handbook's submission steps are information for the owner: this agent has not submitted, uploaded a video or contacted organizers.
