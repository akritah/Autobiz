import os
import json
import uuid
import time
import traceback
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
from dotenv import load_dotenv

load_dotenv()

# Redis guard must happen before CrewAI lock initialization.
redis_url = os.getenv("REDIS_URL", "").strip()
if not redis_url:
    os.environ.pop("REDIS_URL", None)

# LLM Configuration
SUPPORTED_DEFAULT_MODEL = "gemini/gemini-3.8-flash"
LEGACY_GEMINI_MODELS = {
    "gemini-1.5-pro",
    "gemini/gemini-1.5-pro",
    "gemini-2.5-flash",
    "gemini/gemini-2.5-flash",
}
configured_model = os.getenv("GEMINI_MODEL", SUPPORTED_DEFAULT_MODEL).strip()
DEFAULT_MODEL = (
    SUPPORTED_DEFAULT_MODEL
    if not configured_model or configured_model in LEGACY_GEMINI_MODELS
    else configured_model
)
DEFAULT_TEMPERATURE = 0.7
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
_local_flag = os.getenv("AUTOBIZ_LOCAL_AGENTS", "auto").strip().lower()
if _local_flag in {"1", "true", "yes", "on"}:
    LOCAL_AGENT_MODE = True
elif _local_flag in {"0", "false", "no", "off"}:
    LOCAL_AGENT_MODE = False
else:
    LOCAL_AGENT_MODE = not (GEMINI_API_KEY or GROQ_API_KEY)
if LOCAL_AGENT_MODE and not (GEMINI_API_KEY or GROQ_API_KEY):
    DEFAULT_MODEL = "local-dataset"
SUPPORTED_MODELS = {
    "local-dataset",
    "gemini/gemini-2.0-flash",
    "gemini/gemini-3.8-flash",
    "groq/llama-3.3-70b-versatile",
}


def _normalize_model(model: str | None) -> str:
    """Prevent removed Gemini model IDs from reaching the provider API."""
    candidate = (model or "").strip()
    if not candidate or candidate in LEGACY_GEMINI_MODELS:
        return SUPPORTED_DEFAULT_MODEL
    return candidate

from crewai import Agent, Crew, LLM, Process, Task
from crewai.tools import tool
from app.memory.faiss_store import memory_system
from services.structured_logging import structured_logger, LogLevel, LogType
from services.structured_response import StructuredResponseBuilder, AgentInsight, InsightSection
from services.retail_ml_pipeline import run_retail_forecasting_submission_pipeline


# Remove the old Groq-only model set
# DEFAULT_MODEL = "groq/llama-3.3-70b-versatile"
# DEFAULT_TEMPERATURE = 0.7
# SUPPORTED_GROQ_MODELS = {
#     "groq/llama-3.3-70b-versatile",
#     "groq/llama-3.1-8b-instant",
#     "groq/mixtral-8x7b-32768",
#     "groq/gemma2-9b-it",
# }


# ===== BUSINESS TOOLS AS PROPER CREWAI TOOLS =====

@tool("Revenue Projection Calculator")
def revenue_projection(price_change_percent: float, current_revenue: float = 100000.0) -> str:
    """
    Calculates projected revenue impact based on price change percentage.
    
    Args:
        price_change_percent: Price change in percent (e.g., 10.0 for +10%)
        current_revenue: Current monthly revenue in dollars (default: $100,000)
    
    Returns:
        Projected revenue and impact analysis as a formatted string.
    """
    try:
        price_multiplier = 1 + (price_change_percent / 100)
        # Price elasticity: 10% price increase = ~3% volume decrease
        volume_change = -(price_change_percent * 0.3) / 100
        net_multiplier = price_multiplier * (1 + volume_change)
        projected = current_revenue * net_multiplier
        impact = projected - current_revenue
        
        return (
            f"Price change: {price_change_percent:+.1f}%\n"
            f"Current revenue: ${current_revenue:,.2f}/month\n"
            f"Projected revenue: ${projected:,.2f}/month\n"
            f"Net impact: {'+' if impact >= 0 else ''}{impact:,.2f}/month\n"
            f"Analysis: {'Positive' if impact >= 0 else 'Negative'} revenue impact "
            f"after accounting for estimated volume change."
        )
    except Exception as e:
        return f"Error calculating revenue projection: {str(e)}"


@tool("Email Sender")
def send_email(recipient: str, subject: str, body: str) -> str:
    """
    Simulates sending an email to a stakeholder.
    
    Args:
        recipient: Email address of recipient
        subject: Email subject line
        body: Email content/body
    
    Returns:
        Confirmation string with send details.
    """
    try:
        timestamp = datetime.now(timezone.utc).isoformat()
        # Log the email simulation to console
        print(f"[EMAIL SIMULATED] To: {recipient} | Subject: {subject} | Timestamp: {timestamp}")
        
        body_preview = body[:100] + ('...' if len(body) > 100 else '')
        return (
            f"Email successfully sent (simulated).\n"
            f"To: {recipient}\n"
            f"Subject: {subject}\n"
            f"Sent at: {timestamp}\n"
            f"Body preview: {body_preview}"
        )
    except Exception as e:
        return f"Error sending email: {str(e)}"


