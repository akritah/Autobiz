from __future__ import annotations

from typing import Any

from app.memory.faiss_store import memory_system
from services.crew import AGENT_DEFINITIONS, _agent_voice_prompt, _local_agent_response
from services.llm_client import generate_text, llm_available


def route_agent(message: str) -> str:
    text = message.lower()
    rules = [
        ("marketing_agent", ("market", "campaign", "brand", "ads", "retention", "email", "audience")),
        ("sales_agent", ("sales", "pipeline", "convert", "upsell", "cross-sell", "outreach", "lead")),
        ("finance_agent", ("finance", "margin", "cash", "aov", "price", "pricing", "profit", "cost")),
        ("operations_agent", ("inventory", "stock", "warehouse", "fulfill", "sla", "operations", "supply")),
        ("forecasting_agent", ("forecast", "demand", "arima", "mape", "predict", "model")),
    ]
    for agent_id, keywords in rules:
        if any(keyword in text for keyword in keywords):
            return agent_id
    return "ceo_agent"


def _snapshot_facts() -> tuple[dict[str, Any], str]:
    from services.analytics_snapshot import get_analytics_snapshot

    try:
        snapshot = get_analytics_snapshot(force_refresh=False)
    except Exception as exc:
        return {}, f"Retail snapshot unavailable ({exc})."
    dashboard = snapshot.get("dashboard", {})
    products = dashboard.get("top_products", [])
    product_lines = [
        f"{item['name']} — ${item['revenue']:,.2f} ({item['units']:,} units)"
        for item in products[:5]
    ]
    facts = (
        f"Retail dataset {snapshot.get('dataset', {}).get('name', 'n/a')} "
        f"from {snapshot.get('dataset', {}).get('date_start', 'n/a')} to "
        f"{snapshot.get('dataset', {}).get('date_end', 'n/a')}. "
        f"Revenue ${dashboard.get('total_revenue', 0):,.2f}, "
        f"{dashboard.get('total_orders', 0):,} orders, "
        f"{dashboard.get('active_users', 0):,} customers, "
        f"AOV ${dashboard.get('average_order_value', 0):,.2f}. "
        f"Inventory health {dashboard.get('inventory_health_score', 0)}/100. "
        f"Top products: {'; '.join(product_lines) or 'none listed'}."
    )
    return snapshot, facts


def _retrieved_block(message: str, business_id: int) -> tuple[str, list[dict[str, Any]]]:
    kb = memory_system.retrieve(message, k=4, tags={"knowledge", "retail"})
    business_tag = f"business-{business_id}"
    # MemorySystem falls back to an unfiltered search when a tag has no hits,
    # so enforce business ownership after retrieval as well.
    docs = [item for item in memory_system.retrieve(message, k=10, tags={business_tag})
            if business_tag in item.get("tags", [])]
    results = kb + [item for item in docs if item.get("id") not in {row.get("id") for row in kb}]
    if not results:
        results = memory_system.retrieve(message, k=6)
    if not results:
        return "", []
    lines = []
    for item in results:
        snippet = str(item.get("content", "")).strip()[:500]
        title = item.get("title") or item.get("source") or "source"
        lines.append(f"- {title}: {snippet}")
    return "Retrieved context from this business's uploaded datasets and documents:\n" + "\n".join(lines), results


def _direct_data_answer(message: str, snapshot: dict[str, Any], retrieved: list[dict[str, Any]]) -> str | None:
    if not snapshot:
        return None
    dashboard = snapshot.get("dashboard", {})
    products = dashboard.get("top_products", [])
    text = message.lower()

    if any(term in text for term in ("top product", "best seller", "best-selling", "highest revenue product")):
        if not products:
            return "I do not have a ranked product list yet. Upload a sales CSV so I can rank SKUs."
        lines = "\n".join(
            f"{idx}. {item['name']} — ${item['revenue']:,.2f} from {item['units']:,} units"
            for idx, item in enumerate(products, start=1)
        )
        return (
            "Here are the strongest products in the current retail dataset:\n\n"
            f"{lines}\n\n"
            "If you want, I can turn this into a campaign, a sales attach plan, or a stocking list."
        )

    if any(term in text for term in ("how much revenue", "total revenue", "sales total", "what is revenue")):
        return (
            f"Tracked revenue is ${dashboard.get('total_revenue', 0):,.2f} "
            f"from {dashboard.get('total_orders', 0):,} orders. "
            f"Average order value is ${dashboard.get('average_order_value', 0):,.2f}, "
            f"and month-over-month change is {dashboard.get('revenue_change_pct', 0):+.2f}%."
        )

    if any(term in text for term in ("how many customer", "active customer", "customer count")):
        return (
            f"There are {dashboard.get('active_users', 0):,} customers in the dataset, "
            f"across {dashboard.get('total_orders', 0):,} orders."
        )

    if retrieved and any(term in text for term in ("this file", "uploaded", "document", "dataset", "what does", "summarize")):
        snippets = []
        for item in retrieved[:4]:
            snippets.append(f"**{item.get('title', 'Document')}**\n{str(item.get('content', ''))[:450]}")
        return (
            "I used the uploaded file and indexed documents to answer:\n\n"
            + "\n\n".join(snippets)
        )
    return None


def answer_chat(message: str, history: str = "", business_id: int = 1) -> dict[str, Any]:
    agent_id = route_agent(message)
    definition = AGENT_DEFINITIONS.get(agent_id, {})
    snapshot, facts = _snapshot_facts()
    retrieved_text, retrieved = _retrieved_block(message, business_id)
    # Uploaded business material is authoritative for this business. Use the
    # bundled retail snapshot only when no business uploads exist.
    has_business_uploads = any(
        f"business-{business_id}" in item.get("tags", []) for item in memory_system.metadata
    )
    if has_business_uploads:
        snapshot, facts = {}, "Use the retrieved material from this business's uploaded datasets and documents."
        direct = None
    else:
        direct = _direct_data_answer(message, snapshot, retrieved)

    data_instruction = (
        "Use the business's uploaded data and documents as the source of truth. "
        "State when the retrieved material does not contain the answer. "
        if has_business_uploads else
        "Use the retail transaction knowledge base. Line value = Quantity × UnitPrice. "
    )
    prompt = (
        f"You are the AutoBiz {definition.get('role', 'business advisor')}. "
        f"{_agent_voice_prompt(agent_id)}\n"
        f"{data_instruction}"
        "Recorded value is not profit. Invoice count uses distinct InvoiceNo.\n"
        f"Answer the user's question directly. Be human, specific, and formatted.\n"
        f"Business facts:\n{facts}\n\n"
        f"{retrieved_text}\n\n"
        f"{('Recent conversation:\n' + history) if history else ''}\n"
        f"User question: {message}\n"
        "If the question is about an uploaded file, quote that file. "
        "Do not invent SKUs, dates, or numbers that are not in the facts."
    )

    reply = None
    source = "dataset"
    if llm_available():
        reply = generate_text(prompt, temperature=0.5)
        if reply:
            source = "ai+dataset"

    if not reply:
        reply = direct or _local_agent_response(agent_id, message)

    return {
        "reply": reply.strip(),
        "agent": agent_id,
        "agent_name": definition.get("name", agent_id),
        "source": source,
        "used_documents": [item.get("title") or item.get("source") for item in retrieved[:4]],
    }
