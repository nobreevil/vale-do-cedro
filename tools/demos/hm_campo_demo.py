"""Showcase video for the 5 PokeXGames HM / field animations: previews/hm-campo-pxg.mp4."""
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
from vale.engine import hm_fx
from vale.gameplay.field import NODES
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'hm-campo-pxg.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

CARDS = [
    ('cut', 'Cut', '7fe878'),
    ('rock_smash', 'Rock Smash', 'e6b888'),
    ('dig', 'Dig', 'd99f6c'),
    ('flash_light', 'Flash', 'ffe67a'),
    ('headbutt', 'Headbutt', '98db72'),
]


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def setup_partner(sid, lv=25):
    pr = Growth()
    pr.key, _ = pr.add_captured(sid, lv)
    pr.refresh()
    g = arena(pr, tactical=True)
    g.wait = 100
    g.auto_attack = False
    g.herd.depart = 100
    return g


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_pack = 120   # 4.0s: All 5 HM animations looping cleanly
    s_cut = 100    # 3.3s: Cut on the trail bush -> persistent stump
    s_break = 100  # 3.3s: Rock Smash on the trail boulder -> persistent gravel
    s_flash = 100  # 3.3s: Flash starburst on the trail at dusk
    total = s_pack + s_cut + s_break + s_flash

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

        # Scene 1: 5-card gallery
        for i in range(s_pack):
            idx = (i // 15) % 4
            frame.fill(C('0e1b2f'))
            make_label(frame, 'Novas Animações HM / Habilidades de Campo   •   5 ações', 550, 34, 22, 'ffe680')
            make_label(frame, f'Quadro {idx + 1} / 4   •   assets/hm/', 550, 108, 19, '8cecff')
            for j, (key, title, col) in enumerate(CARDS):
                cx = 134 + j * 208
                cy = 355
                p.draw.rect(frame, C('162640'), (cx - 94, cy - 125, 188, 250), border_radius=14)
                p.draw.rect(frame, C(col), (cx - 94, cy - 125, 188, 250), 2, border_radius=14)
                im = hm_fx.scaled_frame(key, idx, 160)
                frame.blit(im, im.get_rect(center=(cx, cy - 12)))
                make_label(frame, title, cx, cy + 92, 19, col)
                sub = 'Em campo' if key in ('cut', 'rock_smash', 'flash_light') else 'Pronto p/ mapa'
                make_label(frame, sub, cx, cy + 114, 12, '9fb4cc')
            for k in range(4):
                bx = 415 + k * 70
                p.draw.rect(frame, C('ffe680' if k == idx else '273a58'), (bx, 585, 52, 10), border_radius=5)
            if i in (0, 30, 60, 90):
                cue('tick')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Live Cut on silva node -> persistent stump
        g = setup_partner('bulbasaur', 15)
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        pt_cut = NODES['silva'][1]
        g.pos = pt_cut + V(78, 10)
        g.pet = pt_cut + V(58, 34)
        g._cam_pos = g._cam_target()
        for i in range(s_cut):
            if i == 18:
                g.field.begin('Cut')
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Cut (Ao Vivo)   •   Arbusto cortado vira toco permanente no chão', 550, 29, 22, '7fe878')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Live Break / Rock Smash on pedra node -> persistent gravel pile
        g2 = setup_partner('blastoise', 36)
        g2.hour = 14.0
        g2.weather = Weather(10)
        g2.audio = cue
        pt_brk = NODES['pedra'][1]
        g2.pos = pt_brk + V(-82, 10)
        g2.pet = pt_brk + V(-58, 34)
        g2._cam_pos = g2._cam_target()
        for i in range(s_break):
            if i == 18:
                g2.field.begin('Break')
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, 'Rock Smash / Break (Ao Vivo)   •   Rocha racha e vira cascalho', 550, 29, 22, 'e6b888')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 4: Live Flash at dusk
        g3 = setup_partner('pikachu', 15)
        g3.hour = 18.8
        g3.weather = Weather(10)
        g3.audio = cue
        g3.pos = V(650, 440)
        g3.pet = V(730, 460)
        g3._cam_pos = g3._cam_target()
        for i in range(s_flash):
            if i == 18:
                g3.field.begin('Flash')
            g3.step(1 / FPS, V())
            g3.draw()
            frame.fill(C('11213c'))
            frame.blit(g3.ui, (0, 60))
            make_label(frame, 'Flash (Ao Vivo)   •   Clarão dourado e halo de luz ao anoitecer', 550, 29, 22, 'ffe67a')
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
