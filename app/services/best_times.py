"""Fastest time over standard distances, found anywhere inside a run."""
from typing import Any

import numpy as np
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run import Run, RunPoint
from app.services.pace_calculator import moving_steps

DISTANCES_M = (1000, 5000, 10000, 21097.5)
EARTH_RADIUS_M = 6371008.8
# Nobody runs this fast, so a jump like this is the GPS losing its place.
MAX_SPEED_M_S = 11
# Runs measured per request, so the first look at a long history can't time out.
BATCH = 50


def best_times(
    lat: Any, lon: Any, seconds: Any, distance_m: float | None, moving_seconds: float | None = None
) -> dict[str, float]:
    """
    Fastest seconds for each distance the run covers, keyed by metres.
    Pauses don't count if moving_seconds says how long the run took without them.
    """
    if len(lat) < 2:
        return {}
    lat, lon = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    seconds = np.asarray(seconds, float)
    moving, paused = moving_steps(seconds, moving_seconds)
    haversine = (
        np.sin(np.diff(lat) / 2) ** 2 + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(np.diff(lon) / 2) ** 2
    )
    steps = 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(haversine))
    steps[paused | (steps > MAX_SPEED_M_S * np.diff(seconds))] = 0
    covered = np.concatenate(([0.0], np.cumsum(steps)))

    # Match the run's official distance, so a 5.00 km run isn't missed because the points add up to 4.98.
    # A bigger gap means missing GPS, and stretching over that would invent speed.
    if distance_m and covered[-1] and abs(distance_m / covered[-1] - 1) < 0.03:
        covered *= distance_m / covered[-1]
    return fastest(covered, np.concatenate(([0.0], np.cumsum(moving))))


def fastest(covered: Any, seconds: Any) -> dict[str, float]:
    """The same, from metres covered so far at each moment."""
    times = {}
    for target in DISTANCES_M:
        # A centimetre of slack for rounding.
        ends = covered >= target - 0.01
        if ends.any():
            starts = np.interp(np.maximum(covered[ends] - target, 0), covered, seconds)
            times[str(target)] = round(float((seconds[ends] - starts).min()), 1)
    return times


async def measure_new_runs(db: AsyncSession, user_id: int) -> int:
    """Fill in best_times for runs that don't have them yet. Returns how many are still waiting."""
    waiting = (
        await db.execute(
            select(Run.id, Run.distance_km, Run.duration_seconds)
            .where(Run.user_id == user_id, Run.best_times.is_(None))
            .order_by(Run.started_at.desc())
        )
    ).all()
    for run_id, distance_km, moving_seconds in waiting[:BATCH]:
        points = (
            await db.execute(
                select(RunPoint.latitude, RunPoint.longitude, RunPoint.timestamp)
                .where(RunPoint.run_id == run_id)
                .order_by(RunPoint.sequence)
            )
        ).all()
        times = best_times(
            [p.latitude for p in points],
            [p.longitude for p in points],
            [p.timestamp.timestamp() for p in points],
            (distance_km or 0) * 1000,
            moving_seconds,
        )
        await db.execute(update(Run).where(Run.id == run_id).values(best_times=times))
    return max(0, len(waiting) - BATCH)
