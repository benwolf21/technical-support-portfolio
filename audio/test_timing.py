import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import wave

import timing


class TimingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def clip(self, name, rate, frames):
        path = self.folder / name
        with wave.open(str(path), "wb") as f:
            f.setparams((2, 2, rate, 0, "NONE", ""))
            f.writeframes(bytes(4 * frames))
        return path

    def test_header_change_matches_demo_without_identifying_the_song(self):
        a = self.clip("private-a.wav", 48000, 384000)
        b = self.clip("private-b.wav", 44100, 384000)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            timing.main([str(a), str(b)])
        self.assertNotIn("private", out.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["B_minus_A_ms"], 707.483)
        self.assertEqual(report["timing"], "same_frame_count_different_rate")

    def test_resampled_duration_and_short_exports(self):
        a = timing.measure(self.clip("a.wav", 48000, 48000))
        for rate, frames, expected in [
            (44100, 44100, "equal_duration"),
            (48000, 47999, "different_frame_count"),
            (44100, 44099, "different_rates_and_frame_counts"),
        ]:
            b = timing.measure(self.clip("b.wav", rate, frames))
            result = timing.diagnose(a, b)
            self.assertEqual(result["timing"], expected)
            self.assertEqual(result["B_minus_A_ms"] < 0, frames != rate)

    def test_truncation_is_reported_without_printing_paths(self):
        a = self.clip("private-a.wav", 48000, 50000)
        b = self.clip("private-b.wav", 48000, 50000)
        b.write_bytes(b.read_bytes()[:-1])
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            timing.main([str(a), str(b)])
        self.assertIn("B could not be read", err.getvalue())
        self.assertNotIn("private", err.getvalue())
