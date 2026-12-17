"""See and delete your own account."""
import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user, verify_password
from app.database import get_db
from app.models.user import User
from app.rate_limit import limit
from app.schemas.auth import AccountDelete, UserResponse

router = APIRouter(prefix="/account", tags=["account"])


@router.get("", response_model=UserResponse)
async def get_account(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user


@router.post("/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    body: AccountDelete,
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    """Delete the account and, through the foreign keys, everything that belongs to it."""
    limit(f"delete:{current_user.id}", 10, 15 * 60)
    if not await asyncio.to_thread(verify_password, body.password, current_user.hashed_password):
        # Not 401: the frontend would take that as the session ending.
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That password isn't right")
    await db.execute(delete(User).where(User.id == current_user.id))
