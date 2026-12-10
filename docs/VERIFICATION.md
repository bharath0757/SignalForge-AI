# Actual verification results

## Handbook alignment revision — 10 December 2026

| Check | Observed result |
|---|---|
| Backend regression tests | **76 passed** |
| Combined statement/branch coverage | **97.04%**; 1,012 statements and 270 branches; 95% gate retained |
| Python lint, formatting and types | Ruff passed; mypy passed across 20 application files |
| Static security | Bandit passed with no findings |
| Locked dependency audits | pip-audit runtime requirements and npm audit: no known vulnerabilities reported |
| Frontend unit tests | **11 passed** |
| Frontend checks | ESLint, TypeScript and Next.js production build passed |
| Isolated browser suite | **6 passed**, headless Edge, 7.6 seconds, local production build |
| Automated accessibility | No axe violations in tested desktop/mobile overview and judge-event result; scrollable shock comparison given keyboard focus after a detected failure |
| Real prices | Yahoo import returned ten NSE companies, Nifty 50, 495 aligned daily observations, latest date 10 December 2026 |
| Real source content | Yahoo RSS returned 16 news items; corrected RBI adapter returned nine policy documents |
| NSE source | Empty relevant results / ReadTimeout observed; live filing extraction not established. Fixed-host PDF parser and rejection cases pass local tests |
| Gemini | Not configured in checked Vercel Production project; owner explicitly chose deterministic debate for this release |

New acceptance tests cover fixed-destination PDF parsing, malformed/oversized content, initial-loss drawdown and exposure scaling, snapshot TTL/failure cooldown, independent source outages, forged judge attribution, duplicate quote non-amplification, RBI local timestamps, isolated verified fresh policy shocks, and explicit market failure without synthetic substitution. The browser suite adds failed-market retry persistence and arbitrary fake/poisoned judge input. Mobile screenshot inspection at 375px showed readable controls and no page-level overflow; native dialog Escape/focus restoration is exercised by the suite.

The first live Yahoo request exposed a SQLite provider-cache conflict. Sequential retrieval and worker-local temporary caches corrected it; the real import then succeeded. RBI's timezone-less dates were previously discarded; known-source IST handling now admits them without substituting retrieval time. Restricted Windows browser startup and loopback connectivity required narrowly approved local execution; no security setting was disabled. A broad alert locator matched the framework announcer and was narrowed to the application's alert. A coverage run during a source edit was discarded; the final unchanged-code run above passed the original gate.

### Hosted checks and final corrections

Commit `1452d7d` deployed successfully to https://signalforge-ai-pink.vercel.app on 10 December 2026. A real market POST returned HTTP 200 in 10.22 seconds, with ten companies, price date 10 December, ten RBI documents, one NSE announcement, 16 news items and a passed historical drawdown check. Public browser inspection confirmed imported data, source counts, 41 exact evidence spans and explicit deterministic debate. The deployment's error/fatal log query returned no records in the checked 15-minute window. Counts describe that snapshot and can change.

Final inspection then tightened policy relevance (issuer mentions or broad macro/monetary topics), removed the premature synthetic label while loading, and preserved the request source for file-imported snapshots. Their regression checks are included in the counts above. API/source availability is not a guarantee of complete filing coverage; an NSE announcement does not establish successful full PDF extraction.

The full GitHub workflow for `1452d7d` passed backend tests/security/audit and frontend build/tests/browser/audit steps, then failed during uv cache cleanup because the background `uv run` server retained a lock. CI now starts the already-installed interpreter directly and stops both test servers on exit. No test or coverage gate was removed.

The repository audit after `1452d7d` measured **1,461,838 bytes** including Git history, one local branch (`main`), and zero high-confidence historical secret-pattern findings. Remote branch inspection also found only `main`. Subsequent small corrections increase this size slightly; the audit remains required.

## Previous release — 9 December 2026

Local checks on **9 December 2026**. These are measured engineering results, not an evaluator score or a claim of financial performance.

| Check | Actual result |
|---|---|
| Backend regression suite | **55 passed**; includes data, trust, citation, provider failure, forecast leakage, portfolio, API/auth, rate-limit recovery and shock tests |
| Backend coverage | **98.64% combined statement/branch coverage**; required threshold 95%; 747 statements and 208 branches |
| Python lint / format | Ruff check and format check passed |
| Python typing | mypy passed across 15 application source files |
| Python static security | Bandit application scan passed with no findings |
| Python dependency audit | pip-audit of locked runtime dependencies: no known vulnerabilities reported |
| Frontend unit tests | **11 passed** in Vitest, including malformed/opaque/cross-origin rejection and service-binding URL normalization |
| Frontend types / lint | TypeScript and ESLint passed |
| Production build | Next.js 16.5.1 build passed |
| Browser end-to-end | **3 passed** in isolated headless Microsoft Edge on Windows |
| Public Vercel deployment | **3 browser tests passed** against https://signalforge-ai-pink.vercel.app on 9 December 2026; HTTPS health returns 200, offline/synthetic, no Gemini key configured; error/fatal runtime-log scan found no entries |
| Automated accessibility | axe WCAG A/AA scans: no violations in tested desktop and 375px mobile overview views |
| Frontend dependency audit | npm audit: no known vulnerabilities reported |
| Docker Compose configuration | `docker compose config --quiet` passed |
| Render Blueprint configuration | Passed validation against Render's published JSON schema; no deployment created |
| Clean clone / fresh dependencies | Frozen Python install and `npm ci` succeeded; all 54 backend tests passed again at 98.41% coverage; production frontend build passed |
| Clean-clone repository audit at `6be562f` | 811,073 tracked bytes + 286,478 Git bytes = **1,097,551 bytes**; only local `main`; no high-confidence historical secret-pattern findings |
| Repository audit before final audit commit | 806,193 tracked bytes + 331,008 Git bytes = **1,137,201 bytes**; local branch `main`; zero high-confidence historical secret-pattern findings |

