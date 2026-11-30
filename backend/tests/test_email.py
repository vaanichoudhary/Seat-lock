from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.core.config import settings
from app.services import email as email_module
from app.services.email import send_email
from app.services.email_templates import booking_confirmed_email, welcome_email


def make(event_name="Neon Nights Live", username="alice"):
    return booking_confirmed_email(
        to="alice@example.com", username=username, booking_id=12, event_name=event_name,
        starts_at=datetime(2026, 12, 5, 13, 30, tzinfo=timezone.utc),  # 7:00 PM IST
        seats=["A1", "A2"], total=Decimal("2998.00"), booking_url="http://localhost:5173/bookings/12",
    )


def test_confirmation_email_has_the_booking_details():
    mail = make()
    assert mail.subject == "Your tickets are here: Neon Nights Live"
    for part in (mail.text, mail.html):
        assert "Sat, 5 Dec 2026 · 7:00 PM IST" in part
        assert "A1, A2" in part
        assert "₹2,998" in part
        assert "http://localhost:5173/bookings/12" in part
        assert "SL000012" in part   # the booking ID customers see


def test_names_typed_by_users_cannot_inject_html():
    mail = make(event_name='<script>alert("hi")</script>', username="<b>bob</b>")
    assert "<script>" not in mail.html and "<b>bob</b>" not in mail.html
    assert "&lt;script&gt;" in mail.html


async def test_smtp_backend_sends_text_and_html(monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert (host, port) == (settings.smtp_host, settings.smtp_port)
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            return False
        def send_message(self, msg):
            sent.append(msg)

    monkeypatch.setattr(settings, "email_backend", "smtp")
    monkeypatch.setattr(email_module.smtplib, "SMTP", FakeSMTP)

    await send_email(make())

    assert len(sent) == 1
    msg = sent[0]
    assert msg["To"] == "alice@example.com"
    assert msg["From"] == settings.email_from
    assert [part.get_content_type() for part in msg.iter_parts()] == ["text/plain", "text/html"]


async def test_brevo_backend_posts_to_the_api(monkeypatch):
    calls = []

    class FakeResponse:
        status_code = 201
        text = '{"messageId": "x"}'

    class FakeClient:
        def __init__(self, timeout):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *exc):
            return False
        async def post(self, url, json, headers):
            calls.append((url, json, headers))
            return FakeResponse()

    monkeypatch.setattr(settings, "email_backend", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "test-key")
    monkeypatch.setattr(settings, "email_from", "Seat Lock <me@example.com>")
    monkeypatch.setattr(email_module.httpx, "AsyncClient", FakeClient)

    await send_email(make())

    url, body, headers = calls[0]
    assert url == email_module.BREVO_URL
    assert headers == {"api-key": "test-key"}
    assert body["sender"] == {"name": "Seat Lock", "email": "me@example.com"}
    assert body["to"] == [{"email": "alice@example.com"}]
    assert "A1, A2" in body["htmlContent"] and "A1, A2" in body["textContent"]


async def test_brevo_error_raises_so_the_outbox_retries(monkeypatch):
    class FakeResponse:
        status_code = 401
        text = "Key not found"

    class FakeClient:
        def __init__(self, timeout):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *exc):
            return False
        async def post(self, url, json, headers):
            return FakeResponse()

    monkeypatch.setattr(settings, "email_backend", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "bad-key")
    monkeypatch.setattr(email_module.httpx, "AsyncClient", FakeClient)

    with pytest.raises(RuntimeError, match="401"):
        await send_email(make())


def test_welcome_email_escapes_the_username():
    mail = welcome_email(to="a@b.com", username="<i>eve</i>", events_url="https://seatlock.app")
    assert mail.subject == "Welcome to Seat Lock"
    assert "<i>eve</i>" not in mail.html and "&lt;i&gt;eve&lt;/i&gt;" in mail.html
    assert "https://seatlock.app" in mail.text
