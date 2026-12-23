"""Showcase video of Hybrid B+C visual style across Pallet & Trilha (crisp pixel-art, 1px dark PXG outline, warm palette harmony & foot AO)."""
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
from vale.gameplay import boss, party
from vale.gameplay.progress import Growth
from vale.paths import AUDIO_DIR, PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'visual-pxg-unificado.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=19, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    ensure_display()
    FPS = 30
    frame = p.Surface((1100, 720))
    total = 240   # 8.0s walking & swapping partners (Blastoise, Charizard, Pikachu) + wild encounter in Pallet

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
            pr = Growth.begin(Path(sd) / 'vis.json', 'squirtle')
            pr.gain(45000)
            uid_ch, _ = pr.add_captured('charizard', 38)
            uid_pk, _ = pr.add_captured('pikachu', 22)
            g = Game(pr, tactical=True)
            g.book_mode = True
            vale.start(g)
            g.audio = cue
            g.hour = 14.3
            g.auto_attack = False
            g.life = pr.max_hp
            boss.spawn_alpha(g, species='gyarados', pos=V(g.pos) + V(175, 16))
            g.target_locked = True

            for i in range(total):
                if i == 80:
                    party.choose(g, uid_ch)
                elif i == 160:
                    party.choose(g, uid_pk)
                mv = V(0, 1) if 20 <= i < 45 else (V(0, -1) if 105 <= i < 130 else V())
                g.step(1 / FPS, mv)
                g.draw()
                frame.fill(C('11213c'))
                frame.blit(g.ui, (0, 60))
                if i < 80:
                    cap = 'Visual B+C Aplicado em Todas as 152 Espécies   •   Blastoise + Gyarados (Pixel Art 1:1 + Contorno PXG 1px)'
                elif i < 160:
                    cap = 'Harmonia de Paleta + AO nos Pés   •   Charizard casando com a luz quente de Pallet!'
                else:
                    cap = 'Mesma Linguagem Visual do Kaio   •   Pikachu nítido, sem borrão waifu2x!'
                make_label(frame, cap, 550, 29, 18, '7ee6ff')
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
