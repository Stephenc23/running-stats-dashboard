"""Run with: python -m unittest"""
import unittest
from datetime import UTC, datetime, timedelta

from app.live_sync import _values, not_sent
from app.models.run import Run

START = datetime(2026, 1, 15, 7, tzinfo=UTC)


class NotSentTest(unittest.TestCase):
    def test_skips_runs_already_there_deleted_or_uploaded(self):
        runs = [Run(garmin_id=n, started_at=START + timedelta(days=n)) for n in (1, 2, 3)]
        uploaded = [START + timedelta(days=2, seconds=50)]
        self.assertEqual([r.garmin_id for r in not_sent(runs, {1}, uploaded)], [3])

    def test_copy_gets_the_live_account_and_a_new_id(self):
        values = _values(Run(id=7, user_id=14, garmin_id=3, treadmill=True), user_id=1)
        self.assertNotIn("id", values)
        self.assertEqual((values["user_id"], values["garmin_id"], values["treadmill"]), (1, 3, True))


if __name__ == "__main__":
    unittest.main()
