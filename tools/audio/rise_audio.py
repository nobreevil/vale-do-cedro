"""Sons de subir de nível e da evolução, compostos por script. Temas originais.

`level` é uma vinheta de um segundo. `evo_rise` cresce até o instante da mudança (3,55 s) e `evo_done` é a chegada.
"""
from pathlib import Path
import wave
import numpy as np

RATE = 44100
OUT = Path(__file__).resolve().parents[2] / 'assets' / 'audio'
A4 = 440.


def hz(n):
    return A4 * 2 ** ((n - 69) / 12)


def bell(f, d, k=4., bright=.35):
    t = np.arange(int(d * RATE)) / RATE
    y = np.sin(2 * np.pi * f * t) + bright * np.sin(4 * np.pi * f * t) * np.exp(-t * 5) + .16 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 9)
    return y * np.exp(-t * k) * np.minimum(1, t * 220) * np.minimum(1, (d - t) * 30)


def warm(f, d, swell=.12):
    """Nota sustentada, com duas vozes levemente desafinadas."""
    t = np.arange(int(d * RATE)) / RATE
    y = sum(np.sin(2 * np.pi * f * c * t + p) + .3 * np.sin(4 * np.pi * f * c * t) + .1 * np.sin(6 * np.pi * f * c * t) for c, p in ((.997, 0), (1.003, 1)))
    return y * np.minimum(1, t / swell) * np.minimum(1, (d - t) / .35)


def put(y, at, part, gain):
    i = int(at * RATE)
    part = part[:max(0, len(y) - i)]
    y[i:i + len(part)] += part * gain


def room(y, wet=.22):
    """Cauda curta de eco."""
    out = y.copy()
    for d, g in ((.061, .6), (.097, .45), (.149, .32), (.223, .2)):
        n = int(d * RATE)
        out[n:] += y[:-n] * g * wet
    return out


def save(name, y, peak):
    y = room(y)
    y[-RATE // 20:] *= np.linspace(1, 0, RATE // 20)
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((y / abs(y).max() * peak).astype('<i2').tobytes())


def main():
    rng = np.random.default_rng(5)
    y = np.zeros(int(1.5 * RATE))
    for at, n in ((0, 67), (.09, 72), (.18, 74), (.27, 79)):
        put(y, at, bell(hz(n), 1.1, 4.5), .34)
    for n in (60, 67, 76, 84):
        put(y, .36, bell(hz(n), 1.1, 3.2), .26)
    save('level', y, 17500)

    # A subida: baixo que cresce, notas que apressam e ar.
    y = np.zeros(int(3.75 * RATE))
    for at, n in ((0, 45), (1.2, 48), (2.35, 53)):
        put(y, at, warm(hz(n), 1.6, .5), .16)
        put(y, at, warm(hz(n + 7), 1.6, .6), .1)
    at, i, scale = .25, 0, (69, 72, 76, 79, 81, 84, 88, 91)
    while at < 3.45:
        k = at / 3.45
        put(y, at, bell(hz(scale[i % 8] + 12 * (k > .72)), .5, 9), .1 + .17 * k)
        at += .3 - .21 * k
        i += 1
    t = np.arange(len(y)) / RATE
    air = rng.normal(size=len(y))
    air = np.convolve(air, np.ones(9) / 9, 'same') - np.convolve(air, np.ones(70) / 70, 'same')
    y += air * .32 * np.clip(t / 3.55, 0, 1) ** 2.5 * np.clip((3.62 - t) * 14, 0, 1)
    save('evo_rise', y, 18000)

    # A chegada: brilho, acorde aberto e uma frase curta.
    y = np.zeros(int(4. * RATE))
    t = np.arange(int(1.1 * RATE)) / RATE
    put(y, 0, np.sin(2 * np.pi * (88 * t - 26 * t ** 2)) * np.exp(-t * 4.5), .7)
    noise = rng.normal(size=len(t))
    put(y, 0, (noise - np.convolve(noise, np.ones(12) / 12, 'same')) * np.exp(-t * 6) * np.minimum(1, t * 150), .13)
    for at, chord, d in ((0, (48, 60, 64, 67, 72), 1.35), (1.1, (53, 60, 65, 69), .8), (1.6, (55, 62, 67, 71), .7), (2.1, (48, 60, 64, 67, 76), 1.9)):
        for n in chord:
            put(y, at, warm(hz(n), d, .05), .075)
    for at, n in ((.12, 79), (.42, 84), (.72, 88), (1.1, 86), (1.35, 84), (1.6, 86), (1.85, 91), (2.1, 96)):
        put(y, at, bell(hz(n), 1.7, 2.6), .25)
    save('evo_done', y, 20000)


if __name__ == '__main__':
    main()
