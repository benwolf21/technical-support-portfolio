"""Exercise the first and last frames of latency-compensated Wolf Halo exports."""
from itertools import product
import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import wave

from check import run


def write_markers(path, rate, channels, frames, padding):
    # Opposite signs and separate channels expose swaps and off-by-one trims.
    data = bytearray(2 * channels * (frames + padding))
    struct.pack_into("<h", data, 0, 2048)
    struct.pack_into("<h", data, 2 * (frames * channels - 1), -2048)
    with wave.open(str(path), "wb") as f:
        f.setparams((channels, 2, rate, 0, "NONE", ""))
        f.writeframes(data)


def decode(path, rate, channels, frames):
    streams = json.loads(run("ffprobe", "-v", "error", "-of", "json",
                             "-show_entries", "stream=sample_rate,channels,codec_name", path))["streams"]
    if len(streams) != 1:
        raise ValueError("Expected a single stream")
    spec = streams[0]
    if (spec["codec_name"], spec["sample_rate"], spec["channels"]) != ("pcm_f32le", str(rate), channels):
        raise ValueError(f"Incorrect output format {spec}")
    data = run("ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "f32le", "-")
    if len(data) != 4 * channels * frames:
        raise ValueError(f"Expected {frames} frames, received {len(data) // (4 * channels)}")
    samples = struct.unpack(f"<{frames * channels}f", data)
    if not all(map(math.isfinite, samples)):
        raise ValueError("Nonfinite output")
    return samples


def verify(normal, raw, channels):
    # Measure the delay directly from the leading marker in the padded control.
    start = next((i for i, sample in enumerate(raw) if abs(sample) > 1e-5), None)
    if not start or start % channels or start + len(normal) > len(raw):
        raise ValueError("Missing, misrouted or incomplete delayed reference")
    if raw[start] < 0.01 or raw[start + len(normal) - 1] > -0.01:
        raise ValueError("Missing or inverted reference marker")
    for index, value in enumerate(normal):
        if abs(value - raw[start + index]) > 1e-6:
            frame, channel = divmod(index, channels)
            raise ValueError(f"Mismatch at frame {frame + 1}, channel {channel + 1}")
    return start // channels


def exercise(exe, folder, rate, channels, frames, lookahead):
    outputs = []
    for mode, padding in [("normal", 0), ("raw", rate // 10)]:
        source = folder / f"{mode}.wav"
        result = folder / f"{mode}-out.wav"
        write_markers(source, rate, channels, frames, padding)
        run(exe, source, result, f"lookahead={lookahead}", *(["raw"] if padding else []))
        outputs.append(decode(result, rate, channels, frames + padding))
    return verify(*outputs, channels)


if __name__ == "__main__":
    executable = Path(sys.argv[1]).resolve() / "target/release/halo-render"
    for rate in (44100, 48000, 96000):
        for channels in (1, 2):
            for frames, lookahead in product((511, 512, 513), (0.5, 1.5, 10)):
                with tempfile.TemporaryDirectory() as tmp:
                    label = f"{rate} Hz | {channels} ch | {frames} frames | {lookahead} ms"
                    try:
                        delay = exercise(executable, Path(tmp), rate, channels, frames, lookahead)
                    except ValueError as error:
                        raise SystemExit(f"{label} FAIL {error}") from error
                    print(f"{label} | removed {delay} frames | PASS")
