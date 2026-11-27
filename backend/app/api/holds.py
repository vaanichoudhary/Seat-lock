from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.models import BookingSeat, Event, Seat, SeatStatus, User
from app.schemas.holds import HoldRequest, HoldResponse, MyHoldResponse, ReleaseResponse

router = APIRouter(prefix="/events", tags=["holds"])


@router.post("/{event_id}/hold", response_model=HoldResponse)
async def hold_seats(
    event_id: int,
    body: HoldRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")

    now = datetime.now(timezone.utc)
    if now < event.sale_opens_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ticket sales have not opened yet")
    if now >= event.starts_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "Event has already started")

    # Lock the requested seats that are free (available, or held with an expired hold).
    # SKIP LOCKED treats seats locked by a concurrent request as taken instead of
    # waiting on them; ordering by id keeps the lock order consistent.
    free = or_(
        Seat.status == SeatStatus.AVAILABLE,
        and_(Seat.status == SeatStatus.HELD, Seat.held_until < now),
    )
    result = await db.execute(
        select(Seat.id)
        .where(Seat.id.in_(body.seat_ids), Seat.event_id == event_id, free)
        .order_by(Seat.id)
        .with_for_update(skip_locked=True)
    )
    locked_ids = list(result.scalars().all())

    # all or nothing
    if len(locked_ids) != len(body.seat_ids):
        await db.rollback()  # release the locks we did get
        unavailable = sorted(set(body.seat_ids) - set(locked_ids))
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {"message": "Some seats are not available", "unavailable_seat_ids": unavailable},
        )

    held_until = now + timedelta(minutes=settings.hold_minutes)
    await db.execute(
        update(Seat)
        .where(Seat.id.in_(locked_ids))
        .values(status=SeatStatus.HELD, held_by_user_id=user.id, held_until=held_until)
    )
    await db.commit()

    return HoldResponse(event_id=event_id, seat_ids=locked_ids, held_until=held_until)


@router.get("/{event_id}/hold", response_model=MyHoldResponse)
async def my_hold(
    event_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # active holds not yet attached to a booking; lets the client restore a selection
    in_booking = select(BookingSeat.seat_id).where(BookingSeat.active)
    result = await db.execute(
        select(Seat.id, Seat.held_until)
        .where(
            Seat.event_id == event_id,
            Seat.held_by_user_id == user.id,
            Seat.status == SeatStatus.HELD,
            Seat.held_until > datetime.now(timezone.utc),
            Seat.id.not_in(in_booking),
        )
        .order_by(Seat.id)
    )
    rows = result.all()
    return MyHoldResponse(
        seat_ids=[r.id for r in rows],
        held_until=min((r.held_until for r in rows), default=None),
    )


@router.delete("/{event_id}/hold", response_model=ReleaseResponse)
async def release_seats(
    event_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # seats attached to a booking are released by cancelling the booking instead
    in_booking = select(BookingSeat.seat_id).where(BookingSeat.active)
    result = await db.execute(
        update(Seat)
        .where(
            Seat.event_id == event_id,
            Seat.held_by_user_id == user.id,
            Seat.status == SeatStatus.HELD,
            Seat.id.not_in(in_booking),
        )
        .values(status=SeatStatus.AVAILABLE, held_by_user_id=None, held_until=None)
    )
    await db.commit()
    return ReleaseResponse(released=result.rowcount)
