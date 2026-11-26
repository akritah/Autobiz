from datetime import datetime, timezone
from importlib import metadata
import asyncio
import json
import os
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from app.core.config import settings

router = APIRouter()

FALLBACK_MODEL = "local-dataset"
FALLBACK_TEMPERATURE = 0.7
FALLBACK_PROVIDER = "local"
VALID_MODELS = {
    "local-dataset",
    "gemini/gemini-2.0-flash",
    "gemini/gemini-3.8-flash",
    "groq/llama-3.3-70b-versatile",
}
SUPPORTED_MODELS = VALID_MODELS


def _to_renderable_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("overall_summary", "executive_summary", "result", "response"):
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate
        return json.dumps(value, indent=2, ensure_ascii=True)
    if isinstance(value, tuple):
        return str(value[0]) if value else ""
    if value is None:
        return ""
    return str(value)

FALLBACK_AGENTS = {
    "ceo_agent": {
        "id": "ceo_agent",
        "name": "CEO Agent",
        "role": "Strategic Overseer",
        "status": "active",
        "description": "Coordinates strategy across all departments and issues executive decisions.",
        "last_run": None,
    },
    "marketing_agent": {
        "id": "marketing_agent",
        "name": "Marketing Agent",
        "role": "Campaign Manager",
        "status": "idle",
        "description": "Designs channel strategy and improves campaign ROI using segment analysis.",
        "last_run": None,
    },
    "sales_agent": {
        "id": "sales_agent",
        "name": "Sales Agent",
        "role": "Revenue Optimizer",
        "status": "idle",
        "description": "Optimizes pipeline conversion, pricing decisions, and upsell opportunities.",
        "last_run": None,
    },
    "finance_agent": {
        "id": "finance_agent",
        "name": "Finance Agent",
        "role": "Financial Health Manager",
        "status": "idle",
        "description": "Tracks cash flow, burn, and unit economics to keep finances healthy.",
        "last_run": None,
    },
    "operations_agent": {
        "id": "operations_agent",
        "name": "Operations Agent",
        "role": "Efficiency Specialist",
        "status": "active",
        "description": "Improves workflow efficiency, inventory flow, and SLA compliance.",
        "last_run": None,
    },
    "forecasting_agent": {
        "id": "forecasting_agent",
        "name": "Forecasting Agent",
        "role": "Demand Forecasting Scientist",
        "status": "active",
        "description": "Runs ARIMA + regression forecasting and pricing/ROI analytics.",
        "last_run": None,
    },
}

try:
    from services.crew import run_agent_task, get_agent_status as crew_get_agent_status, get_all_agents
    from services.crew import (
        get_agent_logs,
        append_agent_log,
        agent_logs,
        get_agent_config,
        update_agent_config,
        run_full_crew,
        AGENT_DEFINITIONS,
        DEFAULT_MODEL,
        DEFAULT_TEMPERATURE,
    )
    from services import crew as crew_module

    CREW_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover
    run_agent_task = None
    crew_get_agent_status = None
    get_all_agents = None
    get_agent_logs = None
    append_agent_log = None
    agent_logs = {}
    get_agent_config = None
    update_agent_config = None
    run_full_crew = None
    AGENT_DEFINITIONS = FALLBACK_AGENTS
    DEFAULT_MODEL = FALLBACK_MODEL
    DEFAULT_TEMPERATURE = FALLBACK_TEMPERATURE
    SUPPORTED_MODELS = VALID_MODELS
    crew_module = None
    CREW_IMPORT_ERROR = exc


class ExecuteAgentRequest(BaseModel):
    input: str
    context: dict = Field(default_factory=dict)
    business_id: int = 1


class UpdateAgentConfigRequest(BaseModel):
    model: str | None = None
    temperature: float | None = None
    goal: str | None = None


def _fallback_agent(agent_id: str):
    return FALLBACK_AGENTS.get(agent_id)


