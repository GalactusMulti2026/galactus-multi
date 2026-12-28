import os
import sys
from sqlalchemy import inspect, text
from app.database import Base, engine, SessionLocal
from app.models import User
from app.security import hash_password

def main():
    email = os.getenv("OWNER_EMAIL", "").strip().lower()
    password = os.getenv("OWNER_PASSWORD", "")
    if not email or not password:
        print("Set OWNER_EMAIL and OWNER_PASSWORD in the server environment.", file=sys.stderr)
        raise SystemExit(2)
    if len(password) < 16:
        print("OWNER_PASSWORD must be at least 16 characters.", file=sys.stderr)
        raise SystemExit(2)

    # Create all current tables, then safely add role to an existing users table
    # if this installation predates the owner role.
    Base.metadata.create_all(bind=engine)
    columns = {c["name"] for c in inspect(engine).get_columns("users")}
    if "role" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user'"))

    db = SessionLocal()
    try:
        existing_owner = db.query(User).filter(User.role == "owner").first()
        if existing_owner:
            print("An owner account already exists. Bootstrap refused.")
            raise SystemExit(3)
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            existing.role = "owner"
            existing.is_active = True
            existing.password_hash = hash_password(password)
            db.commit()
            print(f"Existing account promoted to owner: {email}")
        else:
            owner = User(email=email, password_hash=hash_password(password), role="owner", is_active=True)
            db.add(owner)
            db.commit()
            print(f"Owner account created: {email}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
