"""Prévia da ficha, dos objetivos, do PC e da Pokédex. Usa um arquivo temporário."""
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
from vale.ui import atlas, goals, summary
from vale.world import vale, village

FPS = 30
OUT = PREVIEWS_DIR / 'sistemas.mp4'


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

        def press(g, key, caption, seconds):
            g.keydown(key)
            run(g, caption, seconds)

        def write_name(g, text, caption):
            g.keydown(p.K_n)
            run(g, caption, .5)
            for c in text:
                g.type(c)
                run(g, caption, .13)
            run(g, caption, .5)
            press(g, p.K_RETURN, caption, 1.2)

        progress = Growth.begin(path, 'squirtle')
        progress.lesson = None
        progress.total['squirtle'] = xp_for_level(14)
        progress.refresh()
        rng = Random(8)
        for species, level, shiny in (('pidgey', 5, False), ('rattata', 7, False), ('caterpie', 4, True), ('oddish', 9, False),
                                      ('geodude', 13, False), ('pidgey', 9, False), ('poliwag', 8, False), ('pidgey', 3, False)):
            progress.add_captured(species, level, shiny=shiny, rng=rng, location='Rota 1' if species != 'geodude' else 'Gruta dos Cristais')
        progress.crystal_loot = progress.delivered = True
        g = world(progress)
        g.life = progress.max_hp - 21
        g.expire = 0
        run(g, 'Quatro telas novas ou refeitas', 1.5)
        text = 'Ficha (Y): atributos, natureza, evolução e golpes'
        press(g, p.K_y, text, 4)
        write_name(g, 'Casquinha', 'Dê um apelido a qualquer parceiro.')
        for _ in range(3):
            press(g, p.K_RIGHT, 'As setas percorrem a equipe.', 1.5)
        press(g, p.K_ESCAPE, 'O apelido aparece no jogo.', 2)
        press(g, p.K_j, 'Objetivos (J): continuam depois da entrega à Lia.', 4)
        press(g, p.K_RETURN, 'Enter marca o lugar e a seta dourada mostra o caminho.', 3)
        g.trip = None
        press(g, p.K_TAB, 'Pokédex: vistos, capturados e onde cada um vive', 1.5)
        for name, seconds in (('pidgey', 3.5), ('butterfree', 3.5), ('magikarp', 2.5)):
            ux.dex_select(g, tuple(ux.DEX).index(name))
            run(g, 'Quem falta aparece como silhueta, com uma pista.' if name != 'pidgey' else
                'Pokédex: vistos, capturados e onde cada um vive', seconds)
        g.keydown(p.K_ESCAPE)
        village.change(g, 'hall', 900, 380, 1)
        run(g, 'No PC do Centro Pokémon', 1)
        press(g, p.K_RETURN, 'No PC do Centro Pokémon', 1.5)
        for _ in range(4):
            press(g, p.K_o, 'O muda a ordem: nível, nome, espécie, potencial.', 1.3)
        for _ in range(4):
            press(g, p.K_f, 'F filtra: equipe, Box, Shiny, repetidos.', 1.3)
        g.row = next(i for i, u in enumerate(village._depot_list(g)) if u in progress.stored)
        g.page = g.row // 5
        run(g, 'S solta um repetido, sempre com confirmação.', 1.2)
        press(g, p.K_s, 'S solta um repetido, sempre com confirmação.', 2.8)
        press(g, p.K_RETURN, 'O registro na Pokédex continua.', 2)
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
