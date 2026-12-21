"""Showcase video for the 8 looping PokeXGames status VFX: previews/status-vfx-pxg.mp4."""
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
from vale.engine import status_vfx
from vale.gameplay.tactics import STATUS_META
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'status-vfx-pxg.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

LABELS = {
    'poison': ('Veneno', 'c86eff'),
    'burn': ('Queimadura', 'ff7e4a'),
    'freeze': ('Congelado', '78ecff'),
    'paralyze': ('Paralisia', 'ffe45c'),
    'sleep': ('Sono', '8ad6ff'),
    'confusion': ('Confusão', 'ffe070'),
    'stun': ('Atordoado', 'ffd95e'),
    'heal_buff': ('Cura / Buff', '6ef5a4'),
}

LIVE_SEQ = [
    ('burn', 'QUEIM. — Anel de chamas em loop'),
    ('freeze', 'CONGEL. — Cristais e névoa de gelo'),
    ('paralysis', 'PARAL. — Arcos elétricos amarelos'),
    ('confusion', 'CONFUSO — Estrelas e pato tonto'),
    ('poison', 'VENENO — Bolhas tóxicas roxas'),
    ('sleep', 'SONO — Letras Zzz subindo'),
    ('stun', 'ATORDO. — Halo dourado girando'),
    ('heal_buff', 'CURA — Aura verde com cruzes +'),
]


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_grid = 120    # 4.0s: 2x4 showcase grid of all 8 looping status VFX
    per_fx = 36     # 1.2s each live in-game
    s_live = per_fx * len(LIVE_SEQ)
    total = s_grid + s_live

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

        # Scene 1: 2x4 grid of all 8 VFX
        for i in range(s_grid):
            t = i / FPS
            frame.fill(C('0e1b2f'))
            make_label(frame, 'Novos Status e Efeitos de Batalha (VFX em Loop)   •   8 efeitos', 550, 34, 22, 'ffe680')
            for idx, kind in enumerate(status_vfx.VFX_IDS):
                col = idx % 4
                row = idx // 4
                cx = 165 + col * 255
                cy = 235 + row * 270
                lbl, hx = LABELS[kind]
                p.draw.rect(frame, C('162640'), (cx - 106, cy - 102, 212, 212), border_radius=14)
                p.draw.rect(frame, C(hx), (cx - 106, cy - 102, 212, 212), 2, border_radius=14)
                im = status_vfx.frames(kind)[int(t * 7.5) % 4]
                big = p.transform.scale(im, (132, 132))
                frame.blit(big, big.get_rect(center=(cx, cy - 12)))
                make_label(frame, lbl, cx, cy + 82, 19, hx)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Live in-game cycling through all 8 VFX on Stantler & Blastoise
        g = arena(tactical=True)
        g.hour = 14.5
        g.weather = Weather(10)
        g.audio = cue
        g.active = True
        g.next = 999.0
        g.auto_attack = False
        g.target_locked = True
        g.pos = V(650, 440)
        g.pet = V(765, 460)
        g.foe = V(930, 460)
        g._cam_pos = g._cam_target()
        prev_idx = -1
        for i in range(s_live):
            idx = i // per_fx
            kind, desc = LIVE_SEQ[idx]
            if idx != prev_idx:
                prev_idx = idx
                g.statuses.clear_all()
                if kind == 'heal_buff':
                    g.statuses.apply('pet', 'heal_buff', g.t, 4.0)
                else:
                    g.statuses.apply('foe', kind, g.t, 4.0)
                cue('tick')
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            _, hx = LABELS[status_vfx.STATUS_TO_VFX[kind]]
            make_label(frame, f'Ao Vivo em Campo   •   {desc}', 550, 29, 22, hx)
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
