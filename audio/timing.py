"""Compare the timing of two local PCM WAV exports without printing paths."""
import argparse
from fractions import Fraction
import json
import wave
import struct


def measure(path):
    with wave.open(str(path), "rb") as audio:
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
        if audio.readframes(1):
            raise ValueError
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
    return {"A": a, "B": b, "B_minus_A_ms": round(float(delta * 1000), 3),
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
