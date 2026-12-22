"""Prévia dos temas de cada lugar, da música de luta e dos passos por piso. Veja com som."""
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
from vale.engine import music
from vale.engine.lighting import mix_forest
from vale.gameplay import gym, session, mob
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import PREVIEWS_DIR, audio_path
from vale.world import pallet, vale

FPS = 30
OUT = PREVIEWS_DIR / 'som.mp4'
PALLET = (17.5, 13.6), (19, 15.5), (22, 16), (26.5, 16.5)
ROUTE = (43.5, 22), (43.5, 17.5), (47, 16.5), (50, 12)
CAVE = (81.5, 19.5), (81.5, 15.5), (77.5, 14.5), (81.5, 12)
GYM = (82, -9.5), (82, -18), (82.5, -21)


def main():
    ensure_display()
    frame = p.Surface((1100, 720))
    cues, levels, count = [], [], 0
    deck = music.deck
    deck.reset()
    with tempfile.TemporaryDirectory() as tmp:
        raw, sound, path = Path(tmp) / 'raw.mp4', Path(tmp) / 'audio.wav', Path(tmp) / 'save.json'
        pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720',
             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20',
             '-pix_fmt', 'yuv420p', str(raw)], stdin=subprocess.PIPE)

        now = [None]

        def audio(key):
            if any(k == key and count - at < 3 for at, k, _ in cues[-9:]):
                return
            cues.append((count, key, .85))
            music.jingle(key, 2)

        def tread(key):
            cues.append((count, key, .85 * music.STRIDE * 1.5))

        def write(ui, caption):
            nonlocal count
            frame.fill(C('11213c'))
            frame.blit(ui, (0, 60))
            im = font(23).render(caption, True, C('ffe08a'))
            frame.blit(im, im.get_rect(center=(550, 30)))
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            deck.watch(now[0], 1 / FPS)
            mix_forest(12, dt=1 / FPS)
            levels.append((deck.on, deck.held, deck.gain[music.PLACE], deck.gain[music.FIGHT], deck.duck))
            count += 1

        def world(progress):
            g = Game(progress, tactical=True)
            g.audio = audio
            g.tread = tread
            now[0] = g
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
                q.hp = q.max_hp = 60 + 3 * foes
                q.actor.look(V(-1, 0))
            g.spawns.focus(g, sp)
            g.target_locked = True
            g._cam_pos = g._cam_target()
            g.companion.look(V(1, 0))
            g.hero.look(V(1, 0))
            return g, pack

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

        def walk(g, caption, *path_):
            """Anda pelos pontos dados, em casas do mapa."""
            for x, y in path_:
                q, tries = vale.point(x, y), 0
                while g.pos.distance_to(q) > 7 and tries < 200:
                    run(g, caption, 1 / FPS, q - g.pos)
                    tries += 1

        def visit(progress, x, y):
            g = world(progress)
            g.pos = vale.point(x, y)
            g.pet = g.pos + V(-60, 10)
            g.expire = 0
            g._cam_pos = g._cam_target()
            return g

        progress = Growth.begin(path, 'squirtle')
        progress.lesson = None
        progress.instances['squirtle'].xp_total = progress.total['squirtle'] = xp_for_level(14)
        progress.refresh()
        g = world(progress)
        walk(g, 'Ligue o som. Pallet: tema de cidade e passos na pedra', *PALLET)
        g = visit(progress, *ROUTE[0])
        walk(g, 'Rota 1: a música troca aos poucos. Passos na terra e na grama', *ROUTE[1:])
        g, pack = battle('squirtle', 'r1_campo', 14, 4, 16)
        run(g, 'A luta começa e a música acelera.', 1.2)
        g.auto_attack = True
        g.cast(next(i for i, q in enumerate(g.book) if q.name == 'Water Gun'))
        fight(g, 'A luta começa e a música acelera.', 22)
        run(g, 'Depois do último inimigo, a música da rota continua de onde parou.', 5)
        g = visit(progress, *CAVE[0])
        walk(g, 'Gruta dos Cristais: tema lento, com eco', *CAVE[1:])
        g = world(progress)
        g.pos = vale.door('home')
        pallet.interact(g)
        assert g.room == 'home'
        for d in (V(1, 0), V(-1, 0), V(0, -1), V(0, 1)):
            run(g, 'Dentro de casa: passos no assoalho', 1.2, d)
        g = visit(progress, *GYM[0])
        walk(g, 'Ginásio de Pewter: marcha pesada, do salão até a luta', *GYM[1:])
        gym.start(g)
        run(g, 'Ginásio de Pewter: marcha pesada, do salão até a luta', 7)
        pipe.stdin.close()
        assert pipe.wait() == 0

        def clip(name):
            return np.frombuffer(subprocess.run(
                ['ffmpeg', '-loglevel', 'error', '-i', str(audio_path(name)), '-f', 's16le', '-ac', '1', '-ar', '44100', '-'],
                capture_output=True, check=True).stdout, '<i2').astype(float)

        # A mistura segue quadro a quadro os volumes que o jogo aplicaria nos dois canais.
        size = 44100 // FPS
        tracks = {name: clip(name) for name in music.LEVEL}
        mix, at, battle_at, last, old = np.zeros(count * size), 0, 0, None, (0, 0)
        for i, (name, held, place, brawl, duck) in enumerate(levels):
            if name != last:
                last, at = name, 0
            new = (music.LEVEL[name] * place * duck, music.LEVEL['batalha'] * brawl * duck)
            for k, (track, start) in enumerate(((tracks[name], at), (tracks['batalha'], battle_at))):
                if new[k] or old[k]:
                    mix[i * size:(i + 1) * size] += np.take(track, range(start, start + size), mode='wrap') * np.linspace(old[k], new[k], size)
            old = new
            at += 0 if held else size
            battle_at = battle_at + size if brawl else 0
        mix *= 1.6
        for frame_, name, gain in cues:
            s, i = clip(name) * gain, frame_ * size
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
