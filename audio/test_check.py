"""Exercise the same file boundary as the Wolf Halo command-line comparison."""
import math
from pathlib import Path
import struct
import tempfile
import unittest

import check


class RenderTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "render.wav"

    def write_render(self, *, rate=48000, channels=2, codec="pcm_f32le",
                     samples=72000, value=0.125):
        # Keep the *same* sequence of values when changing the declared format.
        data = struct.pack("<f", value) * samples
        check.run("ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(rate),
                  "-ac", str(channels), "-i", "pipe:0", "-c:a", codec, self.path,
                  data=data)

    def test_float_stereo_at_48_khz_keeps_every_sample(self):
        self.write_render()
        self.assertEqual(check.read_render(self.path), (0.125,) * 72000)

    def test_wrong_clock_can_preserve_every_sample(self):
        self.write_render(rate=44100)
        decoded = check.run("ffmpeg", "-v", "error", "-i", self.path, "-f", "f32le", "-")
        self.assertEqual(check.unpack(decoded), (0.125,) * 72000)
        with self.assertRaisesRegex(ValueError, "sample_rate.*48000.*44100"):
            check.read_render(self.path)

    def test_mono_at_twice_the_duration_is_rejected(self):
        self.write_render(channels=1)
        with self.assertRaisesRegex(ValueError, "channels.*2.*1"):
            check.read_render(self.path)

    def test_integer_wav_is_rejected_even_for_an_exactly_representable_value(self):
        self.write_render(codec="pcm_s16le")
        with self.assertRaisesRegex(ValueError, "codec_name.*pcm_f32le.*pcm_s16le"):
            check.read_render(self.path)

    def test_missing_frame_is_rejected(self):
        self.write_render(samples=71998)
        with self.assertRaisesRegex(ValueError, "36,000 stereo frames"):
            check.read_render(self.path)

    def test_nonfinite_samples_are_rejected(self):
        for value in [math.nan, math.inf, -math.inf]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Nonfinite"):
                check.unpack(struct.pack("<f", value) * 72000)


if __name__ == "__main__":
    unittest.main()
