"""Som curto da queda: tom que desce e baque no chão. Mesma base de ball_audio.py."""
from pathlib import Path
import wave
import numpy as np

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / 'assets' / 'audio' / 'faint.wav'


def main():
    rng = np.random.default_rng(12)
    y = np.zeros(int(.95 * RATE))
    t = np.arange(int(.46 * RATE)) / RATE
    for part, amp in ((1, .5), (2, .16), (3, .08)):
        phase = 2 * np.pi * part * (560 * t - 420 * t ** 2)
        y[:len(t)] += amp * np.sin(phase) * np.minimum(1, t * 90) * np.minimum(1, (.46 - t) * 14)
    u = np.arange(int(.4 * RATE)) / RATE
    thud = np.sin(2 * np.pi * (105 * u - 70 * u ** 2)) * np.exp(-u * 15)
    dust = np.convolve(rng.normal(size=len(u)), np.ones(24) / 24, 'same') * np.exp(-u * 20) * 1.1
    i = int(.46 * RATE)
    y[i:i + len(u)] += (thud * .9 + dust) * np.minimum(1, u * 400) * np.minimum(1, (.4 - u) * 30)
    with wave.open(str(OUT), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y / abs(y).max() * 19000).astype('<i2').tobytes())


if __name__ == '__main__':
    main()