The browser workflow covers research, exact citation highlighting and Escape/focus restoration, Hindi/context changes, portfolio export, all three shock scenarios, mobile overflow and runtime page errors. Separate cases cover backend failure/retry UI, public live-AI spending denial, cross-origin rejection and oversized requests. The successful workflow recorded no JavaScript page errors. An additional browser console inspection reported no errors or warnings; a 768px layout check found no page-level horizontal overflow. Manual screenshot inspection covered desktop and mobile; the skip link received a visible keyboard outline.

## Reproducible synthetic results

`outputs/evaluation.json` contains the generated evidence:

- Selected DEMO01 forecast evaluation: **Brier 0.232412**, versus 0.25 for always-50%, across only **8** non-overlapping windows.
- Synthetic paper portfolio total return: **2.0592%**; synthetic benchmark: **23.9036%**. This example did **not** outperform the benchmark.
- Rebalance-boundary drawdown: **−1.1084%**. This is not daily/intraperiod drawdown.
- Fake fraud: unverified, no changed forecasts. Poisoned document: quarantined, no changed forecasts. Hypothetical rate hike: admitted inside the simulation; DEMO01 changes, with unaffected symbols unchanged. DEMO02 is recomputed but remains at its clipping floor.
- Four exact evidence spans in the selected brief, zero rejected quotations in the deterministic baseline, zero provider calls.

These are demonstrations on seeded fabricated data. They do not establish real-world calibration, investment skill, general manipulation immunity or a 97% judging score.

## Failures found and resolved

- Final focused review found malformed Origin headers could raise an uncaught URL parsing error. Invalid/opaque/non-HTTP origins now receive a controlled 403 before backend access; valid same-host requests still work.
- Final focused review found a full rate-limit client table retained expired clients. It now reclaims only expired windows when capacity is reached; regression tests prove active clients cannot reset their budgets through eviction.
- The first GitHub Actions run caught an invalid ARIA label on the lazy chart placeholder, a transient state missed by the local run. The placeholder now exposes a named indeterminate progress bar; the accessibility assertion remains enabled.
- Initial full coverage execution inside the restricted Windows process environment encountered a native SCS-library handle exception. The same full suite passed with narrowly approved native execution; individual groups also passed. No machine security setting was changed.
- Browser verification found a localhost/127.0.0.1 origin comparison mismatch. Host comparison was corrected while cross-origin rejection was retained and tested.
- The error-screen browser assertion initially matched Next.js's route announcer as well as the application alert; the test now selects the application alert precisely.
- Source timestamp review found that NSE retrieval time could be mistaken for publication time. The adapter now requires a parseable source publication timestamp and skips undated records; regression tests cover this.

## Remaining external checks and limits

- **Gemini:** no API key was configured; the user explicitly chose offline-first testing. No live inference, account quota, billing or model-availability check was run.
- **Market sources:** live provider requests and redistribution permissions were not verified. Adapter success/failure behavior is tested through local transports and fixtures.
- **Deployment:** the Vercel synthetic demo is verified over HTTPS, including citations, context changes, exports, all three shocks, error handling and desktop/mobile axe checks. No Render service was created. Persistent storage, live data and production-scale load remain outside this verification.
- **Containers:** Docker CLI is installed, but Docker Desktop's Linux engine is not running. Image build and container runtime smoke tests remain unverified; Compose syntax was checked.
- **Accessibility:** axe and keyboard/screenshot checks do not replace a complete assistive-technology audit. No native-speaker review or installed-voice pronunciation testing was performed.
- **Tool warnings:** Starlette's test client reports an httpx deprecation warning. Tests pass; this is recorded rather than suppressed. The installed ESLint 9 line reports an upstream support warning; the selected Next.js-compatible configuration passes lint and the dependency audit reports no vulnerabilities.
- No hackathon submission, demo-video upload, external announcement or evaluator attempt was made.

The clean clone used an independent Git object store and newly installed dependency environments. Dependency environments and build artifacts are ignored and are not part of the source repository. The remote had only `main` before delivery. GitHub Actions results are available on the repository's Actions page after pushing; no unobserved CI result is claimed here. Later documentation commits may slightly increase the measured repository size.
