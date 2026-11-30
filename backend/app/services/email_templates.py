"""Email content.

Mail apps (Gmail, Outlook...) ignore modern CSS, so every email here uses
<table> layouts and inline style="..." attributes. Anything a user typed
(names, event titles, reasons) goes through escape() before it enters HTML.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html import escape

from app.services.email import Email

IST = timezone(timedelta(hours=5, minutes=30), "IST")

BRAND = "#7c3aed"
INK = "#111827"
MUTED = "#6b7280"
LINE = "#e5e7eb"
SOFT = "#f9fafb"
FONT = "'Helvetica Neue',Helvetica,Arial,sans-serif"


# ---------- small helpers ----------
def booking_ref(booking_id: int) -> str:
    """The code customers see: booking 12 -> SL000012."""
    return f"SL{booking_id:06d}"


def _when(dt: datetime) -> str:
    # "Sat, 5 Dec 2026 · 7:00 PM IST"
    t = dt.astimezone(IST)
    hour = t.hour % 12 or 12
    return f"{t:%a}, {t.day} {t:%b %Y} · {hour}:{t:%M %p} IST"


def _money(amount: Decimal) -> str:
    # ₹1,500 for whole rupees, ₹1,499.50 otherwise
    return f"₹{amount:,.0f}" if amount == amount.to_integral() else f"₹{amount:,.2f}"


def _button(text: str, url: str) -> str:
    return (
        f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 auto"><tr>'
        f'<td style="background:{BRAND};border-radius:10px">'
        f'<a href="{escape(url)}" style="display:inline-block;padding:14px 32px;font-family:{FONT};'
        f'font-size:15px;font-weight:bold;color:#ffffff;text-decoration:none">{escape(text)}</a>'
        f"</td></tr></table>"
    )


def _p(html: str, *, size: int = 15, color: str = MUTED, margin: str = "0 0 16px") -> str:
    return f'<p style="margin:{margin};font-family:{FONT};font-size:{size}px;line-height:1.6;color:{color}">{html}</p>'


def _eyebrow(text: str, color: str) -> str:
    return (f'<p style="margin:0 0 8px;font-family:{FONT};font-size:12px;font-weight:bold;'
            f'letter-spacing:1.5px;text-transform:uppercase;color:{color}">{text}</p>')


def _h1(html: str) -> str:
    return f'<h1 style="margin:0 0 12px;font-family:{FONT};font-size:26px;line-height:1.25;color:{INK}">{html}</h1>'


def _icon_rows(items: list[tuple[str, str, str]]) -> str:
    """A list of (icon, title, text) rows, used for features and next steps."""
    rows = "".join(
        f'<tr><td valign="top" style="width:44px;padding:0 0 18px">'
        f'<div style="width:32px;height:32px;line-height:32px;text-align:center;border-radius:8px;'
        f'background:#f3e8ff;font-size:16px">{icon}</div></td>'
        f'<td valign="top" style="padding:0 0 18px;font-family:{FONT}">'
        f'<div style="font-size:15px;font-weight:bold;color:{INK}">{title}</div>'
        f'<div style="font-size:14px;line-height:1.5;color:{MUTED}">{text}</div></td></tr>'
        for icon, title, text in items
    )
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table>'


def _layout(*, preheader: str, body: str, to: str, reason: str, hero_image: str | None = None,
            hero_alt: str = "") -> str:
    """The frame every email shares: logo header, optional photo, body, footer."""
    hero = (
        f'<tr><td><img src="{escape(hero_image)}" width="560" alt="{escape(hero_alt)}" '
        f'style="display:block;width:100%;max-width:560px;height:auto;border:0"></td></tr>'
        if hero_image else ""
    )
    year = datetime.now(IST).year
    return f"""\
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Seat Lock</title></head>
<body style="margin:0;padding:0;background:#f3f4f6">
<!-- preheader: the grey preview line shown next to the subject in the inbox -->
<div style="display:none;max-height:0;overflow:hidden;opacity:0;mso-hide:all">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f4f6;padding:32px 12px">
<tr><td align="center">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px">
    <tr><td style="padding:0 4px 20px">
      <table role="presentation" cellpadding="0" cellspacing="0"><tr>
        <td style="width:34px;height:34px;background:{BRAND};border-radius:9px;text-align:center;
                   font-family:{FONT};font-size:18px;font-weight:bold;color:#ffffff">S</td>
        <td style="padding-left:10px;font-family:{FONT};font-size:19px;font-weight:bold;color:{INK}">
          Seat <span style="color:{BRAND}">Lock</span></td>
      </tr></table>
    </td></tr>
  </table>

  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="max-width:560px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid {LINE}">
    {hero}
    <tr><td style="padding:32px">{body}</td></tr>
  </table>

  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px">
    <tr><td style="padding:24px 8px;text-align:center;font-family:{FONT};font-size:12px;line-height:1.6;color:#9ca3af">
      This email was sent to {escape(to)} {reason}.<br>
      &copy; {year} Seat Lock. All rights reserved.
    </td></tr>
  </table>
