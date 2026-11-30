"""Wishlist: events a user saved for later.

PUT and DELETE are "idempotent": doing them twice has the same result as once.
Saving an already-saved event is fine, removing an unsaved one is fine. So a
double-click on the heart button can never cause an error.
"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models import Event, User, WishlistItem
from app.schemas.events import EventOut

router = APIRouter(prefix="/wishlist", tags=["wishlist"])


@router.get("", response_model=list[EventOut])
async def my_wishlist(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # one query: join the saved rows to their events, newest saved first
    result = await db.execute(
        select(Event)
        .join(WishlistItem, WishlistItem.event_id == Event.id)
        .where(WishlistItem.user_id == user.id)
        .order_by(WishlistItem.created_at.desc(), WishlistItem.id.desc())
    )
    return result.scalars().all()


@router.put("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def save_event(event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if await db.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    # ON CONFLICT DO NOTHING: if it's already saved, the unique constraint would
    # complain; this tells Postgres to quietly skip the insert instead
    await db.execute(
        insert(WishlistItem)
        .values(user_id=user.id, event_id=event_id)
        .on_conflict_do_nothing(constraint="uq_wishlist_user_event")
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_event(event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(
        delete(WishlistItem).where(WishlistItem.user_id == user.id, WishlistItem.event_id == event_id)
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
