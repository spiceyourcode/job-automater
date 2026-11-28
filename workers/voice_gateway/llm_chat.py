"""Streaming chat for voice gateway — Gemini, Groq, OpenRouter, then OpenAI."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from typing import Any

import httpx

from config import settings
from voice_gateway.config import VOICE_LLM_MODEL, VOICE_LLM_PROVIDER
from voice_gateway.pipeline import PipelineError

logger = logging.getLogger(__name__)

_OPENAI_STREAM = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "qrok": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}

_DEFAULT_MODEL = {
    "openai": "gpt-4o-mini",
    "qrok": "llama-3.1-8b-instant",
    "google": "gemini-2.5-flash",
    "openrouter": "openrouter/free",
}

_PROVIDER_ORDER = ("google", "qrok", "openrouter", "openai")

_cooldown_until: dict[str, float] = {}


def _qrok_key() -> str:
    return (settings.qrok_api_key or settings.groq_api_key or "").strip()


def _openrouter_key() -> str:
    return (settings.openrouter_api_key or settings.open_router_api_key or "").strip()


def _api_key(provider: str) -> str:
    if provider == "openai":
        return (settings.openai_api_key or "").strip()
    if provider == "qrok":
        return _qrok_key()
    if provider == "google":
        return (settings.google_api_key or "").strip()
    if provider == "openrouter":
        return _openrouter_key()
    return ""


def _cooling(provider: str) -> bool:
    until = _cooldown_until.get(provider)
    if until is None:
        return False
    if time.monotonic() >= until:
        _cooldown_until.pop(provider, None)
        return False
    return True


def _mark_cooldown(provider: str, status: int | None) -> None:
    if status in (401, 402, 403, 429):
        _cooldown_until[provider] = time.monotonic() + (120 if status == 429 else 3600)


def _pick_providers() -> list[str]:
    if VOICE_LLM_PROVIDER and VOICE_LLM_PROVIDER != "auto":
        return [VOICE_LLM_PROVIDER]
    return [p for p in _PROVIDER_ORDER if _api_key(p) and not _cooling(p)]


def stream_chat_reply(history: list[dict[str, str]]) -> Iterator[str]:
    """Yield assistant text deltas; tries providers in order."""
    providers = _pick_providers()
    if not providers:
        raise PipelineError("llm_unavailable")
    last_err: Exception | None = None
    for provider in providers:
        try:
            if provider == "google":
                yield from _stream_google(history)
            else:
                yield from _stream_openai_compat(provider, history)
            logger.info("voice_llm provider=%s", provider)
            return
        except Exception as exc:
            last_err = exc
            status = None
            if isinstance(exc, httpx.HTTPStatusError):
                status = exc.response.status_code
            _mark_cooldown(provider, status)
            logger.warning("voice_llm_fail provider=%s err=%s", provider, type(exc).__name__)
    raise PipelineError("llm_unavailable") from last_err


def chat_reply(history: list[dict[str, str]]) -> str:
    return "".join(stream_chat_reply(history)).strip()[:400]


def _model_for(provider: str) -> str:
    if provider == "openrouter":
        configured = (settings.openrouter_model or "").strip()
        if configured:
            return configured
    if VOICE_LLM_MODEL and provider != "google":
        return VOICE_LLM_MODEL
    return _DEFAULT_MODEL[provider]


def _iter_sse_payloads(res: httpx.Response) -> Iterator[dict[str, Any]]:
    for line in res.iter_lines():
        if not line:
            continue
        raw = line.decode() if isinstance(line, bytes) else line
        if raw.startswith("data: "):
            raw = raw[6:]
        if raw.strip() == "[DONE]":
            break
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            yield payload


def _stream_openai_compat(
    provider: str,
    history: list[dict[str, str]],
) -> Iterator[str]:
    url = _OPENAI_STREAM[provider]
    key = _api_key(provider)
    if not key:
        raise PipelineError("llm_unavailable")
    body: dict[str, Any] = {
        "model": _model_for(provider),
        "messages": history,
        "stream": True,
        "temperature": 0.7,
        "max_tokens": 180,
    }
    headers = {"authorization": f"Bearer {key}", "content-type": "application/json"}
    if provider == "openrouter":
        headers["HTTP-Referer"] = "https://jobautomater.local"
        headers["X-Title"] = "Job Automater"
    with httpx.Client(timeout=120.0) as client:
        with client.stream("POST", url, headers=headers, json=body) as res:
            res.raise_for_status()
            for payload in _iter_sse_payloads(res):
                delta = payload.get("choices", [{}])[0].get("delta", {}).get("content") or ""
                if delta:
                    yield delta


def _stream_google(history: list[dict[str, str]]) -> Iterator[str]:
    key = _api_key("google")
    if not key:
        raise PipelineError("llm_unavailable")
    model = _DEFAULT_MODEL["google"]
    system = "\n".join(m["content"] for m in history if m["role"] == "system")
    contents = [
        {
            "role": "model" if m["role"] == "assistant" else "user",
            "parts": [{"text": m["content"]}],
        }
        for m in history
        if m["role"] != "system"
    ]
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:streamGenerateContent?alt=sse"
    )
    body: dict[str, Any] = {
        "contents": contents or [{"role": "user", "parts": [{"text": "Hello"}]}],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 180,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    with httpx.Client(timeout=120.0) as client:
        with client.stream(
            "POST",
            url,
            headers={"content-type": "application/json", "x-goog-api-key": key},
            json=body,
        ) as res:
            res.raise_for_status()
            for payload in _iter_sse_payloads(res):
                candidates = payload.get("candidates") or []
                if not candidates:
                    continue
                parts = (candidates[0].get("content") or {}).get("parts") or []
                for part in parts:
                    text = part.get("text") or ""
                    if text:
                        yield text
