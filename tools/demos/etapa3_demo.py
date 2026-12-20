"""Generate Stage 3 showcase video: previews/etapa3-equipe-boxes-spawns.mp4."""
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

from test_clinic import *
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = PREVIEWS_DIR / 'etapa3-equipe-boxes-spawns.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)


def make_label(frame, txt, x, y, sz=23, col='ffffff'):
    im = font(sz).render(txt, True, C(col))
    frame.blit(im, im.get_rect(center=(x, y)))


def build_six_party_progress() -> Growth:
    gr = Growth()
    rng = Random(77)
    gr.add_captured('stantler', 16, rng=rng)
    gr.add_captured('stantler', 18, shiny=True, rng=rng)
    gr.add_captured('squirtle', 8, rng=rng)
    gr.add_captured('wartortle', 19, rng=rng)
    return gr


def main():
    FPS = 30
    frame = p.Surface((1100, 720))

    s_world = 150    # 5.0s: Multi-enemy spawns + minimap + target cycling with 'T'
    s_capture = 275  # 9.2s: Full 6/6 team (F1-F6), complete 3-rock capture -> PC Box 1!
    s_pc = 210       # 7.0s: Centro Pokémon healing 6/6 + PC de Kaio Boxes 1-4 & pagination
    total = s_world + s_capture + s_pc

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

        # Scene 1: Multi-enemy world (Squirtle NW, Wartortle South, Stantler East + Herd) + 'T' target switch
        g = Game()
        g.hour = 13.5
        g.weather = Weather(10)
        g.audio = cue
        g.pos = V(540, 440)
        g.pet = V(620, 450)
        g.wait = 100
        g.herd.depart = 100
        for i in range(s_world):
            if i < 55:
                d = V(-1, -0.35)
                cap = 'Etapa 3   •   Mundo Multi-Inimigos (Squirtle, Wartortle, Stantler + Bando)'
            elif i < 100:
                d = V(0.5, 0.9)
                cap = 'Etapa 3   •   Minimapa mostra todos os selvagens e tecla T troca o alvo'
            else:
                d = V(1, 0.25)
                cap = 'Etapa 3   •   Alvo dinâmico com espécie, nível e barra de vida próprios'
            if i in (58, 102):
                g.keydown(p.K_t)
            g.step(1 / FPS, d)
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 23)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 2: Full 6/6 party (F1-F6 compact HUD + Shiny) + complete capture of 7th Pokémon -> PC Box 1
        g = Game(build_six_party_progress())
        g.hour = 14.0
        g.weather = Weather(10)
        g.audio = cue
        g.wait = 100
        g.herd.depart = 100
        for _ in range(4):
            if g.spawns.selected and g.spawns.selected.id == 'squirtle_nw':
                break
            g.keydown(p.K_t)
        sq = g.spawns.selected
        g.pos = sq.pos + V(-95, 25)
        g.pet = sq.pos + V(-35, 38)
        g.hp = max(1, int(sq.max_hp * 0.22))
        g.roll.seed(1)
        for i in range(s_capture):
            if i == 20:
                g.cursor = V(120, 150)  # Show hover Nature / IV / Shiny tooltip!
            elif i == 65:
                g.cursor = V(0, 0)
                g.action(p.K_e)  # Throw Pokéball -> completes ~i=220 -> Box 1 (1)!
            if i < 65:
                cap = 'Etapa 3   •   Equipe 6/6 (F1-F6) com Natureza, IVs e Shiny'
            elif i < 230:
                cap = 'Etapa 3   •   Capturando 7º Pokémon (com equipe cheia vai para Box 1)'
            else:
                cap = 'Etapa 3   •   Capturado! Enviado para Box 1 e mundo aberto segue ativo'
            g.step(1 / FPS, V())
            g.draw()
            frame.fill(C('11213c'))
            frame.blit(g.ui, (0, 60))
            make_label(frame, cap, 550, 29, 23)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))
            cur += 1

        # Scene 3: Centro Pokémon — healing 6/6 + PC de Kaio with Boxes 1-4 & pagination
        gr_pc = g.progress
        g2 = Game(gr_pc)
        g2.hour = 14.0
        g2.weather = Weather(10)
        g2.audio = lambda _: None
        g2.life = 28
        for idx, k in enumerate(party.roster(g2)):
            if k != g2.progress.key:
                g2.reserve[k] = (20 + idx * 8, 0)
        village.change(g2, 'hall', 548, 390, 6)
        g2.audio = cue
        for i in range(s_pc):
            if i == 10:
                g2.keydown(p.K_RETURN)
            elif i == 28:
                g2.keydown(p.K_RETURN)
            elif i == 90:
                g2.care = None
                g2.menu = 'depot'
                g2.tab = 0
                g2.page = 0
                g2.row = 0
                g2.box_index = 0
            elif i == 140:
                g2.keydown(p.K_e)
            elif i == 165:
                g2.page = 1
                g2.row = 5
            if i < 90:
                cap = 'Centro Pokémon   •   Lia cura os 6 Pokémon da equipe simultaneamente'
            elif i < 140:
                cap = 'PC de Kaio   •   Boxes 1-4, Natureza, IVs, Shiny e Equipe (6/6)'
            elif i < 165:
                cap = 'PC de Kaio   •   Troca de Box com Q / E ou clique nas abas'
            else:
                cap = 'PC de Kaio   •   Paginação (< 2/2 >) mostra Squirtle guardado na Box 1'
            g2.step(1 / FPS, V())
            g2.draw()
            frame.fill(C('11213c'))
            frame.blit(g2.ui, (0, 60))
            make_label(frame, cap, 550, 29, 23)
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
    print(f'Saved Etapa 3 showcase: {OUT_MP4} ({total} frames, {total/FPS:.1f}s)')


if __name__ == '__main__':
    main()
