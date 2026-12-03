"""Minimal Resend client for workers — never logs recipient or body (HG-8)."""

from __future__ import annotations

import logging

import httpx

from config import settings

logger = logging.getLogger(__name__)


def send_resend_email(*, to: str, subject: str, text: str) -> bool:
    """Send one transactional email. Returns True when accepted by Resend."""
    key = (settings.resend_api_key or "").strip()
    to_addr = (to or "").strip()
    if not key or not to_addr:
        logger.info(
            "resend_skipped reason=%s subject_len=%s",
            "no_key" if not key else "no_recipient",
            len(subject),
        )
        return False
    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "authorization": f"Bearer {key}",
                "content-type": "application/json",
            },
            json={
                "from": settings.email_from,
                "to": [to_addr],
                "subject": subject,
                "text": text,
            },
            timeout=10.0,
        )
        if response.status_code >= 400:
            logger.warning(
                "resend_failed status=%s subject_len=%s",
                response.status_code,
                len(subject),
            )
            return False
        logger.info("resend_ok subject_len=%s", len(subject))
        return True
    except httpx.HTTPError:
        logger.warning("resend_failed reason=http_error subject_len=%s", len(subject))
        return False