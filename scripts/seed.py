"""
Seed the database with demo accounts for local development / live demo use.

Run with:
    python scripts/seed.py
(from the repository root, or inside the backend container:
 docker compose exec backend python /app/../scripts/seed.py -- see README)

Creates, if they do not already exist:
    admin@examsphere.dev    / Admin@12345   (ADMIN)
    examiner@examsphere.dev / Examiner@12345 (EXAMINER)
    student@examsphere.dev  / Student@12345  (STUDENT)

NOTE: These are demo-only credentials intended for a portfolio/live-demo
environment. Rotate or remove them before using this project against real
user data.
"""
import sys
from pathlib import Path

# Make the backend/ package importable whether this script is run from the
# repo root, from inside backend/, or from inside the backend Docker container.
_repo_root = Path(__file__).resolve().parents[1]
sys.path.append(str(_repo_root / "backend"))
sys.path.append(str(_repo_root))

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.enums import UserRole
from app.models.user import User

DEMO_USERS = [
    ("admin@examsphere.dev", "Admin@12345", "Platform Admin", UserRole.ADMIN),
    ("examiner@examsphere.dev", "Examiner@12345", "Demo Examiner", UserRole.EXAMINER),
    ("student@examsphere.dev", "Student@12345", "Demo Student", UserRole.STUDENT),
]


def seed() -> None:
    db = SessionLocal()
    try:
        for email, password, full_name, role in DEMO_USERS:
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                print(f"Skipping {email} (already exists)")
                continue

            user = User(
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role=role,
                is_active=True,
            )
            db.add(user)
            print(f"Created {role.value}: {email} / {password}")

        db.commit()
        print("Seeding complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
