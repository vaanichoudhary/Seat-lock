"""Release expired holds and bookings.

Not required for correctness (expired holds are already treated as free);
it keeps seat maps and booking statuses accurate.
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, BookingSeat, BookingStatus, Seat, SeatStatus
from app.services.bookings import release_booking

logger = logging.getLogger("seatlock.cleanup")

BATCH_SIZE = 500


@dataclass
class CleanupResult:
    bookings_expired: int
    holds_released: int


async def run_cleanup_once(db: AsyncSession) -> CleanupResult:
    now = datetime.now(timezone.utc)

    # expire overdue bookings; SKIP LOCKED leaves ones a request (e.g. a webhook) is handling
    result = await db.execute(
        select(Booking)
        .where(Booking.status == BookingStatus.PENDING, Booking.expires_at <= now)
        .order_by(Booking.id)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    bookings = list(result.scalars().all())
    for booking in bookings:
        await release_booking(db, booking, BookingStatus.EXPIRED)
    await db.commit()

    # release expired holds, except seats owned by an active booking
    in_booking = select(BookingSeat.seat_id).where(BookingSeat.active)
    result = await db.execute(
        update(Seat)
        .where(
            Seat.status == SeatStatus.HELD,
            Seat.held_until <= now,
            Seat.id.not_in(in_booking),
        )
        .values(status=SeatStatus.AVAILABLE, held_by_user_id=None, held_until=None)
    )
    await db.commit()

    cleaned = CleanupResult(bookings_expired=len(bookings), holds_released=result.rowcount)
    if cleaned.bookings_expired or cleaned.holds_released:
        logger.info("cleanup: %s bookings expired, %s holds released",
                    cleaned.bookings_expired, cleaned.holds_released)
    return cleaned
