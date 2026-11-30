"""Seed demo events and seats. Keeps user accounts; resets everything else.

Usage (from backend/):  python -m scripts.seed [--production]
"""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select, text

from app.core.db import SessionLocal, engine
from app.core.security import hash_password
from app.models.model import Event, Seat, SeatStatus, User, UserRole

TABLES = "outbox, idempotency_keys, payments, booking_seats, bookings, seats, wishlist_items, events"


def photo(unsplash_id: str) -> str:
    return f"https://images.unsplash.com/photo-{unsplash_id}?w=900&q=80&auto=format&fit=crop"


# name, description, venue, city, days until event, sale opens in (hours, 0 = now), price, rows, seats per row, photo
EVENTS = [
    ("Flash Sale Concert", "The biggest night of the season. Limited seats, so book early.",
     "Skyline Arena", "Mumbai", 30, 0, "500", 10, 50, "1514525253161-7a46d19cd819"),
    ("Neon Nights Live", "A night of synth-pop, lasers and a sold-out crowd.",
     "The Neon Hall", "Bengaluru", 12, 0, "1499", 8, 20, "1501386761578-eac5c94b800a"),
    ("Coastline Music Festival", "Two stages, sunset sets and food trucks by the sea.",
     "Sunset Beach Grounds", "Goa", 45, 0, "2499", 10, 24, "1470229722913-7c0e2dbbafd3"),
    ("Holi Beats Festival", "Colours, dhol and DJs all afternoon.",
     "Riverside Lawns", "Delhi", 60, 48, "999", 8, 18, "1540039155733-5bb30b53aa14"),
    ("Indie Rock Night", "Three local bands, one loud basement.",
     "The Basement Club", "Pune", 8, 0, "699", 6, 14, "1493225457124-a3eb161ffa5f"),
    ("Techno Warehouse", "Underground techno until sunrise.",
     "Dock 9 Warehouse", "Mumbai", 20, 0, "1199", 6, 16, "1478147427282-58a87a120781"),
    ("Jazz by the Lake", "Smooth jazz under the stars with a live quartet.",
     "Lakeview Amphitheatre", "Bengaluru", 15, 0, "899", 5, 12, "1511192336575-5a79af67a629"),
    ("Sax & Soul Sessions", "Late-night saxophone and soul. Small room, big sound.",
     "The Blue Room", "Delhi", 10, 0, "599", 5, 10, "1415201364774-f6f0bb35f28f"),
    ("Classical Symphony Evening", "The city orchestra plays Beethoven and Tchaikovsky.",
     "Royal Opera Hall", "Mumbai", 35, 24, "1799", 10, 22, "1503095396549-807759245b35"),
    ("Retro Bollywood Night", "Sing along to the 90s hits you know by heart.",
     "Starlight Grounds", "Hyderabad", 25, 0, "799", 8, 16, "1516450360452-9312f5e86fc7"),
]


async def main() -> None:
    local = engine.url.host in ("localhost", "127.0.0.1")
    if not local and "--production" not in sys.argv:
        raise SystemExit(f"Refusing to seed non-local database {engine.url.host} (add --production)")
    password = os.environ.get("SEED_ORGANIZER_PASSWORD", "organizer123")
    if not local and password == "organizer123":
        raise SystemExit("Set SEED_ORGANIZER_PASSWORD: the default password is public on GitHub")

    async with SessionLocal() as session:
        await session.execute(text(f"TRUNCATE TABLE {TABLES} RESTART IDENTITY CASCADE"))

        organizer = await session.scalar(select(User).where(User.email == "organizer@example.com"))
        if organizer is None:
            organizer = User(
                username="organizer1",
                email="organizer@example.com",
                password_hash=hash_password(password),
                role=UserRole.ORGANIZER,
            )
            session.add(organizer)
            await session.flush()

        now = datetime.now(timezone.utc)
        this_hour = now.replace(minute=0, second=0, microsecond=0)
        total_seats = 0
        for name, desc, venue, city, days, sale_hours, price, rows, per_row, photo_id in EVENTS:
            event = Event(
                organizer_id=organizer.id,
                name=name,
                description=desc,
                photo_url=photo(photo_id),
                venue=venue,
                city=city,
                # 13:30 UTC = 7:00 PM IST
                starts_at=(now + timedelta(days=days)).replace(hour=13, minute=30, second=0, microsecond=0),
                sale_opens_at=this_hour + timedelta(hours=sale_hours),
                ticket_price=Decimal(price),
            )
            session.add(event)
            await session.flush()
            session.add_all(
                Seat(event_id=event.id, seat_number=f"{chr(65 + r)}{n}", status=SeatStatus.AVAILABLE)
                for r in range(rows)
                for n in range(1, per_row + 1)
            )
            total_seats += rows * per_row

        await session.commit()
        print(f"Seeded {len(EVENTS)} events with {total_seats} seats (organizer id={organizer.id})")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
