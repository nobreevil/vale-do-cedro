"""Generate Stage 2b close-up animation showcase: previews/etapa2b-animacoes.mp4."""
from math import tau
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

from test_clinic import *
from vale.game import get_stage
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa2b-animacoes.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=24, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))
    terrain = get_terrain()
    grass_strip = terrain.subsurface(p.Rect(200, 300, 1100, 660)).copy()

    # Scene lengths
    s_closeup = 270   # 9.0s: 2x zoom scrolling walk + attack showcase
    s_world = 150     # 5.0s: live world patrol & walk in Trilha do Cedro
    s_combat = 180    # 6.0s: Hydro Pump roaring attack + Stantler antler charge + Pokéball throw
    s_clinic = 120    # 4.0s: Lia breathing and waving behind counter
    total = s_closeup + s_world + s_combat + s_clinic

    audio = np.resize(read(str(AUDIO_DIR / 'morning.wav'))[1], 1470 * total).astype(float) * 0.34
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

        # Scene 1: Close-up 2x Zoom Walk & Attack (scrolling grass so locomotion reads immediately!)
        cast_order = [
            ('stantler', 'Stantler'),
            ('blastoise', 'Blastoise'),
            ('wartortle', 'Wartortle'),
            ('squirtle', 'Squirtle'),
            ('trainer', 'Kaio'),
        ]
        xs = [120, 345, 560, 755, 955]
        actors = [(aid, name, Motion(RIGS[aid], 0, seed=11 + i)) for i, (aid, name) in enumerate(cast_order)]

        for i in range(s_closeup):
            t = i / FPS
            ui = get_ui()
            # Cycle: 0..104 side walk (L), 105..194 diagonal SE walk, 195..269 Attack / Command pose!
            attacking = i >= 195
            facing = 1 if (105 <= i < 195) else 0
            scroll_speed = 0 if attacking else 145
            scroll_x = int((i * scroll_speed / FPS) % 1100)
            ui.blit(grass_strip, (-scroll_x, 0))
            ui.blit(grass_strip, (1100 - scroll_x, 0))

            # Dark translucent showcase card
            box_bg = p.Surface((1060, 420), p.SRCALPHA)
            box_bg.fill((10, 20, 32, 138))
            p.draw.rect(box_bg, (96, 224, 255, 210), box_bg.get_rect(), 2, border_radius=18)
            ui.blit(box_bg, (20, 125))

            if attacking:
                sub = 'Poses reais de ATAQUE / COMANDO (agachamento, boca aberta, chifres, braço estendido)'
                cap = 'Etapa 2b   •   Poses de Ataque e Comando (Zoom 2×)'
            elif facing == 1:
                sub = 'Caminhada diagonal SE   •   Passadas alternadas, pernas erguidas, cauda e cachecol animados'
                cap = 'Etapa 2b   •   Animações Reais em Movimento (Zoom 2×)'
            else:
                sub = 'Caminhada perfil L   •   Sem "PNG ambulante": quadros de passo reais e pés no chão'
                cap = 'Etapa 2b   •   Animações Reais em Movimento (Zoom 2×)'

            for (aid, name, actor), cx in zip(actors, xs):
                actor.facing = facing
                actor.walking = not attacking
                actor.phase = (t * tau * (1.85 if aid != 'stantler' else 1.55)) % tau
                actor.react(1 / FPS, combat=attacking)
                img, _ = actor.pose(t, brace=1.0 if attacking else 0.0, order=1.0 if attacking else 0.0)
                scale = 1.65 if aid in ('stantler', 'blastoise') else 2.0
                big = p.transform.scale_by(img, scale)
                # Shadow on ground
                sh = p.Surface((round(96 * scale * 0.6), round(24 * scale * 0.6)), p.SRCALPHA)
                p.draw.ellipse(sh, (8, 12, 18, 135), sh.get_rect())
                ground_y = 445
                ui.blit(sh, sh.get_rect(center=(cx, ground_y - 6)))
                ui.blit(big, (round(cx - big.get_width() / 2), round(ground_y - RIGS[aid].anchor * scale)))
                lbl = font(18).render(name, True, C('ffffff'))
                ui.blit(lbl, lbl.get_rect(center=(cx, 488)))

            s_im = font(17).render(sub, True, C('9aeaff'))
            ui.blit(s_im, s_im.get_rect(center=(550, 520)))
            frame.fill(C('11213c'))
            frame.blit(get_stage().still(), (0, 60))
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Live World Walking in Trilha do Cedro
        g = setup()
        g.hour = 13.5
        g.weather = Weather(10)
        g.reserve = {}
        g.life = 120
        g.pos = V(640, 440)
        g.pet = V(745, 455)
        g.wait = 0.2
        g.herd.depart = 0.2
        g.audio = cue
        for i in range(s_world):
            if i < 55:
                d = V(1, 0)
            elif i < 95:
                d = V(0, 1)
            else:
                d = V(-1, -0.3)
            g.step(1 / FPS, d)
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Mundo Vivo   •   Kaio, Blastoise e Bando de Stantler caminhando', 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Combat + Roaring Hydro Pump + Antler Charge + Pokéball Throw
        g = setup()
        g.hour = 14.5
        g.weather = Weather(10)
        g.reserve = {}
        g.life = 120
        g.pos = V(635, 433)
        g.pet = V(767, 457)
        g.foe = V(965, 472)
        g.audio = cue
        for i in range(s_combat):
            if i == 15:
                g.click(V(607, 610), 1)  # Hydro Pump!
            if i == 105:
                g.hp = 20
                g.roll.seed(1)
                g.action(p.K_e)  # Pokéball throw!
            g.step(1 / FPS, V())
            g.draw()
            cap = 'Combate   •   Blastoise rugindo Hydro Pump e Stantler investindo'
            if i >= 105:
                cap = 'Captura   •   Kaio em pose de comando / arremesso'
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 4: Centro Pokémon — Nurse Lia breathing and greeting wave!
        g = setup()
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = lambda _: None
        enter(g)
        g.audio = cue
        for i in range(s_clinic):
            if i == 30:
                g.keydown(p.K_RETURN)
            if i == 75:
                g.keydown(p.K_RETURN)
            g.step(1 / FPS, V())
            g.draw()
            cap = 'Centro Pokémon   •   Lia respirando e acenando atrás do balcão'
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 24)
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
    print(f'Saved animation showcase: {OUT_MP4} ({total} frames)')


if __name__ == '__main__':
    main()
