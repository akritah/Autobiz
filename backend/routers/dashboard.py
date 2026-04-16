from fastapi import APIRouter
from services.crew import get_all_agents, agent_logs

router = APIRouter()


def _metrics_payload():
    agents = get_all_agents()
    active_count = sum(1 for a in agents if a.get("status") == "active")

    all_last_runs = [a.get("last_run") for a in agents if a.get("last_run")]
    last_agent_run = max(all_last_runs) if all_last_runs else None

    total_executions = sum(len(agent_logs.get(a.get("id"), [])) for a in agents)

    return {
        "total_revenue": 284750,
        "revenue_change_pct": 12.4,
        "inventory_health_score": 87,
        "pricing_accuracy": 94.2,
        "active_alerts": 3,
        "agents_active": active_count,
        "agents_total": 5,
        "total_agent_executions": total_executions,
        "last_agent_run": last_agent_run,
        "groq_provider": True,
        "model": "groq/llama-3.3-70b-versatile",
        "revenue_trend": [
            {"month": "Oct", "value": 198000},
            {"month": "Nov", "value": 221000},
            {"month": "Dec", "value": 247000},
            {"month": "Jan", "value": 261000},
            {"month": "Feb", "value": 271000},
            {"month": "Mar", "value": 284750},
        ],
        "top_products": [
            {"name": "Enterprise Plan", "revenue": 142000, "growth": 18.2},
            {"name": "Pro Plan", "revenue": 89000, "growth": 9.1},
            {"name": "Starter Plan", "revenue": 53750, "growth": 4.3},
        ],
    }


@router.get("/metrics")
async def get_metrics():
    return _metrics_payload()


@router.get("/summary")
async def get_summary():
    return _metrics_payload()
