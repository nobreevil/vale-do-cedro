"""Prévia dos treinadores da Rota 3: convite, duelos, dupla da Lara, prêmio e objetivo. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, p, ensure_display
from vale.gameplay import mob
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import design
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'treinadores-rota-3.mp4'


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
            frame.fill('#141518')
            frame.blit(ui, (0, 60))
            design.label(frame, 550, 29, caption, 24, design.PAPER, title=True)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            count += 1

        pr = Growth.begin(path, 'squirtle')
        pr.lesson, pr.delivered, pr.crystal_loot = None, True, True
        pr.badges.append('pewter')
        pr.cleared.add('r3_camp')
        pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(13)
        for line in ('oddish', 'pidgey'):
            pr.add_captured(line, 13)
        pr.seen.update(('spearow', 'ekans', 'jigglypuff', 'weedle', 'butterfree', 'pidgey', 'geodude', 'machop'))
        pr.refresh()
        g = Game(pr, tactical=True)
        g.audio = audio
        g.roll = Random(4)
        vale.start(g)
        g.life = pr.max_hp

        def run(caption, seconds, d=V()):
            for _ in range(max(1, round(seconds * FPS))):
                g.step(1 / FPS, d)
                g.draw()
                write(g.ui, caption)

        def fight(caption, limit=45):
            seen = set()
            for k in range(limit * FPS):
                for tg in mob.warnings(g):
                    if id(tg) not in seen and 0 < tg.impact - g.t < .3:
                        seen.add(id(tg))
                        g.dodge()
                        break
                if g.active and g.hp and k % 22 == 14:
                    for i, q in sorted(enumerate(g.book), key=lambda e: -e[1].move.power * (1 + (mob.reach_of(e[1].move) is not None))):
                        if q.level <= g.progress.level and q.move.power > 0 and g.ready_in(q) <= 0:
                            g.cast(i)
                            break
                run(caption, 1 / FPS)
                if not g.duel:
                    return
            raise RuntimeError('duelo longo demais')

        def visit(key, start, text):
            vale.arrive(g, vale.point(*start))
            g.region_until = g.expire = 0
            pos = g.residents[key][1]
            for _ in range(5 * FPS):
                if vale.near(g) == key and g.pos.distance_to(pos) < 74:
                    break
                run(text, 1 / FPS, (pos - g.pos).normalize())
            run(text, .8)
            g.keydown(p.K_RETURN)
            run('O duelo é só por convite: dá para recusar e seguir viagem.' if key == 'nico' else
                'Lara luta em dupla.' if key == 'lara' else 'Tadeu espera perto do Centro do acampamento.', 3.2)
            g.keydown(p.K_RETURN)

        def prize(caption):
            run(caption, 2.8)
            g.keydown(p.K_RETURN)
            run(caption, 1)
            while g.growing is not None:
                run(caption, 1 / FPS)

        visit('nico', (37.8, -55.6), 'A Pokébola marca quem ainda não foi vencido.')
        fight('Um Pokémon por vez. As Pokébolas no alto mostram quantos faltam.')
        prize('A primeira vitória rende moedas e experiência.')
        g.life = g.progress.max_hp
        visit('lara', (41, -61.4), 'Lara fica no segundo patamar da rota.')
        fight('Dois ao mesmo tempo: golpes em área acertam a dupla.')
        prize('A primeira vitória rende moedas e experiência.')
        g.life = g.progress.max_hp
        visit('tadeu', (39, -66.3), 'O último fica no sopé do Monte Lua.')
        fight('Derrotado? A equipe volta curada ao Centro mais próximo.')
        prize('A revanche fica sempre aberta, sem novo prêmio.')
        g.keydown(p.K_j)
        run('Os três treinadores também são um objetivo (J).', 2.6)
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
