"""Prévia das lutas contra grupos: golpes em área, avisos de vários selvagens e troca de alvo. Usa um arquivo temporário."""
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
from vale.gameplay import session, mob
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import interface as ux
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'combate-em-grupo.mp4'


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

        def battle(starter, spawn, level, count_, foes, seed=3):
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
            pack = [sp] + sorted((q for q in g.spawns.spawns if q is not sp and q.species in ('pidgey', 'rattata', 'oddish', 'caterpie')),
                                 key=lambda q: q.pos.distance_to(sp.pos))[:count_ - 1]
            for i, q in enumerate(pack):
                q.pos = sp.pos + V([0, 25, 30, 95, 100, 110][i], [0, 74, -74, 20, -50, 90][i])
                q.home = q.ai.home = q.pos.copy()
                q.route = [q.pos.copy()]
                q.waypoint = 0
                q.level = foes
                q.hp = q.max_hp = 80 + 4 * foes
                q.actor.look(V(-1, 0))
            g.spawns.focus(g, sp)
            g.target_locked = True
            g._cam_pos = g._cam_target()
            g.companion.look(V(1, 0))
            g.hero.look(V(1, 0))
            return g, pack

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

        def slot(g, name):
            return next(i for i, q in enumerate(g.book) if q.name == name)

        def fight(g, caption, seconds, hero=V()):
            """Usa o melhor golpe disponível e esquiva dos avisos, como um jogador."""
            for k in range(int(seconds * FPS)):
                ahead = mob.warnings(g)
                if ahead and 0 < ahead[0].impact - g.t < .3:
                    g.dodge()
                if g.active and g.hp and k > 8:
                    for i, q in sorted(enumerate(g.book), key=lambda e: -e[1].move.power * (1 + (mob.reach_of(e[1].move) is not None))):
                        if q.level <= g.progress.level and q.move.power > 0 and g.ready_in(q) <= 0:
                            g.cast(i)
                            break
                run(g, caption, 1 / FPS, hero)
                if not g.active and k > 20:
                    run(g, caption, 1)
                    break

        g, pack = battle('bulbasaur', 'r1_campo', 14, 4, 11)
        g.cursor = V(ux.move_rect(slot(g, 'Razor Leaf'), ux.places(g)).center)
        run(g, 'Passe o mouse no golpe para ver a área que ele alcança.', 3.5)
        g.cursor = V()
        strike(g, pack[0], slot(g, 'Razor Leaf'), 'Um golpe em área acerta todos de uma vez.', 2.4)
        g.auto_attack = True
        fight(g, 'Cada um tem a própria vida e ataca por conta própria.', 7)
        g, pack = battle('squirtle', 'r1_campo', 14, 5, 13)
        g.auto_attack = True
        g.cast(slot(g, 'Water Gun'))
        run(g, 'Jatos atravessam quem está na linha.', 1.4)
        fight(g, 'No máximo dois avisos ao mesmo tempo, para dar para esquivar.', 11)
        g, pack = battle('charmander', 'r1_campo', 40, 5, 12)
        for q in pack:
            q.hp = min(q.hp, 60)
        g.hp = pack[0].hp
        run(g, 'Com o parceiro bem mais forte, dá para limpar o grupo.', 1.2)
        strike(g, pack[0], slot(g, 'Ember'), 'Com o parceiro bem mais forte, dá para limpar o grupo.', 3.6)
        run(g, 'A experiência de todos é somada.', 1.2)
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
