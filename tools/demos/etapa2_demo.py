"""Generate Stage 2 showcase video: previews/etapa2-visual-25d.mp4 (H.264 + AAC, PT-BR)."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import numpy as np
from scipy.io.wavfile import read, write

_ROOT = Path(__file__).resolve().parents[2]
for _rel in ('src', 'tests'):
    _p = str(_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from test_clinic import *
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa2-visual-25d.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=24, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def draw_cast_showcase(frame, ui_surf, t, facing, title, sub):
    terrain = get_terrain()
    ui_surf.blit(terrain, (-190, -240))
    # Soft dark backdrop panel behind showcase row
    shade = p.Surface((1040, 440), p.SRCALPHA)
    shade.fill((12, 22, 34, 155))
    p.draw.rect(shade, (96, 220, 255, 210), shade.get_rect(), 2, border_radius=18)
    ui_surf.blit(shade, (30, 120))

    cast = [
        ('stantler', 'Stantler'),
        ('blastoise', 'Blastoise'),
        ('wartortle', 'Wartortle'),
        ('squirtle', 'Squirtle'),
        ('trainer', 'Kaio'),
        ('attendant', 'Lia'),
    ]
    xs = [125, 310, 485, 645, 800, 955]
    for (aid, name), cx in zip(cast, xs):
        actor = Motion(RIGS[aid], facing, seed=17)
        actor.walking = (int(t * 2) % 2) == 1
        actor.phase = t * 4.5
        img, _ = actor.pose(t)
        # Contact shadow
        sh = p.Surface((90, 26), p.SRCALPHA)
        p.draw.ellipse(sh, (8, 12, 18, 125), sh.get_rect())
        ui_surf.blit(sh, (cx - 45, 430))
        ui_surf.blit(img, (round(cx - img.get_width() / 2), round(446 - RIGS[aid].anchor)))
        # Label pill
        lbl = font(18).render(name, True, C('ffffff'))
        ui_surf.blit(lbl, lbl.get_rect(center=(cx, 492)))

    # 8-dir indicator
    dir_lbl = ['Leste (L)', 'Sudeste (SE)', 'Sul (S)', 'Sudoeste (SO)',
               'Oeste (O)', 'Noroeste (NO)', 'Norte (N)', 'Nordeste (NE)'][facing]
    d_im = font(20).render(f'Direção: {dir_lbl}', True, C('9aeaff'))
    ui_surf.blit(d_im, d_im.get_rect(center=(550, 158)))
    s_im = font(17).render(sub, True, C('d8e8f8'))
    ui_surf.blit(s_im, s_im.get_rect(center=(550, 535)))

    frame.fill(C('11213c'))
    frame.blit(ui_surf, (0, 60))
    make_label(frame, title, 550, 29, 24)


def main():
    FPS = 30
    # Build frame script
    segments = []
    # 1. Cast 8-direction rotation showcase (160 frames ~ 5.3s)
    segments.append(('cast', 160))
    # 2. Trilha do Cedro — 2.5D signpost/stump + combat Hydro Pump (180 frames ~ 6.0s)
    segments.append(('trail', 180))
    # 3. Praça do Cedro — 2.5D fountain walk (110 frames ~ 3.7s)
    segments.append(('plaza', 110))
    # 4. Centro Pokémon — Nurse Lia pixel art behind counter + HD dialog (120 frames ~ 4.0s)
    segments.append(('clinic', 120))
    # 5. Rain + Night performance showcase (110 frames ~ 3.7s)
    segments.append(('rain_night', 110))

    total_frames = sum(n for _, n in segments)
    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total_frames).astype(float) * 0.34
    cur_idx = 0

    def cue(key):
        try:
            _, s = read(str(AUDIO_DIR / f'{key}.wav'))
            start = cur_idx * 1470
            audio[start:start + len(s)] += s[:len(audio) - start]
        except Exception:
            pass

    frame = p.Surface((1100, 720))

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

        # Segment 1: Cast rotation showcase
        for i in range(160):
            g_ui = get_ui()
            t = i / FPS
            facing = (i // 20) % 8
            draw_cast_showcase(
                frame, g_ui, t, facing,
                'Etapa 2   •   Novos Sprites Pixel Art (8 direções)',
                'Stantler, Blastoise, Wartortle, Squirtle, Kaio e Lia unificados no estilo do Vale do Cedro',
            )
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur_idx += 1

        # Segment 2: Trilha do Cedro — 2.5D walk + Hydro Pump
        g = setup()
        g.hour = 13.5
        g.weather = Weather(10)
        g.reserve = {}
        g.life = 120
        g.pos = V(960, 440)
        g.pet = V(870, 460)
        g.audio = cue
        for i in range(180):
            d = V()
            if i < 45:
                d = V(0, -1)  # walk behind signpost area
                cap = 'Profundidade 2.5D   •   Trilha do Cedro (placa e toco)'
            elif i < 85:
                d = V(-0.6, 0.7)
                cap = 'Profundidade 2.5D   •   Kaio e Blastoise em movimento'
            else:
                if i == 90:
                    g.foe = g.pet + V(185, 10)
                    g.click(V(607, 610), 1)
                cap = 'Combate   •   Novos sprites com Hydro Pump e impacto'
            g.step(1 / FPS, d)
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur_idx += 1

        # Segment 3: Praça do Cedro — fountain Y-sorting
        g = setup()
        g.hour = 16.0
        g.weather = Weather(10)
        g.audio = lambda _: None
        g.pos = V(305, -310)
        g.pet = V(385, -305)
        g.audio = cue
        for i in range(110):
            d = V(0, 1) if i >= 35 and i < 80 else V(0.5, 0) if i < 35 else V(0, -0.5)
            g.step(1 / FPS, d)
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Praça do Cedro   •   Fonte com profundidade 2.5D', 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur_idx += 1

        # Segment 4: Centro Pokémon — Lia pixel art behind Y-sorted counter + HD portrait dialog
        g = setup()
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = lambda _: None
        enter(g)
        g.audio = cue
        for i in range(120):
            if i == 42:
                g.keydown(p.K_RETURN)
            if i == 80:
                g.keydown(p.K_RETURN)
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            cap = 'Centro Pokémon   •   Lia em pixel art atrás do balcão 2.5D'
            if i >= 42:
                cap = 'Enfermeira Lia   •   Sprite no mundo + retrato HD no diálogo'
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur_idx += 1

        # Segment 5: Rain + Night FPS showcase
        g = setup()
        g.hour = 21.5
        g.weather.transition('Chuva', 0.2)
        g.audio = lambda _: None
        for _ in range(15):
            g.step(1 / FPS, V())
        g.draw()
        # Measure actual frame render time inside this segment
        t_meas0 = time.perf_counter()
        n_meas = 0
        for i in range(110):
            d = V(0.5 if i < 55 else -0.5, 0)
            g.step(1 / FPS, d)
            g.draw()
            n_meas += 1
            elapsed = max(1e-4, time.perf_counter() - t_meas0)
            fps_now = n_meas / elapsed
            # Draw sleek FPS badge in corner
            badge = p.Surface((330, 52), p.SRCALPHA)
            badge.fill((10, 24, 38, 210))
            p.draw.rect(badge, (105, 245, 190, 230), badge.get_rect(), 2, border_radius=10)
            txt = font(18).render(f'Chuva+Noite: {fps_now:.0f} FPS  (antes: 37 FPS)', True, C('86ffdb'))
            badge.blit(txt, txt.get_rect(center=(165, 26)))
            g.ui.blit(badge, (385, 92))
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Otimização de Performance   •   Chuva + Noite (3× mais rápido)', 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur_idx += 1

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
    print(f'Saved showcase video: {OUT_MP4} ({total_frames} frames, measured {n_meas/(time.perf_counter()-t_meas0):.1f} FPS in Rain+Night)')


if __name__ == '__main__':
    main()
