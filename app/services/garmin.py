"""
Import runs from Garmin Connect with the user's own Personal API key.

API reference: https://developer.garmin.com/gc-developer-program/personal/swagger-docs/
"""
import asyncio
import base64
import hashlib
import io
import json
import logging
import zipfile
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from http.client import HTTPException as HTTPProtocolError
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet, InvalidToken
import numpy as np
from garmin_fit_sdk import Decoder, Stream
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.run import DeletedGarminRun, Run
from app.models.user import User
from app.services.best_times import fastest
from app.services.gps_processor import process_gpx_string
from app.services.pace_calculator import compute_pace_and_splits, moving_steps, split_by_km
from app.services.run_store import save_run

settings = get_settings()
logger = logging.getLogger(__name__)

# Small enough that one request finishes well inside a hosting timeout.
PAGE_SIZE = 10
# Watches can upload days late, so each sync looks back a little before the last one.
LOOK_BACK = timedelta(days=7)
# Garmin's last 24 hours. Asking for them too often gets an account blocked.
TOKEN_LIFE = timedelta(hours=23)
DEGREES_PER_SEMICIRCLE = 180 / 2**31

TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
SEARCH_PATH = "/activitylist-service/activities/search/activities"
DOWNLOAD_PATH = "/download-service/files/activity/"


class GarminError(Exception):
    """Garmin could not be read. The message is shown to the user."""


class GarminKeyError(GarminError):
    """The key is wrong, expired or deleted."""


class GarminLimited(GarminError):
    """Too many requests. People who kept asking report blocks lasting days, so wait until retry_at."""

    def __init__(self, retry_at: datetime) -> None:
        minutes = max(1, round((retry_at - datetime.now(UTC)).total_seconds() / 60))
        wait = f"{minutes} min" if minutes < 120 else f"{round(minutes / 60)} hours"
        super().__init__(f"Garmin is limiting requests right now. Try again in about {wait}.")
        self.retry_at = retry_at


class GarminNotFound(GarminError):
    """Garmin has nothing at that address, such as no file for a run typed in by hand."""


def _cipher() -> Fernet:
    digest = hashlib.sha256(b"garmin-key:" + settings.secret_key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_key(api_key: str) -> str:
    return _cipher().encrypt(api_key.encode()).decode()


def decrypt_key(encrypted: str) -> str:
    try:
        return _cipher().decrypt(encrypted.encode()).decode()
    except InvalidToken:  # SECRET_KEY was changed
        raise GarminKeyError("Your saved Garmin key can't be read any more. Please connect again.")


def retry_wait(body: bytes, retry_after: str | None) -> timedelta:
    """How long to leave Garmin alone. It answers with retryInSeconds, where -1 means blocked with no end given."""
    try:
        seconds = int(json.loads(body)["retryInSeconds"])
    except (ValueError, KeyError, TypeError):
        seconds = int(retry_after) if retry_after and retry_after.isdecimal() else 3600
    if seconds < 0:
        return timedelta(days=1)
    return timedelta(seconds=min(seconds, 7 * 86400) + 5)


def _request(path: str, authorization: str, method: str = "GET") -> bytes:
    request = Request(settings.garmin_api_base_url + path, method=method)
    # Unredirected, so the credential is never passed on to another host.
    request.add_unredirected_header("Authorization", authorization)
    try:
        with urlopen(request, timeout=30) as response:
            return response.read()
    except HTTPError as e:
        body = e.read(1000)
        if e.code != 404 or not path.startswith(DOWNLOAD_PATH):  # runs typed in by hand have no file
            logger.warning("Garmin answered %s to %s: %r", e.code, path.split("?")[0], body[:300])
        if e.code in (401, 403):
            raise GarminKeyError("Garmin didn't accept your key. It may have expired, so create a new one and connect again.")
        if e.code == 404:
            raise GarminNotFound("Garmin Connect has a problem right now. Try again later.")
        if e.code == 429:
            raise GarminLimited(datetime.now(UTC) + retry_wait(body, e.headers.get("Retry-After")))
        raise GarminError("Garmin Connect has a problem right now. Try again later.")
    except (OSError, HTTPProtocolError) as e:
        logger.warning("Garmin could not be reached: %r", e)
        raise GarminError("Couldn't reach Garmin Connect. Try again later.")


async def new_token(db: AsyncSession, user_id: int, api_key: str) -> str:
    """Exchange the key for an access token and keep it. Raises GarminKeyError if the key is not valid."""
    answer = await asyncio.to_thread(_request, TOKEN_PATH, f"ApiKey {api_key}", "POST")
    token = answer.decode().strip()
    await _save(
        db, user_id, garmin_token_encrypted=encrypt_key(token), garmin_token_expires_at=datetime.now(UTC) + TOKEN_LIFE
    )
    return token


async def _save(db: AsyncSession, user_id: int, **values: Any) -> None:
    """Commit at once, so it is kept even if this request fails later."""
    await db.execute(update(User).where(User.id == user_id).values(**values))
    await db.commit()


def _list_runs(token: str, start: int, since: datetime | None) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"activityType": "running", "start": start, "limit": PAGE_SIZE}
    if since:
        params["startDate"] = since.date().isoformat()
    return json.loads(_request(f"{SEARCH_PATH}?{urlencode(params)}", f"Bearer {token}") or b"[]")


