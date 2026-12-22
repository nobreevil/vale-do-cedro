"""Prévia da Rota 3: de Pewter ao acampamento do Monte Lua, a pé, com luta, Centro e banca."""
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
from vale.gameplay import economy, mob
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import PREVIEWS_DIR, audio_path
from vale.ui import atlas
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'rota-3.mp4'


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
             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '21',
             '-pix_fmt', 'yuv420p', str(raw)], stdin=subprocess.PIPE)
        progress = Growth.begin(path, 'squirtle')
        progress.lesson = None
        progress.delivered = True
        progress.instances['squirtle'].xp_total = progress.total['squirtle'] = xp_for_level(16)
        progress.refresh()
        economy.add_coins(progress, 400)
        g = Game(progress, tactical=True)
        g.roll = Random(5)

        def audio(key):
            if not any(k == key and count - at < 3 for at, k, _ in cues[-9:]):
                cues.append((count, key, .85))
                music.jingle(key, 2)

        g.audio = audio
        g.tread = lambda key: cues.append((count, key, .85 * music.STRIDE * 1.5))
        vale.start(g)
        g.life = progress.max_hp
        g.auto_attack = False

        def run(caption, seconds, d=V(), hour=None):
            nonlocal count
            for _ in range(max(1, round(seconds * FPS))):
                if hour:
                    g.hour = hour
                g.step(1 / FPS, d)
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                im = font(23).render(caption, True, C('ffe08a'))
                frame.blit(im, im.get_rect(center=(550, 30)))
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                deck.watch(g, 1 / FPS)
                mix_forest(12, dt=1 / FPS)
                levels.append((deck.on, deck.held, deck.gain[music.PLACE], deck.gain[music.FIGHT], deck.duck))
                count += 1

        def walk(caption, *path_, near=8, hour=None):
            for x, y in path_:
                q, tries = vale.point(x, y), 0
                while g.pos.distance_to(q) > near and tries < 240:
                    run(caption, 1 / FPS, (q - g.pos).normalize(), hour)
                    tries += 1

        vale.arrive(g, vale.point(16, -63))
        g.calm_until = 1e9
        g.expire = 0
        text = 'Saindo de Pewter a leste, o calçamento vira a estrada da Rota 3'
        walk(text, (21, -63), (25, -62.6), (28, -61), (30, -57.6), hour=9.5)
        text = 'A estrada sobe em degraus. Só dá para passar pelas escadas'
        walk(text, (34, -55.7), (40, -55.5), (45, -55.9), (47, -57), (47, -60), (44.5, -61.4), hour=9.5)

        # Luta em grupo na clareira do alto.
        nest = [s for s in g.spawns.spawns if s.id.startswith('r3_ninho')]
        text = 'Bando de Spearow na clareira do alto, nível 11 a 14'
        walk('O parceiro acompanha pelas subidas', (39, -61.5), (36.4, -61.7), (36, -63), (36, -65.8), hour=9.5)
        center = sum((s.pos for s in nest), V()) / len(nest)
        for i, s in enumerate(nest):
            s.pos = center + V([0, 40, -30][i], [0, 74, 60][i])
            s.home = s.ai.home = s.pos.copy()
            s.route = [s.pos.copy()]
            s.waypoint = 0
        q = center + V(120, 40)
        while g.pos.distance_to(q) > 8:
            run(text, 1 / FPS, (q - g.pos).normalize(), 9.5)
        g.calm_until = 0
        g.spawns.focus(g, nest[0])
        g.target_locked = True
        for k in range(FPS * 24):
            ahead = mob.warnings(g)
            if ahead and 0 < ahead[0].impact - g.t < .3:
                g.dodge()
            if (g.active or k < 45) and g.hp and k % 4 == 0:
                for i, q in sorted(enumerate(g.book), key=lambda e: -e[1].move.power * (1 + (mob.reach_of(e[1].move) is not None))):
                    if q.level <= progress.level and q.move.power > 0 and g.ready_in(q) <= 0:
                        g.cast(i)
                        break
            run(text, 1 / FPS, hour=9.5)
            if k > 60 and not g.active and not mob.fighting(g):
                break
        assert any(not s.alive for s in nest) or not g.hp
        run(text, 1.5, hour=9.5)
        if g.spawns.selected:
            g.spawns.release(g)
        mob.scatter(g)
        g.calm_until = 1e9
        g.life = max(1, g.life // 2)
        walk('Ao fim da subida, o acampamento do sopé', (36, -65.8), (38.5, -66.2), (43, -65.7), hour=17.2)
        g.expire = 0
        walk('Primeiro Centro Pokémon fora de uma cidade', (43, -66.2), hour=17.2)
        g.keydown(p.K_RETURN)
        assert g.room == 'r3_care'
        run('Lia cura a equipe e abre o PC', .8)
        run('Lia cura a equipe e abre o PC', 1.2, V(0, -1))
        g.keydown(p.K_RETURN)
        assert g.life == progress.max_hp
        run('Lia cura a equipe e abre o PC', 2.4)
        g.keydown(p.K_ESCAPE)
        walk('À noite, com postes, braseiro e vaga-lumes', (45, -65.5), (48, -66.0), hour=21)
        run('À noite, com postes, braseiro e vaga-lumes', 2.5, hour=21)
        g.keydown(p.K_RETURN)
        assert g.shop
        run('O mascate vende na banca, ao ar livre', 2.6)
        g.keydown(p.K_ESCAPE)
        walk('A boca do Monte Lua está fechada por pedras até a próxima etapa', (51, -65.2), (54.4, -65.4), hour=21)
        g.keydown(p.K_RETURN)
        run('A boca do Monte Lua está fechada por pedras até a próxima etapa', 3.5, hour=21)
        g.keydown(p.K_m)
        g.atlas = [q[0] for q in atlas.PLACES].index('Rota 3')
        run('A rota e o acampamento entram no mapa, com os selvagens de cada lugar', 4)
        pipe.stdin.close()
        assert pipe.wait() == 0

        def clip(name):
            return np.frombuffer(subprocess.run(
                ['ffmpeg', '-loglevel', 'error', '-i', str(audio_path(name)), '-f', 's16le', '-ac', '1', '-ar', '44100', '-'],
                capture_output=True, check=True).stdout, '<i2').astype(float)

        # Mesma mistura do jogo: volumes dos dois canais, quadro a quadro.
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
        for at_, name, gain in cues:
            s, i = clip(name) * gain, at_ * size
            mix[i:i + len(s)] += s[:max(0, len(mix) - i)]
        with wave.open(str(sound), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(np.clip(mix, -31000, 31000).astype('<i2').tobytes())
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(raw), '-i', str(sound), '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(OUT)], check=True)
    print(OUT, round(count / FPS, 1), 's')


if __name__ == '__main__':
    main()
