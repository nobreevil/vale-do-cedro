"""Prévia do salvamento de posição, vida e horário. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, C, p, font, ensure_display, get_ui
from vale.gameplay import session
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.settings import Settings
from vale.ui.title import TitleScreen
from vale.world import vale

FPS = 30
OUT = PREVIEWS_DIR / 'continuar-de-onde-parou.mp4'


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

        def write(ui, caption, hold=1):
            nonlocal count
            frame.fill(C('11213c'))
            if ui:
                frame.blit(ui, (0, 60))
            im = font(23).render(caption, True, C('ffe08a'))
            frame.blit(im, im.get_rect(center=(550, 30 if ui else 360)))
            pipe.stdin.write(p.image.tobytes(frame, 'RGB') * hold)
            count += hold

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

        pr = Growth.begin(path, 'squirtle')
        pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(9)
        pr.add_captured('oddish', 8, rng=Random(1))
        pr.add_captured('pidgey', 7, rng=Random(2))
        pr.refresh()
        g = world(pr)
        # Situação de exemplo: fim de tarde na rua de Pewter, com a equipe ferida.
        vale.arrive(g, vale.door(vale.CITIES[2]) if isinstance(vale.CITIES[2], str) else vale.door(vale.CITIES[2][1]))
        g.hour = 18.4
        g.life = 21
        others = [k for k in pr.party_uids if k != pr.key]
        g.reserve[others[0]] = (0, 0)
        g.reserve[others[1]] = (17, 0)
        g.expire = 0
        run(g, 'Pewter, começo da noite. A equipe está ferida depois das lutas.', 3)
        run(g, 'O jogo salva sozinho enquanto você anda.', 3.4, V(1, .15))
        before = g.pos.copy(), g.life, g.hour
        g.keydown(p.K_ESCAPE)
        session.store(g)
        g.cursor = V(0, 0)
        run(g, 'Ao pausar também salva. O aviso fica no pé da janela.', 4)
        session.store(g)
        del g
        write(None, 'Jogo fechado e aberto de novo...', 2 * FPS)
        title = TitleScreen(path, Settings(Path(tmp) / 'config.json'), lambda _: None, audio)
        ui = get_ui()
        for _ in range(5 * FPS):
            title.step(1 / FPS)
            title.draw(ui, V(0, 0))
            write(ui, 'A tela inicial mostra onde e a que horas você parou.')
        title.key(p.K_RETURN)
        assert title.result == 'continue'
        g = world(Growth(path))
        assert g.pos.distance_to(before[0]) < 1 and g.life == before[1] and abs(g.hour - before[2]) < .01
        run(g, 'Mesmo lugar, mesma hora e a mesma vida em cada Pokémon.', 5)
        run(g, 'É só seguir viagem.', 3, V(-1, 0))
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
