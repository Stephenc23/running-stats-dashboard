"""Parse GPX and produce structured point data for storage and calculation."""
import math
from datetime import datetime
from decimal import Decimal
from typing import Any

import gpxpy
import gpxpy.gpx
from dateutil import tz

# More than a day of running at one point a second.
MAX_POINTS = 100_000


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz.UTC)
    return dt.astimezone(tz.UTC)


def process_gpx_string(gpx_content: str) -> dict[str, Any]:
    """
    Parse GPX XML and return structured data for a single activity.
    Assumes one track with one segment (or merges all points in order).
    Returns dict with:
      - started_at: datetime (UTC)
      - ended_at: datetime | None (UTC)
      - points: list of {lat, lon, elevation_m, timestamp}
    """
    gpx = gpxpy.parse(gpx_content)
    points: list[dict[str, Any]] = []
    started_at: datetime | None = None
    ended_at: datetime | None = None

    for track in gpx.tracks:
        for segment in track.segments:
            for pt in segment.points:
                ts = _ensure_utc(pt.time)
                if ts is None:
                    continue
                # Also false for nan, which a file can contain.
                if not (-90 <= pt.latitude <= 90 and -180 <= pt.longitude <= 180) or len(points) >= MAX_POINTS:
                    raise gpxpy.gpx.GPXException("Impossible position, or too many points")
                if started_at is None or ts < started_at:
                    started_at = ts
                if ended_at is None or ts > ended_at:
                    ended_at = ts
                points.append({
                    "lat": Decimal(str(round(pt.latitude, 7))),
                    "lon": Decimal(str(round(pt.longitude, 7))),
                    "elevation_m": float(pt.elevation)
                    if pt.elevation is not None and math.isfinite(pt.elevation)
                    else None,
                    "timestamp": ts,
                })

    if not points:
        return {"started_at": started_at or datetime.now(tz.UTC), "ended_at": ended_at, "points": []}

    return {
        "started_at": started_at,
        "ended_at": ended_at,
        "points": points,
    }
