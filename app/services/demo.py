"""The demo account: twelve weeks of made-up runs around Vancouver that always end yesterday."""
import asyncio
import json
import math
import random
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import DEMO_EMAIL
from app.models.run import Run, RunPoint
from app.models.user import User
from app.services.best_times import EARTH_RADIUS_M, measure_new_runs
from app.services.pace_calculator import compute_elevation, compute_pace_and_splits
from app.services.run_store import save_run

# [latitude, longitude] along real paths, © OpenStreetMap contributors. "park" is a loop.
ROUTES = json.loads(Path(__file__).with_name("demo_routes.json").read_text())
WEEKS = 12
POINT_EVERY = 10  # seconds
# Days before the last run: what, where, km, minutes per km. A little long, as GPS points cut the corners.
RACES = {
    66: ("5K race", "bay", 5.2, 4.85),
    52: ("10K race", "park", 10.35, 5.05),
    41: ("Half marathon", "park", 21.8, 5.35),
}


def _plan() -> list[tuple[int, str, str, float, list[float]]]:
    """Days before the last run, title, route, km, and the pace of each kilometre."""
    rng = random.Random(4)
    plan = []
    for week in range(WEEKS):
        fitness = week * 0.02  # slower further back
        for day, title, route, km, pace in (
            (0, "Easy run", "bay", rng.uniform(5.5, 7.5), 6.1),
            (2, "Seawall long run", "park", 12.5 - week * 0.35 + rng.uniform(-0.5, 0.5), 6.05),
            # None lately, so a faster run is what the demo suggests next.
            (4, "Tempo run" if week else "Easy run", "bay", rng.uniform(6.0, 6.8), 5.25 if week else 6.2),
            (5, "Easy run", "bay", rng.uniform(5.0, 6.5), 6.15),
        ):
            ago = week * 7 + day
            if any(0 <= ago - race <= 2 or 0 < race - ago <= 1 for race in RACES):
                continue  # rest around a race
            paces = [pace + fitness + rng.uniform(-0.12, 0.12) for _ in range(math.ceil(km))]
            if title == "Tempo run":
                paces[0] = paces[-1] = paces[-2] = 6.1 + fitness
            plan.append((ago, title, route, km, paces))
    for ago, (title, route, km, pace) in RACES.items():
        plan.append((ago, title, route, km, [pace + rng.uniform(-0.06, 0.06) for _ in range(math.ceil(km))]))
    return plan


def _points(route: str, km: float, paces: list[float], start: datetime) -> list[dict[str, Any]]:
    """A GPS point every few seconds: laps of the park, or out along the bay and back."""
    lat, lon = np.array(ROUTES[route]).T
    north = np.radians(np.diff(lat))
    east = np.radians(np.diff(lon)) * np.cos(np.radians(lat[:-1]))
    along = np.concatenate(([0.0], np.cumsum(np.hypot(north, east)))) * EARTH_RADIUS_M / 1000
    length = along[-1]

    points, done, seconds = [], 0.0, 0
    while done < km:
        at = done % length if route == "park" else min(done, km - done)
        hill = 2 * math.pi * at / length
        points.append({
            "lat": round(float(np.interp(at, along, lat)), 7),
            "lon": round(float(np.interp(at, along, lon)), 7),
            "elevation_m": round(6 + 3 * math.sin(4 * hill) + math.sin(9 * hill), 1),
            "timestamp": start + timedelta(seconds=seconds),
        })
        done += POINT_EVERY / 60 / paces[int(done)]
        seconds += POINT_EVERY
    return points


def make_runs(last: date) -> list[tuple[Run, list[dict[str, Any]], list[dict[str, Any]]]]:
    """Every run with its points and splits, the newest one on the given day."""
    runs = []
    for ago, title, route, km, paces in _plan():
        # Pages show the visitor's own time, so this is early morning in eastern North America.
        start = datetime.combine(last - timedelta(days=ago), time(11, 10 + ago % 40), UTC)
        points = _points(route, km, paces, start)
        ended_at = points[-1]["timestamp"]
        stats = compute_pace_and_splits(points, start, ended_at)
        splits = stats.pop("splits")
        gain, loss = compute_elevation(points)
        runs.append((
            Run(title=title, started_at=start, ended_at=ended_at, elevation_gain_m=gain, elevation_loss_m=loss, **stats),
            points,
            splits,
        ))
    return runs


async def open_demo(db: AsyncSession) -> User:
    """The demo user, created on the first visit. Later visits move the runs forward so they stay recent."""
    # No password matches "!", and no one can register or sign in with a .invalid address.
    await db.execute(
        insert(User).values(email=DEMO_EMAIL, hashed_password="!").on_conflict_do_nothing(index_elements=[User.email])
    )
    # Locked, so two visitors at once don't both create or move the runs.
    user = (await db.execute(select(User).where(User.email == DEMO_EMAIL).with_for_update())).scalar_one()
    yesterday = datetime.now(UTC).date() - timedelta(days=1)
    newest = await db.scalar(select(func.max(Run.started_at)).where(Run.user_id == user.id))
    if newest is None:
        for run, points, splits in await asyncio.to_thread(make_runs, yesterday):
            run.user_id = user.id
            await save_run(db, run, points, splits)
        await measure_new_runs(db, user.id)
    elif (behind := yesterday - newest.astimezone(UTC).date()) > timedelta(0):
        mine = select(Run.id).where(Run.user_id == user.id)
        await db.execute(
            update(RunPoint).where(RunPoint.run_id.in_(mine)).values(timestamp=RunPoint.timestamp + behind),
            execution_options={"synchronize_session": False},
        )
        await db.execute(
            update(Run).where(Run.user_id == user.id)
            .values(started_at=Run.started_at + behind, ended_at=Run.ended_at + behind),
            execution_options={"synchronize_session": False},
        )
    return user
