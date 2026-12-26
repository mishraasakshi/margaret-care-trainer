"""Talks to the Groq API. Everything about the AI provider lives in this file."""
import json
import os
import time

import httpx
from dotenv import load_dotenv

load_dotenv()

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.getenv("GROQ_MODEL_NAME", "openai/gpt-oss-120b")

# US dollars per 1 million tokens, from console.groq.com/docs/models on 23 Dec 2026.
PRICE_IN = 0.33
PRICE_OUT = 0.71
MAX_WAIT = 8   # longest rate-limit wait, in seconds, before telling the student


class LLMError(Exception):
    """Raised with a message that is safe to show to the student."""


def cost_usd(tokens_in, tokens_out):
    return tokens_in / 1_000_000 * PRICE_IN + tokens_out / 1_000_000 * PRICE_OUT


def _seconds(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 2.0


def ask(messages, schema, name, temperature=0.6, effort="low"):
    """Ask the model for an answer in a fixed JSON shape. Returns (data, tokens_in, tokens_out)."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise LLMError("No GROQ_API_KEY found. Add it to the .env file.")
    body = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
        "reasoning_effort": effort,
        "max_completion_tokens": 800 if effort == "low" else 2000,  # kept small to stay inside the rate limit
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": name, "strict": True, "schema": schema},
        },
    }
    for attempt in range(2):
        try:
            r = httpx.post(URL, json=body, timeout=30, headers={"Authorization": "Bearer " + key})
        except httpx.HTTPError:
            raise LLMError("Could not reach the AI service. Please try again.")
        wait = _seconds(r.headers.get("retry-after"))
        if r.status_code != 429 or attempt == 1 or wait > MAX_WAIT:
            break
        time.sleep(wait)   # a short rate limit: wait once, then try again
    if r.status_code == 429:
        raise LLMError("The AI service is busy (rate limit). Wait a few seconds and try again.")
    if r.status_code != 200:
        # Log the reason for the developer, but do not show it to the student.
        print("Groq error", r.status_code, r.text[:300])
        raise LLMError("The AI service returned an error (%s)." % r.status_code)
    try:
        payload = r.json()
        data = json.loads(payload["choices"][0]["message"]["content"])
        usage = payload.get("usage", {})
    except (ValueError, KeyError, IndexError, TypeError):
        raise LLMError("The AI service gave an unreadable answer. Please try again.")
    return data, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
