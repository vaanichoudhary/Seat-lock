"""Email content. HTML uses inline styles and tables for mail-client compatibility."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html import escape

from app.services.email import Email

IST = timezone(timedelta(hours=5, minutes=30), "IST")
BRAND = "#9333ea"


def _when(dt: datetime) -> str:
    # "Sat, 5 Dec 2026 · 7:00 PM IST"
    t = dt.astimezone(IST)
    hour = t.hour % 12 or 12
    return f"{t:%a}, {t.day} {t:%b %Y} · {hour}:{t:%M %p} IST"


def _money(amount: Decimal) -> str:
    # ₹1,500 for whole rupees, ₹1,499.50 otherwise
    return f"₹{amount:,.0f}" if amount == amount.to_integral() else f"₹{amount:,.2f}"


def booking_confirmed_email(
    *, to: str, username: str, booking_id: int, event_name: str, starts_at: datetime,
    seats: list[str], total: Decimal, booking_url: str,
) -> Email:
    when = _when(starts_at)
    seat_list = ", ".join(seats)

    text = (
        f"Hi {username},\n\n"
        f"You're going to {event_name}!\n\n"
        f"When:    {when}\n"
        f"Seats:   {seat_list}\n"
        f"Total:   {_money(total)}\n"
        f"Booking: #{booking_id}\n\n"
        f"Show booking #{booking_id} at the entry gate.\n"
        f"View your ticket: {booking_url}\n\n"
        f"- Seat Lock"
    )

    # user-supplied values must be escaped before going into HTML
    e_name, e_user = escape(event_name), escape(username)
    rows = "".join(
        f'<tr><td style="padding:6px 0;color:#6b7280">{label}</td>'
        f'<td style="padding:6px 0;text-align:right;font-weight:600;color:#111827">{escape(value)}</td></tr>'
        for label, value in [
            ("When", when), ("Seats", seat_list), ("Tickets", str(len(seats))), ("Booking ID", f"#{booking_id}"),
        ]
    )

    html = f"""\
<!doctype html>
<html><body style="margin:0;padding:0;background:#f4f4f8;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f8;padding:32px 12px">
<tr><td align="center">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb">
    <tr><td style="background:{BRAND};padding:20px 28px;color:#ffffff;font-size:20px;font-weight:bold">
      &#127903; Seat<span style="color:#fbcfe8">Lock</span>
    </td></tr>
    <tr><td style="padding:28px">
      <p style="margin:0 0 4px;color:#16a34a;font-size:12px;font-weight:bold;letter-spacing:1px">&#10003; BOOKING CONFIRMED</p>
      <h1 style="margin:0 0 8px;font-size:24px;color:#111827">You're going to {e_name}!</h1>
      <p style="margin:0 0 20px;color:#6b7280">Hi {e_user}, your payment went through and your seats are locked in.</p>

      <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
             style="border-top:2px dashed #e5e7eb;border-bottom:2px dashed #e5e7eb;padding:8px 0;font-size:14px">
        {rows}
      </table>

      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:12px;font-size:18px">
        <tr><td style="font-weight:bold;color:#111827">Total paid</td>
            <td style="text-align:right;font-weight:bold;color:#111827">{_money(total)}</td></tr>
      </table>

      <p style="margin:28px 0 8px;text-align:center">
        <a href="{escape(booking_url)}" style="display:inline-block;background:{BRAND};color:#ffffff;
           text-decoration:none;font-weight:bold;padding:12px 28px;border-radius:10px">View your ticket</a>
      </p>
      <p style="margin:0;text-align:center;color:#9ca3af;font-size:12px">Show booking #{booking_id} at the entry gate.</p>
    </td></tr>
  </table>
  <p style="color:#9ca3af;font-size:12px;margin-top:16px">Seat Lock · you got this because you booked tickets.</p>
</td></tr>
</table>
</body></html>"""

    return Email(to=to, subject=f"Confirmed: {event_name} · booking #{booking_id}", text=text, html=html)


def welcome_email(*, to: str, username: str, events_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"Welcome to Seat Lock! Your account is ready.\n\n"
        f"Pick a show, choose your seats and they're held for you for a few minutes\n"
        f"while you pay, so nobody else can grab them.\n\n"
        f"Browse events: {events_url}\n\n"
        f"- Seat Lock"
    )
    e_user = escape(username)
    html = f"""\
