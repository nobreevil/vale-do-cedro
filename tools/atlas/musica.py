"""Original 6/8 lute and recorder cue for the travel atlas."""

import numpy as np
import wave
from pathlib import Path

sr = 32000
rng = np.random.default_rng(851)
beat = 7 / 24
track = np.zeros(84 * sr)


def note(t0, midi, volume, wind=0):
    start = int(t0 * sr)
    t = np.arange(min(int(sr * 2.1), len(track) - start)) / sr
    ph = 2 * np.pi * 440 * 2 ** ((midi - 69) / 12) * t
    if wind:
        ph += 0.15 * np.sin(2 * np.pi * 4.7 * t)
        tone = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.065 * np.sin(3 * ph)
        env = (
            np.minimum(1, t * 17)
            * np.clip((wind - t) * 9, 0, 1)
            * (0.8 + 0.1 * np.sin(29 * t))
        )
    else:
        tone = sum(
            np.sin(k * ph + 0.00018 * k * k * ph)
            * np.exp(-t * (2.5 + k * 1.4))
            / k**1.1
            for k in range(1, 9)
        )
        env = 1 - np.exp(-t * 560)
    track[start : start + len(t)] += tone * env * volume


chords = [
    [50, 57, 62, 65],
    [48, 55, 60, 64],
    [43, 55, 59, 62],
    [50, 57, 62, 65],
    [46, 53, 58, 62],
    [41, 53, 57, 60],
    [48, 55, 60, 64],
    [45, 52, 57, 61],
]
tunes = [
    [69, 72, 74, 76],
    [79, 76, 72, 67],
    [71, 74, 79, 76],
    [74, 69, 65, 69],
    [70, 74, 77, 74],
    [72, 69, 65, 69],
    [67, 72, 76, 79],
    [76, 73, 69, 73],
]
for i in range(48):
    c = chords[i % 8] if i != 47 else chords[0]
    for j, n in enumerate([0, 1, 2, 3, 2, 1]):
        note((i * 6 + j) * beat + rng.random() * 0.01, c[n], 0.27 if j == 0 else 0.15)
    if i % 8 not in (0, 4) or i > 39:
        for j, m in enumerate(tunes[i % 8] if i != 47 else [74, 69, 65, 62]):
            note(
                (i * 6 + [0, 2, 3, 5][j]) * beat,
                m,
                0.085 if j % 2 else 0.11,
                beat * (1 if j % 2 else 2),
            )
for delay, v in ((0.092, 0.16), (0.188, 0.12), (0.334, 0.08)):
    k = round(sr * delay)
    track[k:] += track[:-k] * v
with wave.open(
    str(Path(__file__).resolve().parents[2] / "assets/audio/atlas_kanto.wav"), "wb"
) as f:
    f.setparams((1, 2, sr, 0, "NONE", "none"))
    f.writeframes((track * 29000 / np.max(np.abs(track))).astype("<i2").tobytes())
