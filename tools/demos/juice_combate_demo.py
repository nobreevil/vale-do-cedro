"""Showcase video for Item 3: Universal Combat Juice (Hit-Flash, Dash Afterimages, Elemental Bursts & Ground Decals)."""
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
from vale.engine import juice
from vale.game import Game, ensure_display, font, C
from vale.gameplay import boss, combat
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'juice-combate-vfx.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=19, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    ensure_display()
    FPS = 30
    frame = p.Surface((1100, 720))
    total = 270   # 9.0s showcasing contact dash ghosts + hit-flash + all elemental ground decals & impact bursts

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
            pr = Growth.begin(Path(sd) / 'jdemo.json', 'charmander')
            pr.gain(45000)  # Charizard
            g = Game(pr, tactical=True)
            g.book_mode = True
            vale.start(g)
            g.audio = cue
            g.hour = 15.2
            g.auto_attack = False
            g.life = pr.max_hp
            sp = boss.spawn_alpha(g, species='onix', pos=V(g.pos) + V(190, 0))
            g.active = True
            g.next = 999.0

            events = [
                (18, 'fire', 'Chamas: marca queimada + explosão ígnea + Hit-Flash!'),
                (62, 'ice', 'Gelo: placa glacial rachada + estilhaços + Hit-Flash!'),
                (106, 'electric', 'Elétrico: poça energizada + faíscas losangulares!'),
                (150, 'ground', 'Terra / Rocha: cratera de impacto + onda de choque!'),
                (194, 'poison', 'Veneno / Psíquico: poça tóxica + rastro fantasma de investida!'),
            ]
            cap = 'Juice de Combate Universal   •   Hit-Flash, Rastros Fantasma, Partículas e Marcas no Chão!'
            for i in range(total):
                g.bar_time = 10.0
                for frame_i, elem, label_txt in events:
                    if i == frame_i:
                        cap = label_txt
                        juice.on_cast(g, g.pet, elem)
                        juice.on_impact(g, sp.pos + V((frame_i % 3 - 1) * 28, (frame_i % 2) * 18 - 10), elem, power=36, crit=True, strong=True)
                        g.foe_struck = g.t
                        g.popup(sp.pos + V(0, -108), 'CRÍTICO!', 'ffe259', 23, 1.0)
                        cue('won' if elem in ('fire', 'ice') else 'lock')
                # Demonstrate contact dash afterimage trail between frames 205..240
                if 205 <= i <= 240 and i % 3 == 0:
                    im = g.companion.pose(g.t)[0]
                    k = (i - 205) / 35.0
                    pos_dash = g.pet.lerp(sp.pos, k * 0.72)
                    juice.spawn_afterimage(g, im, pos_dash, g.companion.rig.anchor, 'fire', g.t)
                if i == 240:
                    g.foe_struck = g.t
                    juice.on_impact(g, sp.pos, 'fire', power=42, crit=True, strong=True)
                    cue('won')
                g.step(1 / FPS, V())
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                make_label(frame, cap, 550, 29, 19, 'ffe066')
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
