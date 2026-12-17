"""Run with: python -m unittest"""
import unittest
from datetime import UTC, datetime

import numpy as np

from app.services.best_times import best_times
from app.services.pace_calculator import compute_pace_and_splits

METRES_PER_DEGREE = 6371008.8 * np.pi / 180


def run(speeds):
    """Points one second apart heading north at the given speeds in metres per second."""
    metres = np.concatenate(([0], np.cumsum(speeds)))
    return metres / METRES_PER_DEGREE, np.zeros(len(metres)), np.arange(len(metres)), metres[-1]


class BestTimesTest(unittest.TestCase):
    def test_finds_the_fast_part_inside_a_longer_run(self):
        times = best_times(*run([3.0] * 1000 + [5.0] * 200 + [3.0] * 1000))
        self.assertAlmostEqual(times["1000"], 200, delta=0.5)
        self.assertEqual(set(times), {"1000", "5000"})

    def test_pause_is_left_out(self):
        # 500 m in 125 s, a 10 minute stop with a 100 m walk, then 500 m in 125 s. Nothing is recorded while stopped.
        metres = np.concatenate((np.arange(126) * 4, 600 + np.arange(126) * 4))
        seconds = np.concatenate((np.arange(126), 725 + np.arange(126)))
        lat, lon = metres / METRES_PER_DEGREE, np.zeros(252)
        self.assertAlmostEqual(best_times(lat, lon, seconds, 1000, 251)["1000"], 251, delta=1)
        points = [
            {"lat": a, "lon": 0.0, "timestamp": datetime.fromtimestamp(s, UTC)} for a, s in zip(lat, seconds.tolist())
        ]
        splits = compute_pace_and_splits(points, None, None, 251)["splits"]
        self.assertAlmostEqual(sum(s["duration_seconds"] for s in splits), 251, delta=1)
        self.assertAlmostEqual(sum(s["distance_km"] for s in splits), 1, delta=0.01)

    def test_gap_the_watch_did_not_pause_for_still_counts(self):
        lat, lon, seconds, _ = run([4.0] * 300)
        keep = np.r_[0:100, 160:301]  # a tunnel
        self.assertAlmostEqual(best_times(lat[keep], lon[keep], seconds[keep], 1200, 300)["1000"], 250, delta=0.5)

    def test_stop_counts_when_the_watch_kept_running(self):
        self.assertAlmostEqual(best_times(*run([4.0] * 125 + [0.0] * 60 + [4.0] * 125))["1000"], 310, delta=0.5)

    def test_standing_at_the_start_is_not_counted(self):
        self.assertAlmostEqual(best_times(*run([0.0] * 30 + [4.0] * 250))["1000"], 250, delta=0.5)

    def test_gps_jump_is_not_speed(self):
        lat, lon, seconds, _ = run([3.0] * 400)
        lat[200:] += 2000 / METRES_PER_DEGREE
        self.assertAlmostEqual(best_times(lat, lon, seconds, 1200)["1000"], 333.3, delta=2)

    def test_exact_distance_counts_when_gps_reads_slightly_short(self):
        lat, lon, seconds, _ = run([4.0] * 1245)
        self.assertIn("5000", best_times(lat, lon, seconds, 5000))
        self.assertNotIn("5000", best_times(lat, lon, seconds, 4980))

    def test_run_without_gps(self):
        self.assertEqual(best_times([], [], [], 5000), {})


if __name__ == "__main__":
    unittest.main()
