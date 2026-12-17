"""Distance per week for the dashboard chart."""
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

WEEKS = 12


def weekly_distance(runs: Iterable[tuple[datetime, float | None]], now: datetime) -> list[dict[str, Any]]:
    """
    Sum (started_at, distance_km) pairs into the last 12 seven-day periods, oldest first.
    Periods count back from now, so the latest one is always a full week and matches runs_this_week.
    """
    totals = [0.0] * WEEKS
    for started_at, distance_km in runs:
        # A watch with a fast clock can put a run in the future; count it as this week.
        weeks_ago = max(0, (now - started_at) // timedelta(days=7))
        if weeks_ago < WEEKS:
            totals[weeks_ago] += distance_km or 0
    return [
        {"week_ending": now - timedelta(weeks=i), "distance_km": round(totals[i], 2)}
        for i in reversed(range(WEEKS))
    ]
