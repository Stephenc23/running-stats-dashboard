"""Run with: python -m unittest"""
import asyncio
import unittest
from datetime import UTC, date, datetime, timedelta
from unittest.mock import AsyncMock, Mock

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import ValidationError

from app.auth import DEMO_EMAIL, create_access_token, get_current_user, session_stamp
from app.models.user import User
from app.schemas.auth import UserCreate, UserLogin
from app.services.best_times import best_times
from app.services.demo import make_runs
from app.services.recommendations import advise


class DemoRunsTest(unittest.TestCase):
    def test_runs_are_believable_and_lead_to_a_run_worth_suggesting(self):
        last = date(2026, 6, 1)
        runs = []
        for run, points, splits in make_runs(last):
            run.best_times = best_times(
                [p["lat"] for p in points], [p["lon"] for p in points], [p["timestamp"].timestamp() for p in points],
                run.distance_km * 1000, run.duration_seconds,
            )
            runs.append(run)
            self.assertTrue(4.5 < run.avg_pace_min_per_km < 6.8, run.title)
            self.assertTrue(splits)
        runs.sort(key=lambda r: r.started_at, reverse=True)
        self.assertEqual(runs[0].started_at.date(), last)
        self.assertEqual(len({r.started_at.date() for r in runs}), len(runs))
        for distance in ("1000", "5000", "10000", "21097.5"):
            self.assertTrue(any(distance in r.best_times for r in runs), distance)
        # Visitors come at any time of the next day.
        for hour in range(24):
            now = datetime(2026, 6, 2, hour, tzinfo=UTC)
            self.assertEqual(advise(runs, now)["next"]["kind"], "tempo", now)
            self.assertEqual(sum(now - r.started_at < timedelta(days=7) for r in runs), 4, now)


class ReadOnlyTest(unittest.TestCase):
    def user_for(self, email, method):
        user = User(id=3, email=email, hashed_password="!")
        db = AsyncMock()
        db.execute.return_value = Mock(scalar_one_or_none=Mock(return_value=user))
        token = create_access_token({"sub": "3", "v": session_stamp(user)})
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        return asyncio.run(get_current_user(Mock(method=method), db, credentials))

    def test_the_demo_can_look_but_not_change(self):
        self.assertEqual(self.user_for(DEMO_EMAIL, "GET").id, 3)
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method), self.assertRaises(HTTPException) as caught:
                self.user_for(DEMO_EMAIL, method)
            self.assertEqual(caught.exception.status_code, 403)
        self.assertEqual(self.user_for("a@example.com", "DELETE").id, 3)

    def test_nobody_can_register_or_sign_in_as_the_demo(self):
        for schema in (UserCreate, UserLogin):
            with self.assertRaises(ValidationError):
                schema(email=DEMO_EMAIL, password="long enough")
