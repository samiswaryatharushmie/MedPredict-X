"""Create a local administrator interactively, without passwords in command history."""
from getpass import getpass
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.security import hash_password
from app.database.db import SessionLocal
from app.models.account import User
from app.models.patient import Patient  # registers FK metadata
from app.schemas.account import Login

def main():
    username = input("Admin username: ").strip()
    password = getpass("Password (12-128 characters): ")
    if not 12 <= len(password) <= 128 or password != getpass("Confirm password: "):
        raise SystemExit("Passwords must match and be 12-128 characters long.")
    try:
        data = Login(username=username, password=password)
    except ValidationError:
        raise SystemExit("Invalid username or password format.") from None
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == data.username)) is not None:
            raise SystemExit("Username already exists; no changes made.")
        db.add(User(username=data.username, password_hash=hash_password(password), role="admin"))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise SystemExit("Could not create account; no changes made.") from None
    print("Administrator created successfully.")

if __name__ == "__main__":
    main()
