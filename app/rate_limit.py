"""Limits on how often something can be tried."""
import time

from fastapi import HTTPException, status

# shortcut: counts live in this process, so they reset on a restart and don't span servers. Move to Redis before running two.
_attempts: dict[str, list[float]] = {}
_MAX_KEYS = 10_000


def limit(key: str, times: int, seconds: int) -> None:
    """Count an attempt, or refuse it with a 429 if there were too many lately."""
    now = time.monotonic()
    if len(_attempts) > _MAX_KEYS:
        for old in [k for k, expiries in _attempts.items() if expiries[-1] <= now]:
            del _attempts[old]
    recent = [expiry for expiry in _attempts.get(key, []) if expiry > now]
    if len(recent) >= times:
        wait = max(1, round((recent[0] - now) / 60))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many attempts. Try again in about {wait} min.",
            headers={"Retry-After": str(wait * 60)},
        )
    _attempts[key] = [*recent, now + seconds]


def forget(key: str) -> None:
    _attempts.pop(key, None)