@tool("Demand Forecasting Analyzer")
def demand_forecasting_analyzer(trigger: str = "run forecasting analysis") -> str:
    """Runs ARIMA + regression retail forecasting pipeline on Tata dataset.

    Args:
        trigger: Optional free-text instruction for the analyzer. This is kept
            to ensure the tool exposes a valid JSON schema to CrewAI/Groq.
    """
    try:
        report = run_retail_forecasting_submission_pipeline(force_refresh=False)
        models = report.get("models", {})
        ensemble = models.get("ensemble", {})
        pricing = report.get("pricing_and_roi", {})
        top_feature = "n/a"
        explainability = report.get("explainability", {})
        top_features = explainability.get("top_features", [])
        if top_features:
            top_feature = str(top_features[0].get("feature", "n/a"))

        return (
            "Forecasting pipeline completed successfully.\n"
            f"Trigger: {trigger}\n"
            f"Ensemble accuracy: {ensemble.get('accuracy', 'n/a')}\n"
            f"MAPE: {ensemble.get('mape', 'n/a')}\n"
            f"Stockout reduction (%): {pricing.get('stockout_reduction_pct', 'n/a')}\n"
            f"Revenue efficiency uplift (%): {pricing.get('revenue_efficiency_uplift_pct', 'n/a')}\n"
            f"Top explanatory feature: {top_feature}"
        )
    except Exception as e:
        return f"Error running demand forecasting analysis: {str(e)}"



AGENT_DEFINITIONS: dict[str, dict[str, Any]] = {
    "ceo_agent": {
        "id": "ceo_agent",
        "name": "CEO Agent",
        "role": "Chief Executive Officer",
        "goal": "Make high-level strategic decisions that grow revenue, reduce risk, and align all departments toward company goals.",
        "backstory": "You are a seasoned CEO who has scaled multiple startups. You think in systems, prioritize ruthlessly, and communicate decisions with clarity and confidence.",
        "description": "Coordinates strategy across all departments and issues executive decisions.",
        "default_status": "active",
        "tools": ["revenue_projection"],
    },
    "marketing_agent": {
        "id": "marketing_agent",
        "name": "Marketing Agent",
        "role": "Marketing Manager",
        "goal": "Design campaigns that maximize customer acquisition and retention while keeping cost per acquisition low.",
        "backstory": "You are a performance marketing expert who has driven growth for D2C brands using data-driven channel strategies.",
        "description": "Designs channel strategy and improves campaign ROI using segment analysis.",
        "default_status": "idle",
        "tools": [],
    },
    "sales_agent": {
        "id": "sales_agent",
        "name": "Sales Agent",
        "role": "Sales Director",
        "goal": "Convert leads into customers, grow revenue pipeline, and identify upsell opportunities in the existing customer base.",
        "backstory": "You are a top-performing sales leader who combines CRM insights with consultative selling to exceed revenue targets consistently.",
        "description": "Optimizes pipeline conversion, pricing decisions, and upsell opportunities.",
        "default_status": "idle",
        "tools": ["send_email"],
    },
    "finance_agent": {
        "id": "finance_agent",
        "name": "Finance Agent",
        "role": "Chief Financial Officer",
        "goal": "Keep the company financially healthy by monitoring cash flow, optimizing spend, and projecting future financial scenarios.",
        "backstory": "You are a CFO with deep experience in startup finance. You use data to prevent financial surprises and enable bold decisions.",
        "description": "Tracks cash flow, burn, and unit economics to keep finances healthy.",
        "default_status": "idle",
        "tools": ["revenue_projection"],
    },
    "operations_agent": {
        "id": "operations_agent",
        "name": "Operations Agent",
        "role": "Operations Manager",
        "goal": "Eliminate bottlenecks, streamline workflows, and ensure every team operates at peak efficiency with minimal waste.",
        "backstory": "You are an operations specialist who has optimized supply chains, reduced fulfillment errors, and improved SLA compliance at scale.",
        "description": "Improves workflow efficiency, inventory flow, and SLA compliance.",
        "default_status": "active",
        "tools": [],
    },
    "forecasting_agent": {
        "id": "forecasting_agent",
        "name": "Forecasting Agent",
        "role": "Demand Forecasting Scientist",
        "goal": "Build robust demand forecasts and translate them into inventory and pricing decisions with measurable ROI.",
        "backstory": "You are an ML forecasting specialist skilled in time-series modeling, regression, and decision analytics for retail operations.",
        "description": "Runs ARIMA + regression forecasting, evaluates model performance, and reports pricing/stockout insights.",
        "default_status": "active",
        "tools": ["demand_forecasting"],
    },
}


