"""Make an account an admin, so it can review organizer applications.

Usage (from backend/):
  python -m scripts.make_admin you@example.com                  # existing account -> admin
  python -m scripts.make_admin admin@seatlock.com --create      # create the account too (asks for a password)
  add --production to change a non-local database

The password is never a command-line argument (it would stay in your shell history).
It is typed at a hidden prompt, or read from the ADMIN_PASSWORD environment variable.
No welcome email is sent: this skips the normal sign-up route on purpose.
"""
import asyncio
import getpass
import os
import sys

from sqlalchemy import select

from app.core.db import SessionLocal, engine
from app.core.security import hash_password
from app.models import User, UserRole

MIN_PASSWORD = 8   # same rule as sign-up (app/schemas/auth.py)


def ask_password() -> str:
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password for the new admin: ")
    if len(password) < MIN_PASSWORD:
        raise SystemExit(f"Password must be at least {MIN_PASSWORD} characters")
    return password


async def main() -> None:
    emails = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(emails) != 1:
        raise SystemExit("Usage: python -m scripts.make_admin you@example.com [--create] [--production]")
    email = emails[0].lower()
    create = "--create" in sys.argv

    local = engine.url.host in ("localhost", "127.0.0.1")
    if not local and "--production" not in sys.argv:
        raise SystemExit(f"Refusing to change non-local database {engine.url.host} (add --production)")

    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            if not create:
                raise SystemExit(f"No account with email {email}. Sign up first, or add --create.")
            username = email.split("@")[0]   # admin@seatlock.com -> "admin"
            if await session.scalar(select(User).where(User.username == username)):
                raise SystemExit(f"Username {username!r} is taken; sign up with this email first instead.")
            user = User(username=username, email=email, password_hash=hash_password(ask_password()),
                        role=UserRole.ADMIN)
            session.add(user)
            action = "created as an admin"
        else:
            user.role = UserRole.ADMIN
            action = "is now an admin"
        await session.commit()
    await engine.dispose()
    print(f"{email} {action} on {engine.url.host}")


if __name__ == "__main__":
    asyncio.run(main())
