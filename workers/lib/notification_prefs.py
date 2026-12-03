"""Default notification channel prefs (keep in sync with api notification-preferences.ts)."""

from __future__ import annotations

from typing import Any

DEFAULT_NOTIFICATION_PREFS: dict[str, dict[str, bool]] = {
    "high_match": {"inApp": True, "email": True, "slack": False, "telegram": False},
    "interview_invitation": {
        "inApp": True,
        "email": True,
        "slack": False,
        "telegram": False,
    },
    "offer": {"inApp": True, "email": True, "slack": False, "telegram": False},
    "rejection": {"inApp": True, "email": False, "slack": False, "telegram": False},
    "docs_ready": {"inApp": True, "email": False, "slack": False, "telegram": False},
    "application_confirmation": {
        "inApp": True,
        "email": True,
        "slack": False,
        "telegram": False,
    },
    "submit_failed": {"inApp": True, "email": True, "slack": False, "telegram": False},
    "followup_reminder": {
        "inApp": True,
        "email": True,
        "slack": False,
        "telegram": False,
    },
    "weekly_digest": {"inApp": True, "email": True, "slack": False, "telegram": False},
    "security_login": {"inApp": True, "email": True, "slack": False, "telegram": False},
}


def resolve_channel_pref(
    stored_prefs: Any, type_: str, channel: str
) -> bool:
    """Merge stored JSON prefs with defaults for a notification type."""
    base = dict(DEFAULT_NOTIFICATION_PREFS.get(type_, {"inApp": True, "email": False}))
    if isinstance(stored_prefs, dict):
        override = stored_prefs.get(type_)
        if isinstance(override, dict):
            base.update({k: bool(v) for k, v in override.items() if k in base or channel in k})
    ch = base.get(channel)
    return bool(ch) if ch is not None else False