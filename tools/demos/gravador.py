"""Grava uma prévia MP4 com a trilha, os efeitos e os volumes que o jogo aplicaria.

Uso: with Recorder(saida) as rec: g = rec.game(progresso); rec.run(g, 'Legenda', 2)
"""
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np
from vale.engine import music
from vale.game import Game, V, p, ensure_display, get_stage
from vale.engine.lighting import mix_forest
from vale.paths import audio_path
from vale.ui import atlas, design
from vale.world import vale

FPS, RATE = 30, 44100


def clip(name):
    return np.frombuffer(subprocess.run(
        ['ffmpeg', '-loglevel', 'error', '-i', str(audio_path(name)), '-f', 's16le', '-ac', '1', '-ar', str(RATE), '-'],
        capture_output=True, check=True).stdout, '<i2').astype(float)


class Recorder:
    def __init__(self, out, size=(1650, 1080)):
        """No tamanho padrão grava o quadro em alta definição. Com (1100, 720), a cópia `g.ui`, que a demonstração pode retocar."""
        ensure_display()
        self.out, self.count, self.cues, self.levels = Path(out), 0, [], []
        self.frame = p.Surface(size)
        music.deck.reset()

    def __enter__(self):
        self.box = tempfile.TemporaryDirectory()
        self.tmp = Path(self.box.name)
        self.pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % self.frame.get_size(), '-r', str(FPS),
             '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20' if self.frame.get_width() < 1400 else '24', '-pix_fmt', 'yuv420p', str(self.tmp / 'raw.mp4')],
            stdin=subprocess.PIPE)
        return self

    def audio(self, key):
        if not any(k == key and self.count - at < 3 for at, k, _ in self.cues[-9:]):
            self.cues.append((self.count, key, .85))
            music.jingle(key, 2)

    def tread(self, key):
        self.cues.append((self.count, key, .85 * music.STRIDE * 1.5))

    def game(self, progress):
        g = Game(progress, tactical=True)
        g.audio, g.tread = self.audio, self.tread
        vale.start(g)
        g.life = progress.max_hp
        return g

    def shot(self, g, caption):
        g.draw()
        self.frame.fill('#141518')
        full = self.frame.get_width() == get_stage().frame.get_width()
        k = 1.5 if full else 1
        self.frame.blit(get_stage().frame if full else g.ui, (0, 60 * k))
        design.label(self.frame, 550 * k, 29 * k, caption, round(24 * k), design.PAPER, title=True)
        self.push(g)

    def push(self, g):
        """Grava `self.frame` e o som deste instante."""
        self.pipe.stdin.write(p.image.tobytes(self.frame, 'RGB'))
        deck = music.deck
        deck.watch(g, 1 / FPS)
        mix_forest(12, dt=1 / FPS)
        self.levels.append((deck.on, deck.held, deck.gain[music.PLACE], deck.brawl, deck.gain[music.FIGHT], deck.duck))
        self.count += 1

    def run(self, g, caption, seconds, d=None):
        for _ in range(max(1, round(seconds * FPS))):
            g.step(1 / FPS, d or V())
            self.shot(g, caption)

    def walk(self, g, caption, *path, sprint=False):
        """Anda pelos pontos dados, em casas do mapa."""
        for q in path:
            q = vale.point(*q)
            trip = atlas.Route('', q) if vale.area(q) else None
            for _ in range(FPS * 20):
                if g.pos.distance_to(q) < 8:
                    break
                g.sprint = sprint
                self.run(g, caption, 1 / FPS, ((trip.ahead(g.pos) if trip else q) - g.pos).normalize())
            else:
                raise RuntimeError(f'Kaio não chegou a {q}')
        g.sprint = False

    def __exit__(self, kind, *_):
        self.pipe.stdin.close()
        failed = self.pipe.wait()
        if kind is None:
            assert failed == 0
            self.mix()
            print(self.out, round(self.count / FPS, 1), 's')
        self.box.cleanup()

    def mix(self):
        size = RATE // FPS
        tracks = {name: clip(name) for name in {k for q in self.levels for k in (q[0], q[3])}}
        out = np.zeros(self.count * size)
        seek, last, old = [0, 0], [None, None], [0, 0]
        for i, (name, held, place, brawl, fight, duck) in enumerate(self.levels):
            for k, (key, gain) in enumerate(((name, place), (brawl, fight))):
                if key != last[k]:
                    last[k], seek[k] = key, 0
                new = music.LEVEL[key] * gain * duck
                if new or old[k]:
                    out[i * size:(i + 1) * size] += np.take(tracks[key], range(seek[k], seek[k] + size), mode='wrap') * np.linspace(old[k], new, size)
                old[k] = new
            seek[0] += 0 if held else size
            seek[1] = seek[1] + size if fight else 0
        out *= 1.6
        for at, name, gain in self.cues:
            s, i = clip(name) * gain, at * size
            out[i:i + len(s)] += s[:max(0, len(out) - i)]
        sound = self.tmp / 'audio.wav'
        with wave.open(str(sound), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(np.clip(out, -31000, 31000).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(self.tmp / 'raw.mp4'), '-i', str(sound), '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(self.out)], check=True)
