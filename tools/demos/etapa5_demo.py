"""Generate Stage 5 showcase video: previews/etapa5-ui-polida.mp4."""
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from scipy.io.wavfile import read, write

_ROOT = Path(__file__).resolve().parents[2]
for _rel in ('src', 'tests'):
    _p = str(_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_clinic import *
from vale.game import get_stage
from vale.settings import Settings
from vale.ui.title import TitleScreen
from vale.ui import interface as ux
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa5-ui-polida.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_title = 135    # 4.5s: Animated Title Screen -> hover -> open Settings briefly
    s_battle = 180   # 6.0s: Field Battle List -> click to lock target -> rotating reticle -> T cycle
    s_menus = 150    # 5.0s: Pause menu -> Options (toggle FPS + adjust volume) -> Scalable Pokédex
    total = s_title + s_battle + s_menus

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.34
    cur = 0

    def cue(key):
        try:
            _, s = read(str(AUDIO_DIR / f'{key}.wav'))
            st = cur * 1470
            audio[st:st + len(s)] += s[:len(audio) - st]
        except Exception:
            pass

    with tempfile.TemporaryDirectory() as tmp:
        raw_mp4 = Path(tmp) / 'raw.mp4'
        wav_path = Path(tmp) / 'audio.wav'
        pipe = subprocess.Popen(
            [
                'ffmpeg', '-loglevel', 'error', '-y',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720', '-r', str(FPS), '-i', '-',
                '-c:v', 'libx264', '-threads', '5', '-preset', 'veryfast',
                '-crf', '19', '-maxrate', '3600k', '-bufsize', '4M', '-pix_fmt', 'yuv420p',
                str(raw_mp4),
            ],
            stdin=subprocess.PIPE,
        )

        # Scene 1: Animated Title Screen
        settings = Settings(None)
        ui = get_ui()
        title = TitleScreen(None, settings, audio=cue)
        title.summary = 'Blastoise Nv. 36   •   3 Pokémon'
        title.items = ['continue', 'new', 'options', 'quit']
        for i in range(s_title):
            if i == 55:
                title.key(p.K_DOWN)
                cue('clinic0')
            elif i == 80:
                title.key(p.K_DOWN)
                cue('clinic1')
            elif i == 98:
                title.choose(2)  # Open Settings
            title.step(1 / FPS)
            title.draw(ui, V(550, 342) if i < 55 else V(550, 462))
            cap = 'Etapa 5   •   Tela Inicial animada com resumo do save e Configurações'
            frame.fill(C('11213c'))
            frame.blit(get_stage().still(), (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Field Battle List + Target Lock
        g = Game(tactical=True, settings=settings)
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        g.wait = 100
        g.herd.depart = 100
        g.pos = V(700, 440)
        g.pet = V(780, 460)
        g._cam_pos = g._cam_target()
        for i in range(s_battle):
            rows = ux.battle_rows(g)
            if i == 30 and len(rows) > 1:
                g.cursor = V(rows[1][0].center)
            elif i == 55 and len(rows) > 1:
                g.click(V(rows[1][0].center), 1)
                cue('clinic2')
            elif i == 115:
                g.keydown(p.K_t)
                cue('clinic1')
            elif i == 145:
                g.cursor = V(1000, 300)
            g.step(1 / FPS, V())
            g.draw()
            if i < 55:
                cap = 'Etapa 5   •   Painel Batalha lista selvagens próximos com HP e nível'
            elif i < 115:
                cap = 'Etapa 5   •   Target Lock: retículo 2.5D no chão e barra de alvo travada'
            else:
                cap = 'Etapa 5   •   Tecla T alterna o alvo sem sobreposição de nomes na HUD'
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Pause -> Options -> Scalable Pokédex
        for i in range(s_menus):
            if i == 0:
                g.keydown(p.K_ESCAPE)
            elif i == 30:
                g.keydown(p.K_o)
            elif i == 48:
                g.options.key(p.K_LEFT)  # Lower music slider
            elif i == 62:
                g.options.key(p.K_DOWN)
                g.options.key(p.K_DOWN)
                g.options.key(p.K_DOWN)
                g.options.key(p.K_DOWN)
                g.options.key(p.K_DOWN)
                g.options.key(p.K_RETURN)  # Toggle show_fps
                g.fps = 104
            elif i == 80:
                g.keydown(p.K_ESCAPE)  # Close options
                g.keydown(p.K_ESCAPE)  # Resume
                g.keydown(p.K_TAB)     # Open Pokédex
            elif i == 112:
                g.keydown(p.K_RIGHT)
            elif i == 132:
                g.keydown(p.K_UP)
            g.step(1 / FPS, V())
            g.draw()
            if i < 30:
                cap = 'Etapa 5   •   Menu do Treinador com atalho direto para Configurações'
            elif i < 80:
                cap = 'Etapa 5   •   Áudio, efeitos, auto-ataque, tela cheia e FPS salvos'
            else:
                cap = 'Etapa 5   •   Pokédex escalável com contador de capturados e selos'
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        pipe.stdin.close()
        assert pipe.wait() == 0
        write(str(wav_path), 44100, np.clip(audio, -31000, 31000).astype('int16'))
        subprocess.run(
            [
                'ffmpeg', '-loglevel', 'error', '-y',
                '-i', str(raw_mp4), '-i', str(wav_path),
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '144k',
                '-movflags', '+faststart', str(OUT_MP4),
            ],
            check=True,
        )
    print(f'Saved Etapa 5 showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
