"""Grava vídeo demonstrativo da Etapa 3: Caçada Tática, Furtividade, Iscas, Armadilhas e Rastreamento."""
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
from vale.gameplay.spawns import WildSpawn
from vale.paths import PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'cacada-tatica-furtividade-rastreamento.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = '6ef5a4'):
    bar = pg.Surface((W, 34), pg.SRCALPHA)
    bar.fill((10, 16, 26, 208))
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
        pr = Growth.begin(Path(td) / 'stealth.json', 'pikachu')
        pr.pack[economy.BERRY_IDX] = 6
        pr.pack[economy.POKEBALL_IDX] = 12
        pr.pack[economy.ULTRABALL_IDX] = 6
        pr.select_ball('ultraball')
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 14.2
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)  # Dispensa tutorial

        # Coloca um Eevee Shiny arisco na praça para a caçada tática!
        eevee_pos = g.pos + V(190, 8)
        eevee = WildSpawn(
            {'id': 'demo_eevee', 'species': 'eevee', 'level_range': [20, 20], 'aggro': False, 'route': [[eevee_pos.x, eevee_pos.y]]},
            73, g.roll,
        )
        eevee.pos = eevee_pos.copy()
        eevee.shiny = True
        eevee.actor.facing = 1  # Olhando para leste
        g.spawns.spawns.append(eevee)

        # Cena 1 (0.0s - 1.8s): Ativa Rastreamento de Pegadas -> trilha luminosa aponta até o Eevee Shiny!
        g.keydown(pg.K_SLASH)
        for _ in range(52):
            g.step(1 / FPS, V(0.25, 0))
            push_frame(g, 'ETAPA 3 • RASTREAMENTO (/) — Pegadas elementais revelam um Eevee Shiny escondido!', '7ef3ff')

        # Cena 2 (1.8s - 4.0s): Kaio agacha (Modo Furtivo) + anel de ruído verde + aproxima sem assustar
        g.keydown(pg.K_RCTRL)
        for _ in range(62):
            g.step(1 / FPS, V(0.75, 0.05))
            push_frame(g, 'MODO FURTIVO (Ctrl dir.) • Anel de ruído reduzido — aproxime-se de Pokémon ariscos sem assustar!', '6ef5a4')

        # Cena 3 (4.0s - 6.3s): Arremessa Isca de Fruta -> Eevee caminha até a fruta e fica distraído (♥ ISCA)
        lure_pt = g.pos + V(62, 16)
        g.stealth.use_tool(g, 'berry', lure_pt)
        for _ in range(68):
            g.step(1 / FPS, V())
            push_frame(g, 'ISCA DE FRUTA (Shift dir.) • Atrai e distrai o alvo (♥ ISCA) abrindo espaço para emboscada!', 'ff7a90')

        # Cena 4 (6.3s - 8.4s): Arma Rede Elétrica + Bomba Sonífera em outro selvagem próximo!
        vulpix_pos = g.pos + V(125, -42)
        vulpix = WildSpawn(
            {'id': 'demo_vulpix', 'species': 'vulpix', 'level_range': [18, 18], 'aggro': False, 'route': [[vulpix_pos.x, vulpix_pos.y]]},
            79, g.roll,
        )
        vulpix.pos = vulpix_pos.copy()
        g.spawns.spawns.append(vulpix)
        g.stealth.use_tool(g, 'net', eevee.pos.copy())
        for i in range(62):
            if i == 24:
                g.stealth.use_tool(g, 'smoke', vulpix.pos.copy())
            g.step(1 / FPS, V())
            push_frame(g, 'ARMADILHAS DE CAMPO • Rede Elétrica prende (5s) e Bomba Sonífera adormece em área (6s)!', 'ffe45c')

        # Cena 5 (8.4s - 11.4s): Captura Furtiva (E) direto no Eevee Shiny vivo -> BACK-STRIKE / REDE!
        g.keydown(pg.K_e)
        for _ in range(90):
            g.step(1 / FPS, V())
            push_frame(g, 'CAPTURA FURTIVA (E) • Pokébola direto em alvo vivo com bônus tático (+32% a +35%)!', '6ef5a4')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Stealth preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