AGENT_LAST_RUN: dict[str, str | None] = {agent_id: None for agent_id in AGENT_DEFINITIONS}
AGENT_CONFIGS: dict[str, dict[str, Any]] = {
    agent_id: {
        "id": definition["id"],
        "name": definition["name"],
        "role": definition["role"],
        "goal": definition["goal"],
        "backstory": definition["backstory"],
        "tools": definition["tools"],
        "model": _normalize_model(DEFAULT_MODEL),
        "temperature": DEFAULT_TEMPERATURE,
        "provider": DEFAULT_MODEL.split("/", 1)[0],
    }
    for agent_id, definition in AGENT_DEFINITIONS.items()
}

LOG_DIR = Path(__file__).parent.parent / "data"
LOG_FILE = LOG_DIR / "agent_logs.json"
RETAIL_REPORT_FILE = LOG_DIR / "ml_results" / "retail_forecasting_report.json"


def _retail_dataset_context() -> str:
    """Load the cached retail analysis so agents can use dataset-backed facts."""
    try:
        with open(RETAIL_REPORT_FILE, "r", encoding="utf-8") as handle:
            report = json.load(handle)

        dataset = report.get("dataset", {})
        best_model = report.get("best_model", {})
        pricing = report.get("pricing_and_roi", {})
        top_features = report.get("explainability", {}).get("top_features", [])
        feature = top_features[0].get("feature") if top_features else "not available"
        return (
            "Cached retail dataset context from Online Retail Data Set.csv: "
            f"{dataset.get('rows_after_cleaning', 'unknown')} cleaned weekly observations, "
            f"{dataset.get('start_date', 'unknown')} to {dataset.get('end_date', 'unknown')}; "
            f"best forecast model {best_model.get('model', 'unknown')} with "
            f"{best_model.get('accuracy', 'unknown')} accuracy; "
            f"price elasticity {pricing.get('price_elasticity', 'unknown')}; "
            f"revenue efficiency uplift {pricing.get('revenue_efficiency_uplift_pct', 'unknown')}%; "
            f"top explanatory feature {feature}."
        )
    except (OSError, ValueError, TypeError, AttributeError):
        return ""


def _load_logs_from_disk() -> dict[str, list[dict[str, Any]]]:
    try:
        LOG_DIR.mkdir(exist_ok=True)
        if LOG_FILE.exists():
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    return {
                        str(agent_id): entries if isinstance(entries, list) else []
                        for agent_id, entries in loaded.items()
                    }
    except Exception as e:
        print(f"[crew] Could not load agent logs from disk: {e}")
    return {}


def _refresh_logs_from_disk() -> dict[str, list[dict[str, Any]]]:
    """Reload logs from disk into the in-memory cache.

    This keeps log reads consistent even if the backend process reloads or
    another execution path has written new entries to agent_logs.json.
    """
    global _LOGS_FILE_MTIME_NS
    try:
        current_mtime = LOG_FILE.stat().st_mtime_ns
    except OSError:
        current_mtime = None
    if current_mtime == _LOGS_FILE_MTIME_NS:
        return AGENT_LOGS

    loaded = _load_logs_from_disk()
    for agent_id in AGENT_DEFINITIONS:
        loaded.setdefault(agent_id, [])

    AGENT_LOGS.clear()
    AGENT_LOGS.update(loaded)
    _LOGS_FILE_MTIME_NS = current_mtime
    return AGENT_LOGS


def _save_logs_to_disk(logs: dict[str, list[dict[str, Any]]]) -> None:
    global _LOGS_FILE_MTIME_NS
    try:
        LOG_DIR.mkdir(exist_ok=True)
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
        _LOGS_FILE_MTIME_NS = LOG_FILE.stat().st_mtime_ns
    except Exception as e:
        print(f"[crew] Could not save agent logs to disk: {e}")


AGENT_LOGS: dict[str, list[dict[str, Any]]] = _load_logs_from_disk()
try:
    _LOGS_FILE_MTIME_NS: int | None = LOG_FILE.stat().st_mtime_ns
except OSError:
    _LOGS_FILE_MTIME_NS = None
for _agent_id in AGENT_DEFINITIONS:
    AGENT_LOGS.setdefault(_agent_id, [])

# Lowercase alias used by routers that aggregate cross-agent metrics.
agent_logs = AGENT_LOGS



def _require_agent(agent_id: str) -> dict[str, Any]:
    if agent_id not in AGENT_DEFINITIONS:
        raise KeyError(f"Unknown agent_id: {agent_id}")
    return AGENT_DEFINITIONS[agent_id]


def _get_agent_tools(agent_id: str) -> list[Any]:
    """Return instantiated tool objects for the given agent."""
    definition = AGENT_DEFINITIONS.get(agent_id, {})
    tool_names = definition.get("tools", [])
    tools = []
    
    for tool_name in tool_names:
        if tool_name == "revenue_projection":
            tools.append(revenue_projection)
        elif tool_name == "send_email":
            tools.append(send_email)
        elif tool_name == "demand_forecasting":
            tools.append(demand_forecasting_analyzer)
    
    return tools


