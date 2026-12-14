# Does the limiter still sound like the original?

[Try the listening demo in English](https://benwolf21.github.io/halo/) · [Écouter en français](https://benwolf21.github.io/halo/#fr) · [Run the comparison](check.py)

**Decision** — All six command-line renders passed on macOS 26.7, Apple silicon. The largest absolute error was 0.00001740 in Tight mode. I’d accept this build for the next stage of plug-in testing. A host compatibility release still needs separate sign-off.

## A regression a listener might miss

A Rust port can give an engineer the right audio and the wrong information. The [earlier investigation](https://github.com/benwolf21/wolf-halo-rust/tree/0c51078#matches-the-original) found a loudness meter reading 0.26 dB low in the original C++ implementation. The Rust meter corrected its weighting filter. The meter has its own tone test because comparing output audio alone would miss that defect.

## When both meters move but the bass is gone

[Try the stereo case](https://benwolf21.github.io/halo/channel/) · [Essayer en français](https://benwolf21.github.io/halo/channel/#fr) · [Check the WAVs with Python](stereo.md)

Two exports can produce the same mismatch count while sounding completely different. Compare the missing channel with a copy of the other side, then test which routing restores every sample.

## When matching samples play at the wrong speed

[Investigate an exported loop that drifts](loop-drift.md) · [Run the interactive timing lab](https://benwolf21.github.io/halo/#lab)

A QA experiment exposed a blind spot in the comparison script. Changing only the declared rate of temporary WAV files from 48 kHz to 44.1 kHz let all six cases pass. A player would take about 816 ms to play those 36,000 frames instead of 750 ms. The renderer itself produced the correct headers.

The [updated check](check.py) inspects the container, sample rate, channel count and encoding before decoding the samples. The [regression tests](test_check.py) include a file whose values match exactly but whose sample rate is wrong. The check now stops with `sample_rate: expected 48000, got 44100`. The unchanged renders still pass.

## Test evidence

The December 14, 2026 check used the existing local release binary of Wolf Halo in a checkout at [0c51078](https://github.com/benwolf21/wolf-halo-rust/tree/0c51078). It exercised file input, argument handling, processing and file output. Each case used 36,000 stereo frames from the same 48 kHz stress signal, including an abrupt spike. Raw mode keeps latency aligned with the C++ reference.

| Style | Ceiling (dBFS) | Measured sample peak (dBFS) | Largest absolute sample error | Result |
|---|---:|---:|---:|---|
| Punchy | −0.2 | −0.220 | 0.00000268 | Pass |
| Transparent | −0.2 | −0.220 | 0.00000107 | Pass |
| Warm | −1.0 | −1.020 | 0.00000757 | Pass |
| Aggressive | −0.3 | −0.320 | 0.00000858 | Pass |
| Smooth | −1.0 | −1.000 | 0.00001228 | Pass |
| Tight | −0.1 | −0.120 | 0.00001740 | Pass |

The [existing regression thresholds](https://github.com/benwolf21/wolf-halo-rust/blob/0c51078/halo-dsp/tests/matches_the_cpp_engine.rs) require an absolute difference below 0.0001 and sample amplitude within 0.000001 of the ceiling or lower. The script rejects missing cases, nonfinite values and incorrect sample counts. Sample peaks alone do not establish true-peak behavior after encoding.

## Can a short export lose its last note?

**54 of 54 compensated exports passed** on the [tested revision](https://github.com/benwolf21/wolf-halo-rust/commit/666fd99ea4f82f88b97f76f53dda4a14a97a4296). The six C++ comparisons above deliberately keep the processing delay. A user normally exports with that delay removed. These two paths need separate checks.

The [boundary test](edges.py) writes a positive pulse at the very beginning and a negative one at the very end. In stereo, the pulses occupy different channels. Each case renders twice. The control keeps the delay and adds 100 ms of silence to capture the tail. The ordinary export gets no extra silence. The test finds the first pulse in the control, aligns the two files and compares every sample within 0.000001. It also checks the frame count, encoding, channel count and sample rate.

| Sample rate | Delay at 0.5 ms lookahead | At 1.5 ms | At 10 ms |
| --- | ---: | ---: | ---: |
| 44.1 kHz | 68 frames | 120 frames | 663 frames |
| 48 kHz | 72 frames | 128 frames | 720 frames |
| 96 kHz | 120 frames | 233 frames | 1,416 frames |

Each cell covers mono and stereo at 511, 512 and 513 frames, just before, at and after the renderer’s block boundary. At 96 kHz with 10 ms lookahead, the measured delay exceeds the entire clip. Checking duration alone could miss an export that replaced the ending with silence. [Negative tests](test_edges.py) deliberately shift the audio by one frame, remove the last sample and damage the control.

The table reports measured delays in the default Punchy style. These checks verify trimming against the same engine. They cannot establish how a particular DAW handles plug-in delay compensation.

[Support example in English and French for a rejected recording](invalid-sample.md)

## Repeat the test

Use Python 3, FFmpeg with FFprobe and a Rust toolchain. From this repository’s root, run the following in a fresh checkout. The first command tests the checker itself without needing Rust or a second repository.

```sh
python3 -B -m unittest discover -s audio -v
git clone https://github.com/benwolf21/wolf-halo-rust.git ../wolf-halo-rust
git -C ../wolf-halo-rust checkout 666fd99ea4f82f88b97f76f53dda4a14a97a4296
(cd ../wolf-halo-rust && cargo build --release --locked -p halo-render)
python3 audio/check.py ../wolf-halo-rust
python3 audio/edges.py ../wolf-halo-rust
```

If a case fails, preserve the input, exact settings, first differing frame and channel. Check raw mode and the sample rate before attributing the difference to the limiter. A one-frame offset can make two similar files fail every comparison.

## How to demonstrate the difference

Play four bars of the [separate listening example](https://benwolf21.github.io/halo/) and listen to the kick. Switch to B without restarting playback. The processed sample peak falls from −7.45 to −14.02 dBFS after matching both files to −21.0 LUFS integrated. Ask the producer which version keeps the attack they want. The example uses an original synthesized rhythm, separate from the stress signal.

Next I’d test session reload, bypass and automation in a named host at 44.1, 48 and 96 kHz, then compare offline bounce with real-time playback. Those checks remain open.

Codex ran the CLI comparison, prepared the demo and helped write this report using the project’s existing reference files.

