# Integration test report

Date: 2026-11-03

## Checks executed

| Workflow/check | Result | Evidence |
|---|---|---|
| Backend Python compilation | Passed | `py_compile` completed for backend modules after the startup/database changes |
| Frontend TypeScript | Passed | `cd frontend && npx tsc --noEmit` |
| Frontend production build | Passed | `cd frontend && npm run build` passed after releasing an existing process holding `frontend/.next/trace` |
| `GET /health` | Passed | HTTP 200 from the running backend; database reported `ok`, Redis `unavailable` |
| `GET /api/dashboard/summary` | Passed | HTTP 200; response was generated from the retail CSV and ML artifacts |
| `GET /api/agents` | Passed | HTTP 200; registered agents were returned |
| `POST /api/chat` | Passed locally | HTTP 200; response included reply, conversation ID, status, and structured response |
| `GET /api/reports` | Passed | HTTP 200 with report list |
| `POST /api/reports/generate` | Passed | HTTP 200 with a ready report artifact |
| Integration status routes | Passed | HTTP 200 with environment-backed `not_configured` status; hardcoded live-connection claims were removed |
| Full backend smoke suite | Passed | Corrected `backend/smoke_test.py` registered a test user, used current agent IDs, and passed all 14 checks |

## Workflow trace

1. Frontend bootstrapping and TypeScript compilation work.
2. Frontend API base URL is environment-driven; the dataset page no longer
   falls back to localhost in production.
3. FastAPI routes receive requests and dashboard/report code loads the bundled
   retail CSV.
4. Retail preprocessing removes cancellations and non-positive transactions,
   aggregates weekly demand, and runs cached or fresh ML analysis.
5. Forecast metrics and permutation importance are included in dashboard/report
   responses.
6. Curated RAG retrieval is available through the memory system, but uploaded
   datasets are process-local and no document extraction pipeline was found.
7. Agent routes support local CrewAI fallback and provider-backed execution
   when credentials are configured.
8. The dashboard renders the returned metrics and agent summaries; the strategy
   queue no longer presents invented recommendations as backend output.

## Earlier failures fixed during this audit

- The smoke harness assumed a pre-seeded demo account; it now registers a
  controlled test account before login.
- The smoke harness assumed dictionary wrappers for agent and conversation
  lists; it now validates the actual list response shape.
- The smoke harness used the removed `inventory_optimizer` ID; it now exercises
  the registered `ceo_agent`.

## Remaining integration gaps

- Use valid seeded credentials or add a controlled test fixture for authenticated
  end-to-end tests.
- Update stale smoke-test agent IDs to the registered agent IDs.
- Release the process holding `frontend/.next` and rerun `npm run build`.
- Add durable dataset/vector storage and document ingestion before production
  RAG uploads.
- Apply auth dependencies consistently to business-sensitive API routes.
- Replace simulated forecasting and status-only integrations with real
  business-data/provider workflows if those features are required.