</td></tr>
</table>
</body></html>"""


# ---------- booking confirmed ----------
def booking_confirmed_email(
    *, to: str, username: str, booking_id: int, event_name: str, starts_at: datetime,
    seats: list[str], total: Decimal, booking_url: str, image_url: str | None = None,
) -> Email:
    ref = booking_ref(booking_id)
    when = _when(starts_at)
    seat_list = ", ".join(seats)
    count = len(seats)
    tickets = f"{count} ticket{'s' if count != 1 else ''}"

    text = (
        f"Booking successful\n"
        f"Your tickets are here!\n\n"
        f"Hi {username},\n"
        f"Thank you for booking with Seat Lock. Your payment was successful and your tickets are confirmed.\n\n"
        f"{event_name}\n"
        f"Date & time: {when}\n"
        f"Seats:       {seat_list}\n"
        f"Tickets:     {count}\n"
        f"Booking ID:  {ref}\n\n"
        f"Total paid:  {_money(total)}\n\n"
        f"View your tickets: {booking_url}\n\n"
        f"Before you go\n"
        f"- Show your booking ID ({ref}) at the entrance.\n"
        f"- Please arrive at least 30 minutes before the show starts.\n"
        f"- Carry a valid government-issued photo ID.\n\n"
        f"Enjoy the show!\n"
        f"Team Seat Lock"
    )

    def detail(label: str, value: str, big: bool = False) -> str:
        size = 18 if big else 15
        return (f'<div style="font-family:{FONT};font-size:11px;font-weight:bold;letter-spacing:1px;'
                f'text-transform:uppercase;color:#9ca3af;margin-bottom:4px">{label}</div>'
                f'<div style="font-family:{FONT};font-size:{size}px;font-weight:bold;color:{INK}">{value}</div>')

    ticket = f"""\
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
       style="border:1px solid {LINE};border-radius:12px;background:{SOFT};margin:8px 0 24px">
  <tr><td colspan="2" style="padding:20px 20px 16px;border-bottom:1px dashed #d1d5db">
    {detail("Event", escape(event_name), big=True)}</td></tr>
  <tr><td colspan="2" style="padding:16px 20px 0">{detail("Date &amp; time", escape(when))}</td></tr>
  <tr>
    <td style="padding:16px 20px 0;width:50%" valign="top">{detail("Seats", escape(seat_list))}</td>
    <td style="padding:16px 20px 0;width:50%" valign="top">{detail("Tickets", str(count))}</td>
  </tr>
  <tr><td colspan="2" style="padding:16px 20px 20px">{detail("Booking ID", ref)}</td></tr>
</table>"""

    summary = f"""\
<p style="margin:0 0 10px;font-family:{FONT};font-size:15px;font-weight:bold;color:{INK}">Payment summary</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-family:{FONT};font-size:14px">
  <tr><td style="padding:6px 0;color:{MUTED}">Tickets ({tickets})</td>
      <td style="padding:6px 0;text-align:right;color:{INK}">{_money(total)}</td></tr>
  <tr><td style="padding:12px 0 0;border-top:1px solid {LINE};font-size:16px;font-weight:bold;color:{INK}">Total paid</td>
      <td style="padding:12px 0 0;border-top:1px solid {LINE};text-align:right;font-size:16px;font-weight:bold;color:{INK}">
        {_money(total)}</td></tr>
</table>"""

    good_to_know = f"""\
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
       style="margin-top:28px;border-radius:12px;background:#faf5ff">
  <tr><td style="padding:18px 20px;font-family:{FONT};font-size:14px;line-height:1.7;color:#4b5563">
    <b style="color:{INK}">Before you go</b><br>
    &bull; Show your booking ID (<b>{ref}</b>) at the entrance.<br>
    &bull; Please arrive at least 30 minutes before the show starts.<br>
    &bull; Carry a valid government-issued photo ID.
  </td></tr>
