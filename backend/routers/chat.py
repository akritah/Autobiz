from datetime import datetime, timezone
import uuid
from fastapi import APIRouter
from pydantic import BaseModel
from services.crew import run_agent_task

router = APIRouter()

# In-memory conversation store for local/runtime chat sessions.
conversation_store: dict[str, list[dict]] = {}


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


@router.post("")
async def chat(body: ChatRequest):
    conversation_id = body.conversation_id or str(uuid.uuid4())

    if conversation_id not in conversation_store:
        conversation_store[conversation_id] = []

    now_ts = datetime.now(timezone.utc).isoformat()
    conversation_store[conversation_id].append(
        {
            "role": "user",
            "content": body.message,
            "timestamp": now_ts,
        }
    )

    history = conversation_store[conversation_id]
    context = ""
    if len(history) > 1:
        prev = history[-3:-1]
        context = "Previous context: " + " | ".join(
            f"{m['role']}: {m['content'][:100]}" for m in prev
        )

    prompt = f"{context}\n\nUser question: {body.message}" if context else body.message

    try:
        reply = run_agent_task("ceo_agent", prompt)
        status = "success"
    except Exception as e:
        reply = f"Agent temporarily unavailable: {str(e)}"
        status = "error"

    reply_ts = datetime.now(timezone.utc).isoformat()
    conversation_store[conversation_id].append(
        {
            "role": "assistant",
            "content": reply,
            "timestamp": reply_ts,
        }
    )

    return {
        "reply": reply,
        "response": reply,
        "conversation_id": conversation_id,
        "timestamp": reply_ts,
        "status": status,
        "agent": "ceo_agent",
    }


@router.get("/conversations")
async def conversations():
    return [
        {
            "id": conv_id,
            "preview": msgs[0]["content"][:80] if msgs else "",
            "message_count": len(msgs),
            "last_updated": msgs[-1]["timestamp"] if msgs else None,
        }
        for conv_id, msgs in conversation_store.items()
    ]


@router.get("/conversations/{conversation_id}")
async def conversation_detail(conversation_id: str):
    msgs = conversation_store.get(conversation_id, [])
    return {
        "id": conversation_id,
        "messages": msgs,
    }
