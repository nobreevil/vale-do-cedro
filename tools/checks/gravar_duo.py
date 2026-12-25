"""Grava vídeo demonstrativo da Etapa 2: Modo Dupla + Ultimates Combinados (Duo Sync)."""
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
from vale.gameplay import party
from vale.gameplay.dungeon import DimensionalRun, ZONES
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'modo-dupla-ultimates-combinados.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = 'ffd25a'):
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

    def push_frame(g: Game, caption: str, accent: str = 'ffd25a'):
        g.draw(show_hud=True)
        frame = g.ui.copy()
        draw_caption(frame, caption, accent)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'duo.json', 'charmander')
        pr.gain(48000)  # Charizard
        blastoise_uid, _ = pr.add_captured('blastoise', 38, location='Pallet')
        pikachu_uid, _ = pr.add_captured('pikachu', 32, location='Pallet')

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 13.5
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)  # Fecha tutorial para visão limpa

        # Monta arena com Chefe Dimensional Gyarados + guardiões
        run = DimensionalRun(g, ZONES[0])
        g.dz = run
        run._spawn_room(g, 3)
        boss = run.boss_spawn
        boss.max_hp = boss.hp = 1400
        boss.pos = g.pet + V(165, -8)
        g.spawns.focus(g, boss)
        g.hp = 1400
        g.target_locked = True
        g.foe = boss.pos.copy()
        g.active = True

        # Cena 1 (0.0s - 1.4s): Charizard luta e completa a barra de Sincronia (DUO SYNC)
        g.duo.gauge = 42.0
        for i in range(42):
            if i == 12:
                g.cast(0)
            g.step(1 / FPS, V())
            push_frame(g, 'ETAPA 2 • MODO DUPLA — Golpes, reações e Esquivas Perfeitas carregam a barra DUO SYNC', '5ba8ff')

        # Cena 2 (1.4s - 4.3s): Pressiona CAPS -> Blastoise entra em campo ao lado do Charizard!
        g.duo.gauge = 100.0
        g.keydown(pg.K_CAPSLOCK)
        for i in range(86):
            if i == 44:
                g.cast(1 if len(g.book) > 1 else 0)
            g.step(1 / FPS, V())
            push_frame(g, 'MODO DUPLA ATIVO • Charizard + Blastoise flanqueiam o chefe e preparam reações elementais!', 'ffd25a')

        # Cena 3 (4.3s - 6.8s): Pressiona CAPS de novo -> ULTIMATE COMBINADO: CICLONE DE VAPOR ESCALDANTE!
        g.duo.gauge = 100.0
        g.keydown(pg.K_CAPSLOCK)
        for i in range(74):
            g.step(1 / FPS, V())
            push_frame(g, 'ULTIMATE COMBINADO (Fogo + Água) • CICLONE DE VAPOR ESCALDANTE — Dano em área + cura da dupla!', 'ff7a3d')

        # Cena 4 (6.8s - 11.2s): Troca principal para Pikachu (com Blastoise em campo!) -> TEMPESTADE ABISSAL!
        party.deploy(g, pikachu_uid)
        g.duo.gauge = 100.0
        g.duo.ult_ready_at = 0.0
        # Ativa Synchro junto com Modo Dupla para mostrar as Etapas 1 + 2 trabalhando juntas!
        g.synchro.toggle(g)
        for i in range(38):
            g.cursor = g.spot(boss.pos + V(0, -24))
            g.step(1 / FPS, V(0.1, -0.45) if i < 20 else V())
            push_frame(g, 'ETAPAS 1 + 2 JUNTAS • Pikachu no Modo Synchro + Blastoise no Modo Dupla!', 'ffe45c')

        g.keydown(pg.K_CAPSLOCK)
        for i in range(78):
            g.cursor = g.spot(boss.pos + V(0, -24))
            g.step(1 / FPS, V())
            push_frame(g, 'ULTIMATE COMBINADO (Elétrico + Água) • TEMPESTADE ABISSAL — Raios em cadeia sobre a arena!', '4fd2ff')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Duo Sync preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
