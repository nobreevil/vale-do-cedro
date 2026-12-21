"""Showcase video: Shiny Pokémon (visual + aura), Kanto level-up evolution, rare stone drop & stone evolution."""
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
from vale.gameplay import evolution, party
from vale.engine import shiny as shiny_fx
from vale.ui import interface as ux
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'shiny-evolucao-pedras.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_shiny = 135   # 4.5s: Shiny Charizard (black/gold!) vs Shiny Stantler (lime-green!) with golden aura
    s_stone = 180   # 6.0s: Mochila -> Pedras (9 elemental stones) -> click Pedra do Trovão on Pikachu -> Raichu!
    s_level = 165   # 5.5s: Shiny Charmander Nv.15 levels up -> evolves to Shiny Charmeleon + Pokédex drop info
    total = s_shiny + s_stone + s_level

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

        # Scene 1: Shiny Charizard & Shiny Stantler in field + rare stone drop popup
        pr = Growth()
        uid_ch, _ = pr.add_captured('charizard', 36, shiny=True)
        pr.key = uid_ch
        pr.refresh()
        g = arena(pr, tactical=True)
        g.hour = 14.5
        g.weather = Weather(10)
        g.audio = cue
        g.wait = 100
        g.herd.depart = 100
        g.auto_attack = False
        g.primary_traits['shiny'] = True
        g.target_locked = True
        g.pos = V(640, 440)
        g.pet = V(750, 462)
        g.foe = V(930, 462)
        g._cam_pos = g._cam_target()
        for i in range(s_shiny):
            if i == 75:
                g.progress.add_stone('moon_stone', 1)
                g.popup(g.foe + V(0, -104), '+1 Pedra da Lua!', '9db8ff', 20, 1.8)
                g.msg('Drop raro!   +1 Pedra da Lua!')
                cue('won')
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Pokémon Shiny   •   Paleta exclusiva, aura dourada, +10% stats e drop raro!', 550, 29, 20, 'ffe680')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Mochila -> Pedras (9 elemental stones) -> evolve Pikachu -> Raichu with Thunder Stone!
        pr2 = Growth()
        uid_pk, _ = pr2.add_captured('pikachu', 18, shiny=False)
        pr2.key = uid_pk
        pr2.refresh()
        for sid in ('fire_stone', 'water_stone', 'thunder_stone', 'leaf_stone', 'moon_stone', 'rock_stone'):
            pr2.add_stone(sid, 1)
        g2 = arena(pr2, tactical=True)
        g2.hour = 14.0
        g2.weather = Weather(10)
        g2.audio = cue
        g2.wait = 100
        g2.herd.depart = 100
        g2.pos = V(640, 440)
        g2.pet = V(755, 462)
        g2.foe = V(960, 462)
        g2._cam_pos = g2._cam_target()
        tabs = dict(ux.bag_tab_rects())
        stones_r = dict(ux.bag_stone_rects())
        for i in range(s_stone):
            if i == 8:
                g2.keydown(p.K_i)
            elif i == 22:
                g2.click(V(tabs[1].center), 1)
            elif i == 42:
                g2.cursor = V(stones_r['thunder_stone'].center)
            elif i == 62:
                g2.click(V(stones_r['thunder_stone'].center), 1)
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            cap = (
                'Mochila → Pedras   •   9 Pedras Elementais (clique na Pedra do Trovão!)'
                if i < 62
                else 'Evolução por Pedra   •   Pikachu evoluiu para Raichu!'
            )
            make_label(frame, cap, 550, 29, 21, 'ffd63a')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Normal Charmander Lv.15 -> XP -> Charmeleon Lv.16 (Shinys do NOT evolve!)
        pr3 = Growth()
        uid_cm, _ = pr3.add_captured('charmander', 15, shiny=False)
        pr3.key = uid_cm
        pr3.refresh()
        g3 = arena(pr3, tactical=True)
        g3.hour = 14.0
        g3.weather = Weather(10)
        g3.audio = cue
        g3.wait = 100
        g3.herd.depart = 100
        g3.pos = V(640, 440)
        g3.pet = V(755, 462)
        g3.foe = V(960, 462)
        g3._cam_pos = g3._cam_target()
        for i in range(s_level):
            if i == 15:
                g3.earn(g3.progress.need + 20)
            g3.step(1 / FPS, V())
            g3.draw()
            frame.fill(C('11213c'))
            frame.blit(g3.ui, (0, 60))
            make_label(frame, 'Evolução por Nível (Kanto Completo)   •   Charmander → Charmeleon (Shinys não evoluem)', 550, 29, 19, 'ff9d5c')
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
