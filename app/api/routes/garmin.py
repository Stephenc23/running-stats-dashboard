"""Connect a Garmin account and import its runs."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.schemas.garmin import GarminConnect, GarminStatus, GarminSyncResult
from app.services.garmin import GarminError, GarminKeyError, connect, sync_page

router = APIRouter(prefix="/garmin", tags=["garmin"])


def _http_error(e: GarminError) -> HTTPException:
    # Not 401: the frontend would take that as our own session ending.
    code = status.HTTP_400_BAD_REQUEST if isinstance(e, GarminKeyError) else status.HTTP_502_BAD_GATEWAY
    return HTTPException(status_code=code, detail=str(e))


@router.get("", response_model=GarminStatus)
async def garmin_status(current_user: Annotated[User, Depends(get_current_user)]) -> GarminStatus:
    return GarminStatus(
        available=get_settings().garmin_available,
        connected=current_user.garmin_key_encrypted is not None,
        synced_at=current_user.garmin_synced_at,
        retry_at=current_user.garmin_retry_at,
    )


@router.put("", response_model=GarminStatus)
async def connect_garmin(
    body: GarminConnect,
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
    current_user: Annotated[User, Depends(get_current_user)],
) -> GarminStatus:
    try:
        await connect(db, current_user, body.api_key)
    except GarminError as e:
        raise _http_error(e)
    return GarminStatus(available=True, connected=True, synced_at=None, retry_at=None)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_garmin(
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    """Forget the key. Runs already imported stay, and so does any wait Garmin asked for."""
    current_user.garmin_key_encrypted = None
    current_user.garmin_token_encrypted = None
    current_user.garmin_next_start = None
    current_user.garmin_synced_at = None
    await db.flush()


@router.post("/sync", response_model=GarminSyncResult)
async def sync_garmin(
    db: Annotated[AsyncSession, Depends(get_db, scope="function")],
    current_user: Annotated[User, Depends(get_current_user)],
    start: Annotated[int, Query(ge=0)] = 0,
) -> GarminSyncResult:
    """Import one page of runs. Call again with next_start until it is null, but not before retry_at."""
    if current_user.garmin_key_encrypted is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Connect Garmin first")
    try:
        added, next_start, retry_at = await sync_page(db, current_user, start)
    except GarminError as e:
        raise _http_error(e)
    return GarminSyncResult(added=added, next_start=next_start, retry_at=retry_at)
