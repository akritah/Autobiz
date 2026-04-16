import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
from dotenv import load_dotenv

load_dotenv()

# Redis guard must happen before CrewAI lock initialization.
redis_url = os.getenv("REDIS_URL", "").strip()
if not redis_url:
    os.environ.pop("REDIS_URL", None)

groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
if not groq_api_key:
    raise EnvironmentError("GROQ_API_KEY is not set. Add it to backend/.env and restart.")

from crewai import Agent, Crew, LLM, Process, Task
from crewai.tools import tool
from app.memory.faiss_store import memory_system


DEFAULT_MODEL = "groq/llama-3.3-70b-versatile"
DEFAULT_TEMPERATURE = 0.7
SUPPORTED_GROQ_MODELS = {
    "groq/llama-3.3-70b-versatile",
    "groq/llama-3.1-8b-instant",
    "groq/mixtral-8x7b-32768",
    "groq/gemma2-9b-it",
}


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
        "model": DEFAULT_MODEL,
        "temperature": DEFAULT_TEMPERATURE,
        "provider": "groq",
    }
    for agent_id, definition in AGENT_DEFINITIONS.items()
}

LOG_DIR = Path(__file__).parent.parent / "data"
LOG_FILE = LOG_DIR / "agent_logs.json"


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


def _save_logs_to_disk(logs: dict[str, list[dict[str, Any]]]) -> None:
    try:
        LOG_DIR.mkdir(exist_ok=True)
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[crew] Could not save agent logs to disk: {e}")


AGENT_LOGS: dict[str, list[dict[str, Any]]] = _load_logs_from_disk()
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
    
    return tools


def _build_llm(model: str, temperature: float) -> LLM:
    return LLM(
        model=model,
        api_key=groq_api_key,
        temperature=temperature,
    )


def _compose_task_prompt(agent_id: str, role: str, task_input: str, perspective: str) -> str:
    context = memory_system.context_for_agent(agent_id, task_input)
    context_block = f"\n\n{context}" if context else ""
    return (
        f"You are the {role} for AutoBiz, an AI business automation platform.{context_block}\n\n"
        f"Task request: {task_input}\n\n"
        f"Perspective: {perspective}\n"
        f"Use the retrieved project context when it is relevant. Do not invent product details that are not in the source."
    )


def run_agent_task(agent_id: str, task_input: str) -> str:
    """
    Run a single agent task independently.
    
    Args:
        agent_id: One of: ceo_agent, marketing_agent, sales_agent, finance_agent, operations_agent
        task_input: The task/prompt for the agent
    
    Returns:
        The agent's response as a string
    
    Raises:
        ValueError: If agent_id is unknown
        EnvironmentError: If GROQ_API_KEY is not set
    """
    definition = _require_agent(agent_id)
    config = AGENT_CONFIGS[agent_id]
    
    # Get tools for this agent
    tools = _get_agent_tools(agent_id)
    
    # CrewAI Agent expects a CrewAI LLM/BaseLLM instance, not a LangChain chat model.
    llm = _build_llm(config["model"], config["temperature"])
    
    # Create agent with explicit CrewAI LLM object to force Groq provider.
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
            perspective="Provide a specific, actionable response relevant to your role. Be concise but thorough. Use your available tools if they help answer the question more accurately.",
        ),
        expected_output=(
            f"A clear, professional response from the {definition['role']} perspective. "
            f"Include specific recommendations, numbers where relevant, "
            f"and next action steps."
        ),
        agent=agent,
    )
    
    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )
    
    task_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    try:
        result = crew.kickoff()
        result_text = str(result)
        AGENT_LAST_RUN[agent_id] = timestamp
        append_agent_log(
            agent_id,
            {
                "task_id": task_id,
                "input": task_input,
                "result": result_text,
                "timestamp": timestamp,
                "status": "completed",
            },
        )
        return result_text
    except Exception as exc:
        AGENT_LAST_RUN[agent_id] = timestamp
        append_agent_log(
            agent_id,
            {
                "task_id": task_id,
                "input": task_input,
                "result": f"FAILED: {str(exc)}",
                "timestamp": timestamp,
                "status": "failed",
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
    return AGENT_LOGS[agent_id][-10:]


def append_agent_log(agent_id: str, entry: dict[str, Any]) -> None:
    _require_agent(agent_id)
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
        model = str(updates["model"]).strip()
        if model not in SUPPORTED_GROQ_MODELS:
            raise ValueError("Unsupported model")
        config["model"] = model
    if "temperature" in updates and updates["temperature"] is not None:
        temperature = float(updates["temperature"])
        if temperature < 0.0 or temperature > 1.0:
            raise ValueError("temperature must be between 0.0 and 1.0")
        config["temperature"] = temperature

    return config
