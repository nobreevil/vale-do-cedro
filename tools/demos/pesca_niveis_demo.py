"""Showcase video: Fishing Levels (progressive unlocks anti-Gyarados at Nv.1), Baits, and Poké Mart page 2."""
from math import pi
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

from arena import arena
from vale.game import *
from vale.gameplay import economy, field, fishing
from vale.ui import shop as shop_ui
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'pesca-niveis-iscas.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=20, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_fish = 180   # 6.0s: Pesca Nv.1 -> press U to switch to Isca Especial -> cast -> reel & level up!
    s_shop = 135   # 4.5s: Poké Mart page 2 showing Isca Especial & Isca Suprema -> buy Isca Especial!
    total = s_fish + s_shop

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.28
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

        with tempfile.TemporaryDirectory() as sd:
            # Scene 1: Beginner Pesca Nv.1 -> swap bait with U -> cast -> reel & level up to Nv.2
            pr1 = Growth(Path(sd) / 'p1.json')
            pr1.fishing_lv = 1
            pr1.fishing_xp = 25
            pr1.baits = {'special': 2, 'supreme': 0}
            g1 = arena(pr1, tactical=True)
            g1.hour = 14.3
            g1.weather = Weather(10)
            g1.audio = cue
            g1.wait = 100
            g1.herd.depart = 100
            g1.auto_attack = False
            bank = field.BANKS[0][0]
            g1.pos = V(bank)
            g1.pet = V(bank) + V(-72, 16)
            g1._cam_pos = g1._cam_target()
            for i in range(s_fish):
                if i == 30:
                    g1.action(p.K_u)  # simple -> special
                elif i == 56:
                    g1.fishing.toggle(g1)
                    g1.fishing.bite_at = g1.t + 0.9
                elif i == 118:
                    g1.fishing.bite_started = g1.t - (pi / (2 * 4.8))
                    g1.fishing.reel(g1)
                g1.step(1 / FPS, V())
                g1.draw()
                frame.fill(C('11213c'))
                frame.blit(g1.ui, (0, 60))
                if i < 30:
                    cap = 'Pesca Nv.1   •   Apenas peixes comuns (Gyarados só no Nv.12+ com Isca Suprema ou Nv.15!)'
                elif i < 56:
                    cap = 'Tecla U   •   Trocou para Isca Especial (Raros 1,8× • Nv. +2 • +3% Shiny)'
                elif i < 118:
                    cap = 'Bóia azul da Isca Especial   •   Fisgada mais rápida e +3% Shiny!'
                else:
                    cap = f'Subiu para Pesca Nv.{g1.progress.fishing_lv}!   •   Progresso salvo no perfil'
                make_label(frame, cap, 550, 29, 19, '7ee6ff')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 2: Poké Mart page 2 showing Isca Especial & Isca Suprema
            pr2 = Growth(Path(sd) / 'p2.json')
            pr2.pack[economy.COIN_IDX] = 650
            pr2.fishing_lv = 1
            pr2.baits = {'special': 2, 'supreme': 0}
            g2 = arena(pr2, tactical=True)
            g2.audio = cue
            g2.area = 'hall'
            g2.menu = None
            g2.local = V(380, 392)
            g2._cam_pos = g2._cam_target()
            g2.open_shop()
            g2.shop.page = 1  # Page 2 has Éter? No: Fruta, Isca Especial, Isca Suprema!
            for i in range(s_shop):
                if i == 42:
                    g2.cursor = V(g2.shop.action_rect(1).center)
                elif i == 58:
                    g2.click(V(g2.shop.action_rect(1).center), 1)
                elif i == 90:
                    g2.cursor = V(g2.shop.action_rect(2).center)
                elif i == 104:
                    g2.click(V(g2.shop.action_rect(2).center), 1)
                g2.step(1 / FPS, V())
                g2.draw()
                frame.fill(C('11213c'))
                frame.blit(g2.ui, (0, 60))
                make_label(frame, 'Poké Mart → Comprar (Pág. 2)   •   Isca Especial (120 m) e Isca Suprema (350 m)', 550, 29, 19, 'ffbe4d')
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
