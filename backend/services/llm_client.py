from __future__ import annotations

import os
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_MODELS = [
    os.getenv("GEMINI_MODEL", "gemini-2.0-flash").replace("gemini/", "").strip() or "gemini-2.0-flash",
    "gemini-2.0-flash",
    "gemini-flash-latest",
    "gemini-1.5-flash",
]
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()


def llm_available() -> bool:
    return bool(GEMINI_API_KEY or GROQ_API_KEY)


def generate_text(prompt: str, temperature: float = 0.6, max_tokens: int = 900) -> str | None:
    """Call Gemini, then Groq. Returns None if no provider is configured or all fail."""
    errors: list[str] = []
    if GEMINI_API_KEY:
        text, error = _call_gemini(prompt, temperature, max_tokens)
        if text:
            return text
        if error:
            errors.append(error)
    if GROQ_API_KEY:
        text, error = _call_groq(prompt, temperature, max_tokens)
        if text:
            return text
        if error:
            errors.append(error)
    if errors:
        print(f"[llm_client] providers failed: {' | '.join(errors)}")
    return None


def _call_gemini(prompt: str, temperature: float, max_tokens: int) -> tuple[str | None, str | None]:
    last_error = None
    seen: set[str] = set()
    for model in GEMINI_MODELS:
        if model in seen:
            continue
        seen.add(model)
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={GEMINI_API_KEY}"
        )
        payload: dict[str, Any] = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        try:
            response = requests.post(url, json=payload, timeout=45)
            if response.status_code >= 400:
                last_error = f"gemini {model}: {response.status_code} {response.text[:180]}"
                continue
            data = response.json()
            parts = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [])
            )
            text = "".join(str(part.get("text", "")) for part in parts).strip()
            if text:
                return text, None
            last_error = f"gemini {model}: empty response"
        except Exception as exc:
            last_error = f"gemini {model}: {exc}"
    return None, last_error


def _call_groq(prompt: str, temperature: float, max_tokens: int) -> tuple[str | None, str | None]:
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": GROQ_MODEL,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful business analyst. Write clear, human answers. Use short paragraphs and bullets. Do not invent data that is not in the provided context.",
                    },
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=45,
        )
        if response.status_code >= 400:
            return None, f"groq: {response.status_code} {response.text[:180]}"
        data = response.json()
        text = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        return (text or None, None if text else "groq: empty response")
    except Exception as exc:
        return None, f"groq: {exc}"
