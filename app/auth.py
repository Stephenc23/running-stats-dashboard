"""Authentication: JWT and password hashing."""
import hashlib
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import bcrypt
from jose import JWTError, jwt
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.user import User

settings = get_settings()
security = HTTPBearer(auto_error=False)
DEMO_EMAIL = "demo@running-stats.invalid"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8") if isinstance(hashed_password, str) else hashed_password)


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(UTC) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def session_stamp(user: User) -> str:
    """Changes with the password, so a reset signs out everyone who was signed in."""
    return hashlib.sha256(user.hashed_password.encode()).hexdigest()[:16]


def _reset_key(user: User) -> str:
    # The current password hash is part of the key, so a link stops working once it has been used.
    return f"{settings.secret_key}:reset:{user.hashed_password}"


def create_reset_token(user: User) -> str:
    payload = {"sub": str(user.id), "exp": datetime.now(UTC) + timedelta(hours=1)}
    return jwt.encode(payload, _reset_key(user), algorithm=settings.algorithm)


async def user_for_reset_token(db: AsyncSession, token: str) -> User | None:
    try:
        user = await db.get(User, int(jwt.get_unverified_claims(token)["sub"]))
        if user:
            jwt.decode(token, _reset_key(user), algorithms=[settings.algorithm])
        return user
    except (JWTError, KeyError, TypeError, ValueError, DBAPIError):
        return None


async def get_current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: int | None = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if payload.get("v") != session_stamp(user):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    # Everyone shares the demo account, so nobody gets to change it.
    if user.email == DEMO_EMAIL and request.method != "GET":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="You can't change anything in the demo. Create your own account to do this."
        )
    return user


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Ignores capitals. Two old accounts may differ only by those, so an exact match comes first."""
    return await db.scalar(
        select(User)
        .where(func.lower(User.email) == email.lower())
        .order_by((User.email == email).desc(), User.id)
        .limit(1)
    )
