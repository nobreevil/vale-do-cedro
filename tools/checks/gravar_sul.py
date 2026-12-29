"""Grava vídeo passeio pelas novas partes do mapa de Kanto (Celadon, Saffron, Lavender,
Rota 12, Zona do Safári, Fuchsia, Ilha Cinnabar, Planalto Índigo + novos Ginásios e Atlas Sul)."""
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
from vale.gameplay import gym
from vale.gameplay.progress import Growth
from vale.ui import atlas, interface as ux
from vale.world import sul, vale

OUT = ROOT / 'previews' / 'expansao-mapa-kanto-sul.mp4'
OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1100, 660, 30


def caption(surf, tag, title):
    bar = pg.Surface((W, 30), pg.SRCALPHA)
    bar.fill((8, 15, 26, 218))
    pg.draw.line(bar, (94, 230, 255, 175), (0, 29), (W, 29), 1)
    ux.label(bar, 16, 15, tag.upper(), 11, ux.CYAN, 'midleft', True)
    ux.label(bar, W // 2, 15, title, 15, ux.PAPER, 'center', True)
    surf.blit(bar, (0, 0))


def main():
    ensure_display()
    cmd = [
        'ffmpeg', '-y', '-f', 'rawvideo', '-vcodec', 'rawvideo',
        '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-crf', '20', '-preset', 'fast', str(OUT),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def emit(g, tag, title):
        g.draw(show_hud=True)
        fr = g.screen.copy()
        caption(fr, tag, title)
        proc.stdin.write(pg.image.tobytes(fr, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.lesson = None
        pr.level = 50
        pr.add_captured('charizard', 52)
        pr.add_captured('blastoise', 50)
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        g.hour = 11.4
        vale.start(g)
        g.step(1 / FPS, V())

        stops = [
            ('Saffron',     (42.0, 158.0), V(0.55, 0.0),  'SAFFRON CITY — Metrópole Psíquica, Silph Co. & Ginásio da Sabrina'),
            ('Celadon',     (4.0, 158.0),  V(-0.45, 0.2), 'CELADON CITY — Cidade Jardim, Lagoa Central & Ginásio da Erika'),
            ('Lavender',    (69.5, 158.5), V(0.25, 0.45), 'LAVENDER TOWN — Atmosfera Outonal, Torre Pokémon & Rota 12'),
            ('Safári',      (42.0, 182.0), V(0.45, 0.25), 'ZONA DO SAFÁRI — Reserva Selvagem (Scyther, Kangaskhan, Dratini)'),
            ('Fuchsia',     (41.0, 200.5), V(-0.45, 0.1), 'FUCHSIA CITY — Cidade Ninja & Ginásio do Koga'),
            ('Cinnabar',    (1.0, 218.5),  V(-0.35, 0.3), 'ILHA CINNABAR — Ponte Marítima, Ilha Vulcânica & Ginásio do Blaine'),
            ('Liga',        (69.0, 224.0), V(0.0, -0.45), 'PLANALTO ÍNDIGO — Caminho da Vitória & Liga Pokémon'),
        ]

        # 1. Abre o Atlas na 3ª aba (Sul) por 2s
        vale.arrive(g, vale.point(42.0, 158.0))
        atlas.show(g)
        for _ in range(55):
            emit(g, 'Atlas (M)', 'NOVA ABA SUL DE KANTO — 6 Cidades, 4 Rotas, Safári e Liga Pokémon')
        atlas.close(g)

        # 2. Tour por todas as novas regiões!
        for tag, xy, mv, title in stops:
            vale.arrive(g, vale.point(*xy))
            g.region_until = g.t + 2.0
            for _ in range(52):
                g.step(1 / FPS, mv)
                emit(g, tag, title)

        # 3. Duelo no Salão da Liga Pokémon contra o Campeão Lance!
        vale.interact(g, 'in_gym')
        g.step(1 / FPS, V())
        gym.start(g, 'indigo')
        for i in range(65):
            if i == 20:
                g.cast(0)
            g.step(1 / FPS, V(0.3, 0.0) if i < 25 else V())
            emit(g, 'Liga Pokémon', 'SALÃO DO PLANALTO ÍNDIGO — Desafio contra o Campeão Lance!')

    proc.stdin.close()
    proc.wait()
    print(f'Saved South Kanto preview video: {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
