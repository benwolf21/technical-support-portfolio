import unittest

from edges import verify


class EdgeTests(unittest.TestCase):
    normal = (0.125, 0, 0, 0, 0, -0.125)
    raw = (0, 0, 0, 0) + normal + (0, 0)

    def test_delay_counts_stereo_frames(self):
        self.assertEqual(verify(self.normal, self.raw, 2), 2)

    def test_missing_last_sample_identifies_the_channel(self):
        with self.assertRaisesRegex(ValueError, "frame 3, channel 2"):
            verify(self.normal[:-1] + (0,), self.raw, 2)

    def test_one_frame_shift_is_detected_even_at_the_same_length(self):
        with self.assertRaisesRegex(ValueError, "frame 1, channel 1"):
            verify((0, 0) + self.normal[:-2], self.raw, 2)

    def test_faulty_control_cannot_certify_an_export(self):
        for raw in [self.normal, (0,) + self.raw, self.raw[:8], (0,) * 12,
                    (0, 0) + self.normal[:-1] + (0,)]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                verify(self.normal, raw, 2)