def _build_llm(model: str, temperature: float) -> LLM:
    model = _normalize_model(model)
    # Determine which API key to use based on the model provider
    api_key = None
    if model.startswith("gemini"):
        api_key = GEMINI_API_KEY
    elif model.startswith("groq"):
        api_key = GROQ_API_KEY

    if not api_key:
        raise EnvironmentError(f"API Key not found for model {model}. Please check backend/.env")

    return LLM(
        model=model,
        api_key=api_key,
        temperature=temperature,
    )


def _uploaded_dataset_context(query: str, agent_id: str | None = None, k: int = 5) -> str:
    results = memory_system.retrieve(query, k=k, tags={"uploaded", "dataset", "all"})
    if not results and agent_id:
        results = memory_system.retrieve(query, k=k, tags=None)
    if not results:
        return ""
    lines = ["Uploaded documents and datasets:"]
    for item in results:
        snippet = str(item.get("content", "")).replace("\n", " ").strip()[:420]
        title = item.get("title") or item.get("source") or "document"
        lines.append(f"- {title}: {snippet}")
    return "\n".join(lines)


def _compose_task_prompt(agent_id: str, role: str, task_input: str, perspective: str) -> str:
    context = memory_system.context_for_agent(agent_id, task_input)
    context_block = f"\n\n{context}" if context else ""
    retail_context = _retail_dataset_context()
    retail_block = f"\n\n{retail_context}" if retail_context else ""
    uploaded = _uploaded_dataset_context(task_input, agent_id=agent_id)
    uploaded_block = f"\n\n{uploaded}" if uploaded else ""
    return (
        f"You are the {role} for AutoBiz. Answer using the retail transaction knowledge base "
        "and the loaded Online Retail transaction facts. "
        "Line value is Quantity × UnitPrice. Count invoices with DISTINCT InvoiceNo, not row count. "
        "Do not call recorded value profit. Do not invent inventory, costs, or campaign results. "
        f"Answer only from your function.{context_block}{retail_block}{uploaded_block}\n\n"
        f"Task request: {task_input}\n\n"
        f"Perspective: {perspective}\n"
        "Write a human, well-formatted answer with a short heading, bullets, and next steps. "
        "Use only numbers that appear in the context."
    )


def _agent_voice_prompt(agent_id: str) -> str:
    voices = {
        "ceo_agent": (
            "Write as a CEO: priorities, tradeoffs, and one company-wide decision. "
            "Do not write a marketing campaign plan."
        ),
        "marketing_agent": (
            "Write as a marketing lead: audience, channels, offer, and campaign KPI. "
            "Do not talk about warehouse stocking or accounting close."
        ),
        "sales_agent": (
            "Write as a sales director: pipeline, outreach, conversion, and average order value. "
            "Do not write brand campaigns or forecast model math."
        ),
        "finance_agent": (
            "Write as a CFO: revenue, AOV, margin risk, cash, and a small pricing test. "
            "Keep it numerical and cautious."
        ),
        "operations_agent": (
            "Write as an operations manager: inventory health, fulfillment, stockouts, and SLA. "
            "Do not write ad copy."
        ),
        "forecasting_agent": (
            "Write as a demand scientist: model, accuracy, MAPE, leading features, and replenishment. "
            "Stay technical but readable."
        ),
    }
    return voices.get(agent_id, "Write from your specific role only.")


