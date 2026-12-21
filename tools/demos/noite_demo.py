"""Prévia da noite, da vida do cenário e dos textos revisados. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, C, p, font, ensure_display
from vale.gameplay import session
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import pallet, vale

FPS = 30
OUT = PREVIEWS_DIR / 'visual-e-noite.mp4'


def main():
    ensure_display()
    frame = p.Surface((1100, 720))
    cues, count = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        raw, sound, path = Path(tmp) / 'raw.mp4', Path(tmp) / 'audio.wav', Path(tmp) / 'save.json'
        pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720',
             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
             '-pix_fmt', 'yuv420p', str(raw)], stdin=subprocess.PIPE)

        def audio(key):
            cues.append((count, key))

        def write(ui, caption):
            nonlocal count
            frame.fill(C('11213c'))
            frame.blit(ui, (0, 60))
            im = font(23).render(caption, True, C('ffe08a'))
            frame.blit(im, im.get_rect(center=(550, 30)))
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            count += 1

        def world(progress):
            g = Game(progress, tactical=True)
            g.audio = audio
            g.roll = Random(3)
            vale.start(g)
            session.restore(g)
            return g

        def run(g, caption, seconds, d=V()):
            for _ in range(int(seconds * FPS)):
                g.step(1 / FPS, d)
                session.tick(g, 1 / FPS)
                g.draw()
                write(g.ui, caption)

        progress = Growth.begin(path, 'charmander')
        progress.lesson = None
        g = world(progress)
        g.cursor = V()

        def go(x, y, hour):
            vale.arrive(g, session.landing(g, vale.point(x, y)) or vale.point(x, y))
            g.hour = hour
            g.expire = 0
            for _ in range(45):
                g.step(1 / FPS, V())

        go(16, 15, 17.9)
        for i in range(6 * FPS):
            g.hour = 17.9 + 2.6 * i / (6 * FPS)
            run(g, 'Anoitecer em Pallet: postes, janelas e letreiros se acendem.', 1 / FPS)
        run(g, 'Anoitecer em Pallet: postes, janelas e letreiros se acendem.', 2.5)
        go(39, -7.5, 21)
        run(g, 'Viridian à noite', 3, V(1, 0))
        go(43, -15, 21)
        run(g, 'Viridian à noite', 2.5)
        go(12, -63, 21)
        run(g, 'Pewter à noite: museu, oficina e ginásio', 3.5)
        go(27.5, 16, 21)
        run(g, 'Ponte iluminada para a Rota 1', 3.5, V(1, 0))
        go(26, -36, 22)
        run(g, 'Floresta de Viridian: vaga-lumes e noite mais legível', 4.5)
        go(13, 27, 11)
        run(g, 'As plantas baixas se mexem quando você passa.', 2.2, V(1, 0))
        run(g, 'As plantas baixas se mexem quando você passa.', 2.2, V(-1, 0))
        go(16, 11.7, 20.5)
        pallet.interact(g)
        run(g, 'Transição suave ao entrar e sair das casas', 1.8)
        pallet.leave(g)
        run(g, 'Transição suave ao entrar e sair das casas', 1.5)
        g.hour = 11
        for i, name in enumerate(('oddish', 'pidgey')):
            progress.add_captured(name, 6 + i, rng=Random(i))
        g.keydown(p.K_i)
        run(g, 'Textos sem sobreposição: Mochila…', 2.5)
        g.keydown(p.K_i)
        g.keydown(p.K_x)
        run(g, '…e menu de Exploração sem avisos por cima', 2.5)
        g.keydown(p.K_x)
        sp = next(s for s in g.spawns.spawns if s.id == 'r1_campo')
        g.pet = sp.pos + V(-110, 0)
        g.pos = g.pet + V(-60, 20)
        g.spawns.focus(g, sp)
        g._cam_pos = g._cam_target()
        g.active, g.next = True, g.t + 2
        run(g, 'O dano aparece ao lado do nome', .6)
        for k in (p.K_1, p.K_2, p.K_1):
            g.keydown(k)
            run(g, 'O dano aparece ao lado do nome', 1.9)
        pipe.stdin.close()
        assert pipe.wait() == 0

        def clip(name):
            with wave.open(str(AUDIO_DIR / f'{name}.wav')) as w:
                rate, ch = w.getframerate(), w.getnchannels()
                data = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, ch).mean(1)
            return np.interp(np.arange(int(len(data) * 44100 / rate)) * rate / 44100, np.arange(len(data)), data)
        mix = np.resize(clip('cedros') * .4, int(count * 44100 / FPS)).astype(float)
        for at, name in cues:
            s, i = clip(name) * .8, int(at * 44100 / FPS)
            mix[i:i + len(s)] += s[:max(0, len(mix) - i)]
        with wave.open(str(sound), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(np.clip(mix, -31000, 31000).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(raw), '-i', str(sound), '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(OUT)], check=True)
    print(OUT, round(count / FPS, 1), 's')


if __name__ == '__main__':
    main()