<!doctype html>
<html><body style="margin:0;padding:0;background:#f4f4f8;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f8;padding:32px 12px">
<tr><td align="center">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb">
    <tr><td style="background:{BRAND};padding:20px 28px;color:#ffffff;font-size:20px;font-weight:bold">
      &#127903; Seat<span style="color:#fbcfe8">Lock</span>
    </td></tr>
    <tr><td style="padding:28px">
      <h1 style="margin:0 0 8px;font-size:24px;color:#111827">Welcome, {e_user}!</h1>
      <p style="margin:0 0 20px;color:#6b7280;line-height:1.5">
        Your account is ready. Pick a show, choose your seats, and they're held for you
        for a few minutes while you pay, so nobody else can grab them.
      </p>
      <p style="margin:28px 0 8px;text-align:center">
        <a href="{escape(events_url)}" style="display:inline-block;background:{BRAND};color:#ffffff;
           text-decoration:none;font-weight:bold;padding:12px 28px;border-radius:10px">Browse events</a>
      </p>
    </td></tr>
  </table>
  <p style="color:#9ca3af;font-size:12px;margin-top:16px">Seat Lock · you got this because you signed up.</p>
</td></tr>
</table>
</body></html>"""
    return Email(to=to, subject="Welcome to Seat Lock", text=text, html=html)


def _simple_email_html(*, heading: str, body_html: str, button_text: str, button_url: str, footer: str) -> str:
    return f"""\
<!doctype html>
<html><body style="margin:0;padding:0;background:#f4f4f8;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f8;padding:32px 12px">
<tr><td align="center">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb">
    <tr><td style="background:{BRAND};padding:20px 28px;color:#ffffff;font-size:20px;font-weight:bold">
      &#127903; Seat<span style="color:#fbcfe8">Lock</span>
    </td></tr>
    <tr><td style="padding:28px">
      <h1 style="margin:0 0 8px;font-size:24px;color:#111827">{heading}</h1>
      {body_html}
      <p style="margin:28px 0 8px;text-align:center">
        <a href="{escape(button_url)}" style="display:inline-block;background:{BRAND};color:#ffffff;
           text-decoration:none;font-weight:bold;padding:12px 28px;border-radius:10px">{button_text}</a>
      </p>
    </td></tr>
  </table>
  <p style="color:#9ca3af;font-size:12px;margin-top:16px">{footer}</p>
</td></tr>
</table>
</body></html>"""


def organizer_approved_email(*, to: str, username: str, organization_name: str, host_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"Good news: your organizer application for {organization_name} is approved.\n"
        f"You can now create events and sell tickets on Seat Lock.\n\n"
        f"Create your first event: {host_url}\n\n"
        f"- Seat Lock"
    )
    html = _simple_email_html(
        heading=f"You're approved, {escape(username)}!",
        body_html=(
            f'<p style="margin:0 0 20px;color:#6b7280;line-height:1.5">'
            f"Your organizer application for <b>{escape(organization_name)}</b> is approved. "
            f"You can now create events and sell tickets on Seat Lock.</p>"
        ),
        button_text="Create your first event",
        button_url=host_url,
        footer="Seat Lock · you got this because you applied to host events.",
    )
    return Email(to=to, subject="You can now host events on Seat Lock", text=text, html=html)


def organizer_rejected_email(*, to: str, username: str, organization_name: str, reason: str, apply_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"We couldn't approve your organizer application for {organization_name} this time.\n\n"
        f"Reason: {reason}\n\n"
        f"You can fix this and apply again: {apply_url}\n\n"
        f"- Seat Lock"
    )
    html = _simple_email_html(
        heading="About your organizer application",
        body_html=(
            f'<p style="margin:0 0 16px;color:#6b7280;line-height:1.5">'
            f"Hi {escape(username)}, we couldn't approve your application for "
            f"<b>{escape(organization_name)}</b> this time.</p>"
            f'<p style="margin:0 0 20px;padding:12px 16px;background:#fef2f2;border-radius:10px;color:#991b1b">'
            f"<b>Reason:</b> {escape(reason)}</p>"
            f'<p style="margin:0;color:#6b7280;line-height:1.5">You can update your details and apply again.</p>'
        ),
        button_text="Apply again",
        button_url=apply_url,
        footer="Seat Lock · you got this because you applied to host events.",
    )
    return Email(to=to, subject="Update on your Seat Lock organizer application", text=text, html=html)
