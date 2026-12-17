"""Run with: python -m unittest"""
import unittest
from datetime import UTC, datetime, timedelta

from app.models.run import Run
from app.services.recommendations import DAY, advise

NOW = datetime(2026, 6, 1, 7, tzinfo=UTC)


def run(days_ago, km, pace=6.5, now=NOW):
    times = {str(m): pace * 60 * m / 1000 for m in (1000, 5000, 10000) if km * 1000 >= m}
    return Run(
        id=1, started_at=now - timedelta(days=days_ago), distance_km=km, avg_pace_min_per_km=pace, best_times=times
    )


# Four runs a week for six weeks, and one 25-minute 5K two months ago to set the paces.
STEADY = [run(d, km) for w in range(6) for d, km in ((w * 7 + 2, 6), (w * 7 + 3.5, 6), (w * 7 + 5, 6), (w * 7 + 6.9, 9))]
RACE = run(60, 5, 5.0)


class AdviseTest(unittest.TestCase):
    def kind(self, runs):
        return advise(sorted(runs, key=lambda r: r.started_at, reverse=True), NOW)["next"]["kind"]

    def test_new_runner(self):
        self.assertEqual(advise([], NOW)["next"]["distance_km"], 3)

    def test_paces_come_from_the_best_recent_effort(self):
        paces = advise([*STEADY, RACE], NOW)["paces"]
        self.assertAlmostEqual(paces["race"], 5.21, places=2)  # a 25:00 5K is worth about 52:07 for 10K
        self.assertLess(paces["tempo"], paces["easy_from"])

    def test_treadmill_times_only_count_when_there_is_no_gps(self):
        indoor = run(3, 5, 4.5)
        indoor.treadmill = True
        self.assertFalse(advise([indoor, RACE], NOW)["paces"]["treadmill"])
        self.assertTrue(advise([indoor], NOW)["paces"]["treadmill"])

    def test_runs_with_long_stops_do_not_set_the_paces(self):
        intervals = run(3, 5, 4.5)
        intervals.duration_seconds = 1350
        intervals.ended_at = intervals.started_at + timedelta(seconds=2000)
        self.assertEqual(advise([intervals, RACE], NOW)["paces"]["seconds"], 1500)
        self.assertEqual(advise([intervals], NOW)["paces"]["seconds"], 1350)

    def test_long_run_when_due(self):
        self.assertEqual(self.kind([STEADY[0], run(3.5, 5, 5.2), *STEADY[2:], RACE]), "long")

    def test_rest_after_a_long_or_fast_run(self):
        self.assertEqual(self.kind([run(0.5, 10), *STEADY, RACE]), "rest")
        self.assertEqual(self.kind([run(0.5, 5, 5.2), *STEADY, RACE]), "rest")

    def test_easy_the_day_after_resting(self):
        self.assertEqual(self.kind([run(1.5, 10), *STEADY, RACE]), "easy")

    def test_jump_in_distance_means_back_off(self):
        result = advise([run(0.5, 8), run(1.5, 8), run(2, 8), *STEADY, RACE], NOW)
        self.assertEqual(result["next"]["kind"], "rest")
        self.assertIn("usual week is 27.0 km", result["next"]["reason"])

    def test_tempo_once_the_long_run_is_done(self):
        self.assertEqual(self.kind([run(2.5, 10), *STEADY[1:], RACE]), "tempo")

    def test_no_fast_running_for_someone_who_rarely_runs(self):
        self.assertEqual(self.kind([run(4, 5), run(15, 5), RACE]), "easy")

    def test_following_the_advice_for_months_stays_sensible(self):
        for per_week, km, pace in ((2, 3, 7.5), (3, 5, 6.5), (4, 8, 5.8), (6, 12, 5.0)):
            with self.subTest(per_week=per_week, km=km):
                now = NOW
                runs = [run(i * 7 / per_week + 1, km, pace, now) for i in range(per_week * 6)]
                kinds = []
                for _ in range(16 * 7):
                    result = advise(runs, now)
                    plan = result["next"]
                    kinds.append(plan["kind"])
                    if plan["distance_km"]:
                        speed = plan["pace_from"] if plan["kind"] == "tempo" else pace * 1.2
                        done = run(0, plan["distance_km"], speed or pace, now)
                        runs = [done, *(r for r in runs if now - r.started_at < 120 * DAY)]
                        week = sum(r.distance_km for r in runs if now - r.started_at < 7 * DAY)
                        usual = result["usual_week_km"]
                        if usual:
                            self.assertLessEqual(week, max(usual * 1.3, usual + 5) + 2)
                    now += DAY
                text = "".join(k[0] for k in kinds)
                self.assertNotRegex(text, "[lt][elt]")  # always a rest day after a long or fast one
                self.assertNotRegex(text, "[elt]{6}")
                self.assertIn("l", text)


if __name__ == "__main__":
    unittest.main()
