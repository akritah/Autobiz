# Project audit

Audit date: 2026-11-03

Status meanings: **Implemented and verified** means exercised or directly
validated in this worktree. **[!] Partially implemented or requires
verification** means code exists but behavior is incomplete, simulated,
process-local, provider-dependent, or could not be verified. **Missing or not
implemented** means no working implementation was found.

## Frontend

- **Implemented and verified** — Next.js 14 application structure, React pages,
  Tailwind/PostCSS configuration, navigation, auth context, loading/error
  handling, and TypeScript compilation (`npx tsc --noEmit` passed).
- **Implemented and verified** — Dashboard requests backend analytics and
  renders dataset metrics, trends, products, and forecast highlights.
- **Implemented and verified** — Login page calls the FastAPI login endpoint and
  stores the returned bearer token.
- **Implemented and verified** — Chat, agents, reports, logs, settings, and
  dataset pages are present and wired to API calls.
- **[!] Partially implemented or requires verification** — Dataset page uses a
  fixed `businessId = 1`, and the backend dataset registry is in memory.
- **[!] Partially implemented or requires verification** — PDF export exists in
  the frontend but was not browser-tested in this environment.
- **[!] Partially implemented or requires verification** — Responsive classes
  exist, but mobile layout was not browser-tested.
- **Implemented and verified** — No frontend production API call retains the
  dataset page's previous hardcoded localhost fallback; the base URL is
  environment-driven.
- **[!] Partially implemented or requires verification** — `npm run build` was
  attempted but Next.js could not open `frontend/.next/trace` because an
  existing process held the generated directory (`EPERM`).

## Backend/API

- **Implemented and verified** — FastAPI imports, route registration, OpenAPI
  surface, `/health`, auth, agents, chat, dashboard, reports, integrations,
  and dataset routers are present.
- **Implemented and verified** — Pydantic request validation is used on auth,
  chat, agents, reports, and dataset endpoints.
- **Implemented and verified** — CORS and database URLs are environment-driven.
- **Implemented and verified** — Startup now probes the configured SQLAlchemy
  database and creates the current SQLAlchemy tables when reachable.
- **[!] Partially implemented or requires verification** — Dashboard, reports,
  chat, and most agent endpoints do not consistently require bearer auth;
  dataset endpoints do. This is not suitable for multi-tenant production.
- **[!] Partially implemented or requires verification** — SQLite fallback is
  useful locally but normal Render filesystem storage is ephemeral.
- **Implemented and verified** — Global errors return a trace ID; production
  error detail defaults to disabled.
- **[!] Partially implemented or requires verification** — Background work and
  report/ML execution still run from request handlers and can consume API
  workers.

## Machine learning and forecasting

- **Implemented and verified** — Online Retail CSV loading, invalid-date
  removal, cancellation/return filtering, positive quantity/price filtering,
  revenue calculation, and weekly aggregation.
- **Implemented and verified** — Retail pipeline includes lag/rolling/calendar
  features, ARIMA, regression, ensemble output, chronological
  `TimeSeriesSplit`, MAE, RMSE, MAPE, and permutation importance.
- **Implemented and verified** — Retail report artifacts are written under
  `backend/data/ml_results` and loaded from cache when requested.
- **Implemented and verified** — MAPE now excludes zero actual values and
  returns zero when no non-zero observations exist.
- **[!] Partially implemented or requires verification** — The separate
  forecasting/pricing endpoint uses a generated simulated dataset and should
  not be represented as uploaded-business forecasting.
- **[!] Partially implemented or requires verification** — Models are fit on
  demand at weekly granularity although one report label still says “daily”.
- **[!] Partially implemented or requires verification** — No long-lived
  serialized model/preprocessing artifact is loaded at process startup.

## RAG and vector memory

- **Implemented and verified** — Curated corpus loading, tokenization,
  similarity retrieval, tag filtering, context formatting, and dataset item
  indexing are wired to the backend.
- **[!] Partially implemented or requires verification** — The store uses
  deterministic hashed token vectors with dimension 1536, not Sentence
  Transformers embeddings.
- **[!] Partially implemented or requires verification** — FAISS is in-memory;
  it is rebuilt from the curated corpus on restart and user datasets are not
  durable.
- **Implemented and verified** — Dataset deletion now rebuilds the FAISS index
  so vector positions cannot become misaligned with metadata.
- **Missing or not implemented** — General document upload/text extraction for
  PDF, DOCX, and other file formats was not found.

## AI agents

- **Implemented and verified** — CrewAI agent definitions, roles, goals, tasks,
  local fallback mode, agent status/configuration routes, structured response
  helpers, and log files are present.
- **[!] Partially implemented or requires verification** — Hosted Gemini/Groq
  execution depends on provider keys and was not verified against a live
  provider. Local mode is enabled by default.
- **[!] Partially implemented or requires verification** — Rate-limit and
  provider errors are converted to user-facing text, but durable task
  execution and queueing are not present.
- **Implemented and verified** — No provider keys were found in tracked source;
  environment examples contain placeholders only.

## Additional modules

- **Implemented and verified** — Dataset-derived dashboard analytics, revenue
  trends, product concentration, forecasting reports, auto-report config/run
  storage, structured logging, and report JSON responses.
- **[!] Partially implemented or requires verification** — PDF export is a
  frontend capability and was not end-to-end browser-tested.
- **[!] Partially implemented or requires verification** — Integration routes
  now report environment-backed configuration status, but do not synchronize
  live third-party data.
- **[!] Partially implemented or requires verification** — Scheduled report
  files and logs are local filesystem state.
- **Missing or not implemented** — Versioned database migrations.

## Deployment and security

- **Implemented and verified** — `render.yaml`, environment example,
  production host/port commands, `/health`, CORS configuration, and Render
  deployment instructions were added.
- **Implemented and verified** — `.gitignore` excludes environment files,
  generated ML/log data, local caches, and frontend build output.
- **[!] Partially implemented or requires verification** — Render deployment
  requires manual HTTPS frontend/backend URLs and secret values.
- **[!] Partially implemented or requires verification** — Authentication is
  JWT-based but authorization is not consistently applied to all business
  routes.

## Overall conclusion

The application is **not fully production-ready**. It is structurally
deployable as separate Render services after setting environment variables, but
durable user datasets/vector memory, live integrations, consistent API
authorization, migration management, and a clean frontend production build
still require work.
