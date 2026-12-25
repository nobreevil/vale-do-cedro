"""Grava vídeo demonstrativo da Etapa 5: Rancho Vivo / Base Secreta do Vale."""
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

from vale.game import Game, ensure_display, font, C
from vale.gameplay import economy
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'rancho-vivo-base-secreta.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = '6ef5a4'):
    bar = pg.Surface((W, 34), pg.SRCALPHA)
    bar.fill((10, 16, 26, 212))
    pg.draw.line(bar, C(accent), (0, 33), (W, 33), 2)
    lbl = font(17).render(text, True, C('f1f5f9'))
    bar.blit(lbl, lbl.get_rect(center=(W // 2, 16)))
    surface.blit(bar, (0, 0))


def main():
    ensure_display()
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        'ffmpeg', '-y',
        '-f', 'rawvideo', '-vcodec', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-an', '-vcodec', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'fast',
        '-movflags', '+faststart', str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def push_frame(g: Game, caption: str, accent: str = '6ef5a4'):
        g.draw(show_hud=True)
        frame = g.ui.copy()
        draw_caption(frame, caption, accent)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'ranch.json', 'pikachu')
        for sp, lv in (
            ('charizard', 38), ('blastoise', 38), ('venusaur', 38),
            ('gengar', 30), ('snorlax', 30),
            ('bulbasaur', 16), ('onix', 22), ('magnemite', 18), ('lapras', 26),
        ):
            pr.add_captured(sp, lv, location='Pallet')
        pr.pack[economy.COIN_IDX] = 2400
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 13.5
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)

        # Cena 1 (0.0s - 1.2s): Em Pallet, abre o Rancho Vivo pela tecla `'`
        for _ in range(34):
            g.step(1 / FPS, V())
            push_frame(g, "ETAPA 5 • RANCHO VIVO (') — Tira seus Pokémon do PC Box para produzir recursos!", 'ffe066')

        g.keydown(pg.K_QUOTE)

        # Cena 2 (1.2s - 4.0s): Aloca Pokémon do PC Box nas 4 estações produtivas (1–4)
        for idx, k in enumerate((pg.K_1, pg.K_2, pg.K_3, pg.K_4)):
            g.keydown(k)
            for _ in range(21):
                g.step(1 / FPS, V())
                push_frame(g, '4 ESTAÇÕES PRODUTIVAS (1–4) • Horta, Pedreira Elemental, Gerador (-15% Boost) e Lago!', '6ef5a4')

        # Cena 3 (4.0s - 6.6s): Instala decorações do Rancho (Moinho, Estufa, Forja, Fonte) -> acelera produção!
        for k in (pg.K_5, pg.K_6, pg.K_7, pg.K_8):
            g.keydown(k)
            for _ in range(19):
                g.step(1 / FPS, V())
                g.ranch.tick(g, 1.35)
                push_frame(g, 'CUSTOMIZAÇÃO DA BASE (5–8) • Moinho (+25% vel.), Estufa, Forja de Pedras e Fonte da Sorte!', 'ffe066')

        # Cena 4 (6.6s - 9.4s): Coleta toda a produção (Frutas, Pedra Elemental forjada, Iscas e Redes!)
        g.keydown(pg.K_RETURN)
        for _ in range(60):
            g.step(1 / FPS, V())
            push_frame(g, 'COLHEITA DO RANCHO (Enter) • Frutas, Pedras Elementais, Iscas Supremas e Redes Elétricas!', '4fd2ff')

        # Volta ao mundo aberto com o Rancho continuando a produzir em segundo plano
        g.keydown(pg.K_ESCAPE)
        for _ in range(28):
            g.step(1 / FPS, V(0.4, 0))
            push_frame(g, 'Produção contínua em segundo plano enquanto você explora e batalha no Vale!', '6ef5a4')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Living Ranch preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
