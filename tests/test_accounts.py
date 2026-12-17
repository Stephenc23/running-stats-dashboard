"""Run with: python -m unittest"""
import asyncio
import unittest
from unittest.mock import AsyncMock

from fastapi import HTTPException
from gpxpy.gpx import GPXException

from app import rate_limit
from app.auth import create_access_token, create_reset_token, session_stamp, user_for_reset_token
from app.models.user import User
from app.services.gps_processor import process_gpx_string


class ResetTokenTest(unittest.TestCase):
    def setUp(self):
        self.user = User(id=7, email="a@example.com", hashed_password="old-hash")
        self.db = AsyncMock()
        self.db.get.return_value = self.user

    def check(self, token):
        return asyncio.run(user_for_reset_token(self.db, token))

    def test_works_until_the_password_changes(self):
        token = create_reset_token(self.user)
        self.assertIs(self.check(token), self.user)
        stamp = session_stamp(self.user)
        self.user.hashed_password = "new-hash"
        self.assertIsNone(self.check(token))
        self.assertNotEqual(session_stamp(self.user), stamp)

    def test_other_tokens_are_refused(self):
        for token in ("", "x.y.z", create_access_token({"sub": "7"}), create_access_token({"sub": "x"})):
            with self.subTest(token):
                self.assertIsNone(self.check(token))


class LimitTest(unittest.TestCase):
    def test_refuses_then_forgets(self):
        for _ in range(3):
            rate_limit.limit("test", 3, 60)
        with self.assertRaises(HTTPException) as caught:
            rate_limit.limit("test", 3, 60)
        self.assertEqual(caught.exception.status_code, 429)
        rate_limit.limit("someone else", 3, 60)
        rate_limit.forget("test")
        rate_limit.limit("test", 3, 60)

    def test_old_attempts_do_not_count(self):
        rate_limit.limit("old", 1, -1)
        rate_limit.limit("old", 1, 60)


class ImpossibleGpxTest(unittest.TestCase):
    def test_bad_positions_are_refused(self):
        for lat, lon in (("999", "0"), ("nan", "0"), ("0", "inf")):
            gpx = (
                '<gpx version="1.1" creator="t"><trk><trkseg>'
                f'<trkpt lat="{lat}" lon="{lon}"><time>2026-01-15T07:00:00Z</time></trkpt></trkseg></trk></gpx>'
            )
            with self.subTest(lat=lat, lon=lon), self.assertRaises(GPXException):
                process_gpx_string(gpx)


if __name__ == "__main__":
    unittest.main()
