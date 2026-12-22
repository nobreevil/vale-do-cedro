"""Passos de Kaio por piso: grama, terra, pedra e madeira, duas variações de cada."""
from pathlib import Path
import wave
import numpy as np
from scipy.signal import butter, sosfilt

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / 'assets' / 'audio'


def noise(rng, seconds, low, high, decay):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    y = sosfilt(butter(2, (low, high), 'bandpass', fs=RATE, output='sos'), rng.normal(size=n))
    return y / abs(y).max() * np.exp(-t * decay) * np.minimum(1, t * 500)


def tone(hz, seconds, decay, fall=0):
    t = np.arange(int(seconds * RATE)) / RATE
    return np.sin(2 * np.pi * (hz * t - fall * t * t)) * np.exp(-t * decay) * np.minimum(1, t * 700)


def mix(*parts):
    y = np.zeros(int(.24 * RATE))
    for at, amp, part in parts:
        i = int(at * RATE)
        part = part[:len(y) - i]
        y[i:i + len(part)] += amp * part
    return y * np.minimum(1, (len(y) - np.arange(len(y))) / (.02 * RATE))


def step(kind, k):
    rng = np.random.default_rng(40 + k)
    f = 1 + .09 * k
    if kind == 'grass':   # folhas que roçam, sem batida marcada
        return mix((0, .8, noise(rng, .16, 1500 * f, 6200, 30)), (.05, .55, noise(rng, .13, 2300, 7800 * f, 38)), (0, .3, tone(92, .1, 42)))
    if kind == 'dirt':    # baque fofo com um pouco de areia
        return mix((0, .85, tone(118 * f, .13, 36, 160)), (0, .6, noise(rng, .14, 350, 2100 * f, 36)), (.03, .16, noise(rng, .1, 2600, 5200, 45)))
    if kind == 'stone':   # sola seca, clara e curta
        return mix((0, .7, noise(rng, .06, 1300 * f, 4600, 88)), (0, .5, tone(410 * f, .06, 75)), (0, .5, tone(165, .09, 52)))
    return mix((0, .8, tone(205 * f, .16, 34)), (0, .38, tone(520 * f, .09, 58)), (0, .3, noise(rng, .05, 700, 2600, 85)))


def main():
    for kind in ('grass', 'dirt', 'stone', 'wood'):
        for k in range(2):
            y = step(kind, k)
            # Mesma energia percebida entre os pisos, sem estourar o pico.
            y *= min(2100 / np.sqrt((y[:int(.12 * RATE)] ** 2).mean()), 15000 / abs(y).max())
            with wave.open(str(OUT / f'step_{kind}{k}.wav'), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(y.astype('<i2').tobytes())


if __name__ == '__main__':
    main()
