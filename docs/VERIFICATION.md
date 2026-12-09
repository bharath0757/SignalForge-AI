# Actual verification results

Local checks on **9 December 2026**. These are measured engineering results, not an evaluator score or a claim of financial performance.

| Check | Actual result |
|---|---|
| Backend regression suite | **55 passed**; includes data, trust, citation, provider failure, forecast leakage, portfolio, API/auth, rate-limit recovery and shock tests |
| Backend coverage | **98.64% combined statement/branch coverage**; required threshold 95%; 747 statements and 208 branches |
| Python lint / format | Ruff check and format check passed |
| Python typing | mypy passed across 15 application source files |
| Python static security | Bandit application scan passed with no findings |
| Python dependency audit | pip-audit of locked runtime dependencies: no known vulnerabilities reported |
| Frontend unit tests | **10 passed** in Vitest, including malformed/opaque/cross-origin rejection and valid same-host forwarding |
| Frontend types / lint | TypeScript and ESLint passed |
| Production build | Next.js 16.5.1 build passed |
| Browser end-to-end | **3 passed** in isolated headless Microsoft Edge on Windows |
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
- **Deployment:** no public Render/Vercel service was created. Configuration is not a verified deployment. Hosting account/project, permitted data scope and costs need selection before release.
- **Containers:** Docker CLI is installed, but Docker Desktop's Linux engine is not running. Image build and container runtime smoke tests remain unverified; Compose syntax was checked.
- **Accessibility:** axe and keyboard/screenshot checks do not replace a complete assistive-technology audit. No native-speaker review or installed-voice pronunciation testing was performed.
- **Tool warnings:** Starlette's test client reports an httpx deprecation warning. Tests pass; this is recorded rather than suppressed. The installed ESLint 9 line reports an upstream support warning; the selected Next.js-compatible configuration passes lint and the dependency audit reports no vulnerabilities.
- No hackathon submission, demo-video upload, external announcement or evaluator attempt was made.

The clean clone used an independent Git object store and newly installed dependency environments. Dependency environments and build artifacts are ignored and are not part of the source repository. The remote had only `main` before delivery. GitHub Actions results are available on the repository's Actions page after pushing; no unobserved CI result is claimed here. Later documentation commits may slightly increase the measured repository size.