def _require_auth(authorization: str = Header(default="")) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        subject = payload.get("sub")
        if not subject:
            raise HTTPException(status_code=401, detail="Invalid token subject")
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def _diagnostics_payload() -> dict:
    try:
        crewai_version = metadata.version("crewai")
    except Exception:  # pragma: no cover
        crewai_version = "unknown"

    local_flag = os.getenv("AUTOBIZ_LOCAL_AGENTS", "auto").strip().lower()
    local_mode = local_flag in {"1", "true", "yes", "on"} or (
        local_flag in {"auto", ""} and not (
            os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GROQ_API_KEY", "").strip()
        )
    )
    return {
        "local_mode": local_mode,
        "groq_key_set": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "gemini_key_set": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "openai_key_set": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        "serper_key_set": bool(os.getenv("SERPER_API_KEY", "").strip()),
        "redis_url_set": bool(os.getenv("REDIS_URL", "").strip()),
        "provider": "local" if local_mode else DEFAULT_MODEL.split("/", 1)[0],
        "model": DEFAULT_MODEL,
        "crewai_version": crewai_version,
        "agents_registered": len(AGENT_DEFINITIONS),
        "import_source": getattr(crew_module, "__file__", "unavailable"),
    }


def _groq_friendly_error(error_text: str) -> str:
    lowered = error_text.lower()
    if "resource_exhausted" in lowered or "quota" in lowered or "rate limit" in lowered:
        if "gemini" in lowered or "google" in lowered:
            return "Gemini quota or rate limit reached. Wait briefly and retry, or configure another supported provider."
        return "AI provider rate limit reached. Wait briefly and retry."
    if "rate_limit" in lowered or "429" in lowered:
        if "gemini" in lowered or "google" in lowered:
            return "Gemini quota or rate limit reached. Wait briefly and retry, or configure another supported provider."
        return "AI provider rate limit reached. Wait briefly and retry."
    if "invalid_api_key" in lowered or "401" in lowered:
        return "The configured AI provider rejected its API key. Check backend/.env."
    if "authenticationerror" in error_text:
        return "Groq authentication failed. Regenerate key at console.groq.com."
    if "10061" in error_text or "Connection refused" in error_text:
        return "Redis connection blocked agent startup. Set REDIS_URL= empty in .env and restart."
    if "model_not_found" in lowered:
        return "Groq model not found. Use: groq/llama-3.3-70b-versatile"
    return error_text


@router.get("")
async def list_agents():
    if CREW_IMPORT_ERROR is not None or get_all_agents is None:
        return list(FALLBACK_AGENTS.values())
    return get_all_agents()


@router.get("/diagnostics")
async def diagnostics():
    payload = _diagnostics_payload()
    if CREW_IMPORT_ERROR is not None:
        payload["import_error"] = str(CREW_IMPORT_ERROR)
    return payload


