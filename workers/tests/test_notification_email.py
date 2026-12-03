"""Notification email gating via Resend (unit tests)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from lib.notification_prefs import resolve_channel_pref
from lib.resend_mail import send_resend_email


def test_resolve_channel_pref_defaults_email_for_high_match() -> None:
    assert resolve_channel_pref({}, "high_match", "email") is True


def test_resolve_channel_pref_user_can_disable_email() -> None:
    prefs = {"high_match": {"email": False, "inApp": True}}
    assert resolve_channel_pref(prefs, "high_match", "email") is False


@patch("lib.resend_mail.httpx.post")
def test_send_resend_email_calls_api(mock_post: MagicMock) -> None:
    mock_post.return_value = MagicMock(status_code=200)
    with patch("lib.resend_mail.settings") as st:
        st.resend_api_key = "re_test"
        st.email_from = "noreply@example.com"
        ok = send_resend_email(
            to="user@example.com",
            subject="High match found",
            text="Backend role scored 92",
        )
    assert ok is True
    mock_post.assert_called_once()