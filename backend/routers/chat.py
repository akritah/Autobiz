from datetime import datetime, timezone
import json
import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from services.chat_engine import answer_chat

router = APIRouter()

conversation_store: dict[str, list[dict]] = {}


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    business_id: int = 1


def _stringify_reply(raw_reply) -> tuple[str, dict | None]:
    structured_response = None

    if isinstance(raw_reply, tuple):
        text_part = raw_reply[0] if len(raw_reply) > 0 else ""
        meta_part = raw_reply[1] if len(raw_reply) > 1 else None
        if isinstance(meta_part, dict):
            structured_response = meta_part
        return str(text_part), structured_response

    if isinstance(raw_reply, dict):
        structured_response = raw_reply
        for key in ("reply", "overall_summary", "executive_summary", "result", "response"):
            value = raw_reply.get(key)
            if isinstance(value, str) and value.strip():
                return value, structured_response
        return json.dumps(raw_reply, indent=2, ensure_ascii=True), structured_response

    return str(raw_reply), structured_response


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

    structured_response = None
    agent_id = "ceo_agent"
    try:
        raw_reply = answer_chat(body.message, history=context, business_id=body.business_id)
        reply, structured_response = _stringify_reply(raw_reply)
        agent_id = raw_reply.get("agent", agent_id) if isinstance(raw_reply, dict) else agent_id
        status = "success"
    except Exception as e:
        reply = f"I could not finish that answer just now: {str(e)}"
        status = "error"

    reply_ts = datetime.now(timezone.utc).isoformat()
    conversation_store[conversation_id].append(
        {
            "role": "assistant",
            "content": reply,
            "timestamp": reply_ts,
            "agent": agent_id,
        }
    )

    return {
        "reply": reply,
        "response": reply,
        "conversation_id": conversation_id,
        "timestamp": reply_ts,
        "status": status,
        "agent": agent_id,
        "structured_response": structured_response,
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
