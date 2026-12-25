"""Grava vídeo demonstrativo da Etapa 4: Acampamento Portátil, Cozinha de Campanha e Memória de Batalha."""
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
from vale.gameplay import camp as camp_mod, economy
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR
from vale.ui import summary
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'acampamento-cozinha-memoria.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = 'ffb347'):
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

    def push_frame(g: Game, caption: str, accent: str = 'ffb347'):
        g.draw(show_hud=True)
        frame = g.ui.copy()
        draw_caption(frame, caption, accent)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'camp.json', 'pikachu')
        pr.gain(26000)
        for sp, lv in (('charizard', 38), ('blastoise', 38), ('venusaur', 38), ('gengar', 30), ('eevee', 20)):
            pr.add_captured(sp, lv, location='Pallet')
        pr.pack[economy.BERRY_IDX] = 9
        pr.pack[economy.COIN_IDX] = 750
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 18.6  # Fim de tarde aconchegante para a fogueira brilhar!
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)  # Dispensa tutorial

        # Cena 1 (0.0s - 3.2s): Monta Acampamento (;) -> Todos os 6 Pokémon saem ao redor da fogueira!
        g.keydown(pg.K_SEMICOLON)
        for i in range(96):
            if i == 50:
                g.camp.pet_team(g)
            g.step(1 / FPS, V())
            cap = (
                'CARINHO NA EQUIPE (♥) • Aumenta vínculo e desbloqueia traço permanente Vínculo do Vale!'
                if i >= 50
                else 'ETAPA 4 • ACAMPAMENTO PORTÁTIL (;) — Todos os 6 Pokémon da equipe soltos ao redor da fogueira!'
            )
            push_frame(g, cap, 'ff7a90' if i >= 50 else 'ffb347')

        # Cena 2 (3.2s - 5.6s): Abre Cozinha de Campanha e prepara Banquete do Vale!
        g.camp.kitchen_open = True
        for i in range(44):
            g.step(1 / FPS, V())
            push_frame(g, 'COZINHA DE CAMPANHA • 5 receitas com Frutas e moedas que dão buffs reais de combate e XP!', 'ffe066')

        g.keydown(pg.K_5)  # Prepara Banquete do Vale!
        for i in range(56):
            g.step(1 / FPS, V())
            push_frame(g, 'BANQUETE DO VALE PRONTO! • Equipe curada + buff ativo no HUD + Memória de Vínculo!', '6ef5a4')

        # Cena 3 (5.6s - 8.6s): Memória de Batalha desbloqueando traços e exibidos na Ficha do Pokémon (Y)!
        camp_mod.record_memory(g, 'boss_wins', 2)
        camp_mod.record_memory(g, 'reactions', 3)
        camp_mod.record_memory(g, 'perfect_dodges', 2)
        for i in range(36):
            g.step(1 / FPS, V())
            push_frame(g, 'MEMÓRIA DE BATALHA • Cada Pokémon ganha traços permanentes pela história que viveu!', '66f6ff')

        summary.show(g)
        for i in range(58):
            g.step(1 / FPS, V())
            push_frame(g, 'FICHA DO POKÉMON (Y) • Traços desbloqueados aparecem na ficha e dão bônus reais em luta!', 'ffe066')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Camp preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
