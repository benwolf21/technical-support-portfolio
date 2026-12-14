import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import wave

import stereo


class StereoTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def clip(self, name, samples, width=3, rate=48000, channels=2):
        path = self.folder / ('private-' + name + '.wav')
        with wave.open(str(path), 'wb') as out:
            out.setparams((channels, width, rate, 0, 'NONE', ''))
            out.writeframes(b''.join(value.to_bytes(width, 'little', signed=True)
                                     for row in samples for value in row))
        return path

    def test_final_bit_after_two_full_blocks(self):
        prefix = [(1, -1)] * 16384
        a = self.clip('a', prefix + [(-8388608, 8388607)])
        b = self.clip('b', prefix + [(-8388607, 8388607)])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(stereo.main([str(a), str(b)]), 1)
        self.assertNotIn('private', out.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result['left']['different'], 1)
        self.assertEqual(result['left']['first_frame'], 16385)
        self.assertIsNone(result['right']['first_frame'])
        self.assertFalse(result['right']['silent'])

    def test_silence_copy_swap_and_restore(self):
        for width in (2, 3):
            a = self.clip('a', [(0, 0), (-3, 7)], width)
            for pair, counts, silent, cross in [
                ((0, 7), (1, 0), (True, False), (False, False)),
                ((7, 7), (1, 0), (False, False), (True, False)),
                ((7, -3), (1, 1), (False, False), (True, True)),
                ((-3, 7), (0, 0), (False, False), (False, False)),
            ]:
                with self.subTest(width=width, export=pair):
                    b = self.clip('b', [(0, 0), pair], width)
                    result = stereo.compare(a, b)
                    self.assertEqual(result['identical_samples'], counts == (0, 0))
                    for key, expected in [('different', counts), ('silent', silent),
                                          ('matches_opposite_source', cross)]:
                        self.assertEqual(tuple(result[s][key] for s in ('left', 'right')), expected)

    def test_identical_silent_channels_are_not_a_failed_comparison(self):
        path = self.clip('silent', [(0, 0)])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(stereo.main([str(path), str(path)]), 0)
        self.assertTrue(json.loads(out.getvalue())['identical_samples'])

    def test_reject_rounded_bit_depth(self):
        # wave reports a 20-bit declaration as three bytes per sample.
        path = self.clip('padded', [(1, 2)])
        data = bytearray(path.read_bytes())
        data[34:36] = (20).to_bytes(2, 'little')
        path.write_bytes(data)
        with self.assertRaises(ValueError):
            stereo.compare(path, path)

    def test_incompatible_or_damaged_inputs_never_produce_a_match(self):
        a = self.clip('a', [(1, 2)])
        damaged = self.clip('bad', [(1, 2)])
        damaged.write_bytes(damaged.read_bytes()[:-1])
        for b in [damaged, self.clip('mono', [(1,)], channels=1),
                  self.clip('short', []), self.clip('long', [(1, 2)] * 2),
                  self.clip('rate', [(1, 2)], rate=44100), self.clip('bits', [(1, 2)], width=2)]:
            with self.subTest(path=b), contextlib.redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as stopped:
                    stereo.main([str(a), str(b)])
                self.assertEqual(stopped.exception.code, 2)
                self.assertNotIn('private', err.getvalue())