def _local_agent_response(agent_id: str, task_input: str) -> str:
    """Role-specific, dataset-backed answer. Uses an LLM when a key is configured."""
    from services.analytics_snapshot import get_analytics_snapshot
    from services.llm_client import generate_text, llm_available

    try:
        snapshot = get_analytics_snapshot(force_refresh=False)
    except Exception:
        snapshot = {
            "dataset": {"name": "no retail file loaded", "date_end": "n/a"},
            "dashboard": {
                "top_products": [],
                "total_revenue": 0,
                "total_orders": 0,
                "active_users": 0,
                "average_order_value": 0,
                "inventory_health_score": 0,
            },
            "highlights": {"best_accuracy": 0, "roi_uplift_pct": 0, "best_model": "n/a", "mape": 0, "top_feature": "n/a"},
            "ml": {"pricing_and_roi": {"price_elasticity": 0}},
        }
    dashboard = snapshot["dashboard"]
    highlights = snapshot["highlights"]
    products = dashboard.get("top_products", [])
    top_lines = [
        f"{item['name']} (${item['revenue']:,.2f}, {item['units']:,} units)"
        for item in products[:4]
    ]
    top_product = products[0]["name"] if products else "the leading product"
    top_product_revenue = products[0]["revenue"] if products else 0
    revenue = dashboard["total_revenue"]
    orders = dashboard["total_orders"]
    customers = dashboard["active_users"]
    aov = dashboard["average_order_value"]
    accuracy = highlights["best_accuracy"]
    uplift = highlights["roi_uplift_pct"]
    elasticity = snapshot["ml"].get("pricing_and_roi", {}).get("price_elasticity", 0)
    dataset_name = snapshot["dataset"]["name"]
    date_end = snapshot["dataset"]["date_end"]
    inventory = dashboard["inventory_health_score"]
    uploaded = _uploaded_dataset_context(task_input, agent_id=agent_id)
    knowledge = memory_system.context_for_agent(agent_id, task_input, k=5)
    definition = AGENT_DEFINITIONS.get(agent_id, {})
    role = definition.get("role", "business analyst")

    facts = (
        f"Dataset: {dataset_name} through {date_end}. "
        f"Recorded value ${revenue:,.2f} (Quantity × UnitPrice, not profit), "
        f"{orders:,} distinct invoices, {customers:,} identified customers, "
        f"average invoice value ${aov:,.2f}. Top products by recorded value: "
        f"{'; '.join(top_lines) or 'n/a'}. "
        f"Forecast accuracy {accuracy:.2f}%, efficiency scenario {uplift:.1f}%, "
        f"inventory health score {inventory}/100, elasticity {elasticity:.3f}."
    )

    if llm_available():
        prompt = (
            f"You are the {role}. {_agent_voice_prompt(agent_id)}\n"
            "Follow the retail transaction knowledge base: do not treat recorded value as profit, "
            "do not invent stock on hand, and count invoices with InvoiceNo not row count.\n"
            f"Business facts:\n{facts}\n"
            f"{knowledge}\n{uploaded}\n\n"
            f"User request: {task_input}\n\n"
            "Write a unique answer for this role. Format it like a human colleague: "
            "short heading, 2-4 bullets, then 'Next steps'. Do not repeat another agent's wording."
        )
        generated = generate_text(prompt, temperature=0.55)
        if generated:
            return generated.strip()

    templates = {
        "ceo_agent": (
            f"CEO briefing — {dataset_name}\n\n"
            f"The business closed ${revenue:,.2f} across {orders:,} invoices and {customers:,} customers. "
            f"The concentration risk sits with {top_product}. I would protect that SKU, keep planning on the "
            f"{accuracy:.2f}% forecast, and only then chase the {uplift:.1f}% efficiency gain.\n\n"
            "Priorities\n"
            f"1. Hold availability for {top_product} through {date_end} demand patterns.\n"
            "2. Run one cross-functional weekly review using the same KPI pack.\n"
            f"3. Approve a bounded price test rather than a broad increase (elasticity {elasticity:.3f}).\n\n"
            "Decision: treat forecast + top-SKU availability as the operating plan for this cycle."
        ),
        "marketing_agent": (
            f"Marketing recommendation\n\n"
            f"I would not spray spend across the catalog. {top_product} already carries "
            f"${top_product_revenue:,.2f}, so that is the hero offer. "
            f"With {customers:,} known buyers, the job is repeat purchase, not vanity reach.\n\n"
            "Channel plan\n"
            f"- Email / CRM: win-back and bundle around {top_product}.\n"
            "- Paid: retarget previous invoice buyers, not cold traffic.\n"
            "- Creative: show the product in use and a complementary add-on.\n"
            f"- KPI: revenue per campaign and repeat rate, not clicks. Baseline AOV is ${aov:,.2f}.\n\n"
            "This week: one bundle, one segment, one measurable send."
        ),
        "sales_agent": (
            f"Sales play\n\n"
            f"The book of business is {orders:,} orders and ${revenue:,.2f}. "
            f"Average ticket is ${aov:,.2f}. I would coach the team to open with {top_product} "
            "and attach one adjacent SKU on every live conversation.\n\n"
            "Pipeline actions\n"
            "- Rank repeat buyers first; they convert faster than cold accounts.\n"
            f"- Use a simple attach offer so AOV moves above ${aov:,.2f}.\n"
            "- Track conversion by country/segment instead of a single blended rate.\n\n"
            "This week: 20 outreach touches to repeat customers and a 7-day attach-rate scoreboard."
        ),
        "finance_agent": (
            f"Finance view\n\n"
            f"Tracked revenue is ${revenue:,.2f} from {orders:,} orders. AOV is ${aov:,.2f}. "
            f"Price elasticity of {elasticity:.3f} means a blunt increase can erase volume. "
            f"The {uplift:.1f}% efficiency figure is an opportunity, not booked profit.\n\n"
            "Controls\n"
            "- Keep price tests inside 2–5% and compare against a holdout.\n"
            "- Watch contribution margin, not just headline revenue.\n"
            f"- Revisit mix if {top_product} dominates cash generation.\n\n"
            "I would not scale a price change until the test protects both revenue and margin."
        ),
        "operations_agent": (
            f"Operations review\n\n"
            f"Inventory health is {inventory}/100. Forecast accuracy is {accuracy:.2f}%. "
            f"If {top_product} stocks out, we lose the core of the revenue mix.\n\n"
            "Shop-floor actions\n"
            f"- Set safety stock from the weekly forecast, not last month’s gut feel.\n"
            f"- Prioritize inbound and pick-path for {top_product} and the next two SKUs.\n"
            "- Rebalance mid-tail items so capital is not trapped in slow movers.\n\n"
            "Success this week: no stockout on the top SKU and a cleaner replenishment cadence."
        ),
        "forecasting_agent": (
            f"Forecasting notes\n\n"
            f"Best model: {highlights['best_model']} at {accuracy:.2f}% accuracy "
            f"(MAPE {highlights['mape']:.2f}%). Leading driver: {highlights['top_feature']}. "
            f"Elasticity estimate is {elasticity:.3f}, so price is a weak lever compared with availability.\n\n"
            "Model use\n"
            "- Publish a weekly demand number, not a daily overfit.\n"
            f"- Watch {top_product} residuals first; that SKU moves the P&L.\n"
            f"- Pair the forecast with a {uplift:.1f}% efficiency scenario, not a guaranteed lift.\n\n"
            "Next refresh: after the next complete demand week lands in the dataset."
        ),
    }
    body = templates.get(
        agent_id,
        f"{role} notes\n\nI reviewed {dataset_name}. {facts}\n\nRequest: {task_input[:240]}",
    )
    if uploaded:
        body += f"\n\nFrom uploaded files\n{uploaded}"
    request = task_input.strip()
    if request:
        body += f"\n\nOn your request: {request[:280]}"
    return body


