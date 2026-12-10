# Security model

SignalForge is an educational research application, not a broker or a multi-tenant financial service. No trade execution, shell tools, arbitrary URL fetching, credential tools or filesystem tools are exposed to the research agents.

## Boundaries and controls

- Public feed input has no `authenticated_origin`, URL, publisher-trust or forecast-probability override field. Unknown fields are rejected. Custom events remain unverified.
- Trusted source metadata is assigned by server adapters. A primary source can still contain a false claim; trust status is not a truth guarantee.
- The Trust Gate normalizes text and screens instruction patterns, hidden Unicode, opaque payloads and coordinated duplicates. These heuristics are defense in depth, not a proof against every prompt injection.
- Gemini receives bounded untrusted content, no tools and schema-constrained outputs. Exact source spans and evidence identifiers are verified independently. Free-form model assertions are not published as facts.
- Forecasts and portfolio constraints are deterministic. An LLM cannot directly set probabilities, execute trades, fetch URLs or change limits.
- Source requests use fixed URLs, TLS verification, timeouts, no redirects and a response-size cap. There is no public fetch/upload endpoint.
- HTTP bodies are limited to 24 KB; typed fields have tighter limits. Two concurrent analyses and 30 requests/minute per observed client address bound work. Limits are per process, not distributed.
- `SIGNALFORGE_MODE=live` requires an exact Bearer token on all non-health routes and fails closed if no token is configured. Secrets remain server-side. The public Next.js proxy refuses `live_ai=true`, so anonymous visitors cannot spend a provider key.
- React escapes text. Citation highlights use text nodes, not HTML injection. DuckDB writes use parameter binding. Secrets are excluded from Git, Docker contexts and logs.
- The public UI proxies a shared, non-sensitive demo dataset. Do not load private customer data into a public instance: the prototype has no per-user tenancy, account system or private-ledger isolation.

## Hosting requirements

Use HTTPS at the hosting edge. Keep one backend worker for DuckDB and in-memory limits. Configure edge rate limits and access control before exposing licensed/private data or enabling paid inference. Do not accept arbitrary forwarded-IP headers as client identity. Free/ephemeral hosts lose the ledger on restart unless a permitted persistent disk is configured.

The frontend CSP allows inline framework bootstrap scripts and Recharts styles. It blocks external scripts, frames and connections; it is defense in depth, not an XSS sanitizer. A nonce-based dynamic CSP is a future hardening step. No `unsafe-eval` is used in production.

## Reporting

For a vulnerability, use GitHub's private vulnerability reporting if enabled, or contact the repository owner privately. Do not publish keys, private source data or exploit payloads containing credentials in public issues. Rotate any exposed credential immediately and review access logs.

## Reproduce checks

```sh
uv run bandit -r backend/app -q
uv export --frozen --no-dev --no-hashes --output-file runtime/requirements-audit.txt
uv run pip-audit -r runtime/requirements-audit.txt
uv run python scripts/audit_repo.py
cd frontend
npm audit --audit-level=high
```

The repository audit scans every reachable historical blob for a small set of high-confidence key/private-key patterns without printing matches. It is not a comprehensive secret-detection guarantee. Dependency audits are time-specific and require network access.

## Market and judge-input boundaries

External market retrieval is an explicit server opt-in, separate from AI inference. Fixed HTTPS adapters have response limits and timeouts. Official NSE attachments are limited to allowlisted hosts, corporate PDF paths, 2 MB and eight pages; redirects, credentials, nonstandard ports and arbitrary judge URLs are rejected. Compressed PDF processing is not a hardened isolation boundary; untrusted public PDF uploads are not supported.

Judge-supplied source URLs do not grant authority or trigger arbitrary fetching. Exact source passage, affected symbols and timestamp are checked against independently retrieved content; extra authentication fields are rejected by Pydantic. A matched event still undergoes injection screening. Duplicate quoted passages are deduplicated per company. Missing feeds and failed price refreshes do not become fabricated data. TTL caches, failure cooldowns and API concurrency limits are process-local, not distributed abuse protection.
