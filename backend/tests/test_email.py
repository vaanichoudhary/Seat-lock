from datetime import datetime, timezone
from decimal import Decimal

from app.core.config import settings
from app.services import email as email_module
from app.services.email import send_email
from app.services.email_templates import booking_confirmed_email


def make(event_name="Neon Nights Live", username="alice"):
    return booking_confirmed_email(
        to="alice@example.com", username=username, booking_id=12, event_name=event_name,
        starts_at=datetime(2026, 12, 5, 13, 30, tzinfo=timezone.utc),   # = 7:00 PM in India
        seats=["A1", "A2"], total=Decimal("2998.00"), booking_url="http://localhost:5173/bookings/12",
    )


def test_confirmation_email_has_the_booking_details():
    mail = make()
    assert mail.subject == "Confirmed: Neon Nights Live · booking #12"
    for part in (mail.text, mail.html):
        assert "Sat, 5 Dec 2026 · 7:00 PM IST" in part
        assert "A1, A2" in part
        assert "₹2,998" in part
        assert "http://localhost:5173/bookings/12" in part


def test_names_typed_by_users_cannot_inject_html():
    mail = make(event_name='<script>alert("hi")</script>', username="<b>bob</b>")
    assert "<script>" not in mail.html and "<b>bob</b>" not in mail.html
    assert "&lt;script&gt;" in mail.html


async def test_smtp_backend_sends_text_and_html(monkeypatch):
    sent = []

    class FakeSMTP:   # stands in for a real mail server and remembers what it got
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
