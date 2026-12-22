"""Generate Stage 2c showcase video: previews/etapa2c-pxg-hd.mp4."""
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
from vale.engine.render import ground
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa2c-pxg-hd.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=24, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def main():
    FPS = 30
    frame = p.Surface((1100, 720))
    terrain = get_terrain()
    grass_strip = terrain.subsurface(p.Rect(200, 300, 1100, 660)).copy()

    s_closeup = 270   # 9.0s: All 6 characters 1.6x close-up on grass (L, SE, NE/N, ATK)
    s_world = 150     # 5.0s: Trilha do Cedro real-scale walk & 2.5D props
    s_combat = 180    # 6.0s: Hydro Pump, Stantler charge & Pokéball throw
    s_plaza = 90      # 3.0s: Praça do Cedro walking around 2.5D fountain
    s_clinic = 120    # 4.0s: Centro Pokémon — Lia waving behind counter
    total = s_closeup + s_world + s_combat + s_plaza + s_clinic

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

        # Scene 1: All 6 hand-painted 1x sel-out PXG sprites on scrolling grass (1.6x zoom)
        cast_order = [
            ('stantler', 'Stantler'),
            ('blastoise', 'Blastoise'),
            ('wartortle', 'Wartortle'),
            ('squirtle', 'Squirtle'),
            ('trainer', 'Kaio'),
            ('attendant', 'Lia'),
        ]
        xs = [115, 315, 515, 690, 845, 985]
        actors = [(aid, name, Motion(RIGS[aid], 0, seed=11 + i)) for i, (aid, name) in enumerate(cast_order)]

        for i in range(s_closeup):
            t = i / FPS
            ui = get_ui()
            if i < 75:
                facing, attacking, scroll_speed = 0, False, 120
                cap = 'Etapa 2c   •   Integração ao Mundo (1× Sel-Out)   •   Perfil (L)'
                sub = 'Cor, contraste, nitidez e luz quente calibrados no mesmo tom do mapa cedro.png'
            elif i < 150:
                facing, attacking, scroll_speed = 1, False, 120
                cap = 'Etapa 2c   •   Integração ao Mundo (1× Sel-Out)   •   Diagonal (SE)'
                sub = 'Escala proporcional aos marcos do cenário + AO nos pés + sombras suaves'
            elif i < 205:
                facing, attacking, scroll_speed = 7, False, 80
                cap = 'Etapa 2c   •   Integração ao Mundo (1× Sel-Out)   •   Costas (NE)'
                sub = 'Contorno colorido de 1px fundido à cena — sem borda preta nem efeito adesivo'
            else:
                facing, attacking, scroll_speed = 1, True, 0
                cap = 'Etapa 2c   •   Poses de Ataque, Comando e Aceno (Zoom 1,6×)'
                sub = 'Investida, rugido, arremesso de Pokébola e saudação da Enfermeira Lia'

            scroll_x = int((i * scroll_speed / FPS) % 1100)
            ui.blit(grass_strip, (-scroll_x, 0))
            ui.blit(grass_strip, (1100 - scroll_x, 0))

            # Subtle dark pill behind title/subtitle only — sprites stay directly on grass!
            bar = p.Surface((1040, 62), p.SRCALPHA)
            bar.fill((12, 22, 18, 175))
            p.draw.rect(bar, (124, 228, 192, 180), bar.get_rect(), 1, border_radius=12)
            ui.blit(bar, (30, 560))

            scale = 1.6
            ground_y = 435
            for (aid, name, actor), cx in zip(actors, xs):
                actor.facing = facing
                actor.walking = (not attacking) and (aid != 'attendant' or i < 150)
                actor.phase = (t * tau * (1.8 if aid != 'stantler' else 1.5)) % tau
                actor.react(1 / FPS, combat=attacking)
                img, _ = actor.pose(
                    t,
                    brace=1.0 if attacking else 0.0,
                    ram=1.0 if attacking else 0.0,
                    order=1.0 if attacking else 0.0,
                )
                big = p.transform.scale_by(img, scale)
                sw, sh = round(RIGS[aid].shadow[0] * scale), round(RIGS[aid].shadow[1] * scale)
                ground(ui, V(cx, ground_y), sw, sh)
                ui.blit(big, (round(cx - big.get_width() / 2), round(ground_y - RIGS[aid].anchor * scale)))
                lbl_bg = p.Surface((96, 26), p.SRCALPHA)
                lbl_bg.fill((12, 20, 16, 155))
                ui.blit(lbl_bg, lbl_bg.get_rect(center=(cx, 480)))
                lbl = font(18).render(name, True, C('ffffff'))
                ui.blit(lbl, lbl.get_rect(center=(cx, 480)))

            s_im = font(18).render(sub, True, C('d8fff0'))
            ui.blit(s_im, s_im.get_rect(center=(550, 591)))
            frame.fill(C('11213c'))
            frame.blit(get_stage().still(), (0, 60))
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Real-scale live world walking in Trilha do Cedro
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
            make_label(frame, 'Trilha do Cedro   •   Sombras suaves oliva-âmbar e escala real dos marcos', 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Combat & Capture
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
                g.click(V(607, 610), 1)
            if i == 105:
                g.hp = 20
                g.roll.seed(1)
                g.action(p.K_e)
            g.step(1 / FPS, V())
            g.draw()
            cap = 'Combate   •   Blastoise rugindo Hydro Pump e Stantler investindo'
            if i >= 105:
                cap = 'Captura   •   Kaio em pose de comando e arremesso'
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 4: Praça do Cedro walking around 2.5D fountain
        g = setup()
        g.hour = 15.0
        g.weather = Weather(10)
        g.reserve = {}
        g.life = 120
        g.pos = V(690, -250)
        g.pet = V(760, -240)
        g.audio = cue
        for i in range(s_plaza):
            d = V(-1, 0.25) if i < 45 else V(0, -1)
            g.step(1 / FPS, d)
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Praça do Cedro   •   Cor, pedra e fonte integradas na mesma luz', 550, 29, 24)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 5: Centro Pokémon — Nurse Lia behind counter
        g = setup()
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = lambda _: None
        enter(g)
        g.audio = cue
        for i in range(s_clinic):
            if i == 25:
                g.keydown(p.K_RETURN)
            if i == 75:
                g.keydown(p.K_RETURN)
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, 'Centro Pokémon   •   Luz quente das lanternas em Lia e Kaio', 550, 29, 24)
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
    print(f'Saved Stage 2c showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
