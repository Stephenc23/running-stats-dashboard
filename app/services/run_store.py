"""Save a run with its GPS points and splits."""
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run import Run, RunPoint, Split


async def save_run(
    db: AsyncSession, run: Run, points: list[dict[str, Any]], splits: list[dict[str, Any]]
) -> None:
    db.add(run)
    await db.flush()
    db.add_all(
        RunPoint(
            run_id=run.id,
            sequence=seq,
            latitude=p["lat"],
            longitude=p["lon"],
            elevation_m=p.get("elevation_m"),
            timestamp=p["timestamp"],
        )
        for seq, p in enumerate(points)
    )
    db.add_all(
        Split(
            run_id=run.id,
            split_index=s["split_index"],
            distance_km=s["distance_km"],
            duration_seconds=s["duration_seconds"],
            pace_min_per_km=s["pace_min_per_km"],
            elevation_gain_m=s.get("elevation_gain_m"),
        )
        for s in splits
    )
    await db.flush()
