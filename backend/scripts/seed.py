"""Fill the database with everything the site needs: accounts, events, venues, photos and seats.

Usage (from backend/, venv active):
  python -m scripts.seed                  # add whatever is missing. Safe to run again any time.
  python -m scripts.seed --reset          # wipe events, bookings, payments and wishlists first
  add --production to run against a non-local database (e.g. Neon)

Default mode never deletes anything:
  - creates accounts and events that don't exist yet (events are matched by name)
  - fills in a missing venue, city, photo or description on existing events
  - gives seats to events that have none
  - moves demo events whose date has passed to a new future date, so the live demo never looks empty

User accounts are NEVER deleted, not even with --reset.

Accounts (each created only if missing):
  organizer@example.com   owns the demo events.   Password: SEED_ORGANIZER_PASSWORD
  SEED_ADMIN_EMAIL        optional admin account. Password: SEED_ADMIN_PASSWORD
  demo@example.com        optional customer for visitors to try. Password: SEED_DEMO_PASSWORD
On your laptop the organizer and demo passwords default to organizer123 / demo12345.
On a non-local database you must set them yourself (these defaults are public on GitHub).
"""
import asyncio
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionLocal, engine
from app.core.security import hash_password
from app.models.model import Event, Seat, SeatStatus, User, UserRole

RESET_TABLES = "outbox, idempotency_keys, payments, booking_seats, bookings, seats, wishlist_items, events"
IST = timezone(timedelta(hours=5, minutes=30))


@dataclass
class DemoEvent:
    name: str
    description: str
    venue: str
    city: str
    days_away: int      # the event is this many days from today
    time: str           # start time in India, "19:00"
    price: str
    rows: int
    per_row: int
    photo: str          # Unsplash photo id
    sale_in_hours: int = 0   # 0 = tickets on sale now; 48 = sales open in two days ("Opening soon")


