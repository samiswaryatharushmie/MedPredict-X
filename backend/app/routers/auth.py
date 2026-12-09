from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.security import (AdminUser, CurrentUser, DatabaseSession, DUMMY_HASH,
    current_session, hash_password, new_session, unauthorized, verify_password)
from app.models.account import AuthSession, User
from app.models.patient import Patient
from app.schemas.account import AccountCreate, Login, ResearcherCreate, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(data: Login, db: DatabaseSession, response: Response):
    user = db.scalar(select(User).where(User.username == data.username))
    valid = verify_password(data.password.get_secret_value(), user.password_hash if user else DUMMY_HASH)
    if user is None or not valid:
        raise unauthorized()
    token = new_session(db, user)
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=token, expires_in=settings.SESSION_HOURS * 3600,
                         user=UserResponse.model_validate(user))

@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser):
    return user

@router.post("/logout", status_code=204)
def logout(db: DatabaseSession, session: Annotated[AuthSession, Depends(current_session)]):
    db.delete(session)
    db.commit()
    return Response(status_code=204)

@router.post("/accounts", response_model=UserResponse, status_code=201)
def create_account(data: AccountCreate, db: DatabaseSession, admin: AdminUser):
    if db.get(Patient, data.patient_id) is None:
        raise HTTPException(404, "Patient not found")
    user = User(username=data.username, password_hash=hash_password(data.password.get_secret_value()),
                role="patient", patient_id=data.patient_id)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Username or patient account already exists, or patient is unavailable") from error
    db.refresh(user)
    return user


@router.post("/researchers", response_model=UserResponse, status_code=201)
def create_researcher(data: ResearcherCreate, db: DatabaseSession, admin: AdminUser):
    # Role and patient association are fixed server-side, never supplied by caller.
    user = User(username=data.username, password_hash=hash_password(data.password.get_secret_value()),
                role="researcher", patient_id=None)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Username already exists") from error
    db.refresh(user)
    return user
