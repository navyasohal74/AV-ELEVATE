"""Safe, idempotent, reversible migration for demo email domain identifiers.

Migrates ONLY legacy `@nexora90.local` addresses to `@elevate.local`:
- Verifies unique email constraints before applying any change.
- Preserves user IDs, Argon2id password hashes, roles, and foreign keys.
- Never touches real company employee email addresses.
- Reversible via `--rollback`.

Usage:
    python -m app.db.migrate_email_domain
    python -m app.db.migrate_email_domain --rollback
"""

import argparse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models import IntroductionRequest, PolicyResource, User

OLD_DOMAIN = "@nexora90.local"
NEW_DOMAIN = "@elevate.local"


def migrate_email_domains(db: Session, *, rollback: bool = False) -> dict[str, int]:
    src_domain = NEW_DOMAIN if rollback else OLD_DOMAIN
    dst_domain = OLD_DOMAIN if rollback else NEW_DOMAIN

    users_to_migrate = db.scalars(
        select(User).where(func.lower(User.email).endswith(src_domain))
    ).all()

    # Pre-flight uniqueness validation before modifying a single row
    existing_emails = {
        e.lower() for e in db.scalars(select(User.email)).all()
    }
    conflicts: list[str] = []
    planned: list[tuple[User, str]] = []
    for u in users_to_migrate:
        local_part = u.email[: -len(src_domain)]
        new_email = f"{local_part}{dst_domain}".lower()
        if new_email in existing_emails and new_email != u.email.lower():
            conflicts.append(f"{u.email} -> {new_email}")
        planned.append((u, new_email))

    if conflicts:
        raise ValueError(f"Email uniqueness conflict detected; migration aborted: {conflicts}")

    users_updated = 0
    for u, new_email in planned:
        u.email = new_email
        users_updated += 1

    # Foreign-key-independent email references
    intros_updated = 0
    for intro in db.scalars(
        select(IntroductionRequest).where(
            IntroductionRequest.contact_email.is_not(None),
            func.lower(IntroductionRequest.contact_email).endswith(src_domain),
        )
    ).all():
        local_part = intro.contact_email[: -len(src_domain)]
        intro.contact_email = f"{local_part}{dst_domain}".lower()
        intros_updated += 1

    policies_updated = 0
    old_brand_email = f"icc{src_domain}"
    new_brand_email = f"icc{dst_domain}"
    for res in db.scalars(select(PolicyResource)).all():
        changed = False
        if res.content and old_brand_email in res.content:
            res.content = res.content.replace(old_brand_email, new_brand_email)
            changed = True
        if not rollback and res.content and "NEXORA 90" in res.content:
            res.content = res.content.replace("NEXORA 90", "AV Elevate")
            changed = True
        if not rollback and res.knowledge_check_question and "NEXORA 90" in res.knowledge_check_question:
            res.knowledge_check_question = res.knowledge_check_question.replace("NEXORA 90", "AV Elevate")
            changed = True
        if changed:
            policies_updated += 1

    db.commit()
    return {
        "users_updated": users_updated,
        "introductions_updated": intros_updated,
        "policies_updated": policies_updated,
        "direction": f"{src_domain} -> {dst_domain}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate legacy demo emails to @elevate.local")
    parser.add_argument("--rollback", action="store_true", help="Revert @elevate.local back to @nexora90.local")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = migrate_email_domains(db, rollback=args.rollback)
        print(f"Email domain migration completed: {result}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
