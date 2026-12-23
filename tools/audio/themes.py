"""Temas originais das cidades, gruta, Monte Lua, batalha, duelo e ginásio. Só para a geração.

Requer pyFluidSynth, TimGM6mb, numpy, scipy e ffmpeg, a mesma base de vale_score.py.
Uso: python tools/audio/themes.py [nome ...]
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io.wavfile import write

OUT = Path(__file__).resolve().parents[2] / 'assets/audio'
SF = '/usr/share/sounds/sf2/TimGM6mb.sf2'
R = 44100
STEP = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
SHAPE = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 10), 'M': (0, 4, 11), 'n': (0, 3, 10), 's': (0, 5, 7)}


def pitch(name):
    """'f#4' -> 66"""
    return 12 * (int(name[-1]) + 1) + STEP[name[0]] + name.count('#') - name[1:].count('b')


def chord(name):
    """'Bbm' -> (classe da fundamental, intervalos)"""
    n = 2 if name[1:2] in ('#', 'b') and len(name) > 1 else 1
    root = STEP[name[0].lower()] + {'#': 1, 'b': -1}.get(name[1:2], 0) * (n == 2)
    return root % 12, SHAPE[name[n:]]


def line(text):
    """'e5:1 -:.5' -> [(início, nota, duração)]"""
    at, out = 0., []
    for word in text.split():
        name, _, size = word.partition(':')
        size = float(size or 1)
        if name != '-':
            out.append((at, pitch(name), size))
        at += size
    return out, at


class Track:
    def __init__(self, bpm, bars, programs, beats=4, reverb=45, seed=1):
        self.bpm, self.bars, self.beats = bpm, bars, beats
        self.programs, self.reverb = programs, reverb
        self.events, self.rng = [], np.random.default_rng(seed)

    def note(self, ch, at, key, size, vel):
        at = max(0, at + (self.rng.uniform(0, .018) if ch != 9 else self.rng.uniform(0, .006)))
        vel = int(np.clip(vel + self.rng.integers(-4, 5), 1, 127))
        self.events += [(at, 1, ch, int(key), vel), (at + size, 0, ch, int(key), 0)]

    def tune(self, ch, bar, text, vel, shift=0, legato=.94):
        notes, length = line(text)
        assert abs(length % self.beats) < 1e-6, (length, text)
        for at, key, size in notes:
            accent = 6 if at % self.beats == 0 else 0
            self.note(ch, bar * self.beats + at, key + shift, size * legato, vel + accent)
        return bar + int(length / self.beats)

    def render(self, name):
        import fluidsynth
        s = fluidsynth.Synth(gain=.6, samplerate=float(R))
        sf = s.sfload(SF)
        for ch, (program, pan, volume) in self.programs.items():
            s.program_select(ch, sf, 128 if ch == 9 else 0, program)
            for cc, value in ((10, pan), (7, volume), (91, self.reverb), (93, 12)):
                s.cc(ch, cc, value)
        beat, cur, audio = R * 60 / self.bpm, 0, []
        for at, on, ch, key, vel in sorted(self.events):
            end = int(at * beat)
            if end > cur:
                audio.append(s.get_samples(end - cur))
                cur = end
            s.noteon(ch, key, vel) if on else s.noteoff(ch, key)
        n, tail = int(self.bars * self.beats * beat), R * 3
        if n + tail > cur:
            audio.append(s.get_samples(n + tail - cur))
        s.delete()
        a = np.concatenate(audio).reshape(-1, 2).astype(float)
        # A cauda do fim soa sobre o começo, então a repetição não tem emenda.
        a[:tail] += a[n:n + tail] * np.linspace(1, 0, tail)[:, None]
        a = a[:n]
        # Aproxima as partes calmas das cheias, em janelas de 4 s que também dão a volta.
        w = 4 * R
        power = np.concatenate([a[-w // 2:], a, a[:w // 2]])
        total = np.concatenate([[0], np.cumsum((power ** 2).mean(1))])
        level = np.sqrt((total[w:w + n] - total[:n]) / w)
        a *= ((level.mean() / level) ** .75)[:, None]
        a *= 3300 / np.std(a)
        a = 27500 * np.tanh(a / 27500)
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / 'a.wav'
            write(raw, R, np.int16(a))
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(raw), '-c:a', 'libvorbis', '-q:a', '5',
                            '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', str(OUT / f'{name}.ogg')], check=True)
        return name, round(n / R, 1)


def cidade():
    """Sol maior, passeio leve: violão, marimba, flauta e clarineta."""
    t = Track(104, 32, {0: (24, 44, 96), 1: (73, 74, 92), 2: (32, 62, 96), 3: (12, 88, 70), 4: (71, 52, 84), 5: (45, 36, 74), 6: (48, 64, 58), 9: (0, 64, 58)}, seed=4)
    a = 'G D Em C G D C D'.split()
    b = 'C D Bm Em Am D G D'.split()
    form = a + a + b + a
    first = ('b4:1.5 d5:.5 g5:1 f#5:1  a5:1.5 f#5:.5 d5:2  g5:1 f#5:.5 e5:.5 b4:2  e5:1 d5:.5 c5:.5 e5:1 g5:1 '
             'b5:1.5 a5:.5 g5:1 d5:1  f#5:1.5 g5:.5 a5:2  g5:1 e5:1 c5:1 e5:1  d5:3 -:1')
    second = ('e5:1 g5:1 c6:1.5 b5:.5  a5:2 f#5:1 a5:1  b5:1.5 a5:.5 f#5:1 d5:1  e5:3 -:1 '
              'c5:1 e5:1 a5:1.5 g5:.5  f#5:1 a5:1 d5:2  g5:1 b5:1 d6:1.5 b5:.5  a5:3 -:1')
    t.tune(4, 0, first, 62, -12)
    t.tune(1, 8, first, 74)
    t.tune(1, 16, second, 78)
    t.tune(4, 24, first, 60, -12)
    t.tune(1, 24, first, 72)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(55 + (root + i - 55) % 12 for i in shape)
        low, q = 36 + (root - 4) % 12 + 4, bar * 4
        t.note(2, q, low, 1.6, 66)
        t.note(2, q + 2, low + 7 if low < 43 else low - 5, 1.5, 56)
        for j, k in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
            t.note(0, q + j * .5, v[k], .9, 60 if j % 4 == 0 else 46)
        if bar >= 8:
            for j in (.5, 1.5, 2.5, 3.5):
                for k in v[1:]:
                    t.note(5, q + j, k, .3, 40)
        if 16 <= bar < 24:
            for k in v:
                t.note(6, q, k, 3.9, 42)
        if bar % 4 == 3 or bar >= 24:
            for j, k in enumerate((v[0] + 12, v[1] + 12, v[2] + 12)):
                t.note(3, q + 2.5 + j * .5, k, .5, 50)
        if bar >= 8:
            for j in range(8):
                t.note(9, q + j * .5, 70, .2, 46 if j % 2 else 30)
            t.note(9, q + 1, 37, .2, 32)
            t.note(9, q + 3, 37, .2, 36)
    return t


def gruta():
    """Mi menor, lento e espaçado: vibrafone, celesta, cordas graves e gotas."""
    t = Track(72, 16, {0: (11, 50, 92), 1: (8, 84, 78), 2: (89, 64, 74), 3: (42, 40, 84), 4: (75, 78, 70), 5: (46, 34, 72)}, reverb=95, seed=9)
    form = 'Em C Am B7 Em G C D Am Em C G Am C B7 Em'.split()
    tune = ('b4:2 e5:1 g5:1  e5:3 -:1  c5:1 e5:1 a5:2  f#5:3 -:1  g5:1.5 f#5:.5 e5:2  d5:2 b4:2  c5:1 e5:1 g5:1 e5:1  f#5:3 -:1 '
            'a5:2 e5:1 c5:1  b4:3 -:1  e5:1 g5:1 c5:2  d5:3 -:1  c5:1 e5:1 a5:1 g5:1  e5:2 g5:2  f#5:1 d#5:1 b4:2  e5:3 -:1')
    t.tune(0, 0, tune, 62)
    echo, _ = line(tune)
    for at, key, size in echo:
        if size >= 2 and at + 1.5 < 63:
            t.note(1, at + 1.5, key + 12, 1, 40)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(52 + (root + i - 52) % 12 for i in shape)
        low, q = 36 + (root - 4) % 12 + 4, bar * 4
        t.note(3, q, low, 3.8, 58)
        for k in v:
            t.note(2, q, k, 3.9, 46)
        for j, k in enumerate((v[0], v[1], v[2], v[1] + 12)):
            t.note(5, q + j + .5, k, 1.4, 38)
        if bar % 2:
            t.note(4, q + 2.75, v[2] + 24, .3, 34)
            t.note(4, q + 3.25, v[0] + 24, .3, 24)
    return t


def batalha():
    """Lá menor, rápido: cordas em ostinato, metais e bateria."""
    t = Track(152, 32, {0: (48, 48, 88), 1: (61, 72, 88), 2: (33, 64, 104), 3: (45, 84, 80), 4: (56, 56, 80), 5: (30, 40, 34), 9: (0, 64, 92)}, reverb=28, seed=12)
    a = 'Am F G Em Am F Dm E7'.split()
    b = 'F G Am C F G E7 E7'.split()
    form = a + a + b + a
    first = ('a4:1 e5:1 d5:.5 c5:.5 b4:.5 c5:.5  a4:2 c5:1 f5:1  d5:1.5 b4:.5 g4:1 d5:1  e5:3 -:1 '
             'a5:1 g5:.5 e5:.5 c5:1 e5:1  f5:1.5 e5:.5 c5:2  d5:1 f5:1 a5:1 f5:1  g#5:2 e5:1 -:1')
    second = ('c5:1.5 f5:.5 a5:2  b5:1.5 a5:.5 g5:2  e5:1 a5:1 c6:1.5 b5:.5  g5:3 -:1 '
              'a5:1 f5:1 c5:1 f5:1  g5:1 b5:1 d5:2  e5:1 g#5:1 b5:1 g#5:1  e5:1 d5:1 b4:1 g#4:1')
    t.tune(1, 0, first, 80, -12, .85)
    t.tune(4, 8, first, 78, 0, .85)
    t.tune(1, 8, first, 72, -12, .85)
    t.tune(4, 16, second, 82, 0, .88)
    t.tune(0, 24, first, 92, 0, .9)
    t.tune(1, 24, first, 78, -12, .85)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(57 + (root + i - 57) % 12 for i in shape)
        low, q = 28 + (root - 4) % 12, bar * 4
        for j in range(8):
            t.note(2, q + j * .5, low + (12 if j in (3, 6) else 0), .42, 86 if j % 4 == 0 else 68)
        for j, k in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
            t.note(3, q + j * .5, v[k], .3, 62 if j % 4 == 0 else 48)
        for k in v:
            t.note(0, q, k, 3.7, 50)
        if bar >= 16:
            t.note(5, q, low + 12, 1.8, 64)
            t.note(5, q + 2, low + 12, 1.8, 58)
        for j in range(8):
            t.note(9, q + j * .5, 42, .1, 54 if j % 2 == 0 else 38)
        for j in (0, 1.5, 2) if bar % 2 else (0, 2, 2.5):
            t.note(9, q + j, 36, .2, 92)
        t.note(9, q + 1, 38, .2, 78)
        t.note(9, q + 3, 38, .2, 84)
        if bar % 8 == 0:
            t.note(9, q, 49, 2, 72)
        if bar % 8 == 7:
            for j, k in enumerate((48, 48, 45, 45, 43, 43, 41, 41)):
                t.note(9, q + 2 + j * .25, k, .2, 70 + 3 * j)
    return t


def ginasio():
    """Ré menor, marcha pesada: metais, tímpano, órgão e tambores."""
    t = Track(132, 32, {0: (61, 60, 96), 1: (56, 74, 84), 2: (43, 58, 98), 3: (47, 66, 100), 4: (19, 64, 46), 5: (48, 46, 84), 9: (16, 64, 92)}, reverb=60, seed=21)
    a = 'Dm Bb C Dm Gm Dm A7 A7'.split()
    b = 'Bb C F Dm Gm A7 Dm A7'.split()
    form = a + a + b + a
    first = ('d4:1.5 a4:.5 d5:2  f5:1 d5:1 bb4:2  e5:1.5 d5:.5 c5:1 g4:1  a4:3 -:1 '
             'bb4:1 d5:1 g5:1.5 f5:.5  d5:1 f5:1 a4:2  c#5:1 e5:1 a5:1 g5:1  e5:3 -:1')
    second = ('d5:1 f5:1 bb5:1.5 a5:.5  g5:2 e5:1 c5:1  a5:1.5 g5:.5 f5:1 c5:1  d5:3 -:1 '
              'g5:1 bb5:1 a5:.5 g5:.5 d5:1  e5:1 a5:1 g5:1 e5:1  f5:2 d5:2  c#5:1 e5:1 a4:1 -:1')
    t.tune(0, 0, first, 84, 0, .82)
    t.tune(0, 8, first, 84, 0, .82)
    t.tune(5, 8, first, 74, 12, .9)
    t.tune(1, 16, second, 84, 0, .85)
    t.tune(0, 24, first, 92, 0, .85)
    t.tune(1, 24, first, 80, 0, .85)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(55 + (root + i - 55) % 12 for i in shape)
        low, q = 28 + (root - 4) % 12, bar * 4
        for j in (0, .75, 1.5, 2, 2.75, 3.5):
            t.note(2, q + j, low + 12, .4, 88 if j in (0, 2) else 68)
        for j in (0, 2, 3, 3.5) if bar % 2 else (0, 2):
            t.note(3, q + j, 36 + (root - 0) % 12, .8, 84)
        for j in (.0, 1.5, 3):
            for k in v:
                t.note(5, q + j, k, .5, 60)
        if bar >= 16:
            for k in v:
                t.note(4, q, k, 3.8, 56)
        for j in (0, 1.5, 2):
            t.note(9, q + j, 36, .2, 94)
        for j in (1, 3):
            t.note(9, q + j, 38, .2, 80)
        for j in (.5, 1.25, 2.5, 3.25, 3.75):
            t.note(9, q + j, 41 if j < 2 else 43, .2, 60)
        if bar % 8 == 0:
            t.note(9, q, 49, 2, 80)
        if bar % 8 == 7:
            for j in range(8):
                t.note(9, q + 2 + j * .25, 38, .1, 48 + 5 * j)
    return t


def treinador():
    """Mi menor, rápido e dançante: metais curtos, baixo saltado e palmas. Só para duelos na estrada."""
    t = Track(166, 32, {0: (80, 44, 62), 1: (56, 72, 88), 2: (38, 64, 98), 3: (48, 84, 78), 4: (61, 54, 84), 5: (27, 36, 62), 9: (0, 64, 94)}, reverb=26, seed=33)
    a = 'Em C D Bm Em C D Em'.split()
    b = 'G D C G Am Em B7 B7'.split()
    form = a + a + b + a
    first = ('e5:.5 -:.5 e5:.5 g5:.5 b5:1 a5:.5 g5:.5  e5:1 c5:.5 e5:.5 g5:2  f#5:.5 -:.5 f#5:.5 a5:.5 d6:1 a5:1  b5:2 f#5:1 d5:1 '
             'e5:.5 -:.5 e5:.5 g5:.5 b5:1 a5:.5 g5:.5  c6:1 b5:.5 g5:.5 e5:2  d5:.5 f#5:.5 a5:1 f#5:1 d5:1  e5:3 -:1')
    second = ('b5:1.5 g5:.5 d5:1 g5:1  a5:1.5 f#5:.5 d5:2  e5:1 g5:1 c6:1 e6:1  d6:2 b5:1 g5:1 '
              'c6:1 a5:1 e5:1 a5:1  b5:1.5 g5:.5 e5:2  d#5:1 f#5:1 a5:1 b5:1  f#5:.5 -:.5 f#5:.5 -:.5 b5:2')
    t.tune(1, 0, first, 84, 0, .74)
    t.tune(4, 8, first, 78, -12, .74)
    t.tune(1, 8, first, 84, 0, .74)
    t.tune(4, 16, second, 84, 0, .84)
    t.tune(0, 16, second, 60, 0, .8)
    t.tune(1, 24, first, 92, 0, .76)
    t.tune(3, 24, first, 80, 0, .88)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(57 + (root + i - 57) % 12 for i in shape)
        low, q = 28 + (root - 4) % 12, bar * 4
        for j, up in ((0, 0), (.75, 0), (1.5, 12), (2, 0), (2.75, 7), (3.5, 12)):
            t.note(2, q + j, low + up, .4, 90 if j in (0, 2) else 72)
        for j in (.5, 1.5, 2.5, 3.5):
            for k in v:
                t.note(5, q + j, k, .22, 58)
        for k in v:
            t.note(3, q, k, 1.6, 48)
            t.note(3, q + 2.5, k, 1.2, 50)
        for j in range(8):
            t.note(9, q + j * .5, 46 if j % 4 == 3 else 42, .1, 58 if j % 2 else 44)
        for j in (0, .75, 2, 2.5) if bar % 2 else (0, 1.5, 2):
            t.note(9, q + j, 36, .2, 94)
        for j in (1, 3):
            t.note(9, q + j, 38, .2, 82)
            t.note(9, q + j, 39, .2, 52)
        if bar % 8 == 0:
            t.note(9, q, 49, 2, 76)
        if bar % 8 == 7:
            for j, k in enumerate((50, 50, 47, 47, 45, 45, 43, 43)):
                t.note(9, q + 2 + j * .25, k, .2, 72 + 3 * j)
    return t


def lua():
    """Ré lídio em três tempos: celesta, harpa e cordas. Uma valsa lenta para o Monte Lua."""
    t = Track(84, 32, {0: (8, 56, 92), 1: (46, 44, 84), 2: (49, 64, 70), 3: (43, 60, 78), 4: (73, 78, 70), 5: (98, 70, 40)}, beats=3, reverb=95, seed=41)
    form = ('D E D Bm G A DM Bm  D E D F#m G Em A A  Bm G D A Bm G E A  D E D Bm G A D D').split()
    first = ('f#5:2 a5:1  g#5:2 e5:1  d5:1.5 e5:.5 f#5:1  d5:3  b4:1 d5:1 g5:1  e5:2 c#5:1  f#5:3  -:3 '
             'f#5:2 a5:1  b5:2 g#5:1  a5:1.5 f#5:.5 d5:1  c#5:3  b4:1 d5:1 g5:1  b5:1 g5:1 e5:1  a5:3  -:3')
    second = ('d6:1.5 c#6:.5 b5:1  g5:2 b5:1  a5:1.5 f#5:.5 d5:1  e5:3  d5:1 f#5:1 b5:1  d6:2 b5:1  g#5:3  a5:3')
    last = ('f#5:2 a5:1  g#5:2 e5:1  d5:1.5 e5:.5 f#5:1  d5:3  b4:1 d5:1 g5:1  e5:2 c#5:1  d5:3  -:3')
    t.tune(0, 0, first, 64)
    t.tune(4, 16, second, 66)
    t.tune(0, 16, second, 44, 12)
    t.tune(0, 24, last, 62)
    t.tune(4, 24, last, 46, -12)
    for bar, name in enumerate(form):
        root, shape = chord(name)
        v = sorted(54 + (root + i - 54) % 12 for i in shape)
        low, q = 36 + (root - 4) % 12 + 4, bar * 3
        t.note(3, q, low, 2.9, 58)
        for j, k in enumerate((v[0], v[1], v[2], v[0] + 12, v[2], v[1])):
            t.note(1, q + j * .5, k, 1.2, 50 if j == 0 else 40)
        for k in v:
            t.note(2, q, k, 2.95, 44)
        if bar % 4 == 3:
            t.note(5, q + 1, v[1] + 24, 1.8, 40)
            t.note(5, q + 1.5, v[2] + 24, 1.4, 32)
    return t


def voicing(name, floor):
    root, shape = chord(name)
    return root, sorted(floor + (root + i - floor) % 12 for i in shape)


def lago():
    """Mi maior, devagar: vibrafone em gotas, flauta e cordas para o Lago Cristalino."""
    t = Track(74, 24, {0: (11, 50, 84), 1: (73, 70, 74), 2: (49, 60, 72), 3: (32, 64, 66), 4: (88, 40, 56), 5: (9, 96, 40)}, reverb=110, seed=51)
    form = 'E B C#m A  E G#m A B  C#m A E B  A E F#m B  E B C#m A  F#m G#m A B'.split()
    first = ('b4:1.5 e5:.5 g#5:2  f#5:1.5 e5:.5 d#5:2  e5:1 g#5:1 b5:2  c#6:1.5 b5:.5 a5:2  '
             'g#5:1.5 f#5:.5 e5:2  d#5:1 g#5:1 b5:2  a5:1 c#6:1 e6:1 c#6:1  b5:4')
    second = ('g#5:2 e5:1 g#5:1  a5:2 c#6:2  b5:1.5 g#5:.5 e5:2  f#5:4  a5:1 b5:1 c#6:1 e6:1  b5:2 g#5:2  a5:1.5 g#5:.5 f#5:2  f#5:4')
    t.tune(0, 0, first, 62)
    t.tune(1, 8, second, 66)
    t.tune(0, 16, first, 58)
    t.tune(1, 16, first, 48, -12)
    for bar, name in enumerate(form):
        root, v = voicing(name, 52)
        q = bar * 4
        t.note(3, q, 28 + (root - 4) % 12, 3.8, 56)
        for k in v:
            t.note(2, q, k, 3.95, 42)
            t.note(4, q, k + 12, 3.9, 26)
        for j, k in enumerate((v[0] + 12, v[2] + 12, v[1] + 24, v[2] + 12)):
            t.note(0, q + j + .5, k, 1.4, 34)
        if bar % 2:
            t.note(5, q + 2.5, v[2] + 24, 2, 34)
            t.note(5, q + 3, v[0] + 36, 2, 26)
    return t


def cume():
    """Sol maior em marcha larga: trompa, cordas e tímpanos acima das nuvens."""
    t = Track(104, 32, {0: (48, 52, 88), 1: (60, 72, 92), 2: (46, 40, 66), 3: (43, 64, 84), 4: (73, 84, 72), 5: (47, 64, 78)}, reverb=80, seed=61)
    a = 'G D Em C G Bm C D'.split()
    b = 'Em C G D Em C Am D'.split()
    form = a + a + b + a
    first = ('d5:1.5 g5:.5 b5:2  a5:1.5 g5:.5 f#5:2  g5:1 b5:1 e6:1.5 d6:.5  c6:2 g5:2  '
             'b5:1.5 a5:.5 g5:2  f#5:1 b5:1 d6:2  e6:1 c6:1 g5:1 c6:1  a5:4')
    second = ('b5:1.5 e6:.5 g6:2  e6:1 c6:1 g5:2  d6:1.5 b5:.5 g5:2  a5:3 f#5:1  g5:1 b5:1 e6:2  g6:1.5 e6:.5 c6:2  a5:1 c6:1 e6:1 c6:1  d6:4')
    t.tune(1, 0, first, 80, -12)
    t.tune(4, 8, first, 72)
    t.tune(1, 8, first, 66, -12)
    t.tune(0, 16, second, 80)
    t.tune(4, 16, second, 56)
    t.tune(0, 24, first, 84)
    t.tune(1, 24, first, 78, -12)
    for bar, name in enumerate(form):
        root, v = voicing(name, 55)
        low, q = 31 + (root - 7) % 12, bar * 4
        t.note(3, q, low, 1.9, 74)
        t.note(3, q + 2, low + 7, 1.4, 60)
        t.note(3, q + 3.5, low + 7, .45, 52)
        for k in v:
            t.note(0, q, k, 3.8, 48)
        for j, k in enumerate((v[0], v[1], v[2], v[0] + 12, v[1] + 12, v[0] + 12, v[2], v[1])):
            t.note(2, q + j * .5, k + 12, .9, 42)
        if bar % 4 == 0:
            t.note(5, q, 43, 1.5, 78)
        if bar % 8 == 7:
            for j in range(4):
                t.note(5, q + 2 + j * .5, 38, .45, 56 + 7 * j)
    return t


def fornalha():
    """Dó menor pesado: cordas graves, metais e bigorna para o fundo da montanha."""
    t = Track(116, 32, {0: (48, 48, 84), 1: (57, 76, 86), 2: (33, 64, 100), 3: (45, 84, 76), 4: (60, 56, 84), 5: (47, 64, 88), 9: (0, 64, 80)}, reverb=60, seed=71)
    a = 'Cm Cm Ab G Cm Eb Fm G'.split()
    b = 'Ab Bb Cm Cm Ab Bb G G'.split()
    form = a + a + b + a
    first = ('c5:2 g5:1 f5:1  eb5:3 d5:1  c5:1 eb5:1 ab5:2  g5:3 -:1  c6:2 bb5:1 g5:1  bb5:2 eb5:2  ab5:1.5 g5:.5 f5:2  d5:3 -:1')
    second = ('eb5:1.5 ab5:.5 c6:2  d6:1.5 bb5:.5 f5:2  eb6:2 d6:1 c6:1  g5:4  ab5:1 c6:1 eb6:2  f6:1.5 d6:.5 bb5:2  b5:2 d6:2  g5:3 -:1')
    t.tune(4, 0, first, 78, -12)
    t.tune(1, 8, first, 74, -12)
    t.tune(0, 8, first, 60)
    t.tune(0, 16, second, 78)
    t.tune(4, 16, second, 70, -12)
    t.tune(1, 24, first, 80, -12)
    t.tune(0, 24, first, 76)
    for bar, name in enumerate(form):
        root, v = voicing(name, 53)
        low, q = 28 + (root - 4) % 12, bar * 4
        for j in (0, 1.5, 2, 3, 3.5):
            t.note(2, q + j, low, .45, 88 if j == 0 else 70)
        for j in range(8):
            t.note(3, q + j * .5, v[(0, 1, 2, 1, 0, 2, 1, 2)[j]], .3, 60 if j % 4 == 0 else 44)
        for k in v:
            t.note(0, q, k - 12, 3.8, 46)
        t.note(5, q, 36, 1, 84)
        t.note(5, q + 2, 36, 1, 66)
        for j in (0, 2.5) if bar % 2 else (0, 2):
            t.note(9, q + j, 36, .2, 84)
        if bar >= 8:
            t.note(9, q + 1, 40, .2, 58)
            t.note(9, q + 3, 40, .2, 66)
        if bar % 2:
            t.note(9, q + 3, 56, .2, 34)     # bigorna ao longe
        if bar % 8 == 0:
            t.note(9, q, 49, 2, 60)
    return t


def cerulean():
    """Ré maior com harpa, flauta e cordas, em ondas, para a cidade da água."""
    t = Track(96, 32, {0: (48, 50, 84), 1: (73, 60, 80), 2: (46, 74, 78), 3: (32, 64, 84), 4: (11, 44, 60), 5: (71, 78, 74), 9: (0, 64, 44)}, reverb=74, seed=83)
    a = 'DM GM Bm A DM F#m GM As'.split()
    b = 'GM A F#m Bm Em A DM D7'.split()
    form = a + a + b + a
    first = ('f#5:1.5 e5:.5 d5:1 a5:1  b5:3 a5:1  f#5:1 a5:1 d6:1.5 c#6:.5  e5:3 -:1  '
             'f#5:1.5 e5:.5 d5:1 a5:1  c#6:2 a5:2  b5:1 d6:1 g5:1 b5:1  a5:3 -:1')
    second = ('d6:1.5 b5:.5 g5:2  e6:1.5 c#6:.5 a5:2  c#6:1 a5:1 f#5:2  b5:1 c#6:1 d6:2  '
              'g5:1 b5:1 e6:1.5 d6:.5  c#6:2 a5:2  d6:3 a5:1  c6:2 a5:2')
    t.tune(1, 0, first, 72)
    t.tune(5, 8, first, 74, -12)
    t.tune(1, 12, first.split('  ', 4)[4], 58)
    t.tune(1, 16, second, 78)
    t.tune(4, 16, second, 40)
    t.tune(1, 24, first, 76)
    t.tune(5, 24, first, 60, -12)
    for bar, name in enumerate(form):
        root, v = voicing(name, 55)
        low, q = 28 + (root - 4) % 12, bar * 4
        t.note(3, q, low, 2.3, 74)
        t.note(3, q + 2.5, low + 7, 1.3, 58)
        for k in v:
            t.note(0, q, k, 3.8, 40 if bar < 8 else 46)
        wave = (v[0], v[1], v[2], v[0] + 12, v[1] + 12, v[2] + 12, v[1] + 12, v[2])
        for j, k in enumerate(wave):
            t.note(2, q + j * .5, k, .9, 58 if j == 0 else 46)
        if bar % 4 == 3:
            t.note(4, q + 3, v[2] + 24, 1, 34)
        if bar >= 8:
            for j in range(8):
                t.note(9, q + j * .5, 70, .1, 22 if j % 2 else 30)
            t.note(9, q + 2, 37, .1, 26)
    return t


def porto():
    """Fá maior com acordeão, violão e baixo saltado, para o cais e a cidade do porto."""
    t = Track(122, 32, {0: (21, 52, 72), 1: (24, 78, 84), 2: (32, 64, 92), 3: (22, 40, 70), 4: (11, 84, 52), 9: (0, 64, 66)}, reverb=48, seed=97)
    a = 'F Dm Bb C F Am Bb C'.split()
    b = 'Bb C Am Dm Gm C F F7'.split()
    form = a + a + b + a
    first = ('c5:.5 f5:.5 a5:1.5 g5:.5 f5:1  a5:1 f5:.5 d5:2.5  d5:.5 f5:.5 bb5:1.5 a5:.5 g5:1  e5:1 g5:.5 c5:2.5  '
             'c5:.5 f5:.5 a5:1.5 g5:.5 a5:1  c6:1 a5:.5 e5:2.5  bb5:1 a5:.5 g5:.5 f5:1 g5:1  c5:3 -:1')
    second = ('d6:1.5 c6:.5 bb5:1 f5:1  e5:1 g5:1 c6:2  a5:1.5 b5:.5 c6:1 e6:1  d6:3 -:1  '
              'bb5:1 a5:.5 g5:.5 d5:2  e5:.5 f5:.5 g5:1 bb5:1 g5:1  a5:1.5 g5:.5 f5:2  eb5:1 g5:1 a5:2')
    t.tune(0, 0, first, 76)
    t.tune(3, 8, first, 74)
    t.tune(0, 8, first, 50, -12)
    t.tune(0, 16, second, 80)
    t.tune(4, 16, second, 38)
    t.tune(0, 24, first, 78)
    t.tune(3, 24, first, 56, 12)
    for bar, name in enumerate(form):
        root, v = voicing(name, 53)
        low, q = 29 + (root - 5) % 12, bar * 4
        for j, k, w in ((0, low, 88), (1.5, low + 7, 66), (2, low + 7, 78), (3.5, low + 12, 58)):
            t.note(2, q + j, k, .5, w)
        for j in (1, 1.5, 3, 3.5) if bar % 2 else (1, 2.5, 3):
            for n, k in enumerate(v):
                t.note(1, q + j + n * .02, k, .35, 54 if j in (1, 3) else 40)
        t.note(9, q, 36, .1, 58)
        t.note(9, q + 2, 36, .1, 46)
        for j in (1, 3):
            t.note(9, q + j, 37, .1, 44)
        for j in range(8):
            t.note(9, q + j * .5, 70, .1, 40 if j % 2 else 26)
        if bar % 8 == 7:
            for j in (3, 3.25, 3.5, 3.75):
                t.note(9, q + j, 54, .1, 36 + round(j * 4))
    return t


THEMES = {'cerulean': cerulean, 'porto': porto, 'cidade': cidade, 'gruta': gruta, 'batalha': batalha, 'ginasio': ginasio, 'treinador': treinador, 'lua': lua,
          'lago': lago, 'cume': cume, 'fornalha': fornalha}


def build(name):
    return THEMES[name]().render(name)


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as pool:
        for name, seconds in pool.map(build, sys.argv[1:] or THEMES):
            print(name, seconds, 's')
