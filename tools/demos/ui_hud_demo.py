"""Showcase video for the PokeXGames gunmetal/gold/cyan UI HUD pack: previews/ui-hud-pxg.mp4."""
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
from vale.ui import pxg_hud
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'ui-hud-pxg.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=22, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def setup(sid, lv=30):
    pr = Growth()
    pr.key, _ = pr.add_captured(sid, lv)
    pr.refresh()
    pr.delivered = True
    g = arena(pr, tactical=True)
    g.hour = 14.0
    g.weather = Weather(10)
    g.wait = 100
    g.auto_attack = False
    g.herd.depart = 100
    return g


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_kit = 90      # 3.0s: Showcase metallic icons, 3-slice riveted bars & frames
    s_combat = 105  # 3.5s: In-game riveted HP, XP & target danger bars
    s_menu = 105    # 3.5s: X Exploration menu with metallic Fly/Ride/Surf/Teleport icons
    s_fly = 90      # 3.0s: Mounted Fly chip with metallic icon & 300 px/s
    total = s_kit + s_combat + s_menu + s_fly

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.28
    cur = 0

    def cue(key):
        try:
            _, s = read(str(AUDIO_DIR / f'{key}.wav'))
            st = cur * 1470
            audio[st:st + len(s)] += s[:len(audio) - st]
        except Exception:
            pass

    ensure_display()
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

        # Scene 1: Kit showcase
        for i in range(s_kit):
            k = 0.2 + 0.8 * (0.5 + 0.5 * np.sin(i * 0.08))
            frame.fill(C('0e1b2f'))
            make_label(frame, 'Novo Kit UI / HUD Gunmetal   •   Barras, Ícones e Molduras', 550, 34, 22, 'ffe680')
            for j, name in enumerate(('Fly', 'Ride', 'Surf', 'Teleport')):
                cx = 160 + j * 115
                ic = pxg_hud.action_icon(name, 88)
                frame.blit(ic, ic.get_rect(center=(cx, 200)))
                make_label(frame, name, cx, 266, 17, 'd6e8ff')
            for j, (kind, lbl, col) in enumerate([
                ('hp', 'HP', '76f59e'),
                ('danger', 'Alvo', 'ff7a84'),
                ('mana', 'Energia', '68cbff'),
                ('xp', 'XP', 'ffd95e'),
            ]):
                by = 128 + j * 42
                make_label(frame, lbl, 640, by + 11, 15, col)
                pxg_hud.bar(frame, 690, by, 340, 22, k if j != 1 else 1.0 - k * 0.55, kind)
            pb = pxg_hud.frame('pokebar_frame', (480, 104))
            hk = pxg_hud.frame('hotkeybar_frame', (480, 78))
            pd = pxg_hud.frame('pokedex_frame', (420, 287))
            frame.blit(pb, pb.get_rect(center=(310, 445)))
            frame.blit(hk, hk.get_rect(center=(310, 565)))
            frame.blit(pd, pd.get_rect(center=(815, 495)))
            make_label(frame, 'Molduras extras em assets/ui/pxg/', 550, 676, 15, '8da6c2')
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Live combat bars
        g = setup('blastoise', 36)
        g.audio = cue
        g.progress.add_captured('pikachu', 12)
        g.progress.add_captured('charizard', 36)
        g.pos = V(650, 440)
        g.pet = V(760, 460)
        g.foe = V(930, 460)
        g._cam_pos = g._cam_target()
        g.bar_time = 9.0
        g.active = True
        g.next = 999.0
        g.target_locked = True
        for i in range(s_combat):
            if i == 35:
                g.hp = 68
                cue('tick')
            elif i == 68:
                g.hp = 34
                g.life = round(g.progress.max_hp * 0.28)
                cue('tick')
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Barras Gunmetal 3-Slice   •   HP (verde/vermelho), XP dourado e Alvo', 550, 29, 21)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: X Exploration Menu with Dragonite
        g2 = setup('dragonite', 36)
        g2.audio = cue
        g2.pos = V(650, 473)
        g2.pet = V(740, 480)
        g2._cam_pos = g2._cam_target()
        g2.keydown(p.K_x)
        for i in range(s_menu):
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, 'Menu Exploração (X)   •   Ícones metálicos Fly, Ride, Surf e Teleport', 550, 29, 21)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 4: Mounted Fly with metallic icon + 300 px/s pill
        g2.keydown(p.K_x)
        g2.field.begin('Fly')
        for i in range(s_fly):
            d = V(1, 0) if i > 35 else V()
            g2.step(1 / FPS, d)
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, 'Em Voo   •   Chip metálico com ícone e velocidade individual (300 px/s)', 550, 29, 21, '8cecff')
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
