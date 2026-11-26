import sys
import io
import traceback
from uuid import uuid4

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
# Optional Redis import – gracefully handle missing package
try:
    import redis
except ImportError:
    redis = None  # type: ignore
import os
from sqlalchemy import text

# Add backend directory to path for proper imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from routers import auth, agents, chat, dashboard, reports, integrations
from app.core.config import settings
from app.core.database import engine
from app.models.models import Base
from services.auto_reports import initialize_auto_reports_scheduler, shutdown_auto_reports_scheduler
from services.supabase_client import check_supabase

app = FastAPI(title="AI Business Manager API", version="1.0.0")
SHOW_ERROR_DETAILS = os.getenv("AUTOBIZ_DEBUG_ERRORS", "0").strip().lower() in {"1", "true", "yes", "on"}
CORS_ORIGINS = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]

# Global health status
health_status = {
    "database": "unavailable",
    "redis": "unavailable",
    "supabase": "unavailable",
}

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        *CORS_ORIGINS,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Check database and Redis connections on startup."""
    # Test database connection
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        Base.metadata.create_all(bind=engine)
        health_status["database"] = "ok"
        print("Database connection: OK")
    except Exception as e:
        health_status["database"] = "unavailable"
        print(f"Database connection: FAILED - {str(e)}")

    # Test Redis connection
    if settings.REDIS_URL:
        try:
            redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            redis_client.ping()
            health_status["redis"] = "ok"
            print("Redis connection: OK")
        except Exception as e:
            health_status["redis"] = "unavailable"
            print(f"⚠ Redis connection: FAILED - {str(e)}")

    supabase_status = check_supabase()
    health_status["supabase"] = supabase_status.get("status", "unavailable")
    print(f"Supabase connection: {health_status['supabase']} - {supabase_status.get('message')}")

    auto_reports_status = initialize_auto_reports_scheduler()
    if auto_reports_status.get("scheduler_ready"):
        print("✓ Auto-reports scheduler: OK")
    else:
        print(
            "Auto-reports scheduler: DISABLED"
            f" ({auto_reports_status.get('scheduler_error') or 'unknown reason'})"
        )


@app.on_event("shutdown")
async def shutdown_event():
    shutdown_auto_reports_scheduler()


@app.get("/")
async def root():
    return {"message": "AI Business Manager API is running"}


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and Docker health checks."""
    return {
        "status": "ok",
        "version": "1.0.0",
        "database": health_status.get("database", "unavailable"),
        "redis": health_status.get("redis", "unavailable"),
        "supabase": health_status.get("supabase", "unavailable"),
        "supabase_details": check_supabase(),
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Return structured 500 errors with trace IDs for faster debugging."""
    trace_id = str(uuid4())
    error_message = str(exc)
    stack = traceback.format_exc()

    print(f"[ERROR][{trace_id}] {request.method} {request.url.path}: {error_message}")
    if SHOW_ERROR_DETAILS:
        print(stack)

    payload = {
        "detail": "Internal Server Error",
        "trace_id": trace_id,
        "path": request.url.path,
        "method": request.method,
    }
    if SHOW_ERROR_DETAILS:
        payload["error"] = error_message

    return JSONResponse(status_code=500, content=payload)


# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"])
app.include_router(integrations.router, prefix="/api/integrations", tags=["integrations"])

from routers import datasets
app.include_router(datasets.router, prefix="/api/datasets", tags=["datasets"])
