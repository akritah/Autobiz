# Render deployment

The application is deployed as two Render web services backed by a Render
PostgreSQL database:

- `autobiz-backend`: FastAPI and the API documentation.
- `autobiz-frontend`: Next.js dashboard.
- `autobiz-db`: PostgreSQL for users and relational application data.

## Blueprint deployment

1. Push the repository to GitHub without committing `.env` files or secrets.
2. In Render, choose **New > Blueprint** and select the repository.
3. Render reads [render.yaml](./render.yaml) and creates the three resources.
4. Set the manual environment variables when prompted:
   - Backend `SECRET_KEY`: a long random value.
   - Backend `CORS_ORIGINS`: the exact HTTPS URL of the frontend service.
   - Backend `GROQ_API_KEY` and/or `GEMINI_API_KEY` if hosted agents are required.
   - Frontend `NEXT_PUBLIC_API_URL`: the exact HTTPS URL of the backend service.
5. Redeploy the frontend after setting `NEXT_PUBLIC_API_URL`, because it is a
   Next.js browser build-time variable.

## Commands

Backend:

```text
Build: pip install -r requirements.txt
Start: uvicorn main:app --host 0.0.0.0 --port $PORT
Health: /health
```

Frontend:

```text
Build: npm ci && npm run build
Start: npm run start -- --hostname 0.0.0.0 --port $PORT
```

## Environment and persistence

Copy [.env.example](./.env.example) for local setup. Never copy secrets into
the repository. Render's PostgreSQL connection string is injected into
`DATABASE_URL`, and the backend creates the current SQLAlchemy tables at
startup. This is safe for the current schema but is not a replacement for a
versioned migration system.

The bundled CSV and generated ML result JSON/CSV files are part of the current
repository workflow. The FAISS memory store and dataset-management metadata are
currently process-local and are rebuilt from the curated corpus on restart;
user-created datasets are not durable across service restarts. Use object
storage or a database-backed vector store before promising durable production
RAG uploads.

## Readiness limitations

- The retail submission pipeline is CPU- and memory-intensive and executes
  during the first analytics/report request unless cached artifacts exist.
- The general forecasting/pricing endpoint currently evaluates a deterministic
  simulated dataset, not uploaded business data.
- The RAG implementation currently uses deterministic hashed token vectors, not
  Sentence Transformers, and does not persist a FAISS index.
- CrewAI hosted-provider execution requires valid provider credentials; local
  mode is enabled by default in the Blueprint.
- Integration endpoints expose configuration status only; live Shopify, Stripe,
  and Google Analytics synchronization is not implemented.
