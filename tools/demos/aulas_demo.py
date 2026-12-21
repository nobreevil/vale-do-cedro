"""Prévia das aulas de Carvalho, jogadas pelo mesmo roteiro do teste. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests')]
from vale.game import Game, V, C, p, font, ensure_display
from vale.gameplay import session, tutorial
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale
from test_tutorial import follow

FPS = 30
OUT = PREVIEWS_DIR / 'aulas-do-carvalho.mp4'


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
        g.cursor = V()
        captions = dict(
            walk='Novo jogo: o Professor Carvalho aparece no cartão e ensina o básico.',
            meet='A seta dourada segue o caminho livre até um Pokémon fácil.',
            attack='Cada aula avança sozinha quando você faz o que ela pede.',
            dodge='Esquiva: quando o círculo aparecer no chão, Espaço.',
            catch='O Pokémon da aula não desmaia: dá para enfraquecer e capturar com calma.',
            heal='Depois, a seta leva ao Centro para curar.',
            done='No fim: 3 Pokébolas e 150 moedas. Backspace pula as aulas.')
        last = [None, 0]

        def shot():
            """Cada aula abre com uma pausa para leitura; caminhadas passam em velocidade dupla."""
            name = tutorial.step_name(g)
            last[1] += 1
            fresh = name != last[0]
            walking = name in ('meet', 'heal') and not g.room
            if walking and not fresh and last[1] % 2:
                return
            g.draw()
            for _ in range(65 if fresh else 1):
                write(g.ui, captions.get(name, 'Bom começo de jornada!'))
            last[0] = name
        step = g.step

        def filmed(dt, d):
            step(dt, d)
            shot()
        g.step = filmed
        seen = follow(g)
        assert seen[-1] is None
        run(g, 'Bom começo de jornada!', .7)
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
