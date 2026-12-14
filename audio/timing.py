"""Compare the timing of two local PCM WAV exports without printing paths."""
import argparse
from fractions import Fraction
import json
import wave
import struct


def verify_layout(source, rate, width, frames, *, expected_bits=None):
    """Check fields wave ignores or rounds down when calculating frame count."""
    source.seek(0)
    _, size, _ = struct.unpack("<4sI4s", source.read(12))
    end = 8 + size
    while source.tell() + 8 <= end:
        kind, length = struct.unpack("<4sI", source.read(8))
        start = source.tell()
        if start + length > end:
            raise ValueError
        if kind == b"fmt ":
            if length < 16:
                raise ValueError
            format_id, byte_rate, alignment, bits = struct.unpack("<H6xIHH", source.read(16))
            if expected_bits is not None:
                if bits != expected_bits:
                    raise ValueError
                if format_id == 0xFFFE:  # WAVE_FORMAT_EXTENSIBLE
                    if length < 40 or struct.unpack("<H", source.read(4)[2:])[0] != bits:
                        raise ValueError
            if alignment != width or byte_rate != rate * width:
                raise ValueError
        elif kind == b"data":
            if length != frames * width:
                raise ValueError
            return
        # RIFF chunks start on even byte boundaries. Padding is outside length.
        source.seek(start + length + length % 2)
    raise ValueError


def measure(path):
    with open(path, "rb") as source, wave.open(source, "rb") as audio:
        rate, frames = audio.getframerate(), audio.getnframes()
        channels = audio.getnchannels()
        width = channels * audio.getsampwidth()
        if rate <= 0 or frames <= 0 or audio.getcomptype() != "NONE":
            raise ValueError
        # A plausible duration in a truncated header is insufficient.
        remaining = frames
        while remaining:
            count = min(remaining, max(1, 65536 // width))
            if len(audio.readframes(count)) != count * width:
                raise ValueError
            remaining -= count
        verify_layout(source, rate, width, frames)
        return dict(rate_hz=rate, frames=frames, channels=channels)


def diagnose(a, b):
    def duration(row):
        return Fraction(row["frames"], row["rate_hz"])

    delta = duration(b) - duration(a)
    if not delta:
        result = "equal_duration"
    elif a["frames"] == b["frames"]:
        result = "same_frame_count_different_rate"
    elif a["rate_hz"] == b["rate_hz"]:
        result = "different_frame_count"
    else:
        result = "different_rates_and_frame_counts"
    milliseconds = float(delta * 1000)
    # Preserve the direction of differences smaller than the display precision.
    shown = round(milliseconds, 3) or milliseconds
    return {"A": a, "B": b, "B_minus_A_ms": shown,
            "timing": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("export")
    paths = parser.parse_args(argv)
    stats = []
    for label, path in zip("AB", (paths.reference, paths.export)):
        try:
            stats.append(measure(path))
        except (OSError, EOFError, wave.Error, ValueError, OverflowError, struct.error, RuntimeError):
            parser.error(f"{label} could not be read as a complete PCM WAV. Check the file and format.")
    print(json.dumps(diagnose(*stats), indent=2))


if __name__ == "__main__":
    main()
