"""Generate showcase video for the new PokeXGames Pokeball animations: previews/pokebolas-pxg.mp4."""
from pathlib import Path
from random import Random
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

from arena import arena
from vale.game import *
from vale.gameplay.capture import Attempt, BALL_IDS, BALL_COLORS, frames
from vale.ui import interface as ux
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'pokebolas-pxg.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

BALL_NAMES = {
    'pokeball': 'Poké Ball',
    'greatball': 'Great Ball',
    'ultraball': 'Ultra Ball',
    'safariball': 'Safari Ball',
    'masterball': 'Master Ball',
}
STAGE_NAMES = {
    0: 'Repouso',
    1: 'Arremesso',
    2: 'Abertura + Feixe',
    3: 'Balanço Esquerda',
    4: 'Balanço Direita',
    5: 'Captura!',
}


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_pack = 150    # 5.0s: All 5 Pokéballs animating through frames 0..5 at 2x
    s_win = 195     # 6.5s: In-game capture SUCCESS (3 rocks + golden burst)
    s_fail = 175    # 5.8s: In-game capture ESCAPE (2 rocks + red flash + open beam)
    total = s_pack + s_win + s_fail

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.30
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

        # Scene 1: Showcase all 5 balls from pack_pokebolas_pxg.zip
        seq = [0, 1, 2, 3, 4, 3, 4, 5, 5]
        for i in range(s_pack):
            step_idx = min(len(seq) - 1, i * len(seq) // s_pack)
            f_idx = seq[step_idx]
            frame.fill(C('0e1b2f'))
            make_label(frame, 'Novas Animações de Pokébola   •   Estilo PokeXGames (5 modelos)', 550, 32, 23, 'ffe680')
            make_label(frame, f'Quadro atual:  {STAGE_NAMES[f_idx]}', 550, 108, 22, '8cecff')

            # Subtle divider panel
            ux.panel(frame, 48, 150, 1004, 420)
            for bi, bid in enumerate(BALL_IDS):
                cx = 160 + bi * 195
                cy = 345
                glow_rgb, spark_hex = BALL_COLORS[bid]
                if f_idx in (2, 5):
                    halo_s = p.Surface((160, 160), p.SRCALPHA)
                    p.draw.circle(halo_s, (*glow_rgb, 48), (80, 80), 68)
                    frame.blit(halo_s, halo_s.get_rect(center=(cx, cy)))
                im = frames(bid)[f_idx]
                big = p.transform.scale(im, (148, 148))
                frame.blit(big, big.get_rect(center=(cx, cy)))
                make_label(frame, BALL_NAMES[bid], cx, 466, 20, spark_hex)
                make_label(frame, 'assets/pokeballs/', cx, 500, 12, '8da2b8')

            # Mini progress bar of the 6-frame sequence
            for k in range(6):
                bx = 340 + k * 70
                col = 'ffe680' if k == f_idx else '273a58'
                p.draw.rect(frame, C(col), (bx, 622, 52, 10), border_radius=5)
                make_label(frame, str(k), bx + 26, 650, 14, 'ffe680' if k == f_idx else '6f87a3')

            if i in (16, 33, 50, 83, 117):
                cue('clinic1' if i < 100 else 'won')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Real in-game capture SUCCESS
        g = arena(tactical=True)
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        g.hp = 18
        g.roll = Random(1)
        g.pos = V(650, 440)
        g.pet = V(760, 460)
        g.foe = V(930, 455)
        g._cam_pos = g._cam_target()
        for i in range(s_win):
            if i == 10:
                g.action(p.K_e)
                if g.attempt:
                    g.attempt.success = True
                    g.attempt.rocks = [1.8, 2.78, 3.76]
                    g.attempt.result = g.attempt.rocks[-1] + 0.86
                    g.attempt.end = g.attempt.result + 1.65
                    g.attempt.events = [(0.55, 'beam'), (1.46, 'land')] + [(x, 'rock') for x in g.attempt.rocks] + [(g.attempt.result, 'won')]
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Captura em Campo   •   Sucesso (Feixe → 3 Balanços → Brilho Dourado)', 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Real in-game capture ESCAPE
        g2 = arena(tactical=True)
        g2.hour = 14.0
        g2.weather = Weather(10)
        g2.audio = cue
        g2.hp = 20
        g2.roll = Random(15)
        g2.pos = V(650, 440)
        g2.pet = V(760, 460)
        g2.foe = V(930, 455)
        g2._cam_pos = g2._cam_target()
        for i in range(s_fail):
            if i == 10:
                g2.action(p.K_e)
                if g2.attempt:
                    g2.attempt.success = False
                    g2.attempt.rocks = [1.8, 2.78]
                    g2.attempt.result = g2.attempt.rocks[-1] + 0.86
                    g2.attempt.end = g2.attempt.result + 1.52
                    g2.attempt.events = [(0.55, 'beam'), (1.46, 'land')] + [(x, 'rock') for x in g2.attempt.rocks] + [(g2.attempt.result, 'lost'), (g2.attempt.result + 0.91, 'release')]
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, 'Captura em Campo   •   Escapou! (2 Balanços → Flash Vermelho → Abertura)', 550, 29, 22)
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
    print(f'Saved showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
