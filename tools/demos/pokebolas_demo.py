"""Showcase video: selecting Great/Ultra/Safari/Master Ball in the Mochila and throwing them in combat."""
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


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_bag = 135     # 4.5s: Open Mochila, click Ultra Ball -> Master Ball (Q shortcut note)
    s_ultra = 180   # 6.0s: Throw Ultra Ball (golden beam) -> success
    s_master = 180  # 6.0s: Throw Master Ball at 100% HP (magenta beam) -> guaranteed capture!
    total = s_bag + s_ultra + s_master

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

        # Scene 1: Mochila Pokeball selector
        g = arena(tactical=True)
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        g.pos = V(650, 440)
        g.pet = V(760, 460)
        g.foe = V(930, 455)
        g._cam_pos = g._cam_target()
        rects = dict(ux.bag_ball_rects())
        for i in range(s_bag):
            if i == 10:
                g.keydown(p.K_i)
            elif i == 38:
                g.cursor = V(rects['greatball'].center)
                g.click(g.cursor, 1)
            elif i == 64:
                g.cursor = V(rects['ultraball'].center)
                g.click(g.cursor, 1)
            elif i == 90:
                g.cursor = V(rects['safariball'].center)
                g.click(g.cursor, 1)
            elif i == 112:
                g.cursor = V(rects['masterball'].center)
                g.click(g.cursor, 1)
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Mochila   •   5 Pokébolas selecionáveis (clique ou tecla Q)', 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Throw Ultra Ball (golden beam) -> success
        g2 = arena(tactical=True)
        g2.hour = 14.0
        g2.weather = Weather(10)
        g2.audio = cue
        g2.hp = 20
        g2.roll = Random(1)
        g2.progress.select_ball('ultraball')
        g2.pos = V(650, 440)
        g2.pet = V(760, 460)
        g2.foe = V(930, 455)
        g2._cam_pos = g2._cam_target()
        for i in range(s_ultra):
            if i == 10:
                g2.throw('ultraball')
                if g2.attempt:
                    g2.attempt.success = True
                    g2.attempt.rocks = [1.8, 2.78, 3.76]
                    g2.attempt.result = g2.attempt.rocks[-1] + 0.86
                    g2.attempt.end = g2.attempt.result + 1.65
                    g2.attempt.events = [(0.55, 'beam'), (1.46, 'land')] + [(x, 'rock') for x in g2.attempt.rocks] + [(g2.attempt.result, 'won')]
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, 'Ultra Ball (2,0×)   •   Feixe dourado e captura confirmada', 550, 29, 22, 'ffe87a')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Throw Master Ball at 100% HP (magenta beam) -> guaranteed!
        g3 = arena(tactical=True)
        g3.hour = 14.0
        g3.weather = Weather(10)
        g3.audio = cue
        g3.hp = g3.target_max_hp  # 100% HP!
        g3.progress.select_ball('masterball')
        g3.pos = V(650, 440)
        g3.pet = V(760, 460)
        g3.foe = V(930, 455)
        g3._cam_pos = g3._cam_target()
        for i in range(s_master):
            if i == 10:
                g3.throw('masterball')
            g3.step(1 / FPS, V())
            g3.draw()
            frame.fill(C('11213c'))
            frame.blit(g3.ui, (0, 60))
            make_label(frame, 'Master Ball (100%)   •   Captura garantida mesmo com vida cheia!', 550, 29, 22, 'ff96ff')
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
