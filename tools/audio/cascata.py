"""Seamless waterfall loop from filtered noise, with slow fluctuations."""

import numpy as np
from scipy.io.wavfile import write
from pathlib import Path

n = 44100 * 10
rng = np.random.default_rng(77)
f = np.fft.rfftfreq(n, 1 / 44100)
t = np.arange(n) / 44100


def flow(low, high):
    spectrum = np.fft.rfft(rng.standard_normal(n))
    wave = np.fft.irfft(spectrum * (f / (f + low)) ** 2 / (1 + (f / high) ** 2))
    return wave / wave.std()


wave = flow(60, 470) * (0.79 + 0.07 * np.sin(t * 2 * np.pi * 0.4)) + flow(920, 5600) * (
    0.34 + 0.04 * np.sin(t * 2 * np.pi * 0.7)
)
write(
    Path(__file__).resolve().parents[2] / "assets/audio/cascata.wav",
    44100,
    (24000 * np.tanh(wave * 0.39)).astype("int16"),
)
