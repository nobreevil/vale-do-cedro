"""Offline rendering only. Requires pyFluidSynth, TimGM6mb, numpy and scipy."""

from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter, sosfilt
import fluidsynth

D = Path(__file__).resolve().parents[2] / "assets/audio"
R = 44100
rng = np.random.default_rng(73)


def score():
    s = fluidsynth.Synth(gain=0.65, samplerate=float(R))
    sf = s.sfload("/usr/share/sounds/sf2/TimGM6mb.sf2")
    for i, program in enumerate([24, 0, 32, 73, 45, 8, 48]):
        s.program_select(i, sf, 0, program)
        s.cc(i, 10, [39, 80, 62, 68, 91, 48, 64][i])
        s.cc(i, 91, 40)
    chords = [
        (38, 57, 62, 66, 76),
        (37, 57, 61, 64, 71),
        (35, 54, 59, 62, 69),
        (33, 52, 57, 61, 66),
        (31, 55, 59, 62, 69),
        (30, 54, 57, 62, 69),
        (28, 52, 55, 59, 66),
        (33, 52, 57, 62, 64),
    ]
    melody = [
        [66, 69, 74, 76, 0, 74],
        [73, 0, 69, 64, 0, 0],
        [66, 69, 71, 74, 0, 69],
        [66, 0, 64, 61, 0, 0],
        [62, 66, 69, 71, 0, 74],
        [69, 0, 66, 62, 0, 0],
        [64, 66, 67, 71, 0, 69],
        [64, 0, 0, 0, 61, 64],
        [74, 0, 78, 81, 0, 78],
        [76, 0, 73, 69, 0, 0],
        [71, 73, 74, 78, 0, 76],
        [73, 0, 0, 69, 0, 0],
        [71, 0, 74, 79, 0, 78],
        [74, 0, 69, 66, 0, 0],
        [67, 69, 71, 76, 0, 74],
        [73, 0, 69, 64, 0, 0],
    ]
    events = []

    def note(ch, start, key, length, vel):
        events.extend([(start, ch, key, int(vel)), (start + length, ch, key, 0)])

    for bar in range(32):
        b = bar * 6
        root, *v = chords[bar % 8]
        note(2, b, root, 4.8, 55)
        if bar % 8 != 7:
            note(2, b + 4.5, root + 12, 1, 38)
        for j, k in enumerate([0, 1, 2, 3, 2, 1]):
            note(
                0,
                b + j + rng.uniform(0.01, 0.055),
                v[k],
                1.84,
                64 if j % 3 == 0 else 48 + rng.integers(-4, 5),
            )
        if 8 <= bar < 24:
            for n in v[:3]:
                note(6, b + 0.1, n, 5.72, 25)
            for j in (0, 3, 4.5):
                note(4, b + j, v[1], 0.58, 45)
        m = melody[bar % 16]
        for j, n in enumerate(m):
            if not n:
                continue
            dur = next((k - j for k in range(j + 1, 6) if m[k]), 6 - j)
            lead = 3 if 8 <= bar < 16 else 1
            note(lead, b + j, n, 0.92 * dur, 56 if lead == 3 else 71)
            if j == 0 and bar % 2 == 0:
                note(5, b + j + 0.03, n + 12, 1.4, 47)
        if bar >= 16 and bar % 2:
            note(5, b + 4, v[2] + 12, 1.3, 46)
    beat = 11025
    cur = 0
    audio = []
    for at, ch, k, v in sorted(events):
        end = int(at * beat)
        if end > cur:
            audio.append(s.get_samples(end - cur))
        (s.noteon(ch, k, v) if v else s.noteoff(ch, k))
        cur = end
    n = 192 * beat
    audio.append(s.get_samples(n + R * 3 - cur))
    a = np.concatenate(audio).reshape(-1, 2).astype(float)
    a[: R * 3] += a[n:] * np.linspace(1, 0, R * 3)[:, None]
    a = a[:n]
    a *= 3300 / np.std(a)
    write(D / "cedros.wav", R, np.int16(27500 * np.tanh(a / 27500)))
    s.delete()


