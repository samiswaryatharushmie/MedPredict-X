import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.db import get_db
from app.models.account import AuthSession, User

ITERATIONS = 600_000
DatabaseSession = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != ITERATIONS:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False

# Similar password-work cost for unknown usernames.
DUMMY_HASH = hash_password(secrets.token_hex(32))

def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def new_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(AuthSession(token_hash=token_digest(token), user_id=user.id,
                       expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.SESSION_HOURS)))
    db.commit()
    return token

def unauthorized():
    return HTTPException(401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})

def current_session(db: DatabaseSession, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> AuthSession:
    if credentials is None or len(credentials.credentials) > 128:
        raise unauthorized()
    session = db.scalar(select(AuthSession).where(
        AuthSession.token_hash == token_digest(credentials.credentials),
        AuthSession.expires_at > datetime.now(timezone.utc)))
    if session is None:
        raise unauthorized()
    return session

def current_user(db: DatabaseSession, session: Annotated[AuthSession, Depends(current_session)]) -> User:
    user = db.get(User, session.user_id)
    if user is None:
        raise unauthorized()
    return user

CurrentUser = Annotated[User, Depends(current_user)]

def admin_user(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user

AdminUser = Annotated[User, Depends(admin_user)]

def research_user(user: CurrentUser) -> User:
    if user.role not in ("admin", "researcher"):
        raise HTTPException(403, "Research access required")
    return user

ResearchUser = Annotated[User, Depends(research_user)]

def check_patient_access(user: User, patient_id: int) -> None:
    if user.role != "admin" and not (user.role == "patient" and user.patient_id == patient_id):
        raise HTTPException(403, "Access denied")
