"""Showcase video for Item 1: Boost Machine (+1..+50), Dual Held (X/Y), TMs/Move Tutor & Species Abilities."""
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

import pygame as p
from pygame import Vector2 as V
from vale.game import Game, ensure_display, font, C
from vale.gameplay import boost, economy, gear, tms
from vale.gameplay.progress import Growth
from vale.ui import summary
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'boost-tms-held-passivas.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=19, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    ensure_display()
    FPS = 30
    frame = p.Surface((1100, 720))

    s_mart = 105   # 3.5s: Poké Mart -> aba TMs -> compra TM13 Raio de Gelo
    s_sum = 195    # 6.5s: Ficha (Y) -> Passiva + Dual Held X/Y + Boost +1..+50 + Ensinar TM13!
    s_field = 120  # 4.0s: Campo mostrando Blastoise +50 com aura dourada mestre e Ice Beam no slot 1!
    total = s_mart + s_sum + s_field

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.25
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
            pr = Growth.begin(Path(sd) / 'b1.json', 'squirtle')
            pr.gain(45000)  # evolve to Blastoise
            pr.pack[economy.COIN_IDX] = 18000
            pr.add_stone('water_stone', 10)
            slots = gear.slots()
            pr.pack[slots['mystic_water']] = 1
            pr.pack[slots['quick_claw']] = 1
            pr.pack[slots['leftovers']] = 1
            pr.save()

            g = Game(pr, tactical=True)
            g.book_mode = True
            vale.start(g)
            g.audio = cue
            g.hour = 14.5
            g.life = pr.max_hp

            # Scene 1: Poké Mart -> Aba TMs -> comprar TM13 Raio de Gelo
            g.open_shop()
            g.shop.go(3)
            for i in range(s_mart):
                if i == 30:
                    g.shop.row = 1  # TM13 Raio de Gelo
                    g.cursor = V(g.shop.action_rect(1).center)
                elif i == 55:
                    g.shop.trade(1)
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                make_label(frame, 'Poké Mart → Aba TMs   •   12 TMs clássicas de Kanto (comprando TM13 Raio de Gelo)', 550, 29, 19, '7ee6ff')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1
            g.shop = None

            # Scene 2: Ficha (Y) -> Dual Held X/Y + Boost +1 / +50 + Ensinar TM13
            summary.show(g)
            for i in range(s_sum):
                if i == 20:
                    summary.equip(g, pr.key, 'mystic_water', 'x')
                elif i == 42:
                    g.keydown(p.K_u)  # abrir Slot Y
                elif i == 66:
                    g.keydown(p.K_RETURN)  # equipar Garra Rápida no Slot Y
                elif i == 90:
                    g.cursor = V(summary.BOOST_BTN.center)
                elif i == 104:
                    summary.do_boost(g, pr.key)  # +1 com pedra + moedas
                elif i == 124:
                    # demonstrar aura dourada +50
                    pr.instance().boost = 50
                    pr.refresh()
                    g.life = pr.max_hp
                    g.msg('Blastoise atingiu Boost +50! (+60% HP, +50% Stats, -15% CD)')
                    cue('won')
                elif i == 148:
                    g.keydown(p.K_t)  # abrir TM Picker
                elif i == 172:
                    g.keydown(p.K_RETURN)  # ensinar TM13 Raio de Gelo no Slot 1
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                if i < 42:
                    cap = 'Ficha (Y)   •   Passiva Torrente + Dual Held X (Água Mística)'
                elif i < 90:
                    cap = 'Dual Held Slot Y (U)   •   Equipando Garra Rápida junto com Água Mística!'
                elif i < 148:
                    cap = 'Máquina de Boost (B)   •   +1 até +50 usando Pedras Elementais e Moedas!'
                else:
                    cap = 'Move Tutor / TMs (T)   •   TM13 Raio de Gelo ensinada no Slot 1!'
                make_label(frame, cap, 550, 29, 19, 'ffe066')
                pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
                cur += 1

            # Scene 3: Campo com Blastoise +50 (aura dourada) e Ice Beam na hotbar
            g.summary = None
            g.bar_time = 10.0
            for i in range(s_field):
                g.bar_time = 10.0
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                make_label(frame, 'Em Campo   •   Aura Mestre +50, Dual Held X+Y, Passiva e TM13 pronta no Slot 1!', 550, 29, 19, '6ef5a4')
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
