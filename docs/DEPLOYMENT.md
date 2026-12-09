# Deployment and recovery

No public deployment or hackathon submission is performed by the repository scripts. Deployment needs an explicitly selected account/project, allowed data usage, hosting configuration and any required billing approval.

## Local Docker

```sh
docker compose up --build
```

UI: http://localhost:3000. API health: http://localhost:8000/api/health. Both host port mappings bind only to loopback. The backend runs as a non-root user with a named volume for the ledger. `docker compose down` stops the services; omit `-v` to retain data. Docker must be installed and running.

## Render backend

`render.yaml` describes the API from `main`, with automatic deploys off. Review the current plan and cost in Render before creating the service; no plan is silently chosen by code. The Docker image serves port 8000 and `/api/health`. Start in offline mode with synthetic data. Free/ephemeral storage does not retain the ledger; a persistent disk is optional and not provisioned by this configuration.

For private/live research, configure `SIGNALFORGE_MODE=live`, a strong `SIGNALFORGE_API_TOKEN`, the Gemini key/model, exact allowed frontend origin and permitted dataset. Do not expose licensed raw data in a public demo. The API token and Gemini key must be secret variables, never `NEXT_PUBLIC_*`.

## Vercel frontend

Import this repository with root directory `frontend`, framework Next.js, Node 24, install `npm ci`, build `npm run build`. Set server-only `API_BASE_URL` to the selected backend HTTPS origin. If the backend requires a token, configure the same `SIGNALFORGE_API_TOKEN` server-side. The public proxy blocks live AI spending and exposes only shared non-sensitive demo research; keep private datasets behind additional application authentication.

The local standalone image copies `.next/standalone` and `.next/static`. `npm start` also supports local build smoke testing, though Next.js warns that the standalone server is preferred for deployment.

## Release and rollback

1. Run backend/frontend checks, browser tests and repository audit.
2. Record the tested commit on `main` and the previous known-good commit.
3. Deploy the backend, verify health and research, then deploy the frontend with its correct API origin.
4. Smoke-test citation inspection, profile changes, exports and all shock scenarios over HTTPS.
5. If verification fails, redeploy the previous known-good commit using the hosting platform. Keep the single public `main` branch; do not rewrite history or delete data to roll back.

No deployment is claimed verified until these external checks actually run. Live Gemini inference requires a configured key and model access. Data-provider access and rights are separate from a successful installation.