EVENTS = [
    # ---- music ----
    DemoEvent("Flash Sale Concert", "The biggest night of the season. Limited seats, so book early.",
              "Skyline Arena", "Mumbai", 30, "19:00", "500", 10, 50, "1514525253161-7a46d19cd819"),
    DemoEvent("Neon Nights Live", "A night of synth-pop, lasers and a sold-out crowd.",
              "The Neon Hall", "Bengaluru", 12, "20:00", "1499", 8, 20, "1501386761578-eac5c94b800a"),
    DemoEvent("Indie Rock Night", "Three local bands, one loud basement.",
              "The Basement Club", "Pune", 8, "20:30", "699", 6, 14, "1493225457124-a3eb161ffa5f"),
    DemoEvent("Jazz by the Lake", "Smooth jazz under the stars with a live quartet.",
              "Lakeview Amphitheatre", "Bengaluru", 15, "18:30", "899", 5, 12, "1511192336575-5a79af67a629"),
    DemoEvent("Sax & Soul Sessions", "Late-night saxophone and soul. Small room, big sound.",
              "The Blue Room", "Delhi", 10, "21:00", "599", 5, 10, "1415201364774-f6f0bb35f28f"),
    DemoEvent("Classical Symphony Evening", "The city orchestra plays Beethoven and Tchaikovsky.",
              "Royal Opera Hall", "Mumbai", 35, "19:30", "1799", 10, 22, "1503095396549-807759245b35",
              sale_in_hours=24),
    DemoEvent("Retro Bollywood Night", "Sing along to the 90s hits you know by heart.",
              "Starlight Grounds", "Hyderabad", 25, "19:00", "799", 8, 16, "1516450360452-9312f5e86fc7"),
    DemoEvent("Love Songs Live", "An evening of romantic ballads, unplugged and full band.",
              "Harmony Arena", "Delhi", 18, "19:30", "1299", 8, 18, "1429962714451-bb934ecdc4ec"),
    DemoEvent("Rock Legends Tribute", "The greatest rock anthems of all time, played live.",
              "Thunder Grounds", "Hyderabad", 40, "18:00", "1099", 8, 20, "1524368535928-5b5e00ddc76b"),
    DemoEvent("Open Mic Night", "New voices, original songs and spoken word. Every act gets ten minutes.",
              "The Acoustic Cafe", "Pune", 5, "20:00", "299", 4, 10, "1507676184212-d03ab07a01bf"),
    # ---- festivals & parties ----
    DemoEvent("Coastline Music Festival", "Two stages, sunset sets and food trucks by the sea.",
              "Sunset Beach Grounds", "Goa", 45, "16:00", "2499", 10, 24, "1470229722913-7c0e2dbbafd3"),
    DemoEvent("Holi Beats Festival", "Colours, dhol and DJs all afternoon.",
              "Riverside Lawns", "Delhi", 60, "11:00", "999", 8, 18, "1540039155733-5bb30b53aa14",
              sale_in_hours=48),
    DemoEvent("Techno Warehouse", "Underground techno until sunrise.",
              "Dock 9 Warehouse", "Mumbai", 20, "22:00", "1199", 6, 16, "1478147427282-58a87a120781"),
    DemoEvent("EDM Arena Night", "Headline DJs, a massive light show and bass you can feel.",
              "Pulse Arena", "Bengaluru", 28, "20:00", "1999", 10, 24, "1506157786151-b8491531f063"),
    DemoEvent("Bass Drop Festival", "Two days of drum and bass, dubstep and house on three stages.",
              "Vagator Hilltop", "Goa", 50, "17:00", "2999", 10, 24, "1533174072545-7a4b6ad7a6c3",
              sale_in_hours=72),
    DemoEvent("Countdown Confetti Party", "Ring in the new year with live DJs and a confetti finale.",
              "Grand Ballroom", "Mumbai", 32, "21:00", "2499", 10, 20, "1492684223066-81342ee5ff30"),
    # ---- comedy, theatre & sports ----
    DemoEvent("Laugh Riot: Stand-up Night", "Four comedians, one mic and ninety minutes of non-stop laughs.",
              "The Punchline Club", "Bengaluru", 6, "20:00", "499", 6, 12, "1527224857830-43a7acc85260"),
    DemoEvent("Comedy Club Live", "The best new stand-up talent, live on stage.",
              "Laugh Lounge", "Hyderabad", 9, "20:30", "599", 6, 14, "1585699324551-f6c309eedeca"),
    DemoEvent("Romeo & Juliet: The Play", "Shakespeare's classic love story in a fresh modern staging.",
              "Prithvi Stage", "Mumbai", 22, "19:00", "899", 8, 16, "1574267432553-4b4628081c31"),
    DemoEvent("Derby Day Live Screening", "Watch the big match on a giant screen with hundreds of fans.",
              "Fan Zone Stadium", "Pune", 14, "19:30", "349", 10, 20, "1459865264687-595d652de67e"),
]


def photo_url(unsplash_id: str) -> str:
    return f"https://images.unsplash.com/photo-{unsplash_id}?w=900&q=80&auto=format&fit=crop"


def schedule(e: DemoEvent, now: datetime) -> tuple[datetime, datetime]:
    """(starts_at, sale_opens_at) for an event, counted from today, in UTC."""
    hour, minute = map(int, e.time.split(":"))
    day = (now.astimezone(IST) + timedelta(days=e.days_away)).date()
    starts_at = datetime(day.year, day.month, day.day, hour, minute, tzinfo=IST).astimezone(timezone.utc)
    sale_opens_at = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=e.sale_in_hours)
    return starts_at, min(sale_opens_at, starts_at - timedelta(hours=1))


def add_seats(session: AsyncSession, event_id: int, rows: int, per_row: int) -> int:
    session.add_all(
        Seat(event_id=event_id, seat_number=f"{chr(65 + r)}{n}", status=SeatStatus.AVAILABLE)
        for r in range(rows)
        for n in range(1, per_row + 1)
    )
    return rows * per_row


