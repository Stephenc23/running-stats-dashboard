"""Suggest the next run from recent training and best times."""
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from statistics import median
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run import Run
from app.services.best_times import measure_new_runs

DAY = timedelta(days=1)
# Best times older than this say little about fitness now.
HISTORY = 120 * DAY

# Paces as multiples of 10K race pace, close to Daniels' training tables for 10K times of 40 to 65 minutes.
EASY_FROM, EASY_TO, TEMPO = 1.18, 1.32, 1.02
# Faster than this on average is no longer easy running.
HARD = 1.10
# Compared with the median run.
LONG = 1.10


def _rested(run: Run) -> bool:
    """Whether the run had long stops. Best times leave them out, so they can be faster than one straight run."""
    if not run.ended_at or not run.duration_seconds:
        return False
    return (run.ended_at - run.started_at).total_seconds() > run.duration_seconds * 1.05


def _paces(runs: Sequence[Run]) -> dict[str, Any] | None:
    """
    Training paces from the best effort of 5 km or more, compared as 10K times with Riegel's formula.
    Treadmill distance is an estimate, so it only counts when there is nothing measured by GPS.
    A run with long stops only counts when there is none without, or the paces would be too fast.
    """
    efforts = [
        (seconds * (10000 / float(metres)) ** 1.06, float(metres), seconds, run)
        for run in runs
        for metres, seconds in (run.best_times or {}).items()
        if float(metres) >= 5000
    ]
    if not efforts:
        return None
    seconds_10k, metres, seconds, run = min(efforts, key=lambda e: (bool(e[3].treadmill), _rested(e[3]), e[0]))
    pace = seconds_10k / 600
    return {
        "easy_from": pace * EASY_FROM,
        "easy_to": pace * EASY_TO,
        "tempo": pace * TEMPO,
        "race": pace,
        "distance_m": metres,
        "seconds": seconds,
        "run_id": run.id,
        "treadmill": bool(run.treadmill),
        "started_at": run.started_at,
    }


def _is_hard(run: Run, paces: dict[str, Any] | None) -> bool:
    if not paces:
        return False
    fastest_km = (run.best_times or {}).get("1000")
    return bool(
        (run.avg_pace_min_per_km and run.avg_pace_min_per_km <= paces["race"] * HARD)
        or (fastest_km and fastest_km / 60 <= paces["race"])
    )


def _half_km(km: float) -> float:
    return max(2.0, round(km * 2) / 2)


