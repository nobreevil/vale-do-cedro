"""Suspense e comemorações da captura. Mesma oficina de rise_audio.py, com temas originais.

`hush0` a `hush2` são a batida entre os balanços dos raros, cada vez mais tensa.
"""
import numpy as np
from rise_audio import RATE, bell, hz, put, save, warm


def main():
    t = np.arange(int(.3 * RATE)) / RATE
    for i in range(3):
        y = np.zeros(int(.6 * RATE))
        for at, g in ((0, 1.), (.15, .7)):
            put(y, at, np.sin(2 * np.pi * ((74 + 7 * i) * t - 60 * t ** 2)) * np.exp(-t * 15) * np.minimum(1, t * 300), g)
        put(y, .02, bell(hz(62 + 3 * i), .5, 8, .2), .1 + .05 * i)
        save(f'hush{i}', y, 12500)

    y = np.zeros(int(2.5 * RATE))
    for at, n in ((0, 72), (.1, 76), (.2, 79), (.32, 84), (.62, 83), (.76, 84), (.92, 88)):
        put(y, at, bell(hz(n), 1.4, 3.4), .3)
    for at, chord, d in ((0, (48, 55, 64), .6), (.6, (53, 60, 69), .35), (.92, (48, 60, 64, 67), 1.4)):
        for n in chord:
            put(y, at, warm(hz(n), d, .04), .1)
    save('won_rare', y, 19000)

    y = np.zeros(int(4. * RATE))
    for i in range(16):                 # chuva de brilhos
        put(y, i * .045, bell(hz((84, 88, 91, 95, 96)[i % 5] + 12 * (i > 9)), .8, 6), .1 + .008 * i)
    for at, chord, d in ((.1, (50, 57, 62, 66), .8), (.8, (55, 62, 67, 71), .7), (1.4, (57, 61, 64, 69), .6), (1.95, (50, 62, 66, 69, 74), 1.9)):
        for n in chord:
            put(y, at, warm(hz(n), d, .05), .08)
    for at, n in ((.1, 78), (.34, 81), (.58, 86), (.8, 83), (1.1, 86), (1.4, 85), (1.62, 88), (1.95, 90), (2.2, 93), (2.45, 98)):
        put(y, at, bell(hz(n), 1.6, 2.8), .25)
    save('won_shiny', y, 20000)


if __name__ == '__main__':
    main()