@router.get("/{agent_id}/status")
async def get_agent_status(agent_id: str):
    if CREW_IMPORT_ERROR is not None or crew_get_agent_status is None:
        fallback = _fallback_agent(agent_id)
        if not fallback:
            raise HTTPException(status_code=404, detail="Agent not found")
        return fallback

    try:
        return crew_get_agent_status(agent_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Agent not found")


@router.post("/{agent_id}/execute")
async def execute_agent(agent_id: str, payload: ExecuteAgentRequest, authorization: str = Header(default="")):
    """Execute a single agent task with authentication."""
    task_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    if not _fallback_agent(agent_id):
        raise HTTPException(status_code=404, detail="Agent not found")

    # Authenticate request (optional for now, can enable later)
    # auth_payload = _require_auth(authorization)

    if CREW_IMPORT_ERROR is not None or run_agent_task is None:
        return {
            "task_id": task_id,
            "agent_id": agent_id,
            "status": "failed",
            "error": _groq_friendly_error(str(CREW_IMPORT_ERROR)),
            "timestamp": timestamp,
        }

    try:
        # New enhanced function returns (result_text, structured_response_dict)
        task_input = payload.input
        from app.memory.faiss_store import memory_system
        business_tag = f"business-{payload.business_id}"
        uploaded_context = [
            item for item in memory_system.retrieve(payload.input, k=8, tags={business_tag})
            if business_tag in item.get("tags", [])
        ]
        if uploaded_context:
            context_lines = [
                f"- {item.get('title') or item.get('source')}: {str(item.get('content', ''))[:1400]}"
                for item in uploaded_context[:5]
            ]
            task_input += "\n\nUse these uploaded business datasets and RAG documents as the source of truth. "
            task_input += "If they do not contain the answer, say so.\n" + "\n".join(context_lines)
        if payload.context:
            task_input = f"{task_input}\n\nAdditional business context:\n{json.dumps(payload.context, ensure_ascii=True)}"
        result_text, structured_response = await asyncio.to_thread(
            run_agent_task,
            agent_id,
            task_input,
        )
        
        return {
            "task_id": task_id,
            "agent_id": agent_id,
            "status": "completed",
            "result": result_text,
            "structured_response": structured_response,  # New: Full structured response
            "timestamp": timestamp,
        }
    except Exception as exc:
        error = _groq_friendly_error(str(exc))
        return {
            "task_id": task_id,
            "agent_id": agent_id,
            "status": "failed",
            "error": error,
            "timestamp": timestamp,
            "details": str(exc)[:200],
        }


@router.get("/{agent_id}/logs")
async def get_logs(agent_id: str):
    if CREW_IMPORT_ERROR is not None or get_agent_logs is None:
        if not _fallback_agent(agent_id):
            raise HTTPException(status_code=404, detail="Agent not found")
        return []

    try:
        return get_agent_logs(agent_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Agent not found")


@router.get("/{agent_id}/config")
async def get_config(agent_id: str):
    if CREW_IMPORT_ERROR is not None or get_agent_config is None:
        fallback = _fallback_agent(agent_id)
        if not fallback:
            raise HTTPException(status_code=404, detail="Agent not found")
        return {
            "id": agent_id,
            "name": fallback["name"],
            "role": fallback["role"],
            "goal": "Unavailable",
            "backstory": "Unavailable",
            "tools": [],
            "model": FALLBACK_MODEL,
            "temperature": FALLBACK_TEMPERATURE,
            "provider": FALLBACK_PROVIDER,
            "error": str(CREW_IMPORT_ERROR),
        }

    try:
        return get_agent_config(agent_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Agent not found")


@router.post("/{agent_id}/config")
async def update_config(agent_id: str, payload: UpdateAgentConfigRequest):
    if payload.temperature is not None and not (0.0 <= payload.temperature <= 1.0):
        raise HTTPException(status_code=400, detail="temperature must be between 0.0 and 1.0")

    valid_models = SUPPORTED_MODELS
    if payload.model is not None and payload.model not in valid_models:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported model. Choose one of: {', '.join(sorted(valid_models))}",
        )

    if CREW_IMPORT_ERROR is not None or update_agent_config is None:
        fallback = _fallback_agent(agent_id)
        if not fallback:
            raise HTTPException(status_code=404, detail="Agent not found")
        return {
            "id": agent_id,
            "name": fallback["name"],
            "role": fallback["role"],
            "goal": payload.goal or "Unavailable",
            "backstory": "Unavailable",
            "tools": [],
            "model": payload.model or FALLBACK_MODEL,
            "temperature": payload.temperature if payload.temperature is not None else FALLBACK_TEMPERATURE,
            "provider": FALLBACK_PROVIDER,
            "error": str(CREW_IMPORT_ERROR),
        }

    try:
        updates = {
            "model": payload.model,
            "temperature": payload.temperature,
            "goal": payload.goal,
        }
        return update_agent_config(agent_id, updates)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except KeyError:
        raise HTTPException(status_code=404, detail="Agent not found")


@router.post("/crew/run")
async def run_full_crew_endpoint(payload: ExecuteAgentRequest):
    """
    Run all 5 agents as a coordinated crew with CEO synthesizing final strategy.
    
    This endpoint orchestrates all agents sequentially (marketing → sales → finance → operations → CEO).
    Duration: 60-90 seconds typically.
    
    Request body:
        {
            "input": "Your business challenge or analysis request",
            "context": {} (optional)
        }
    
    Response:
        {
            "task_id": "uuid",
            "type": "full_crew",
            "status": "completed" or "failed",
            "result": "CEO's synthesized response",
            "error": null or error message,
            "agents_used": ["ceo_agent", "marketing_agent", "sales_agent", "finance_agent", "operations_agent"],
            "timestamp": "2026-03-30T..."
        }
    """
    task_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    
    if CREW_IMPORT_ERROR is not None or run_full_crew is None:
        return {
            "task_id": task_id,
            "type": "full_crew",
            "status": "failed",
            "result": None,
            "error": _groq_friendly_error(str(CREW_IMPORT_ERROR)),
            "agents_used": ["ceo_agent", "marketing_agent", "sales_agent", "finance_agent", "operations_agent"],
            "timestamp": timestamp,
        }

    try:
        result = _to_renderable_text(
            await asyncio.to_thread(run_full_crew, payload.input)
        )
        return {
            "task_id": task_id,
            "type": "full_crew",
            "status": "completed",
            "result": result,
            "error": None,
            "agents_used": ["ceo_agent", "marketing_agent", "sales_agent", "finance_agent", "operations_agent"],
            "timestamp": timestamp,
        }
    except Exception as exc:
        error = _groq_friendly_error(str(exc))
        return {
            "task_id": task_id,
            "type": "full_crew",
            "status": "failed",
            "result": None,
            "error": error,
            "agents_used": ["ceo_agent", "marketing_agent", "sales_agent", "finance_agent", "operations_agent"],
            "timestamp": timestamp,
        }


@router.get("/summary")
async def get_agent_summary(_: dict = Depends(_require_auth)):
    if CREW_IMPORT_ERROR is not None or get_all_agents is None:
        raise HTTPException(status_code=503, detail=_groq_friendly_error(str(CREW_IMPORT_ERROR)))

    agents = get_all_agents()
    active_count = sum(1 for a in agents if a.get("status") == "active")

    run_counts: dict[str, int] = {}
    all_entries: list[dict] = []
    for agent in agents:
        aid = agent.get("id")
        entries = agent_logs.get(aid, []) if isinstance(agent_logs, dict) else []
        run_counts[aid] = len(entries)
        for entry in entries:
            all_entries.append(
                {
                    "agent_id": aid,
                    "agent_name": agent.get("name", aid),
                    "input": str(entry.get("input", "")),
                    "result": str(entry.get("result", "")),
                    "timestamp": entry.get("timestamp"),
                    "status": entry.get("status")
                    or ("failed" if str(entry.get("result", "")).startswith("FAILED:") else "completed"),
                }
            )

    total_executions = sum(run_counts.values())
    most_used_agent = None
    if run_counts:
        top_id = max(run_counts, key=lambda k: run_counts[k])
        if run_counts[top_id] > 0:
            name_by_id = {a.get("id"): a.get("name") for a in agents}
            most_used_agent = {
                "id": top_id,
                "name": name_by_id.get(top_id, top_id),
                "run_count": run_counts[top_id],
            }

    dated_entries = [e for e in all_entries if e.get("timestamp")]
    dated_entries.sort(key=lambda e: e["timestamp"], reverse=True)
    last_activity = dated_entries[0]["timestamp"] if dated_entries else None

    recent_results = [
        {
            "agent_id": e["agent_id"],
            "agent_name": e["agent_name"],
            "input_preview": e["input"][:60],
            "result_preview": e["result"][:120],
            "timestamp": e["timestamp"],
            "status": e["status"],
        }
        for e in dated_entries[:5]
    ]

    return {
        "total_executions": total_executions,
        "agents_active": active_count,
        "most_used_agent": most_used_agent,
        "last_activity": last_activity,
        "recent_results": recent_results,
    }


@router.post("/chat")
async def agent_chat(payload: dict):
    query = payload.get("query", "")
    from services.chat_engine import answer_chat
    result = answer_chat(query, business_id=int(payload.get("business_id", 1)))
    return {
        "response": result["reply"],
        "agent": result["agent"],
        "used_documents": result["used_documents"],
        "mode": result["source"],
    }


@router.get("/status")
async def overall_status():
    if CREW_IMPORT_ERROR is not None or get_all_agents is None:
        agents = list(FALLBACK_AGENTS.values())
    else:
        agents = get_all_agents()

    active = sum(1 for agent in agents if agent["status"] == "active")
    idle = sum(1 for agent in agents if agent["status"] == "idle")
    return {"active": active, "idle": idle, "total": len(agents)}