@dataclass
class Recording:
    """What a watch recorded. Without GPS, track still has the metres it estimated at each moment."""

    points: list[dict[str, Any]] = field(default_factory=list)
    track: list[tuple[datetime, float]] = field(default_factory=list)
    treadmill: bool = False


def read_recording(archive: bytes) -> Recording:
    """Read Garmin's download: a zip holding the original FIT (or imported GPX) file."""
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        name = z.namelist()[0]
        content = z.read(name)
    if name.lower().endswith(".gpx"):
        return Recording(points=process_gpx_string(content.decode())["points"])
    messages, _ = Decoder(Stream.from_byte_array(bytearray(content))).read()
    recording = Recording(treadmill=any(s.get("sub_sport") == "treadmill" for s in messages.get("session_mesgs", [])))
    for record in messages.get("record_mesgs", []):
        lat, lon, when = record.get("position_lat"), record.get("position_long"), record.get("timestamp")
        if when is not None and record.get("distance") is not None:
            recording.track.append((when, record["distance"]))
        if lat is None or lon is None or when is None:
            continue
        recording.points.append({
            "lat": Decimal(str(round(lat * DEGREES_PER_SEMICIRCLE, 7))),
            "lon": Decimal(str(round(lon * DEGREES_PER_SEMICIRCLE, 7))),
            "elevation_m": record.get("enhanced_altitude", record.get("altitude")),
            "timestamp": when,
        })
    return recording


def measure(run: Run, recording: Recording) -> list[dict[str, Any]]:
    """Get the run's splits. Without GPS, its best times come from the watch's own distance too."""
    run.treadmill = recording.treadmill
    if len(recording.points) > 1 or len(recording.track) < 2:
        return compute_pace_and_splits(
            recording.points, run.started_at, run.ended_at, run.duration_seconds
        )["splits"]
    seconds, _ = moving_steps([when.timestamp() for when, _ in recording.track], run.duration_seconds)
    covered = np.maximum.accumulate([metres for _, metres in recording.track])
    covered[0] = 0  # the few metres before the first reading belong to the run
    # People correct the distance after a treadmill run, and only the total is corrected.
    if run.distance_km and covered[-1]:
        covered *= run.distance_km * 1000 / covered[-1]
    run.best_times = fastest(covered, np.concatenate(([0.0], np.cumsum(seconds))))
    return split_by_km((np.diff(covered) / 1000).tolist(), seconds.tolist())


def _download(token: str, activity_id: int) -> Recording:
    """Get a run's recording, empty if it has no usable file. One odd file must not block the import."""
    try:
        archive = _request(f"{DOWNLOAD_PATH}{activity_id}", f"Bearer {token}")
    except GarminNotFound:
        return Recording()
    try:
        return read_recording(archive)
    except Exception:
        logger.exception("Could not read the file for Garmin activity %s", activity_id)
        return Recording()


