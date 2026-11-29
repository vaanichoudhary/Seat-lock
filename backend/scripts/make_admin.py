"""Give an existing account the admin role, so it can review organizer applications.

Usage (from backend/):  python -m scripts.make_admin you@example.com [--production]
"""
import asyncio
import sys

from sqlalchemy import select

from app.core.db import SessionLocal, engine
from app.models import User, UserRole


async def main() -> None:
    emails = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(emails) != 1:
        raise SystemExit("Usage: python -m scripts.make_admin you@example.com [--production]")
    email = emails[0].lower()

    local = engine.url.host in ("localhost", "127.0.0.1")
    if not local and "--production" not in sys.argv:
        raise SystemExit(f"Refusing to change non-local database {engine.url.host} (add --production)")

    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            raise SystemExit(f"No account with email {email}. Sign up on the site first.")
        user.role = UserRole.ADMIN
        await session.commit()
    await engine.dispose()
    print(f"{email} is now an admin on {engine.url.host}")


if __name__ == "__main__":
    asyncio.run(main())
