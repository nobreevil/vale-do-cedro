"""Prévia do peso do nível, dos números de impacto, das quedas e dos selos da barra. Usa um arquivo temporário."""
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
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import interface as ux
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'combate-impacto.mp4'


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

        def battle(starter, spawn, level, seed=3):
            progress = Growth.begin(path, starter)
            progress.lesson = None
            progress.instances[starter].xp_total = progress.total[starter] = xp_for_level(level)
            progress.refresh()
            g = world(progress)
            g.roll = Random(seed)
            g.life = progress.max_hp
            g.cursor = V()
            g.auto_attack = False
            g.expire = 0
            sp = next(s for s in g.spawns.spawns if s.id == spawn)
            g.pet = sp.pos + V(-125, 0)
            g.pos = g.pet + V(-60, 20)
            g.spawns.focus(g, sp)
            g.target_locked = True
            g._cam_pos = g._cam_target()
            g.companion.look(V(1, 0))
            g.hero.look(V(1, 0))
            return g, sp

        def strike(g, sp, index, caption, seconds=2.2):
            """Usa o golpe e reproduz o impacto em câmera lenta."""
            while g.ready_in(g.book[index]) > 0 or g.t - g.hit < g.move.duration:
                run(g, caption, 1 / FPS)
            g.cast(index)
            hit = g.t + g.move.impact
            for _ in range(int(seconds * FPS)):
                slow = 3 if hit - .05 < g.t < hit + .75 else 1
                for _ in range(slow):
                    g.step(1 / FPS / slow, V())
                    g.draw()
                    write(g.ui, caption)

        names = [s.name for s in ux.BOOKS['charmander']]
        for level in (5, 20):
            g, sp = battle('charmander', 'campina', level)
            sp.level = 4
            text = f'Charmander Nv. {level} contra Pidgey Nv. 4, mesmo golpe ({names[0]})'
            run(g, text, 1.5)
            strike(g, sp, 0, text, 2.4)
        g, sp = battle('squirtle', 'cristais', 12)
        run(g, 'A barra mostra o que é forte ou fraco contra o alvo.', 2.5)
        water = next(i for i, s in enumerate(g.book) if s.move.element == 'water' and s.level <= 12)
        weak = next(i for i, s in enumerate(g.book) if s.move.element == 'normal' and s.level <= 12)
        for i, text in ((water, 'Seta verde: forte. Passe o mouse para ver o detalhe.'), (weak, 'Seta laranja: fraco.')):
            g.cursor = V(ux.move_rect(i, ux.places(g)).center)
            run(g, text, 3)
        g.cursor = V()
        strike(g, sp, weak, 'Golpe fraco: número pequeno', 1.8)
        sp.hp = g.hp = sp.max_hp
        strike(g, sp, water, 'Golpe supereficaz: número grande', 2.2)
        g, sp = battle('pikachu', 'cristais', 20)
        run(g, 'X cinza: golpes elétricos não afetam Geodude.', 3.5)
        g, sp = battle('charmander', 'r1_campo', 9)
        g.roll.random = lambda: .01
        strike(g, sp, 0, 'Golpe crítico', 2.2)
        g.roll = Random(4)
        g, sp = battle('squirtle', 'r1_capim', 9)
        sp.hp = g.hp = 4
        strike(g, sp, 0, 'Quem perde agora tomba e some aos poucos.', 2.6)
        g, sp = battle('squirtle', 'cristais', 9)
        g.active = True
        g.next = g.t + 9
        run(g, 'O parceiro desmaiado também cai…', 1)
        g.life = 0
        run(g, 'O parceiro desmaiado também cai…', 3)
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