def _build_run(user_id: int, activity: dict[str, Any], started_at: datetime) -> Run:
    # Garmin's own totals leave out time spent paused, which GPS points alone can't show.
    distance_km = (activity.get("distance") or 0) / 1000
    seconds = activity.get("duration") or 0
    return Run(
        user_id=user_id,
        garmin_id=activity["activityId"],
        title=(activity.get("activityName") or "Run")[:255],
        started_at=started_at,
        ended_at=started_at + timedelta(seconds=activity.get("elapsedDuration") or seconds),
        distance_km=round(distance_km, 4),
        duration_seconds=round(seconds, 2),
        avg_pace_min_per_km=round(seconds / 60 / distance_km, 2) if distance_km and seconds else None,
        elevation_gain_m=activity.get("elevationGain"),
        elevation_loss_m=activity.get("elevationLoss"),
    )


async def connect(db: AsyncSession, user: User, api_key: str) -> None:
    """Check the key with Garmin and save it."""
    if user.garmin_retry_at and user.garmin_retry_at > datetime.now(UTC):
        raise GarminLimited(user.garmin_retry_at)
    try:
        await new_token(db, user.id, api_key)
    except GarminLimited as e:
        await _save(db, user.id, garmin_retry_at=e.retry_at)
        raise
    # Look through the whole history again: the new key may belong to another Garmin account.
    await _save(
        db, user.id, garmin_key_encrypted=encrypt_key(api_key), garmin_synced_at=None, garmin_next_start=None
    )


async def sync_page(db: AsyncSession, user: User, start: int) -> tuple[int, int | None, datetime | None]:
    """
    Import one page of runs. Returns the runs added, the start of the next page or None when finished,
    and when to carry on if Garmin asked us to wait.
    """
    user_id, synced_at, reached = user.id, user.garmin_synced_at, user.garmin_next_start or 0
    now = datetime.now(UTC)
    if user.garmin_retry_at and user.garmin_retry_at > now:
        return 0, start, user.garmin_retry_at
    added = 0
    try:
        if user.garmin_token_encrypted and user.garmin_token_expires_at and user.garmin_token_expires_at > now:
            token = decrypt_key(user.garmin_token_encrypted)
        else:
            token = await new_token(db, user_id, decrypt_key(user.garmin_key_encrypted or ""))
        activities = await asyncio.to_thread(_list_runs, token, start, synced_at and synced_at - LOOK_BACK)
        ids = [a["activityId"] for a in activities]
        known = {
            garmin_id
            for table in (Run, DeletedGarminRun)
            for garmin_id in await db.scalars(
                select(table.garmin_id).where(table.user_id == user_id, table.garmin_id.in_(ids))
            )
        }
        for activity in activities:
            if activity["activityId"] in known:
                continue
            started_at = datetime.strptime(activity["startTimeGMT"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
            # The same run may already be here from a file upload.
            uploaded = await db.scalar(
                select(Run.id)
                .where(
                    Run.user_id == user_id,
                    Run.garmin_id.is_(None),
                    Run.started_at.between(started_at - timedelta(minutes=2), started_at + timedelta(minutes=2)),
                )
                .limit(1)
            )
            try:
                if uploaded:
                    await db.execute(update(Run).where(Run.id == uploaded).values(garmin_id=activity["activityId"]))
                else:
                    run = _build_run(user_id, activity, started_at)
                    recording = await asyncio.to_thread(_download, token, activity["activityId"])
                    splits = await asyncio.to_thread(measure, run, recording)
                    await save_run(db, run, recording.points, splits)
                # One commit per run, so a failure later on keeps what is already in.
                await db.commit()
            except IntegrityError:  # another tab is importing the same run
                await db.rollback()
                continue
            added += not uploaded
    except GarminKeyError:
        await _save(db, user_id, garmin_token_encrypted=None)
        raise
    except GarminLimited as e:
        await _save(db, user_id, garmin_retry_at=e.retry_at)
        return added, start, e.retry_at

    if len(activities) < PAGE_SIZE:
        await _save(db, user_id, garmin_synced_at=now, garmin_next_start=None)
        return added, None, None
    next_start = start + PAGE_SIZE
    if len(known) == len(activities):
        # Past the newest runs, so jump to where the last import stopped. Listing it all again would use up the limit.
        next_start = max(next_start, reached - PAGE_SIZE)
    await _save(db, user_id, garmin_next_start=max(reached, next_start))
    return added, next_start, None
