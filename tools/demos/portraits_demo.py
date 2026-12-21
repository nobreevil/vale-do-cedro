"""Showcase video for the Kanto 151 PokeXGames portraits: previews/portraits-kanto.mp4."""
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
from vale.engine.portraits import get_portrait
from vale.gameplay import party
from vale.ui import interface as ux
from vale.paths import AUDIO_DIR, PREVIEWS_DIR, PORTRAITS_DIR

OUT_MP4 = PREVIEWS_DIR / 'portraits-kanto.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_atlas = 120   # 4.0s: Circular & Square Kanto 151 portrait showcase
    s_field = 120   # 4.0s: Party bar + Battle List with circular portraits
    s_dex = 150     # 5.0s: Pokédex browsing square portraits across Kanto pages
    total = s_atlas + s_field + s_dex

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.30
    cur = 0

    def cue(key):
        try:
            _, s = read(str(AUDIO_DIR / f'{key}.wav'))
            st = cur * 1470
            audio[st:st + len(s)] += s[:len(audio) - st]
        except Exception:
            pass

    ensure_display()
    circ_atlas = p.image.load(str(PORTRAITS_DIR / 'kanto_circular.png')).convert_alpha()
    sq_atlas = p.image.load(str(PORTRAITS_DIR / 'kanto_square.png')).convert_alpha()
    circ_fit = p.transform.smoothscale(circ_atlas, (960, 600))
    sq_fit = p.transform.smoothscale(sq_atlas, (960, 600))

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

        # Scene 1: Both atlases
        for i in range(s_atlas):
            frame.fill(C('0e1b2f'))
            is_sq = i >= s_atlas // 2
            atlas_im = sq_fit if is_sq else circ_fit
            title = (
                'Kanto 151 Portraits   •   Quadrado HUD (PC e Pokédex)'
                if is_sq
                else 'Kanto 151 Portraits   •   Circular Pokebar (Equipe e Batalha)'
            )
            make_label(frame, title, 550, 32, 22, 'ffe680')
            frame.blit(atlas_im, atlas_im.get_rect(center=(550, 386)))
            if i == s_atlas // 2:
                cue('page')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Field Party bar + Battle List with circular portraits
        g = arena(tactical=True)
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        g.progress.add_captured('pikachu', 12)
        g.progress.add_captured('charizard', 36)
        g.progress.add_captured('gengar', 28)
        g.pos = V(650, 440)
        g.pet = V(760, 460)
        g._cam_pos = g._cam_target()
        for i in range(s_field):
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Em Campo   •   Retratos circulares com moldura metálica por tipo', 550, 29, 22)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Pokédex browsing square portraits
        g.keydown(p.K_TAB)
        for i in range(s_dex):
            if i in (28, 56, 84, 112):
                ux.dex_select(g, (g.dex + 4) % len(ux.DEX))
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Pokédex   •   Retratos quadrados HUD nos cartões de Kanto', 550, 29, 22)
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
