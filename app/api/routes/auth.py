"""Auth routes: register, login, reset a forgotten password."""
import asyncio
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import (
    create_access_token,
    create_reset_token,
    get_password_hash,
    get_user_by_email,
    session_stamp,
    user_for_reset_token,
    verify_password,
)
from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.rate_limit import forget, limit
from app.schemas.auth import ForgotPassword, ResetPassword, Token, UserCreate, UserLogin, UserResponse
from app.services import email as mail
from app.services.demo import open_demo

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


def _login_key(email: str) -> str:
    return f"login:{email.lower()}"


def _token(user: User) -> Token:
    expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(data={"sub": str(user.id), "v": session_stamp(user)}, expires_delta=expires)
    return Token(access_token=access_token, token_type="bearer", expires_in=settings.access_token_expire_minutes * 60)


@router.post("/register", response_model=UserResponse)
async def register(user_in: UserCreate, db: Annotated[AsyncSession, Depends(get_db, scope="function")]) -> User:
    # For the whole site, against scripts that create accounts in bulk.
    limit("register", 100, 60 * 60)
    taken = HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if await get_user_by_email(db, user_in.email):
        raise taken
    user = User(
        email=user_in.email,
        hashed_password=await asyncio.to_thread(get_password_hash, user_in.password),
        full_name=user_in.full_name,
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:  # registered twice at the same moment
        raise taken
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(
    user_in: UserLogin,
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
) -> Token:
    limit(_login_key(user_in.email), 10, 15 * 60)
    user = await get_user_by_email(db, user_in.email)
    if not user or not await asyncio.to_thread(verify_password, user_in.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    forget(_login_key(user_in.email))
    return _token(user)


@router.post("/demo", response_model=Token)
async def demo(db: Annotated[AsyncSession, Depends(get_db, scope="function")]) -> Token:
    """Sign in to the shared, read-only demo account."""
    return _token(await open_demo(db))


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    body: ForgotPassword, background: BackgroundTasks, db: Annotated[AsyncSession, Depends(get_db, scope="function")]
) -> None:
    """Email a reset link. Answers the same whether or not the address has an account."""
    if not mail.is_set_up():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="This site can't send email yet, so passwords can't be reset."
        )
    limit(f"forgot:{body.email.lower()}", 3, 60 * 60)
    user = await get_user_by_email(db, body.email)
    if user:
        # Sent after the answer, so the time it takes doesn't give the account away either.
        background.add_task(mail.send_password_reset, user.email, create_reset_token(user))


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(body: ResetPassword, db: Annotated[AsyncSession, Depends(get_db, scope="function")]) -> None:
    user = await user_for_reset_token(db, body.token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="This link has expired or was already used. Ask for a new one."
        )
    user.hashed_password = await asyncio.to_thread(get_password_hash, body.password)
    forget(_login_key(user.email))