async def ensure_user(session: AsyncSession, *, email: str, username: str, password: str | None,
                      role: UserRole) -> tuple[User | None, str]:
    """Return (user, what happened). Creates the account if missing; never changes a password."""
    user = await session.scalar(select(User).where(User.email == email.lower()))
    if user is not None:
        if role == UserRole.ADMIN and user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            return user, "promoted to admin"
        return user, "already exists"
    if not password:
        return None, "skipped (no password set)"
    if len(password) < 8:
        raise SystemExit(f"Password for {email} must be at least 8 characters")
    # pick a username nobody has taken yet: organizer, organizer2, ...
    base, n, name = username, 1, username
    while await session.scalar(select(User.id).where(User.username == name)):
        n += 1
        name = f"{base}{n}"
    user = User(username=name, email=email.lower(), password_hash=hash_password(password), role=role)
    session.add(user)
    await session.flush()
    return user, "created"


async def main() -> None:
    reset = "--reset" in sys.argv
    local = engine.url.host in ("localhost", "127.0.0.1")
    if not local and "--production" not in sys.argv:
        raise SystemExit(f"Refusing to seed non-local database {engine.url.host} (add --production)")

    def password(var: str, local_default: str | None) -> str | None:
        return os.environ.get(var) or (local_default if local else None)

    now = datetime.now(timezone.utc)
    report: list[str] = []

    async with SessionLocal() as session:
        if reset:
            await session.execute(text(f"TRUNCATE TABLE {RESET_TABLES} RESTART IDENTITY CASCADE"))
            report.append("reset: removed all events, seats, bookings, payments and wishlists (accounts kept)")

        # ---- 1. accounts ----
        organizer, what = await ensure_user(
            session, email="organizer@example.com", username="organizer",
            password=password("SEED_ORGANIZER_PASSWORD", "organizer123"), role=UserRole.ORGANIZER,
        )
        if organizer is None:
            raise SystemExit("Set SEED_ORGANIZER_PASSWORD: the demo events need an organizer account")
        report.append(f"organizer@example.com: {what}")

        if admin_email := os.environ.get("SEED_ADMIN_EMAIL"):
            _, what = await ensure_user(session, email=admin_email, username=admin_email.split("@")[0],
                                        password=os.environ.get("SEED_ADMIN_PASSWORD"), role=UserRole.ADMIN)
            report.append(f"{admin_email}: {what}")

        _, what = await ensure_user(session, email="demo@example.com", username="demo",
                                    password=password("SEED_DEMO_PASSWORD", "demo12345"), role=UserRole.USER)
        report.append(f"demo@example.com: {what}")

        # ---- 2. events + seats ----
        created = updated = renewed = seats_added = 0
        for e in EVENTS:
            starts_at, sale_opens_at = schedule(e, now)
            event = await session.scalar(select(Event).where(Event.name == e.name).order_by(Event.id).limit(1))

            if event is None:
                event = Event(
                    organizer_id=organizer.id, name=e.name, description=e.description,
                    photo_url=photo_url(e.photo), venue=e.venue, city=e.city,
                    starts_at=starts_at, sale_opens_at=sale_opens_at, ticket_price=Decimal(e.price),
                )
                session.add(event)
                await session.flush()   # sends the INSERT so event.id exists for the seats
                seats_added += add_seats(session, event.id, e.rows, e.per_row)
                created += 1
                continue

            # existing event: only fill in what's missing, never overwrite someone's edits
            changed = False
            for field, value in [("description", e.description), ("photo_url", photo_url(e.photo)),
                                 ("venue", e.venue), ("city", e.city)]:
                if not getattr(event, field):
                    setattr(event, field, value)
                    changed = True
            updated += changed

            # date has passed: move it into the future so the demo stays fresh
            if event.starts_at <= now:
                event.starts_at, event.sale_opens_at = starts_at, sale_opens_at
                renewed += 1

            seat_count = await session.scalar(select(func.count()).select_from(Seat).where(Seat.event_id == event.id))
            if seat_count == 0:
                seats_added += add_seats(session, event.id, e.rows, e.per_row)

        await session.commit()

    await engine.dispose()

    report.append(f"events: {created} created, {updated} filled in, {renewed} moved to new dates, "
                  f"{len(EVENTS) - created} already existed")
    report.append(f"seats added: {seats_added}")
    print(f"Seeded {engine.url.host}:")
    for line in report:
        print(f"  - {line}")


if __name__ == "__main__":
    asyncio.run(main())