def run_agent_task(agent_id: str, task_input: str, business_id: int | None = None, user_id: str | None = None) -> tuple[str, dict[str, Any]]:
    """
    Run a single agent task independently with structured logging and responses.
    
    Args:
        agent_id: One of: ceo_agent, marketing_agent, sales_agent, finance_agent, operations_agent
        task_input: The task/prompt for the agent
        business_id: Optional business ID for context isolation
        user_id: Optional user ID for audit trail
    
    Returns:
        Tuple of (result_text, structured_response_dict)
    
    Raises:
        ValueError: If agent_id is unknown
        EnvironmentError: If GROQ_API_KEY is not set
    """
    definition = _require_agent(agent_id)
    config = AGENT_CONFIGS[agent_id]
    task_id = str(uuid.uuid4())
    
    # Start execution context for tracing
    exec_context = structured_logger.start_execution_context(
        business_id=business_id,
        user_id=user_id
    )
    trace_id = exec_context.trace_id
    
    start_time = time.time()
    
    # Log execution start
    structured_logger.log_agent_execution_start(
        agent_id=agent_id,
        task_id=task_id,
        input_text=task_input,
        context=exec_context,
        agent_name=definition["name"],
        agent_role=definition["role"],
    )
    
    # Initialize response builder
    response_builder = StructuredResponseBuilder(trace_id=trace_id, task_id=task_id)
    
    try:
        use_local = LOCAL_AGENT_MODE or config.get("model") == "local-dataset"
        if not use_local:
            try:
                _build_llm(config["model"], config["temperature"])
            except EnvironmentError:
                use_local = True

        if use_local:
            result_text = _local_agent_response(agent_id, task_input)
            execution_time_ms = (time.time() - start_time) * 1000
            AGENT_LAST_RUN[agent_id] = datetime.now(timezone.utc).isoformat()
            append_agent_log(
                agent_id,
                {
                    "task_id": task_id,
                    "input": task_input,
                    "result": result_text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "status": "completed",
                    "trace_id": trace_id,
                    "mode": "local_dataset",
                },
            )
            response = (
                response_builder
                .add_agent_insight(
                    agent_id=agent_id,
                    agent_role=definition["role"],
                    agent_name=definition["name"],
                    executive_summary=result_text,
                    response_confidence=0.9,
                    tokens_used=0,
                    execution_time_ms=execution_time_ms,
                    trace_id=trace_id,
                )
                .set_metrics(execution_time_ms, 0)
                .build()
            )
            return result_text, response.to_dict()

        # Get tools for this agent
        tools = _get_agent_tools(agent_id)
        
        # Build LLM with configuration
        llm = _build_llm(config["model"], config["temperature"])
        
        # Log RAG retrieval
        rag_start = time.time()
        rag_context = memory_system.context_for_agent(agent_id, task_input, k=4)
        rag_time_ms = (time.time() - rag_start) * 1000
        
        rag_results = memory_system.retrieve(task_input, k=4, tags={agent_id, "all"})
        structured_logger.log_rag_retrieval(
            trace_id=trace_id,
            query=task_input,
            results_count=len(rag_results),
            execution_time_ms=rag_time_ms,
            tags_used=[agent_id, "all"],
        )
        
        # Create agent with explicit CrewAI LLM object
        agent = Agent(
            role=definition["role"],
            goal=definition["goal"],
            backstory=definition["backstory"],
            tools=tools,
            llm=llm,
            memory=False,  # CRITICAL: No Redis required
            verbose=True,
            allow_delegation=False,  # Solo execution - no delegation
        )
        
        task = Task(
            description=_compose_task_prompt(
                agent_id=agent_id,
                role=definition["role"],
                task_input=task_input,
                perspective=_agent_voice_prompt(agent_id),
            ),
            expected_output=(
                f"A unique, human-formatted answer from the {definition['role']} only. "
                "Use a short heading, bullets, numbers from the provided data, and next steps. "
                "Do not reuse another agent's wording."
            ),
            agent=agent,
        )
        
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=True,
        )
        
        # Execute crew
        result = crew.kickoff()
        result_text = str(result)
        execution_time_ms = (time.time() - start_time) * 1000
        tokens_estimated = len(result_text.split()) * 1.3 + len(task_input.split())  # Rough estimate
        
        AGENT_LAST_RUN[agent_id] = datetime.now(timezone.utc).isoformat()
        
        # Log successful response
        structured_logger.log_agent_response(
            trace_id=trace_id,
            agent_id=agent_id,
            task_id=task_id,
            output_text=result_text,
            execution_time_ms=execution_time_ms,
            tokens_estimated=int(tokens_estimated),
            agent_role=definition["role"],
        )
        
        # Build structured response
        response = (response_builder
            .add_agent_insight(
                agent_id=agent_id,
                agent_role=definition["role"],
                agent_name=definition["name"],
                executive_summary=result_text[:500] + ("..." if len(result_text) > 500 else ""),
                response_confidence=0.85,
                tokens_used=int(tokens_estimated),
                execution_time_ms=execution_time_ms,
                trace_id=trace_id,
            )
            .set_rag_context(
                query=task_input,
                results_retrieved=len(rag_results),
                sources=[r.get("source", "unknown") for r in rag_results],
                tags_used=[agent_id, "all"],
                retrieval_time_ms=rag_time_ms,
            )
            .set_metrics(execution_time_ms, int(tokens_estimated))
            .build()
        )
        
        # Legacy log for backwards compatibility
        append_agent_log(
            agent_id,
            {
                "task_id": task_id,
                "input": task_input,
                "result": result_text,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "completed",
                "trace_id": trace_id,
            },
        )
        
        return result_text, response.to_dict()
        
    except Exception as exc:
        execution_time_ms = (time.time() - start_time) * 1000
        error_msg = str(exc)
        error_type = type(exc).__name__
        stack = traceback.format_exc()
        
        AGENT_LAST_RUN[agent_id] = datetime.now(timezone.utc).isoformat()
        
        # Log error
        structured_logger.log_error(
            trace_id=trace_id,
            agent_id=agent_id,
            task_id=task_id,
            error_message=error_msg,
            error_type=error_type,
            stack_trace=stack,
            input_text=task_input,
        )
        
        # Build error response
        response = (response_builder
            .add_error(agent_id, error_msg, error_type)
            .set_metrics(execution_time_ms, 0)
            .build()
        )
        
        # Legacy log for backwards compatibility
        append_agent_log(
            agent_id,
            {
                "task_id": task_id,
                "input": task_input,
                "result": f"FAILED: {error_msg}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "failed",
                "trace_id": trace_id,
                "error_type": error_type,
            },
        )
        
        raise


