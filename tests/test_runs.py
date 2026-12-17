"""Run with: python -m unittest"""
import asyncio
import unittest
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException

from app.api.routes.runs import _process_and_save_run
from app.services.weekly_distance import WEEKS, weekly_distance

NOW = datetime(2026, 1, 15, 12, tzinfo=UTC)


class WeeklyDistanceTest(unittest.TestCase):
    def test_runs_land_in_the_right_week(self):
        runs = [
            (NOW + timedelta(hours=1), 1.0),  # fast watch clock
            (NOW - timedelta(days=6), 5.0),
            (NOW - timedelta(days=8), 10.0),
            (NOW - timedelta(days=9), None),
            (NOW - timedelta(days=83), 3.0),
            (NOW - timedelta(days=84), 99.0),  # too old
        ]
        weeks = weekly_distance(runs, NOW)
        self.assertEqual([w["distance_km"] for w in weeks], [3.0] + [0] * (WEEKS - 3) + [10.0, 6.0])
        self.assertEqual(weeks[-1]["week_ending"], NOW)


class BadGpxTest(unittest.TestCase):
    def test_broken_files_are_a_400(self):
        for content in ("", "not xml", "<gpx><trk>", '<gpx><trk><trkseg><trkpt lat="x" lon="1"/></trkseg></trk></gpx>'):
            with self.subTest(content), self.assertRaises(HTTPException) as caught:
                asyncio.run(_process_and_save_run(None, 1, content, None, None))
            self.assertEqual(caught.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
