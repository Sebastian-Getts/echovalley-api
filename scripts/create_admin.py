#!/usr/bin/env python3
"""Create the first administrator without loading demo data."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import get_password_hash  # noqa: E402
from app.models.user import User  # noqa: E402


def main() -> None:
    username = os.environ.get("INITIAL_ADMIN_USERNAME", "admin")
    password = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
    if not password:
        raise SystemExit("INITIAL_ADMIN_PASSWORD is required")
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        if user:
            print(f"admin exists: {username}")
            return
        db.add(User(
            username=username,
            hashed_password=get_password_hash(password),
            full_name="系统管理员",
            is_active=True,
            is_superuser=True,
        ))
        db.commit()
        print(f"created admin: {username}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
