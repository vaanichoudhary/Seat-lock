"""Sending email. The ONLY file that knows HOW an email leaves the app.

Everyone else just calls `await send_email(...)`. Which way it is sent depends on
`email_backend` in .env, so switching to a real provider later (Brevo) means
adding one more branch here, and nothing else in the app changes.
"""
import asyncio
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("seatlock.email")


@dataclass
class Email:
    to: str
    subject: str
    text: str   # plain-text version: for old mail apps, and spam filters like having one
    html: str   # the nice-looking version


async def send_email(email: Email) -> None:
    if settings.email_backend == "console":
        # nothing is sent; just show that we would have sent it
        logger.info("(console email, not sent) to=%s subject=%r", email.to, email.subject)
        return

    if settings.email_backend == "smtp":
        # smtplib is not async: it waits for the mail server. Running it in a thread
        # stops that wait from freezing the whole server (and every user's request).
        await asyncio.to_thread(_send_smtp, email)
        return

    raise ValueError(f"unknown email_backend {settings.email_backend!r}")


def _send_smtp(email: Email) -> None:
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = email.to
    msg["Subject"] = email.subject
    msg.set_content(email.text)                     # part 1: plain text
    msg.add_alternative(email.html, subtype="html")  # part 2: HTML (mail apps show this one)

    # timeout: if the mail server doesn't answer in 10s, fail. The outbox will retry later.
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.send_message(msg)