def advise(runs: Sequence[Run], now: datetime) -> dict[str, Any]:
    """
    Pick one next run. Runs are the last 120 days, newest first, each with a distance.
    Order matters: recover first, then whichever of the long and the faster run is most overdue, else run easy.
    """
    paces = _paces(runs)

    def km_since(days: float) -> float:
        return sum(r.distance_km for r in runs if now - r.started_at < days * DAY)

    week_km = km_since(7)
    # The four weeks before this one, or fewer for a newer runner.
    weeks = min(4.0, (now - runs[-1].started_at) / DAY / 7 - 1) if runs else 0
    usual = (km_since(35) - week_km) / weeks if weeks >= 1 else None
    if usual is not None and usual < 5:
        usual = None

    recent = [r for r in runs if now - r.started_at < 35 * DAY]
    typical = median(r.distance_km for r in recent) if recent else 0
    # A tempo run is often a bit longer than usual without being a long run. A long race still is one.
    last_long = next(
        (r for r in recent if r.distance_km >= typical * (1.5 if _is_hard(r, paces) else LONG)), None
    )
    last_hard = next((r for r in recent if _is_hard(r, paces)), None)

    def answer(kind: str, title: str, detail: str, reason: str, km: float | None = None) -> dict[str, Any]:
        pace_from = pace_to = minutes = None
        if km:
            if paces and kind == "tempo":
                pace_from = pace_to = paces["tempo"]
                minutes = round(20 + 3 * paces["easy_from"])
            elif paces:
                pace_from, pace_to = paces["easy_from"], paces["easy_to"]
                minutes = round(km * (pace_from + pace_to) / 2)
            else:
                usual_paces = [r.avg_pace_min_per_km for r in recent if r.avg_pace_min_per_km]
                minutes = round(km * median(usual_paces)) if usual_paces else None
        return {
            "next": {
                "kind": kind, "title": title, "detail": detail, "reason": reason,
                "distance_km": km, "minutes": minutes, "pace_from": pace_from, "pace_to": pace_to,
            },
            "week_km": round(week_km, 1),
            "usual_week_km": round(usual, 1) if usual else None,
            "last_long_at": last_long.started_at if last_long else None,
            "last_hard_at": last_hard.started_at if last_hard else None,
            "paces": paces,
        }

    if not recent:
        return answer(
            "easy",
            "Ease back in" if runs else "Start with an easy run",
            "Go slowly enough to chat, and walk whenever you need to.",
            "You haven't run in the last five weeks, so start well below what you used to do." if runs
            else "There are no recent runs to go on yet. A short one is a good start.",
            3.0,
        )

    since_last = now - recent[0].started_at
    tough = _is_hard(recent[0], paces) or recent[0] is last_long
    # A sharp jump in distance is a common way to get hurt, so stay near the usual week.
    limit = max(usual * 1.3, usual + 5) if usual else None
    # Half a day short of a week, so a weekly long run started a bit earlier than last time isn't counted twice.
    room = limit - km_since(6.5) if limit else float("inf")
    short = _half_km(min(typical * 0.7, 6))

    if room < 3:
        reason = f"You've run {week_km:.1f} km in the last 7 days and your usual week is {usual:.1f} km. Big jumps are a common way to get hurt."
        if since_last < 1.5 * DAY:
            return answer("rest", "Rest day", f"Take today off, then run an easy {short:g} km when your legs feel fresh.", reason)
        return answer("easy", "Short easy run", "Keep it short and slow. Let your body catch up with the extra distance.", reason, short)

    if tough and since_last < 1.25 * DAY:
        what = "long" if recent[0] is last_long else "fast"
        return answer(
            "rest", "Rest day", f"Take today off, then run an easy {short:g} km tomorrow.",
            f"Your last run was a {what} one. You get fitter while you recover from it, not during it.",
        )
    month = sum(now - r.started_at < 28 * DAY for r in recent)
    # People who already run most days can take more in a row.
    in_a_row = 3 if month < 20 else 5
    if sum(now - r.started_at < (in_a_row + 0.25) * DAY for r in recent) >= in_a_row:
        return answer(
            "rest", "Rest day", "Take today off. A walk is fine.",
            f"You've run {in_a_row} times in the last {in_a_row} days. A day off lets that training sink in.",
        )
    if tough and since_last < 2 * DAY:
        return answer(
            "easy", "Recovery run", "Slower than feels natural. You should be able to chat the whole way.",
            "Your last run was a demanding one, so this one is only to loosen up.", short,
        )

    easy_km = _half_km(min(typical, room))
    if month < 4:
        return answer(
            "easy", "Easy run", "Go slowly enough to chat.",
            f"You've run {month} {'time' if month == 1 else 'times'} in four weeks. Getting to two or three runs a week matters more than going long or fast.",
            easy_km,
        )

    def days_ago(run: Run | None) -> float:
        return (now - run.started_at) / DAY if run else 35

    longest = max(r.distance_km for r in recent)
    # A little further than lately, but not more than about half the week in one go.
    long_km = _half_km(min(max(longest * 1.1, typical * 1.2), max(typical * 1.25, (usual or 0) * 0.5)))
    tempo_km = round(3 + 20 / paces["tempo"], 1) if paces else 0
    long_due = days_ago(last_long) >= 6.5 and long_km <= room
    tempo_due = bool(paces) and month >= 8 and days_ago(last_hard) >= 6 and tempo_km <= min(room, typical * 1.25)

    if long_due and not (tempo_due and days_ago(last_hard) > days_ago(last_long)):
        when = f"Your last long run was {days_ago(last_long):.0f} days ago." if last_long else "Your runs have all been about the same length lately."
        return answer(
            "long", "Long run", "Easy pace all the way. Slow down instead of stopping, and walk the hills if you need to.",
            f"{when} One longer run a week builds endurance.", long_km,
        )
    if tempo_due:
        when = f"It's been {days_ago(last_hard):.0f} days since you ran fast." if last_hard else "All your recent running has been easy."
        return answer(
            "tempo", "Tempo run", "Run 2 km easy, then 20 minutes at tempo pace, then 1 km easy. It should feel hard but steady.",
            f"{when} You've run often enough lately to handle one faster session.", tempo_km,
        )
    return answer(
        "easy", "Easy run", "Go slowly enough to chat.",
        "Your long and fast running is up to date. Easy distance is what holds it all together." if month >= 8
        else "Steady, easy running is what you'll get the most from right now.",
        easy_km,
    )


async def get_recommendations(db: AsyncSession, user_id: int) -> dict[str, Any]:
    await measure_new_runs(db, user_id)
    now = datetime.now(UTC)
    runs = await db.scalars(
        select(Run)
        .where(Run.user_id == user_id, Run.started_at >= now - HISTORY, Run.distance_km > 0)
        .order_by(Run.started_at.desc())
    )
    return advise(runs.all(), now)
