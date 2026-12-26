r"""Development-only CLI script to provision Argon2id demo passwords.

Never exposed as a public API endpoint. Never stores plaintext passwords.

Usage (PowerShell):
    $env:DEMO_PASSWORD = "your-chosen-local-password"
    .\.venv\Scripts\python.exe -m app.db.provision_demo_users

If DEMO_PASSWORD is not set, you will be prompted securely via getpass.
"""

import getpass
import os
from sqlalchemy import select

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models import User


DEMO_USER_EMAILS = [
    # New Joiners
    "dev.malhotra@elevate.local",
    "isha.khanna@elevate.local",
    "karan.bedi@elevate.local",
    "meera.sethi@elevate.local",
    "arjun.rao@elevate.local",
    # Hiring Managers & HR Lead
    "aditya.mehra@elevate.local",
    "rhea.kapoor@elevate.local",
    "sonal.arora@elevate.local",
    "manav.khanna@elevate.local",
]


def provision_demo_passwords(password: str | None = None) -> int:
    pw = password or os.getenv("DEMO_PASSWORD")
    if not pw:
        pw = getpass.getpass("Enter local dev password for seeded demo accounts: ")
    if len(pw) < 8:
        raise ValueError("Demo password must be at least 8 characters long.")

    db = SessionLocal()
    updated = 0
    try:
        for email in DEMO_USER_EMAILS:
            user = db.scalar(select(User).where(User.email == email))
            if user:
                user.hashed_password = hash_password(pw)
                updated += 1
        db.commit()
        return updated
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    count = provision_demo_passwords()
    print(f"Provisioned Argon2id password hashes for {count} seeded demo account(s).")
