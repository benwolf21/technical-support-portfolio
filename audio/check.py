"""Run the CLI as a black box against six independent C++ reference files."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import struct
import math


def run(*args, data=None):
    return subprocess.run(args, input=data, check=True, stdout=subprocess.PIPE).stdout


def unpack(data):
    if len(data) != 72000 * 4:
        raise ValueError(f"Expected 36,000 stereo frames, received {len(data)} bytes")
    samples = struct.unpack("<72000f", data)
    if not all(map(math.isfinite, samples)):
        raise ValueError("Nonfinite sample")
    return samples


def read_render(path):
    # Decoding to raw floats discards the clock, channel layout and encoding.
    # Inspect the delivered WAV before comparing its sample values.
    info = json.loads(run("ffprobe", "-v", "error", "-of", "json",
                          "-show_entries", "format=format_name:stream=sample_rate,channels,codec_name",
                          path))
    if info["format"]["format_name"] != "wav" or len(info["streams"]) != 1:
        raise ValueError("Expected a single-stream WAV")
    stream = info["streams"][0]
    for key, expected in [("sample_rate", "48000"), ("channels", 2), ("codec_name", "pcm_f32le")]:
        if stream.get(key) != expected:
            raise ValueError(f"{key}: expected {expected}, got {stream.get(key)}")
    return unpack(run("ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "f32le", "-"))


def check(repo, tmp):
    fixtures = repo / "halo-dsp/tests/fixtures"
    exe = repo / "target/release/halo-render"
    src = tmp / "source.wav"
    ff = ["ffmpeg", "-v", "error"]
    run(*ff, "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", fixtures / "input.f32",
        "-c:a", "pcm_f32le", src)
    cases = (fixtures / "cases.txt").read_text().splitlines()
    names = set()
    failed = False
    for case in cases:
        name, _, threshold, ceiling, release, look, link, clip, hp, gain, tp = case.split()
        names.add(name)
        dst = tmp / f"render-{len(names)}.wav"
        run(exe, src, dst, "raw", f"style={name}", f"threshold={threshold}",
            f"ceiling={ceiling}", f"release={release}", f"lookahead={look}",
            f"link={link}", f"clip={clip}", f"dethp={hp}", f"gain={gain}",
            "truepeak=on" if tp == "1" else "truepeak=off")
        ref = unpack((fixtures / f"cpp-{name}.f32").read_bytes())
        try:
            actual = read_render(dst)
        except (ValueError, subprocess.CalledProcessError) as exc:
            raise SystemExit(f"{name} FAIL: {exc}") from exc
        peak = max(map(abs, actual))
        delta = max(abs(a-b) for a, b in zip(actual, ref))
        ok = delta < 1e-4 and peak <= 10**(float(ceiling)/20) + 1e-6
        failed |= not ok
        peak_db = 20 * math.log10(peak) if peak else -math.inf
        print(f"{name:12} {delta:.8f}   {peak_db:7.3f} dBFS   {'PASS' if ok else 'FAIL'}")
    if failed or len(cases) != 6 or names != set("punchy transparent warm aggressive smooth tight".split()):
        raise SystemExit(1)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        check(Path(sys.argv[1]).resolve(), Path(d))

