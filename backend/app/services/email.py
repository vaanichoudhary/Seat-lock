"""Email delivery. The transport is chosen by EMAIL_BACKEND: console, smtp or brevo."""
import asyncio
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr

import httpx

from app.core.config import settings

logger = logging.getLogger("seatlock.email")


@dataclass
class Email:
    to: str
    subject: str
    text: str
    html: str


async def send_email(email: Email) -> None:
    if settings.email_backend == "console":
        logger.info("(console email, not sent) to=%s subject=%r", email.to, email.subject)
        return

    if settings.email_backend == "smtp":
        # smtplib is blocking; keep it off the event loop
        await asyncio.to_thread(_send_smtp, email)
        return

    if settings.email_backend == "brevo":
        await _send_brevo(email)
        return

    raise ValueError(f"unknown email_backend {settings.email_backend!r}")


BREVO_URL = "https://api.brevo.com/v3/smtp/email"


async def _send_brevo(email: Email) -> None:
    # HTTP API rather than SMTP: most PaaS hosts block outbound SMTP ports
    if not settings.brevo_api_key:
        raise RuntimeError("EMAIL_BACKEND=brevo but BREVO_API_KEY is not set")

    name, address = parseaddr(settings.email_from)
    payload = {
        "sender": {"name": name or "Seat Lock", "email": address},
        "to": [{"email": email.to}],
        "subject": email.subject,
        "htmlContent": email.html,
        "textContent": email.text,
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(BREVO_URL, json=payload, headers={"api-key": settings.brevo_api_key})
    if r.status_code >= 400:
        # raising lets the outbox record the failure and retry
        raise RuntimeError(f"Brevo rejected the email ({r.status_code}): {r.text[:300]}")


def _send_smtp(email: Email) -> None:
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = email.to
    msg["Subject"] = email.subject
    msg.set_content(email.text)
    msg.add_alternative(email.html, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.send_message(msg)
