from __future__ import annotations

from typing import Any

import requests

from services.supabase_client import SUPABASE_URL, supabase_enabled, supabase_headers

TABLE = "business_reports"


def supabase_reports_enabled() -> bool:
    return supabase_enabled()


def _headers() -> dict[str, str]:
    return supabase_headers()


def _compact_report(report: dict[str, Any], include_full_tables: bool) -> dict[str, Any]:
    compact = {
        "id": report.get("id"),
        "title": report.get("title"),
        "type": report.get("type"),
        "generated_at": report.get("generated_at"),
        "executive_summary": report.get("executive_summary", ""),
        "sections": report.get("sections", []),
        "recommendations": report.get("recommendations", []),
    }
    tables = report.get("tables") or {}
    if include_full_tables:
        compact["tables"] = {
            name: rows[:12] if isinstance(rows, list) else rows
            for name, rows in tables.items()
        }
    else:
        compact["tables"] = {}
    return compact


def save_report(report_id: str, report: dict[str, Any], include_full_tables: bool = True) -> dict[str, Any] | None:
    if not supabase_reports_enabled():
        return None
    payload = _compact_report(report, include_full_tables)
    body = {
        "id": report_id,
        "title": report.get("title") or "Business report",
        "type": report.get("type") or "performance",
        "status": "ready",
        "summary": str(report.get("executive_summary") or "")[:400],
        "payload": payload,
        "created_at": report.get("generated_at"),
    }
    try:
        response = requests.post(
            f"{SUPABASE_URL}/rest/v1/{TABLE}",
            headers={**_headers(), "Prefer": "resolution=merge-duplicates,return=representation"},
            json=body,
            timeout=20,
        )
        if response.status_code >= 400:
            print(f"[supabase_reports] save failed: {response.status_code} {response.text[:240]}")
            return None
        rows = response.json()
        return rows[0] if isinstance(rows, list) and rows else body
    except Exception as exc:
        print(f"[supabase_reports] save error: {exc}")
        return None


def list_saved_reports(limit: int = 40) -> list[dict[str, Any]]:
    if not supabase_reports_enabled():
        return []
    try:
        response = requests.get(
            f"{SUPABASE_URL}/rest/v1/{TABLE}",
            headers=_headers(),
            params={
                "select": "id,title,type,status,summary,created_at",
                "order": "created_at.desc",
                "limit": str(limit),
            },
            timeout=20,
        )
        if response.status_code >= 400:
            print(f"[supabase_reports] list failed: {response.status_code} {response.text[:240]}")
            return []
        rows = response.json()
        if not isinstance(rows, list):
            return []
        return [
            {
                "id": row.get("id"),
                "title": row.get("title"),
                "type": row.get("type"),
                "created_at": row.get("created_at"),
                "status": row.get("status") or "ready",
                "summary": row.get("summary") or "",
                "storage": "supabase",
            }
            for row in rows
        ]
    except Exception as exc:
        print(f"[supabase_reports] list error: {exc}")
        return []


def get_saved_report(report_id: str) -> dict[str, Any] | None:
    if not supabase_reports_enabled():
        return None
    try:
        response = requests.get(
            f"{SUPABASE_URL}/rest/v1/{TABLE}",
            headers=_headers(),
            params={"id": f"eq.{report_id}", "select": "payload,id,title,type,created_at,summary", "limit": "1"},
            timeout=20,
        )
        if response.status_code >= 400:
            return None
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[0]
        payload = row.get("payload") or {}
        if isinstance(payload, dict) and payload:
            payload.setdefault("id", row.get("id"))
            payload.setdefault("title", row.get("title"))
            payload.setdefault("type", row.get("type"))
            payload.setdefault("generated_at", row.get("created_at"))
            payload.setdefault("executive_summary", row.get("summary") or "")
            return payload
        return None
    except Exception as exc:
        print(f"[supabase_reports] get error: {exc}")
        return None
