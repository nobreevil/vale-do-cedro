"""Grava vídeo showcase e capturas em alta resolução da reformulação temática de
Ilha Cinnabar (Fogo/Vulcânico) e Lavender Town (Fantasmagórico/Espectral)."""
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src')]

import pygame as pg
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay.progress import Growth
from vale.ui import atlas, interface as ux
from vale.world import vale

OUT = ROOT / 'previews' / 'cinnabar-fogo-lavender-fantasma.mp4'
SHOT_DIR = ROOT / 'previews' / 'cinnabar_lavender'
OUT.parent.mkdir(parents=True, exist_ok=True)
SHOT_DIR.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1100, 660, 30


def caption(surf, tag, title, accent=ux.CYAN):
    bar = pg.Surface((W, 30), pg.SRCALPHA)
    bar.fill((8, 12, 22, 222))
    rgb = pg.Color('#' + accent)
    pg.draw.line(bar, (rgb.r, rgb.g, rgb.b, 185), (0, 29), (W, 29), 1)
    ux.label(bar, 16, 15, tag.upper(), 11, accent, 'midleft', True)
    ux.label(bar, W // 2, 15, title, 15, ux.PAPER, 'center', True)
    surf.blit(bar, (0, 0))


def main():
    ensure_display()
    cmd = [
        'ffmpeg', '-y', '-f', 'rawvideo', '-vcodec', 'rawvideo',
        '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-crf', '19', '-preset', 'fast', str(OUT),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    shots = {}

    def emit(g, tag, title, accent=ux.CYAN, snap=None):
        g.draw(show_hud=True)
        fr = g.screen.copy()
        caption(fr, tag, title, accent)
        if snap:
            pg.image.save(fr, str(SHOT_DIR / f'{snap}.png'))
            shots[snap] = fr.copy()
        proc.stdin.write(pg.image.tobytes(fr, 'RGB'))

    FIRE = 'ff9248'
    GHOST = 'c48eff'

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.lesson = None
        pr.level = 50
        pr.add_captured('charizard', 52)
        pr.add_captured('gengar', 48)
        pr.add_captured('ninetales', 46)
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        g.hour = 13.0
        vale.start(g)
        g.step(1 / FPS, V())
        g.note_until = 0
        g.notice = None

        # 1. Cinnabar — Praça Vulcânica (braseiros animados, basalto com fendas de magma e brasas)
        vale.arrive(g, vale.point(-1.0, 218.2))
        g.region_until = g.t + 2.5
        for i in range(62):
            g.step(1 / FPS, V(0.32, 0.08))
            emit(
                g, 'Ilha Cinnabar',
                'ILHA CINNABAR — Basalto Vulcânico, Fendas de Magma, Braseiros & Brasas Vivas',
                FIRE, snap='01_cinnabar_praca' if i == 32 else None,
            )

        # 2. Cinnabar — Crateras de Lava + Magmar & Rapidash selvagens
        vale.arrive(g, vale.point(-5.5, 230.6))
        g.region_until = g.t + 2.0
        for i in range(66):
            mv = V(-0.22, 0.16) if i < 28 else V(0.45, -0.05)
            g.step(1 / FPS, mv)
            emit(
                g, 'Cinnabar — Fogo',
                'CRATERAS DE LAVA — Magmar, Rapidash, Charmeleon & Ninetales na Ilha Vulcânica',
                FIRE, snap='02_cinnabar_lava' if i == 24 else None,
            )

        # 3. Cinnabar — Encosta Norte (Charmeleon & Ninetales)
        vale.arrive(g, vale.point(-6.0, 209.6))
        for i in range(48):
            g.step(1 / FPS, V(0.45, 0.0))
            emit(
                g, 'Cinnabar — Fogo',
                'CALDEIRA DE CINNABAR — Habitats de Fogo (Charmeleon & Ninetales)',
                FIRE,
            )

        # 4. Lavender — Torre Pokémon, arcos de cripta, cristais espectrais, névoa e fogos-fátuos
        vale.arrive(g, vale.point(69.5, 158.2))
        g.region_until = g.t + 2.5
        for i in range(64):
            g.step(1 / FPS, V(0.18, 0.25) if i < 34 else V(-0.22, -0.1))
            emit(
                g, 'Lavender Town',
                'LAVENDER TOWN — Atmosfera Fantasmagórica, Ruínas, Névoa & Fogos-Fátuos',
                GHOST, snap='03_lavender_praca' if i == 30 else None,
            )

        # 5. Lavender — Cripta Norte (Haunter & Gengar)
        vale.arrive(g, vale.point(68.8, 149.8))
        for i in range(62):
            mv = V(0.42, 0.0) if i < 32 else V(-0.45, 0.0)
            g.step(1 / FPS, mv)
            emit(
                g, 'Lavender — Fantasma',
                'CRIPTA DA TORRE — Fantasmas Soltos na Névoa (Haunter, Gengar, Gastly & Marowak)',
                GHOST, snap='04_lavender_fantasmas' if i == 26 else None,
            )

        # 6. Lavender — Cemitério Sul (Gastly & Marowak)
        vale.arrive(g, vale.point(69.5, 168.8))
        for i in range(52):
            mv = V(0.42, 0.0) if i < 26 else V(-0.48, 0.0)
            g.step(1 / FPS, mv)
            emit(
                g, 'Lavender — Fantasma',
                'ECOS DA TORRE — Caçadas Fantasmagóricas ao Sul de Lavender',
                GHOST,
            )

        # 7. Atlas Sul atualizado mostrando Cinnabar vulcânica e Lavender sombria
        vale.arrive(g, vale.point(1.0, 218.5))
        for _ in range(8):
            g.step(1 / FPS, V())
        atlas.show(g)
        for i in range(48):
            g.step(1 / FPS, V())
            emit(
                g, 'Atlas Sul (M)',
                'ATLAS SUL — Ilha Cinnabar Vulcânica (Fogo) & Lavender Fantasmagórica (Fantasma)',
                ux.CYAN, snap='05_atlas_sul' if i == 20 else None,
            )
        atlas.close(g)

    proc.stdin.close()
    proc.wait()

    # Storyboard 2x2 das 4 cenas principais (1100x660 cada -> 1100x660 final)
    keys = ('01_cinnabar_praca', '02_cinnabar_lava', '03_lavender_praca', '04_lavender_fantasmas')
    board = pg.Surface((W, H))
    board.fill((10, 12, 18))
    hw, hh = W // 2, H // 2
    for idx, k in enumerate(keys):
        im = pg.transform.smoothscale(shots[k], (hw - 6, hh - 6))
        col, row = idx % 2, idx // 2
        board.blit(im, (col * hw + 3, row * hh + 3))
    pg.image.save(board, str(SHOT_DIR / 'storyboard.png'))
    print(f'Saved video: {OUT} ({OUT.stat().st_size // 1024} KB) and {len(shots)} HD screenshots')


if __name__ == '__main__':
    main()
