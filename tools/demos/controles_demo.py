"""Prévia da corrida, do mapa, da troca de teclas e dos textos maiores. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale import controls
from vale.game import Game, V, C, p, font, ensure_display
from vale.gameplay import session
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.ui import atlas, options
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'qualidade-de-vida.mp4'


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

        def press(*keys):
            for k in keys:
                g.press(k)

        go(-12, 15.5, 11)
        run(g, 'Andando, como antes', 2, V(1, 0))
        g.sprint = True
        run(g, 'Shift: correr (60% mais rápido). O parceiro acompanha.', 4, V(1, 0))
        g.sprint = False
        run(g, 'Shift: correr (60% mais rápido). O parceiro acompanha.', 1.2)
        press(p.K_m)
        run(g, 'M ou clique na bússola: Mapa do Vale', 3.5)
        for i in (6, 5, 4, 3, 2):
            press(p.K_UP)
            run(g, 'Cada lugar mostra os Pokémon que vivem ali e os níveis.', 1.6 if i > 2 else 3)
        press(p.K_DOWN, p.K_DOWN)
        run(g, 'Enter marca o destino…', 1.5)
        press(p.K_RETURN)
        g.sprint = True
        for _ in range(9 * FPS):
            if g.trip:
                run(g, '…e a seta dourada mostra o caminho.', 1 / FPS, g.trip.ahead(g.pos) - g.pos)
        g.sprint = False
        press(p.K_m)
        run(g, 'O trajeto aparece no mapa.', 3.5)
        press(p.K_ESCAPE)
        press(p.K_ESCAPE)
        run(g, 'Menu de pausa com os novos atalhos', 2.5)
        press(p.K_o)
        g.options.sel = 7
        run(g, 'Configurações: "Correr sempre" e "Teclas e controle"', 2.5)
        press(p.K_RETURN)
        run(g, 'Troque qualquer tecla: clique na ação…', 2.5)
        at = list(controls.ACTIONS).index('bag')
        g.cursor = V(options.key_rect(at).center)
        run(g, 'Troque qualquer tecla: clique na ação…', 1)
        g.options.click(g.cursor)
        run(g, '…e aperte a nova.', 1.5)
        press(p.K_z)
        g.cursor = V()
        run(g, 'A Mochila agora abre com Z.', 2.5)
        press(p.K_TAB)
        run(g, 'Controle de videogame: funciona ao conectar', 4.5)
        press(p.K_ESCAPE, p.K_ESCAPE, p.K_ESCAPE, p.K_z)
        run(g, 'Z abre a Mochila. Textos maiores.', 3.5)
        press(p.K_z, p.K_x)
        run(g, 'Menu de Exploração com letras maiores', 3.5)
        press(p.K_x)
        controls.load(None)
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
