"""Tests for email_service — focuses on the dev fallback path."""

import importlib
import sys


def _reload_email_service():
    """Re-import email_service so module-level os.getenv picks up monkeypatched env."""
    if "email_service" in sys.modules:
        del sys.modules["email_service"]
    return importlib.import_module("email_service")


def test_fallback_when_no_api_key_logs_warning_and_prints(monkeypatch, caplog, capsys):
    """When RESEND_API_KEY is absent, a warning is logged and body is printed to stdout."""
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    email_service = _reload_email_service()

    import logging
    with caplog.at_level(logging.WARNING, logger="email_service"):
        email_service.send_transactional(
            to="test@example.com",
            subject="Teste",
            html="<p>Olá</p>",
            text="Olá",
        )

    assert any("RESEND_API_KEY" in r.message for r in caplog.records)
    captured = capsys.readouterr()
    assert "test@example.com" in captured.out
    assert "Teste" in captured.out
    assert "Olá" in captured.out


def test_fallback_does_not_call_resend(monkeypatch):
    """Resend SDK must not be imported or called when RESEND_API_KEY is unset."""
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    email_service = _reload_email_service()

    # Ensure resend is not in sys.modules after a fallback send
    email_service.send_transactional("a@b.com", "S", "<p>H</p>", "H")
    assert "resend" not in sys.modules


def test_invitation_template_contains_accept_url(monkeypatch):
    monkeypatch.setenv("APP_URL", "https://app.auris.ai")
    email_service = _reload_email_service()

    html, text = email_service.invitation_email("tok123", "analyst")

    assert "https://app.auris.ai/accept-invite?token=tok123" in html
    assert "https://app.auris.ai/accept-invite?token=tok123" in text
    assert "Analista" in html


def test_password_reset_template_contains_reset_url(monkeypatch):
    monkeypatch.setenv("APP_URL", "https://app.auris.ai")
    email_service = _reload_email_service()

    html, text = email_service.password_reset_email("resetok456")

    assert "https://app.auris.ai/reset-password?token=resetok456" in html
    assert "https://app.auris.ai/reset-password?token=resetok456" in text
