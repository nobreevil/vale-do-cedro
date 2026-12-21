"""Prévia da economia: bolsa inicial, lojas, contratos e desmaio. Usa um arquivo temporário."""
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
from vale.gameplay.contracts import JOBS
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'economia-do-vale.mp4'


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

        g = world(Growth.begin(path, 'squirtle'))
        g.progress.add_captured('oddish', 5, rng=Random(1))
        g.expire = 0
        g.cursor = V()
        run(g, 'Novo jogo: a bolsa agora começa modesta.', .8)
        g.keydown(p.K_i)
        run(g, '5 Pokébolas, 2 Poções, 2 Frutas e 300 moedas. Sem Master Ball de graça.', 5)
        g.keydown(p.K_i)
        g.keydown(p.K_m)
        run(g, 'M não abre mais a loja: mostra o caminho até a mais próxima.', 4)
        shop = vale.door('shop')
        vale.arrive(g, shop + V(-40, 60))
        run(g, 'Compra e venda só no balcão.', .6)
        for _ in range(60):
            if g.pos.distance_to(shop) < 20:
                break
            run(g, 'Compra e venda só no balcão.', 1 / FPS, shop - g.pos)
        g.keydown(p.K_RETURN)
        assert g.room
        run(g, 'Compra e venda só no balcão.', 1.6, V(0, -1))
        run(g, 'Compra e venda só no balcão.', 1)
        g.keydown(p.K_RETURN)
        assert g.shop
        run(g, 'Compra e venda só no balcão.', 1.5)
        g.click(V(g.shop.action_rect(0).center), 1)
        run(g, 'Uma Pokébola custa 100 moedas.', 2.5)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_ESCAPE)
        g.progress.journal.select('campina')
        g.progress.journal.record(JOBS['campina'].target, JOBS['campina'].goal)
        g.expire = 0
        g.keydown(p.K_l)
        g.board_page = 1
        run(g, 'Para ganhar mais, os contratos (L) agora pagam XP e moedas.', 4.5)
        g.keydown(p.K_1)
        run(g, 'Para ganhar mais, os contratos (L) agora pagam XP e moedas.', 3)
        while g.growing is not None:
            run(g, 'Para ganhar mais, os contratos (L) agora pagam XP e moedas.', 1 / FPS)
        sp = next(s for s in g.spawns.spawns if s.id == 'capim')
        sp.wait = 99
        vale.arrive(g, sp.pos + V(-150, 10))
        g.pet = sp.pos + V(-90, 0)
        g._cam_pos = g._cam_target()
        g.calm_until = 0
        g.auto_attack = False
        g.spawns.focus(g, sp)
        g.active, g.life, g.next, g.expire = True, 6, g.t + 1.2, 0
        for _ in range(8 * FPS):
            run(g, 'E se o parceiro desmaiar?', 1 / FPS)
            if not g.life:
                break
        assert not g.life
        g.expire = 0
        g.keydown(p.K_r)
        run(g, 'R não cura mais a equipe de graça. Troque com P ou vá ao Centro.', 3.5)
        g.keydown(p.K_p)
        run(g, 'R não cura mais a equipe de graça. Troque com P ou vá ao Centro.', 3)
        assert g.life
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
