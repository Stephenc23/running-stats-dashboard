"""
Send runs from this computer to the live site, because Garmin refuses requests from cloud servers.

Runs as the live-sync service in docker-compose.yml. Accounts are matched by email.
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta

from sqlalchemy import func, insert, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.database import AsyncSessionLocal
from app.db_url import asyncpg_connect_args, normalize_database_url
from app.models.run import DeletedGarminRun, Run, RunPoint, Split
from app.models.user import User
from app.services.garmin import GarminError, sync_page

CHECK_EVERY = 60 * 60
SAME_RUN = timedelta(minutes=2)

logger = logging.getLogger(__name__)


def _values(row: Run | RunPoint | Split, **changes: int) -> dict:
    """The row's columns, ready to insert elsewhere under a new id."""
    return {c.key: getattr(row, c.key) for c in inspect(type(row)).column_attrs if c.key != "id"} | changes


def not_sent(runs: list[Run], known: set[int], uploaded: list[datetime]) -> list[Run]:
    """Leave out runs the live account has, deleted, or got from a file upload."""
    return [
        run for run in runs
        if run.garmin_id not in known and not any(abs(run.started_at - at) <= SAME_RUN for at in uploaded)
    ]


async def copy_runs(home: AsyncSession, live: AsyncSession, home_user_id: int, live_user_id: int) -> int:
    """
    Copy Garmin runs the live account doesn't have yet. Runs deleted there stay deleted.
    shortcut: only adds runs, so renaming or deleting one at home doesn't reach the live site.
    """
    known = set(await live.scalars(select(DeletedGarminRun.garmin_id).where(DeletedGarminRun.user_id == live_user_id)))
    uploaded = []
    for garmin_id, started_at in await live.execute(
        select(Run.garmin_id, Run.started_at).where(Run.user_id == live_user_id)
    ):
        if garmin_id is None:
            uploaded.append(started_at)
        else:
            known.add(garmin_id)

    runs = await home.scalars(
        select(Run).where(Run.user_id == home_user_id, Run.garmin_id.is_not(None)).order_by(Run.started_at.desc())
    )
    new = not_sent(runs.all(), known, uploaded)
    for run in new:
        run_id = await live.scalar(insert(Run).values(_values(run, user_id=live_user_id)).returning(Run.id))
        for table in (RunPoint, Split):
            rows = [_values(row, run_id=run_id) for row in await home.scalars(select(table).where(table.run_id == run.id))]
            if rows:
                await live.execute(insert(table), rows)
        await live.commit()  # one at a time, so a lost connection keeps what is already there
    return len(new)


async def fetch_from_garmin(home: AsyncSession, user: User) -> None:
    start: int | None = 0
    while start is not None:
        _, start, retry_at = await sync_page(home, user, start)
        if retry_at:
            return
        await home.refresh(user)


async def sync_everyone(live: AsyncSession) -> None:
    async with AsyncSessionLocal() as home:
        for user in (await home.scalars(select(User).where(User.garmin_key_encrypted.is_not(None)))).all():
            user_id = user.id
            live_user_id = await live.scalar(select(User.id).where(func.lower(User.email) == user.email.lower()))
            if live_user_id is None:
                continue
            try:
                await fetch_from_garmin(home, user)
            except GarminError as e:  # still send what is already here
                logger.warning("Garmin: %s", e)
            logger.info("Sent %s runs to the live site", await copy_runs(home, live, user_id, live_user_id))


async def main() -> None:
    url = normalize_database_url(os.getenv("LIVE_DATABASE_URL", ""))
    if not url:
        raise SystemExit("Set LIVE_DATABASE_URL in .env first.")
    engine = create_async_engine(url, connect_args=asyncpg_connect_args(url), pool_pre_ping=True)
    while True:
        try:
            async with AsyncSession(engine, expire_on_commit=False) as live:
                await sync_everyone(live)
        except Exception:  # no internet, or the Mac was asleep: try again next time
            logger.exception("Could not reach the live site")
        await asyncio.sleep(CHECK_EVERY)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    asyncio.run(main())
