from fastapi import APIRouter, HTTPException, Query
import os

from services.analytics_snapshot import get_analytics_snapshot
from services.crew import get_all_agents, agent_logs, _refresh_logs_from_disk
from services.log_formatter import LogFormatter

router = APIRouter()


def _metrics_payload(force_refresh: bool = False):
    """Generate dashboard metrics using real dataset + ML artifacts + agent logs."""
    agents = get_all_agents()
    active_count = sum(1 for a in agents if a.get("status") == "active")

    all_last_runs = [a.get("last_run") for a in agents if a.get("last_run")]
    last_agent_run = max(all_last_runs) if all_last_runs else None

    total_executions = sum(len(agent_logs.get(a.get("id"), [])) for a in agents)

    try:
        snapshot = get_analytics_snapshot(force_refresh=force_refresh)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to build analytics snapshot: {exc}")

    dashboard = snapshot.get("dashboard", {})
    highlights = snapshot.get("highlights", {})

    return {
        "generated_at": snapshot.get("generated_at"),
        "dataset": snapshot.get("dataset", {}),

        # Real runtime/agent data
        "agents_active": active_count,
        "agents_total": len(agents),
        "total_agent_executions": total_executions,
        "last_agent_run": last_agent_run,

        # Real business analytics from dataset + forecasting output
        "total_revenue": dashboard.get("total_revenue", 0.0),
        "revenue_change_pct": dashboard.get("revenue_change_pct", 0.0),
        "inventory_health_score": dashboard.get("inventory_health_score", 0),
        "pricing_accuracy": dashboard.get("pricing_accuracy", 0.0),
        "active_alerts": dashboard.get("active_alerts", 0),
        "active_users": dashboard.get("active_users", 0),
        "conversion_rate": dashboard.get("conversion_rate", 0.0),
        "growth": dashboard.get("growth", 0.0),
        "average_order_value": dashboard.get("average_order_value", 0.0),
        "total_orders": dashboard.get("total_orders", 0),
        "revenue_trend": dashboard.get("revenue_trend", []),
        "top_products": dashboard.get("top_products", []),

        "groq_provider": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "model": "groq/llama-3.3-70b-versatile",

        "forecast_highlights": {
            "best_model": highlights.get("best_model"),
            "best_accuracy": highlights.get("best_accuracy"),
            "mape": highlights.get("mape"),
            "roi_uplift_pct": highlights.get("roi_uplift_pct"),
            "stockout_reduction_pct": highlights.get("stockout_reduction_pct"),
            "top_feature": highlights.get("top_feature"),
        },

        "_data_sources": {
            "real": [
                "total_revenue",
                "revenue_change_pct",
                "inventory_health_score",
                "pricing_accuracy",
                "active_alerts",
                "active_users",
                "conversion_rate",
                "growth",
                "average_order_value",
                "total_orders",
                "revenue_trend",
                "top_products",
                "agents_active",
                "agents_total",
                "total_agent_executions",
                "last_agent_run",
                "forecast_highlights",
            ],
            "mock": [],
            "note": "All analytics are computed from Online Retail dataset, ML artifacts, and runtime agent logs.",
        },
    }


@router.get("/metrics")
async def get_metrics(force_refresh: bool = False):
    """Get dashboard metrics with optional refresh of analytics snapshot."""
    return _metrics_payload(force_refresh=force_refresh)


@router.get("/summary")
async def get_summary(force_refresh: bool = False):
    """Get dashboard summary (same as metrics)."""
    return _metrics_payload(force_refresh=force_refresh)


@router.get("/agent-logs/formatted")
async def get_formatted_agent_logs(
    agent_id: str = Query(None, description="Optional specific agent ID to retrieve logs for"),
    limit: int = Query(10, ge=1, le=100, description="Maximum logs per agent (1-100)"),
    full_detail: bool = Query(False, description="Include full result text instead of preview")
):
    """Get formatted agent execution logs in readable format.
    
    Returns logs formatted with timestamps, status, and truncated/full results.
    Useful for monitoring agent activity and debugging.
    
    Query Parameters:
    - agent_id: Optional. If provided, returns logs only for that agent.
    - limit: Number of recent logs to include per agent (default: 10)
    - full_detail: If true, includes complete result text; false shows preview only.
    """
    current_logs = _refresh_logs_from_disk()
    formatted = LogFormatter.format_agent_logs(
        current_logs,
        agent_id=agent_id,
        limit=limit,
        full_detail=full_detail
    )
    return formatted


@router.get("/agent-logs/summary")
async def get_agent_logs_summary():
    """Get summary statistics about agent execution logs.
    
    Returns:
    - Total executions across all agents
    - Breakdown by agent (execution count, status distribution)
    - Status summary (completed, failed, etc.)
    - Latest execution timestamp
    """
    stats = LogFormatter.format_summary_stats(_refresh_logs_from_disk())
    return stats


@router.get("/agent-logs/table")
async def get_agent_logs_table(
    agent_id: str = Query(None, description="Optional specific agent ID")
):
    """Get agent logs formatted as ASCII table (for CLI/debug display).
    
    Returns logs in plain text ASCII table format suitable for terminal output.
    """
    logs_data = LogFormatter.format_agent_logs(
        _refresh_logs_from_disk(),
        agent_id=agent_id,
        limit=20,
        full_detail=False
    )
    
    all_logs = []
    for agent_logs_list in logs_data["formatted_logs"].values():
        all_logs.extend(agent_logs_list)
    
    table = LogFormatter.format_as_table(sorted(all_logs, key=lambda x: x["timestamp"], reverse=True))
    
    return {
        "format": "ascii_table",
        "table": table,
        "total_logs": len(all_logs)
    }
