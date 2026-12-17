"""Run with: python -m unittest"""
import io
import unittest
import zipfile
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from urllib.error import HTTPError

from garmin_fit_sdk import Encoder, Profile

from app.models.run import Run
from app.services.garmin import (
    TOKEN_PATH, GarminError, Recording, _request, decrypt_key, encrypt_key, measure, read_recording, retry_wait,
)

START = datetime(2026, 1, 15, 7, tzinfo=UTC)


def zipped(name: str, content: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr(name, content)
    return buffer.getvalue()


class ReadRecordingTest(unittest.TestCase):
    def test_fit(self):
        encoder = Encoder()
        encoder.on_mesg(Profile["mesg_num"]["FILE_ID"], {"manufacturer": "development", "type": "activity"})
        record = Profile["mesg_num"]["RECORD"]
        encoder.on_mesg(record, {"timestamp": START, "heart_rate": 90})  # before the GPS has a fix
        encoder.on_mesg(record, {
            "timestamp": START + timedelta(seconds=5),
            "position_lat": round(51.5 * 2**31 / 180),
            "position_long": round(-0.12 * 2**31 / 180),
            "enhanced_altitude": 24.0,
        })
        points = read_recording(zipped("1_ACTIVITY.fit", bytes(encoder.close()))).points
        self.assertEqual(len(points), 1)
        self.assertAlmostEqual(float(points[0]["lat"]), 51.5, places=6)
        self.assertAlmostEqual(float(points[0]["lon"]), -0.12, places=6)
        self.assertEqual(points[0]["elevation_m"], 24.0)
        self.assertEqual(points[0]["timestamp"], START + timedelta(seconds=5))

    def test_gpx(self):
        gpx = (
            '<gpx version="1.1" creator="t"><trk><trkseg>'
            '<trkpt lat="51.5" lon="-0.12"><time>2026-01-15T07:00:00Z</time></trkpt>'
            "</trkseg></trk></gpx>"
        )
        self.assertEqual(read_recording(zipped("1.gpx", gpx.encode())).points[0]["timestamp"], START)


class TreadmillTest(unittest.TestCase):
    def test_file_without_gps(self):
        encoder = Encoder()
        encoder.on_mesg(Profile["mesg_num"]["FILE_ID"], {"manufacturer": "development", "type": "activity"})
        for second in range(3):
            encoder.on_mesg(
                Profile["mesg_num"]["RECORD"], {"timestamp": START + timedelta(seconds=second), "distance": second * 3.0}
            )
        encoder.on_mesg(Profile["mesg_num"]["SESSION"], {"sport": "running", "sub_sport": "treadmill"})
        recording = read_recording(zipped("1_ACTIVITY.fit", bytes(encoder.close())))
        self.assertEqual((recording.points, recording.treadmill), ([], True))
        self.assertEqual([metres for _, metres in recording.track], [0, 3, 6])

    def test_splits_and_bests_follow_the_corrected_distance(self):
        # The watch counted 4 km at 3 m/s, then 1 km at 4 m/s. The runner corrected it to 5.5 km.
        metres = [*range(0, 4000, 3), *range(4000, 5001, 4)]
        track = [(START + timedelta(seconds=i), float(m)) for i, m in enumerate(metres)]
        run = Run(distance_km=5.5, started_at=START)
        splits = measure(run, Recording(track=track, treadmill=True))
        self.assertTrue(run.treadmill)
        self.assertEqual([s["distance_km"] for s in splits], [1, 1, 1, 1, 1, 0.5])
        self.assertAlmostEqual(sum(s["duration_seconds"] for s in splits), len(metres) - 1, places=1)
        self.assertAlmostEqual(run.best_times["1000"], 1000 / 4.4, delta=1)
        self.assertEqual(set(run.best_times), {"1000", "5000"})

    def test_exact_distance_has_no_part_kilometre(self):
        track = [(START + timedelta(seconds=i), 1.5 + i * 2.9) for i in range(1700)]
        splits = measure(Run(distance_km=5.0, started_at=START), Recording(track=track))
        self.assertEqual([s["distance_km"] for s in splits], [1] * 5)

    def test_gps_runs_are_still_measured_by_gps(self):
        run = Run(distance_km=5.0, started_at=START, ended_at=START)
        points = [{"lat": 51.5 + i / 1000, "lon": 0.0, "timestamp": START + timedelta(minutes=i)} for i in range(3)]
        measure(run, Recording(points=points, track=[(START, 0.0), (START + timedelta(hours=1), 5000.0)]))
        self.assertIsNone(run.best_times)


class KeyTest(unittest.TestCase):
    def test_key_is_not_stored_in_plain_text(self):
        encrypted = encrypt_key("my-key")
        self.assertNotIn("my-key", encrypted)
        self.assertEqual(decrypt_key(encrypted), "my-key")

    def test_failed_request_logs_the_answer_but_not_the_key(self):
        refused = HTTPError("https://garmin.test", 503, "", {}, io.BytesIO(b"down for repairs"))
        with patch("app.services.garmin.urlopen", side_effect=refused), self.assertLogs("app.services.garmin") as logs:
            with self.assertRaises(GarminError):
                _request(TOKEN_PATH, "ApiKey my-key", "POST")
        self.assertIn("503", logs.output[0])
        self.assertIn("down for repairs", logs.output[0])
        self.assertNotIn("my-key", logs.output[0])


class RetryWaitTest(unittest.TestCase):
    def test_waits_as_long_as_garmin_asks(self):
        self.assertEqual(retry_wait(b'{"count":101,"limit":100,"retryInSeconds":40}', None).total_seconds(), 45)
        self.assertEqual(retry_wait(b"", "120").total_seconds(), 125)

    def test_waits_a_day_when_blocked_and_an_hour_when_unsure(self):
        self.assertEqual(retry_wait(b'{"retryInSeconds":-1}', None), timedelta(days=1))
        for body in (b"", b"<html>", b"[]", b'{"retryInSeconds":null}'):
            self.assertEqual(retry_wait(body, None), timedelta(seconds=3605))


if __name__ == "__main__":
    unittest.main()
