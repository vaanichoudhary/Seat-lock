"""Transactional outbox worker.

Delivery is at-least-once: a crash between sending and marking processed_at
causes a resend, so handlers must tolerate duplicates.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Booking, BookingSeat, Event, OrganizerApplication, OutboxEvent, Seat, User
from app.services.email import send_email
from app.services.email_templates import (
    booking_confirmed_email, organizer_approved_email, organizer_rejected_email, welcome_email,
)

logger = logging.getLogger("seatlock.outbox")

BATCH_SIZE = 20


async def _send_booking_confirmed(db: AsyncSession, event: OutboxEvent) -> None:
    booking = await db.get(Booking, event.payload["booking_id"])
    user = await db.get(User, event.payload["user_id"])
    show = await db.get(Event, booking.event_id)
    seats = list((await db.execute(
        select(Seat.seat_number)
        .join(BookingSeat, BookingSeat.seat_id == Seat.id)
        .where(BookingSeat.booking_id == booking.id)
        .order_by(Seat.id)
    )).scalars())

    await send_email(booking_confirmed_email(
        to=user.email,
        username=user.username,
        booking_id=booking.id,
        event_name=show.name,
        starts_at=show.starts_at,
        seats=seats,
        total=booking.total_amount,
        booking_url=f"{settings.frontend_url}/bookings/{booking.id}",
        image_url=show.photo_url,
    ))
    logger.info("EMAIL to %s: booking #%s confirmed, seats %s", user.email, booking.id, ", ".join(seats))


async def _send_welcome(db: AsyncSession, event: OutboxEvent) -> None:
    user = await db.get(User, event.payload["user_id"])
    await send_email(welcome_email(to=user.email, username=user.username, events_url=settings.frontend_url))
    logger.info("EMAIL to %s: welcome", user.email)


async def _send_organizer_decision(db: AsyncSession, event: OutboxEvent) -> None:
    application = await db.get(OrganizerApplication, event.payload["application_id"])
    user = await db.get(User, application.user_id)
    host_url = f"{settings.frontend_url}/organizer"

    if event.event_type == "organizer.approved":
        email = organizer_approved_email(
            to=user.email, username=user.username,
            organization_name=application.organization_name, host_url=host_url,
        )
    else:
        email = organizer_rejected_email(
            to=user.email, username=user.username, organization_name=application.organization_name,
            reason=application.review_note or "", apply_url=host_url,
        )
    await send_email(email)
    logger.info("EMAIL to %s: %s", user.email, event.event_type)


async def _send_refund_required(db: AsyncSession, event: OutboxEvent) -> None:
    # placeholder for the payment gateway's refund API
    logger.info("REFUND %s for payment #%s (booking #%s arrived too late)",
                event.payload["amount"], event.payload["payment_id"], event.payload["booking_id"])


HANDLERS = {
    "booking.confirmed": _send_booking_confirmed,
    "user.registered": _send_welcome,
    "payment.refund_required": _send_refund_required,
    "organizer.approved": _send_organizer_decision,
    "organizer.rejected": _send_organizer_decision,
}


async def process_outbox_once(db: AsyncSession) -> int:
    """Process one batch of pending events. Returns how many succeeded."""
    # SKIP LOCKED lets several workers run concurrently without sharing rows
    result = await db.execute(
        select(OutboxEvent)
        .where(
            OutboxEvent.processed_at.is_(None),
            OutboxEvent.attempts < settings.outbox_max_attempts,
        )
        .order_by(OutboxEvent.id)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    events = list(result.scalars().all())

    done = 0
    for event in events:
        handler = HANDLERS.get(event.event_type)
        try:
            # savepoint per event, so one failure doesn't roll back the batch
            async with db.begin_nested():
                if handler is None:
                    raise ValueError(f"no handler for event type {event.event_type!r}")
                await handler(db, event)
        except Exception:
            # retried next run; after outbox_max_attempts it stays unprocessed for inspection
            event.attempts += 1
            if event.attempts >= settings.outbox_max_attempts:
                logger.exception("outbox event %s gave up after %s attempts", event.id, event.attempts)
            else:
                logger.exception("outbox event %s failed (attempt %s), will retry", event.id, event.attempts)
            continue
        event.processed_at = datetime.now(timezone.utc)
        done += 1

    await db.commit()
    return done
