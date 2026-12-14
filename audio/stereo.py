"""Check sample identity on aligned, unprocessed stereo PCM16 or PCM24 WAVs."""
import argparse
import json
import struct
import wave
from contextlib import ExitStack

from timing import verify_layout


def compare(reference, export):
    with ExitStack() as stack:
        streams = []
        for path in (reference, export):
            source = stack.enter_context(open(path, 'rb'))
            clip = stack.enter_context(wave.open(source, 'rb'))
            if (clip.getnchannels() != 2 or clip.getsampwidth() not in (2, 3)
                    or clip.getframerate() <= 0 or clip.getnframes() <= 0):
                raise ValueError
            streams.append((source, clip))
        (_, a), (_, b) = streams
        if a.getparams()[:4] != b.getparams()[:4]:
            raise ValueError

        width = a.getsampwidth()
        stride = 2 * width
        zero = bytes(width)
        fields = struct.Struct(f'{width}s{width}s')
        sides = [{'different': 0, 'first_frame': None, 'silent': True,
                  'matches_opposite_source': True} for _ in range(2)]
        offset = 0
        while offset < a.getnframes():
            count = min(8192, a.getnframes() - offset)
            block_a, block_b = a.readframes(count), b.readframes(count)
            if len(block_a) != count * stride or len(block_b) != count * stride:
                raise ValueError
            pairs = zip(fields.iter_unpack(block_a), fields.iter_unpack(block_b))
            for frame, (before, after) in enumerate(pairs, offset + 1):
                for i, side in enumerate(sides):
                    if after[i] != before[i]:
                        side['different'] += 1
                        if side['first_frame'] is None:
                            side['first_frame'] = frame
                    if after[i] != zero:
                        side['silent'] = False
                    if after[i] != before[1 - i]:
                        side['matches_opposite_source'] = False
            offset += count
        for source, clip in streams:
            verify_layout(source, clip.getframerate(), stride, offset, expected_bits=width * 8)
        return {'frames': offset, 'rate_hz': a.getframerate(), 'bits': width * 8,
                'left': sides[0], 'right': sides[1],
                'identical_samples': all(side['different'] == 0 for side in sides)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference')
    parser.add_argument('export')
    args = parser.parse_args(argv)
    try:
        report = compare(args.reference, args.export)
    except (OSError, EOFError, wave.Error, ValueError, OverflowError, struct.error, RuntimeError):
        parser.error('Use two complete stereo PCM16 or PCM24 WAVs with matching bit depth, rate and frame count.')
    print(json.dumps(report, indent=2))
    return 0 if report['identical_samples'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