def run_full_crew(task_input: str) -> str:
    """
    Run all 5 agents as a coordinated crew with CEO as synthesizer.
    
    Use this for complex cross-department analysis tasks only.
    WARNING: This is slower than single-agent runs (5x LLM calls, ~60-90 seconds).
    
    Args:
        task_input: The business challenge for all agents to analyze
    
    Returns:
        The CEO's synthesized response combining all department insights
    
    Raises:
        EnvironmentError: If GROQ_API_KEY is not set
    """
    if LOCAL_AGENT_MODE:
        department_ids = [
            "marketing_agent",
            "sales_agent",
            "finance_agent",
            "operations_agent",
        ]
        sections = [
            f"{AGENT_DEFINITIONS[agent_id]['name']}: "
            f"{_local_agent_response(agent_id, task_input)}"
            for agent_id in department_ids
        ]
        sections.append(f"CEO Agent: {_local_agent_response('ceo_agent', task_input)}")
        return "\n\n".join(sections)

    # Build LLM with configuration
    llm = _build_llm(DEFAULT_MODEL, DEFAULT_TEMPERATURE)
    
    # Build all 5 agents with memory=False using explicit CrewAI LLM.
    ceo = Agent(
        role="Chief Executive Officer",
        goal="Coordinate all departments and synthesize a unified strategy.",
        backstory="Experienced CEO who synthesizes insights from all teams.",
        tools=[revenue_projection],
        llm=llm,
        memory=False,
        verbose=True,
        allow_delegation=True,  # CEO can delegate to other agents
    )
    
    marketing = Agent(
        role="Marketing Manager",
        goal="Provide marketing strategy and campaign recommendations.",
        backstory="Data-driven marketer focused on growth and ROI.",
        tools=[],
        llm=llm,
        memory=False,
        verbose=True,
        allow_delegation=False,
    )
    
    sales = Agent(
        role="Sales Director",
        goal="Provide sales pipeline and revenue growth recommendations.",
        backstory="Sales leader who converts data into closed deals.",
        tools=[send_email],
        llm=llm,
        memory=False,
        verbose=True,
        allow_delegation=False,
    )
    
    finance = Agent(
        role="Chief Financial Officer",
        goal="Provide financial health analysis and projections.",
        backstory="CFO who keeps finances healthy and predictable.",
        tools=[revenue_projection],
        llm=llm,
        memory=False,
        verbose=True,
        allow_delegation=False,
    )
    
    operations = Agent(
        role="Operations Manager",
        goal="Identify and resolve operational inefficiencies.",
        backstory="Ops specialist focused on efficiency and SLA.",
        tools=[],
        llm=llm,
        memory=False,
        verbose=True,
        allow_delegation=False,
    )
    
    tasks = [
        Task(
            description=_compose_task_prompt(
                agent_id="marketing_agent",
                role="Marketing Manager",
                task_input=task_input,
                perspective="From a marketing perspective, provide channel recommendations, audience insights, and measurable next actions.",
            ),
            expected_output="Marketing recommendations with channels and metrics.",
            agent=marketing,
        ),
        Task(
            description=_compose_task_prompt(
                agent_id="sales_agent",
                role="Sales Director",
                task_input=task_input,
                perspective="From a sales perspective, provide pipeline, conversion, and revenue actions.",
            ),
            expected_output="Sales strategy with pipeline and revenue actions.",
            agent=sales,
        ),
        Task(
            description=_compose_task_prompt(
                agent_id="finance_agent",
                role="Chief Financial Officer",
                task_input=task_input,
                perspective="From a finance perspective, provide financial analysis with numbers, projections, and risk considerations.",
            ),
            expected_output="Financial analysis with numbers and projections.",
            agent=finance,
        ),
        Task(
            description=_compose_task_prompt(
                agent_id="operations_agent",
                role="Operations Manager",
                task_input=task_input,
                perspective="From an operations perspective, identify bottlenecks, process improvements, and reliability actions.",
            ),
            expected_output="Operational improvements with priority actions.",
            agent=operations,
        ),
        Task(
            description=_compose_task_prompt(
                agent_id="ceo_agent",
                role="Chief Executive Officer",
                task_input=task_input,
                perspective="As CEO, synthesize all department inputs into one executive decision with clear priorities, tradeoffs, and an action plan.",
            ),
            expected_output="Executive summary with top 3 decisions and concrete next steps.",
            agent=ceo,
        ),
    ]
    
    crew = Crew(
        agents=[marketing, sales, finance, operations, ceo],
        tasks=tasks,
        process=Process.sequential,
        verbose=True,
    )
    
    result = crew.kickoff()
    return str(result)



