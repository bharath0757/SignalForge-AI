# Deployment and recovery

The research app is deployed at **https://signalforge-ai-pink.vercel.app**, project `signalforge-ai` in `bharath0757s-projects`. The user authorized Vercel deployment; no hackathon submission was made. Git integration deploys `main`.

## Local Docker

```sh
docker compose up --build
```

UI: http://localhost:3000. API health: http://localhost:8000/api/health. Both host port mappings bind only to loopback. The backend runs as a non-root user with a named volume for the ledger. `docker compose down` stops the services; omit `-v` to retain data. Docker must be installed and running.

## Render backend

`render.yaml` describes the API from `main`, with automatic deploys off. Review the current plan and cost in Render before creating the service; no plan is silently chosen by code. The Docker image serves port 8000 and `/api/health`. Start in offline mode with synthetic data. Free/ephemeral storage does not retain the ledger; a persistent disk is optional and not provisioned by this configuration.

For private/live research, configure `SIGNALFORGE_MODE=live`, a strong `SIGNALFORGE_API_TOKEN`, the Gemini key/model, exact allowed frontend origin and permitted dataset. Do not expose licensed raw data in a public demo. The API token and Gemini key must be secret variables, never `NEXT_PUBLIC_*`.

## Vercel full application

The root `vercel.json` uses Vercel Services (beta) to deploy Next.js and FastAPI together. Import the repository at its root, not `frontend`, for this configuration. Only the frontend has public ingress. Its server-only `API_BASE_URL` binding reaches the private Python service, keeping the public proxy's validation and live-spending block in place. No external backend URL or API key is needed for the synthetic demo.

`vercel_entry.py` preserves the existing application and places the demo ledger under the function's temporary directory. This storage, caches and limits are instance-local and reset across cold starts/redeployments; the hosted ledger is not durable or shared between instances. No private records or licensed datasets should be uploaded to this public demo. Python is pinned to 3.12. Deployment remains offline unless explicitly configured otherwise.

The Vercel project uses Node 24 and `VERCEL_SUPPORT_LARGE_FUNCTIONS=1` for production/preview. The scientific Python dependencies produced a 619.87 MB bundle after excluding frontend/test assets, exceeding the standard 500 MB Python limit. Large Functions (beta) allowed the build; no plan upgrade or paid integration was added. The source repository including Git history remains under 10 MB; installed dependencies are a separate deployment bundle.

To repeat the hosted browser checks from `frontend`, set `PLAYWRIGHT_BASE_URL=https://signalforge-ai-pink.vercel.app` and run `npm run test:e2e`. Windows can also set `PLAYWRIGHT_CHANNEL=msedge`; CI uses Chromium. Do not point the suite at a private live-data deployment: tests create synthetic research runs and deliberately exercise error paths.

## Alternative: Vercel frontend with external API

Import this repository with root directory `frontend`, framework Next.js, Node 24, install `npm ci`, build `npm run build`. Set server-only `API_BASE_URL` to the selected backend HTTPS origin. If the backend requires a token, configure the same `SIGNALFORGE_API_TOKEN` server-side. The public proxy blocks live AI spending and exposes only shared non-sensitive demo research; keep private datasets behind additional application authentication.

The local standalone image copies `.next/standalone` and `.next/static`. `npm start` also supports local build smoke testing, though Next.js warns that the standalone server is preferred for deployment.

## Release and rollback

1. Run backend/frontend checks, browser tests and repository audit.
2. Record the tested commit on `main` and the previous known-good commit.
3. Deploy the backend, verify health and research, then deploy the frontend with its correct API origin.
4. Smoke-test citation inspection, profile changes, exports and all shock scenarios over HTTPS.
5. If verification fails, redeploy the previous known-good commit using the hosting platform. Keep the single public `main` branch; do not rewrite history or delete data to roll back.

No deployment is claimed verified until these external checks actually run. Live Gemini inference requires a configured key and model access. Data-provider access and rights are separate from a successful installation.

## Enable on-demand market research

Set server-only `SIGNALFORGE_MARKET_ENABLED=true` in the Vercel project's Production environment and redeploy `main`. Keep `SIGNALFORGE_MODE=offline` for the public deterministic debate; market retrieval does not require a Gemini key. Health reports `market_enabled`. The normal landing page requests real market data; `/?demo=1` explicitly chooses deterministic synthetic data. No source failure silently changes the selected mode.

Verify source statuses, last price date, citation inspection, custom judge inputs and drawdown checks. NSE/RBI/Yahoo availability can vary by hosting region. Revert the environment opt-in and redeploy if market access is unsuitable; the reproducible synthetic path remains available. Rollback target for this revision is the previously verified `a8b7b1e` deployment.
