from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = (
    os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    or os.getenv("SUPABASE_ANON_KEY", "").strip()
)


def supabase_enabled() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY)


def supabase_headers(prefer: str = "return=representation") -> dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": prefer,
    }


def supabase_rest(path: str, **kwargs: Any) -> requests.Response:
    if not supabase_enabled():
        raise RuntimeError("Supabase is not configured")
    return requests.request(
        kwargs.pop("method", "GET"),
        f"{SUPABASE_URL}{path}",
        headers={**supabase_headers(kwargs.pop("prefer", "return=representation")), **kwargs.pop("headers", {})},
        timeout=kwargs.pop("timeout", 20),
        **kwargs,
    )


def check_supabase() -> dict[str, Any]:
    if not supabase_enabled():
        return {
            "configured": False,
            "connected": False,
            "status": "not_configured",
            "message": "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in backend/.env",
            "tables": {},
        }

    tables: dict[str, str] = {}
    errors: list[str] = []
    connected = False

    try:
        auth_health = requests.get(
            f"{SUPABASE_URL}/auth/v1/health",
            headers={"apikey": SUPABASE_KEY},
            timeout=12,
        )
        connected = auth_health.status_code < 500
    except Exception as exc:
        errors.append(f"auth health: {exc}")

    for table in ("customers", "business_reports"):
        try:
            response = requests.get(
                f"{SUPABASE_URL}/rest/v1/{table}",
                headers=supabase_headers(),
                params={"select": "id", "limit": "1"},
                timeout=12,
            )
            if response.status_code == 200:
                tables[table] = "ok"
                connected = True
            elif response.status_code == 404 or "does not exist" in response.text.lower() or "schema cache" in response.text.lower():
                tables[table] = "missing"
                connected = True
                errors.append(f"{table} table is missing. Run supabase/{table}.sql in the SQL editor.")
            elif response.status_code in (401, 403):
                tables[table] = "unauthorized"
                errors.append(f"{table}: invalid API key")
            else:
                tables[table] = f"error_{response.status_code}"
                errors.append(f"{table}: {response.text[:180]}")
        except Exception as exc:
            tables[table] = "unreachable"
            errors.append(f"{table}: {exc}")

    if not connected:
        status = "unreachable"
        message = errors[0] if errors else "Could not reach Supabase"
    elif tables.get("customers") == "ok":
        status = "ok"
        message = "Supabase is connected and the customers table is ready"
    elif tables.get("customers") == "missing":
        status = "needs_schema"
        message = "Supabase is reachable, but the customers table has not been created yet"
    elif any(value == "unauthorized" for value in tables.values()):
        status = "unauthorized"
        message = "Supabase rejected the API key"
    else:
        status = "degraded"
        message = errors[0] if errors else "Supabase responded with a partial error"

    return {
        "configured": True,
        "connected": connected and status != "unauthorized",
        "status": status,
        "message": message,
        "tables": tables,
        "errors": errors,
        "url": SUPABASE_URL,
    }
