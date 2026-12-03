#!/usr/bin/env python3
"""One-time dev utility: synthesizes short placeholder WAV files for every
sound effect and a loopable background music bed, using only the stdlib
(wave + math - no numpy, no external audio tools). These are deliberately
simple beeps/tones, not real music or sound design - swap the files in
src/sprites/files/audio/ for real audio whenever it's ready; nothing else
in the game needs to change, since audio.py just loads whatever's there.

Re-run this only if you want to regenerate/replace the placeholders:
    uv run python scripts/generate_placeholder_audio.py
"""

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100
AUDIO_DIR = Path(__file__).parent.parent / "src" / "sprites" / "files" / "audio"


def _tone(freq: float, seconds: float, volume: float = 0.5) -> list[int]:
    count = int(SAMPLE_RATE * seconds)
    # Fade the first/last few ms in and out so the clip starts/ends at
    # silence - skips the audible "click" a hard-cut sine wave makes.
    fade_samples = min(count // 4, int(SAMPLE_RATE * 0.015))
    samples = []
    for i in range(count):
        t = i / SAMPLE_RATE
        envelope = 1.0
        if i < fade_samples:
            envelope = i / fade_samples
        elif i > count - fade_samples:
            envelope = (count - i) / fade_samples
        value = math.sin(2 * math.pi * freq * t) * volume * envelope
        samples.append(int(value * 32767))
    return samples


def _chord(freqs: tuple[float, ...], seconds: float, volume: float = 0.5) -> list[int]:
    count = int(SAMPLE_RATE * seconds)
    fade_samples = min(count // 4, int(SAMPLE_RATE * 0.015))
    samples = []
    for i in range(count):
        t = i / SAMPLE_RATE
        envelope = 1.0
        if i < fade_samples:
            envelope = i / fade_samples
        elif i > count - fade_samples:
            envelope = (count - i) / fade_samples
        value = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
        samples.append(int(value * volume * envelope * 32767))
    return samples


def _concat(*clips: list[int]) -> list[int]:
    out: list[int] = []
    for clip in clips:
        out.extend(clip)
    return out


def _save(name: str, samples: list[int]) -> None:
    path = AUDIO_DIR / name
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    print(f"wrote {path}")


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    # Short cheerful two-note rise - a correct scan.
    _save("scan_correct.wav", _concat(_tone(523.25, 0.08), _tone(659.25, 0.14)))

    # A low, short buzz - a statue that doesn't belong.
    _save("scan_wrong.wav", _tone(150.0, 0.18, volume=0.4))

    # A brighter 3-note ascending fanfare - a phase/round wrapping up.
    _save(
        "phase_complete.wav",
        _concat(_tone(523.25, 0.12), _tone(659.25, 0.12), _tone(784.0, 0.22)),
    )

    # A happy little chord - correct quiz answer.
    _save("quiz_correct.wav", _chord((523.25, 659.25, 784.0), 0.35))

    # A quick ascending sparkle - the firework burst on a correct quiz answer.
    _save(
        "firework.wav",
        _concat(_tone(880.0, 0.05, volume=0.3), _tone(1174.7, 0.05, volume=0.3), _tone(1568.0, 0.1, volume=0.35)),
    )

    # A short flat buzzer - wrong quiz answer.
    _save("quiz_wrong.wav", _tone(140.0, 0.3, volume=0.4))

    # Tiny, neutral blips for menu navigation.
    _save("menu_move.wav", _tone(440.0, 0.05, volume=0.3))
    _save("menu_select.wav", _concat(_tone(440.0, 0.06, volume=0.35), _tone(660.0, 0.08, volume=0.35)))

    # A soft, slow major-chord pad, long enough to loop without feeling too
    # repetitive, with a gentle fade already baked into each note so the
    # loop point doesn't pop.
    _save("background_music.wav", _chord((261.63, 329.63, 392.0), 4.0, volume=0.2))


if __name__ == "__main__":
    main()