</table>"""

    body = (
        _eyebrow("&#10003; Booking successful", "#16a34a")
        + _h1("Your tickets are here!")
        + _p(f"Hi {escape(username)}, thank you for booking with Seat Lock. "
             f"Your payment was successful and your tickets are confirmed.")
        + ticket
        + summary
        + f'<div style="height:28px"></div>'
        + _button("View tickets", booking_url)
        + good_to_know
        + _p("Enjoy the show!<br><b style='color:#111827'>Team Seat Lock</b>", margin="28px 0 0")
    )
    html = _layout(
        preheader=f"{tickets} for {event_name} · {when} · Booking ID {ref}",
        body=body, to=to, reason="because you made a booking on Seat Lock",
        hero_image=image_url, hero_alt=event_name,
    )
    return Email(to=to, subject=f"Your tickets are here: {event_name}", text=text, html=html)


# ---------- welcome ----------
def welcome_email(*, to: str, username: str, events_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"Welcome to Seat Lock! Your account has been created.\n\n"
        f"From live concerts to comedy nights, discover what's happening near you\n"
        f"and book your seats in just a few taps.\n\n"
        f"- Choose your exact seats from a live seat map\n"
        f"- Get instant confirmation, with tickets sent to your inbox\n"
        f"- Find all your bookings under My tickets\n\n"
        f"Explore events: {events_url}\n\n"
        f"See you at the show,\n"
        f"Team Seat Lock"
    )
    body = (
        _eyebrow("Welcome aboard", BRAND)
        + _h1(f"Welcome to Seat Lock, {escape(username)}!")
        + _p("Your account has been created. From live concerts to comedy nights, discover "
             "what's happening near you and book your seats in just a few taps.", margin="0 0 24px")
        + _icon_rows([
            ("&#127915;", "Choose your exact seats", "Pick the seats you want from a live seat map."),
            ("&#9889;", "Instant confirmation", "Your tickets land in your inbox the moment you pay."),
            ("&#128241;", "All your tickets in one place", "Find every booking under My tickets."),
        ])
        + f'<div style="height:12px"></div>'
        + _button("Explore events", events_url)
        + _p("See you at the show,<br><b style='color:#111827'>Team Seat Lock</b>", margin="28px 0 0")
    )
    html = _layout(preheader="Your account is ready. Discover concerts, comedy, theatre and more.",
                   body=body, to=to, reason="because you created a Seat Lock account")
    return Email(to=to, subject="Welcome to Seat Lock", text=text, html=html)


# ---------- organizer application decisions ----------
def organizer_approved_email(*, to: str, username: str, organization_name: str, host_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"Congratulations! Your organizer application for {organization_name} has been approved.\n"
        f"You can now create events, set up seating and start selling tickets on Seat Lock.\n\n"
        f"Getting started:\n"
        f"1. Create your event: add the name, date, time and ticket price.\n"
        f"2. Set up seating: choose the number of rows and seats per row.\n"
        f"3. Go live: your event appears on Seat Lock when ticket sales open.\n\n"
        f"Create your first event: {host_url}\n\n"
        f"Welcome aboard,\n"
        f"Team Seat Lock"
    )
    body = (
        _eyebrow("&#10003; Application approved", "#16a34a")
        + _h1(f"Welcome aboard, {escape(username)}!")
        + _p(f"Congratulations! Your organizer application for <b style='color:{INK}'>"
             f"{escape(organization_name)}</b> has been approved. You can now create events, "
             f"set up seating and start selling tickets on Seat Lock.", margin="0 0 24px")
        + _icon_rows([
            ("1", "Create your event", "Add the name, date, time and ticket price."),
            ("2", "Set up seating", "Choose the number of rows and seats per row."),
            ("3", "Go live", "Your event appears on Seat Lock as soon as ticket sales open."),
        ])
        + f'<div style="height:12px"></div>'
        + _button("Create your first event", host_url)
        + _p("Welcome aboard,<br><b style='color:#111827'>Team Seat Lock</b>", margin="28px 0 0")
    )
    html = _layout(preheader=f"{organization_name} can now host events and sell tickets on Seat Lock.",
                   body=body, to=to, reason="because you applied to host events on Seat Lock")
    return Email(to=to, subject="You're approved to host events on Seat Lock", text=text, html=html)


def organizer_rejected_email(*, to: str, username: str, organization_name: str, reason: str, apply_url: str) -> Email:
    text = (
        f"Hi {username},\n\n"
        f"Thank you for your interest in hosting events on Seat Lock.\n"
        f"After reviewing your application for {organization_name}, we're unable to approve it at this time.\n\n"
        f"Feedback from our team: {reason}\n\n"
        f"You're welcome to update your details and apply again: {apply_url}\n\n"
        f"Regards,\n"
        f"Team Seat Lock"
    )
    body = (
        _h1("Update on your organizer application")
        + _p(f"Hi {escape(username)}, thank you for your interest in hosting events on Seat Lock. "
             f"After reviewing your application for <b style='color:{INK}'>{escape(organization_name)}</b>, "
             f"we're unable to approve it at this time.")
        + f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:8px 0 20px">'
          f'<tr><td style="padding:16px 18px;border-left:4px solid #f59e0b;background:#fffbeb;border-radius:8px;'
          f'font-family:{FONT};font-size:14px;line-height:1.6;color:#78350f">'
          f'<b>Feedback from our team</b><br>{escape(reason)}</td></tr></table>'
        + _p("You're welcome to update your details and apply again. We review every application carefully.",
             margin="0 0 28px")
        + _button("Update application", apply_url)
        + _p("Regards,<br><b style='color:#111827'>Team Seat Lock</b>", margin="28px 0 0")
    )
    html = _layout(preheader="An update on your application to host events on Seat Lock.",
                   body=body, to=to, reason="because you applied to host events on Seat Lock")
    return Email(to=to, subject="Update on your organizer application", text=text, html=html)