def sound(name, notes=(), bursts=(), peak=0.43):
    a = np.zeros(R * 4)

    def add(at, tone):
        j = int(R * at)
        a[j : j + len(tone)] += tone

    for at, hz, d, v, slide in notes:
        t = np.arange(int(R * d)) / R
        ph = 2 * np.pi * (hz * t + slide * 0.043 * (1 - np.exp(-t / 0.043)))
        add(
            at,
            v
            * (
                np.sin(ph)
                + 0.22 * np.sin(2.006 * ph) * np.exp(-t * 15)
                + 0.09 * np.sin(3.96 * ph)
            )
            * np.exp(-6 * t / d)
            * (1 - np.exp(-800 * t)),
        )
    for at, lo, hi, d, v, attack in bursts:
        t = np.arange(int(R * d)) / R
        noise = sosfilt(
            butter(3, [lo, hi], fs=R, btype="bandpass", output="sos"),
            rng.normal(size=len(t)),
        )
        env = np.minimum(1, t / attack) ** 2 * np.exp(
            -5 * np.maximum(0, t - attack) / (d - attack)
        )
        add(at, v * noise / np.std(noise) * env)
    for delay, vol in [(0.037, 0.13), (0.083, 0.098), (0.151, 0.055)]:
        j = int(delay * R)
        a[j:] += a[:-j] * vol
    a = a[: np.where(abs(a) > 0.0007)[0][-1] + 220]
    a[-160:] *= np.linspace(1, 0, 160)
    a = np.tanh(a * 1.5)
    write(D / (name + ".wav"), R, np.int16(a / np.max(abs(a)) * peak * 32767))


def effects():
    for k, seq in dict(
        tick=[69],
        accept=[74, 81],
        dismiss=[69, 62],
        dex=[66, 73, 78],
        page=[71, 78],
        lock=[59, 71],
        clinic0=[62, 69],
        clinic1=[66, 74],
        clinic2=[69, 78],
        clinic_in=[57, 62, 66, 69],
        clinic_ok=[62, 66, 69, 74, 76, 81],
        store=[74, 69, 62],
        withdraw=[62, 69, 74],
        xp=[74, 78],
        won=[62, 69, 74, 78, 81],
        lost=[66, 61, 57],
        evolve=[62, 66, 69, 73, 74, 78, 81, 85, 86],
    ).items():
        small = k in ("tick", "page", "dismiss", "lock")
        large = len(seq) >= 4
        notes = [(0, 154, 0.15, 0.58, 225)]
        for j, n in enumerate(seq):
            notes.append(
                (
                    0.015 + j * (0.115 if large else 0.054),
                    440 * 2 ** ((n - 69) / 12),
                    0.29 if small else 0.88 if large else 0.5,
                    0.43 if small else 0.58,
                    10,
                )
            )
        sound(
            k,
            notes,
            [(0, 800, 4600, 0.075, 0.14, 0.004)],
            0.18 if small else 0.31 if not large else 0.4,
        )
    sound(
        "herd",
        [(i * 0.132, 95, 0.16, 0.39, 90) for i in range(5)],
        [(i * 0.132, 230, 1150, 0.16, 0.23, 0.01) for i in range(5)],
        0.155,
    )
    for name in ("open", "bag", "toss", "release", "land", "rock", "beam"):
        dry = name in ("rock", "land")
        burst = [
            (0, 220, 1700, 0.105 if dry else 0.26, 0.34, 0.005 if dry else 0.105),
            (0, 2700, 7300, 0.11, 0.1, 0.014),
        ]
        if name == "bag":
            burst += [
                (0.07 + j * 0.008, 1800, 5200, 0.023, 0.23, 0.004) for j in range(15)
            ]
        sound(
            name,
            [
                (0.012, 110 if dry else 210, 0.24, 0.87, 260),
                (0.034, 740 if dry else 494, 0.16, 0.25, 125),
            ],
            burst,
            0.22,
        )
    import json

    moves = json.loads((D.parents[1] / "data/moves.json").read_text())
    for key, m in moves.items():
        name = m["sound"]
        t = m["impact"]
        launch = m["release"]
        el = m["element"]
        notes = [
            (0, 115, 0.34, 0.45, 210),
            (t, 83, 0.54, 1.05, 173),
            (t + 0.01, 178, 0.22, 0.4, 55),
        ]
        bursts = [
            (0, 130, 690, t + 0.17, 0.4, max(0.03, launch * 0.85)),
            (t, 120, 2200, 0.4, 0.53, 0.008),
            (t, 1800, 5600, 0.18, 0.22, 0.003),
        ]
        if el == "water":
            bursts += [
                (launch, 330, 2700, 0.89, 0.49, 0.08),
                (t, 1200, 7400, 0.92, 0.21, 0.05),
                (launch, 68, 380, 0.82, 0.47, 0.12),
            ]
            for _ in range(56):
                notes.append(
                    (
                        rng.uniform(launch, t + 0.46),
                        rng.uniform(420, 1600),
                        0.087,
                        0.11,
                        -320,
                    )
                )
        elif el == "psychic":
            notes += [
                (j * 0.06, 370 * 2 ** (j / 12), 0.67, 0.25, -150) for j in (0, 4, 7, 11)
            ]
        else:
            bursts += [(launch, 440, 3400, 0.18, 0.28, 0.09)]
        sound(name, notes, bursts, 0.44)


if __name__ == "__main__":
    score()
    effects()
