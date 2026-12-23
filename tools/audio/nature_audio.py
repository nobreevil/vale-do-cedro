"""Revoada: batidas de asa curtas que se afastam, com dois pios. Mesma base de faint_audio.py."""
from pathlib import Path
import wave
import numpy as np

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / 'assets' / 'audio' / 'flap.wav'


def main():
    rng = np.random.default_rng(41)
    y = np.zeros(int(1.5 * RATE))
    for bird in range(4):
        at, gap = .02 + bird * .085, .056 + bird * .005
        for n in range(15 - bird):
            u = np.arange(int(.05 * RATE)) / RATE
            air = np.convolve(rng.normal(size=len(u)), np.ones(9) / 9, 'same')
            air -= np.convolve(air, np.ones(90) / 90, 'same')
            i = int((at + n * gap) * RATE)
            y[i:i + len(u)] += air * np.sin(np.pi * u / .05) ** 2 * np.exp(-n * .17) * .9
    for at, f, amp in ((.1, 3300, .15), (.31, 3900, .1), (.4, 3500, .08)):
        u = np.arange(int(.085 * RATE)) / RATE
        i = int(at * RATE)
        y[i:i + len(u)] += amp * np.sin(2 * np.pi * (f * u + 7000 * u ** 2 - 95000 * u ** 3)) * np.sin(np.pi * u / .085) ** 2
    with wave.open(str(OUT), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y / abs(y).max() * 9500).astype('<i2').tobytes())


if __name__ == '__main__':
    main()
