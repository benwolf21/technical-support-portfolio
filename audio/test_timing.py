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

    def test_sub_microsecond_difference_keeps_direction(self):
        # Just over one second at each rate. The difference is 1/7056000 s.
        a = timing.measure(self.clip("a.wav", 48000, 48037))
        b = timing.measure(self.clip("b.wav", 44100, 44134))
        for first, second, sign in [(a, b, 1), (b, a, -1)]:
            result = timing.diagnose(first, second)
            self.assertAlmostEqual(result["B_minus_A_ms"], sign / 7056, places=10)
            self.assertEqual(result["timing"], "different_rates_and_frame_counts")
        self.assertEqual(timing.diagnose(a, a)["B_minus_A_ms"], 0)

    def test_bad_layout_or_missing_partial_frame(self):
        path = self.clip("private.wav", 48000, 2)
        original = path.read_bytes()
        for start, size, value in [(40, 4, 9), (32, 2, 3), (28, 4, 96000)]:
            with self.subTest(offset=start):
                path.write_bytes(original[:start] + value.to_bytes(size, "little")
                                 + original[start + size:])
                with self.assertRaises(ValueError):
                    timing.measure(path)

    def test_partial_frame_within_riff(self):
        path = self.clip("private.wav", 48000, 2)
        raw = path.read_bytes()
        # Both a present stray byte and a missing byte inside a declared chunk.
        for tail in (b"x", b""):
            path.write_bytes(raw[:4] + (46).to_bytes(4, "little") + raw[8:40]
                             + (9).to_bytes(4, "little") + raw[44:] + tail)
            with self.assertRaises(ValueError):
                timing.measure(path)

    def test_odd_metadata_and_odd_mono_audio(self):
        path = self.folder / "mono.wav"
        with wave.open(str(path), "wb") as audio:
            audio.setparams((1, 1, 44100, 0, "NONE", ""))
            audio.writeframes(b"abc")
        self.assertEqual(timing.measure(path)["frames"], 3)
        raw = path.read_bytes()
        metadata = b"JUNK" + (5).to_bytes(4, "little") + b"data!\0"
        body = raw[8:36] + metadata + raw[36:47] + b"\0"
        path.write_bytes(b"RIFF" + len(body).to_bytes(4, "little") + body)
        self.assertEqual(timing.measure(path)["frames"], 3)
