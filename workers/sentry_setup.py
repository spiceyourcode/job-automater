"""Sentry for Celery workers and beat. No-ops when SENTRY_WORKER_DSN is empty."""
from __future__ import annotations

import logging
import os
import re

import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.logging import LoggingIntegration

from config import settings

_PII_HINT = re.compile(
    r"\b(body_text|tailored_cv|cover_letter|password|authorization|bearer\s+[a-z0-9._-]+)\b",
    re.IGNORECASE,
)
_initialized = False


def _scrub(value: object) -> object:
    if isinstance(value, dict):
        return {key: "[redacted]" if _PII_HINT.search(str(key)) else _scrub(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    if isinstance(value, str) and _PII_HINT.search(value):
        return "[redacted]"
    return value


def _before_send(event: dict, _hint: dict) -> dict:
    request = event.get("request")
    if isinstance(request, dict):
        for key in ("cookies", "headers", "data", "query_string"):
            request.pop(key, None)
    user = event.get("user")
    if isinstance(user, dict):
        for key in ("email", "ip_address", "username"):
            user.pop(key, None)
    if "extra" in event:
        event["extra"] = _scrub(event["extra"])
    breadcrumbs = event.get("breadcrumbs")
    if isinstance(breadcrumbs, dict):
        values = breadcrumbs.get("values")
        if isinstance(values, list):
            breadcrumbs["values"] = _scrub(values)
    return event


def _before_send_log(log: object, _hint: dict) -> object:
    body = log.get("body") if isinstance(log, dict) else getattr(log, "body", None)
    if isinstance(body, str) and _PII_HINT.search(body):
        if isinstance(log, dict):
            log["body"] = "[redacted]"
        else:
            try:
                setattr(log, "body", "[redacted]")
            except Exception:
                return None
    return log


def init_sentry(**_kwargs: object) -> None:
    global _initialized
    if _initialized or not settings.sentry_worker_dsn:
        return
    sample_rate = 0.1 if settings.node_env == "production" else 1.0
    sentry_sdk.init(
        dsn=settings.sentry_worker_dsn,
        environment=settings.node_env,
        release=os.environ.get("SENTRY_RELEASE") or None,
        traces_sample_rate=sample_rate,
        profile_session_sample_rate=sample_rate,
        profile_lifecycle="trace",
        data_collection={
            "user_info": False,
            "cookies": False,
            "http_headers": False,
            "http_bodies": [],
            "url_query_params": False,
            "queues": False,
            "gen_ai": {"inputs": False, "outputs": False},
            "stack_frame_variables": False,
        },
        integrations=[
            CeleryIntegration(monitor_beat_tasks=True),
            LoggingIntegration(level=logging.WARNING, event_level=None),
        ],
        before_send=_before_send,
        before_send_log=_before_send_log,
        _experiments={"agent_setup_complete": True},
    )
    _initialized = True