def get_agent_status(agent_id: str) -> dict[str, Any]:
    definition = _require_agent(agent_id)
    return {
        "id": definition["id"],
        "name": definition["name"],
        "role": definition["role"],
        "status": definition["default_status"],
        "description": definition["description"],
        "last_run": AGENT_LAST_RUN.get(agent_id),
    }


def get_all_agents() -> list[dict[str, Any]]:
    return [get_agent_status(agent_id) for agent_id in AGENT_DEFINITIONS]


def get_agent_logs(agent_id: str) -> list[dict[str, Any]]:
    _require_agent(agent_id)
    _refresh_logs_from_disk()
    return AGENT_LOGS[agent_id][-10:]


def append_agent_log(agent_id: str, entry: dict[str, Any]) -> None:
    _require_agent(agent_id)
    _refresh_logs_from_disk()
    AGENT_LOGS.setdefault(agent_id, []).append(entry)
    if len(AGENT_LOGS[agent_id]) > 50:
        AGENT_LOGS[agent_id] = AGENT_LOGS[agent_id][-50:]
    _save_logs_to_disk(AGENT_LOGS)


def get_agent_config(agent_id: str) -> dict[str, Any]:
    _require_agent(agent_id)
    return AGENT_CONFIGS[agent_id]


def update_agent_config(agent_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    _require_agent(agent_id)
    config = AGENT_CONFIGS[agent_id]

    if "goal" in updates and updates["goal"] is not None:
        config["goal"] = updates["goal"]
    if "model" in updates and updates["model"] is not None:
        model = _normalize_model(str(updates["model"]))
        if model not in SUPPORTED_MODELS and not model.startswith(("gemini/", "groq/")):
            raise ValueError("Unsupported model")
        config["model"] = model
    if "temperature" in updates and updates["temperature"] is not None:
        temperature = float(updates["temperature"])
        if temperature < 0.0 or temperature > 1.0:
            raise ValueError("temperature must be between 0.0 and 1.0")
        config["temperature"] = temperature

    return config
