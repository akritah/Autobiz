from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from services.supabase_client import check_supabase, supabase_enabled, supabase_rest

TABLE = "customers"


def supabase_customers_enabled() -> bool:
    return supabase_enabled()


def get_customer_by_email(email: str) -> dict[str, Any] | None:
    if not supabase_enabled():
        return None
    try:
        response = supabase_rest(
            f"/rest/v1/{TABLE}",
            method="GET",
            params={
                "email": f"eq.{email.strip().lower()}",
                "select": "id,email,hashed_password,full_name,is_active,last_login_at,created_at",
                "limit": "1",
            },
        )
        if response.status_code >= 400:
            print(f"[supabase_customers] get failed: {response.status_code} {response.text[:240]}")
            return None
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
    except Exception as exc:
        print(f"[supabase_customers] get error: {exc}")
    return None


def upsert_customer(
    email: str,
    hashed_password: str,
    full_name: str,
    is_active: bool = True,
    update_last_login: bool = False,
) -> dict[str, Any] | None:
    if not supabase_enabled():
        return None

    now = datetime.now(timezone.utc).isoformat()
    body: dict[str, Any] = {
        "email": email.strip().lower(),
        "hashed_password": hashed_password,
        "full_name": full_name or email.split("@")[0],
        "is_active": is_active,
        "updated_at": now,
    }
    if update_last_login:
        body["last_login_at"] = now

    try:
        response = supabase_rest(
            f"/rest/v1/{TABLE}",
            method="POST",
            prefer="resolution=merge-duplicates,return=representation",
            params={"on_conflict": "email"},
            json=body,
        )
        if response.status_code >= 400:
            print(f"[supabase_customers] upsert failed: {response.status_code} {response.text[:240]}")
            return None
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
        return body
    except Exception as exc:
        print(f"[supabase_customers] upsert error: {exc}")
        return None


def customer_storage_status() -> dict[str, Any]:
    return check_supabase()
