"""Grava vídeo demonstrativo da Etapa 1: Modo Synchro (Controle Direto do Pokémon)."""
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
from vale.gameplay.dungeon import DimensionalRun, ZONES
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'modo-synchro-controle-direto.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = '66f6ff'):
    bar = pg.Surface((W, 34), pg.SRCALPHA)
    bar.fill((10, 16, 26, 205))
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

    def push_frame(g: Game, caption: str, accent: str = '66f6ff'):
        g.draw(show_hud=True)
        frame = g.ui.copy()
        draw_caption(frame, caption, accent)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'synchro.json', 'pikachu')
        pr.gain(32000)
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 13.8
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)  # Dispensa o cartão do tutorial para visão limpa

        # Cena 1 (0.0s - 1.3s): Modo Treinador antes de ativar Synchro
        for i in range(40):
            g.step(1 / FPS, V(0.5, 0) if i < 20 else V())
            push_frame(g, 'ETAPA 1 • MODO SYNCHRO — Pressione ALT ou clique no botão Synchro para assumir o Pokémon', 'ffe066')

        # Cena 2 (1.3s - 4.3s): Ativa Link Synchro + Movimento direto WASD + Kaio em Guarda de Link
        g.keydown(pg.K_LALT)
        g.sprint = False
        dirs = [
            (25, V(1, 0.1)),
            (22, V(0.2, 0.8)),
            (22, V(-1, 0.0)),
            (21, V(-0.1, -0.7)),
        ]
        for frames, vec in dirs:
            for _ in range(frames):
                g.step(1 / FPS, vec)
                push_frame(g, 'LINK SYNCHRO ATIVO • WASD move o Pikachu (escala com Speed) enquanto Kaio mantém Guarda de Link', 'ffe45c')

        # Cena 3 (4.3s - 6.6s): Dashes direcionais encadeados com rastro elétrico & barra de Stamina (3 cargas)
        g.synchro.stamina = 100.0
        for dvec in (V(1, 0.0), V(0.3, 0.8), V(-1, -0.25)):
            g.wish = dvec
            g.dodge()
            for _ in range(23):
                g.step(1 / FPS, V())
                push_frame(g, 'DASH DIRECIONAL (Espaço / Botão Dir.) • i-frames + rastro elemental + 3 cargas de Stamina', '66f6ff')

        # Cena 4 (6.6s - 12.2s): Combate Action RPG contra Chefe Dimensional + Mira Direcional + ESQUIVA PERFEITA!
        run = DimensionalRun(g, ZONES[0])
        g.dz = run
        run._spawn_room(g, 3)
        g.synchro.stamina = 100.0
        boss = run.boss_spawn
        boss.max_hp = boss.hp = 650
        boss.pos = g.pet + V(150, -10)
        g.spawns.focus(g, boss)
        g.hp = 650
        g.target_locked = True
        g.foe = boss.pos.copy()
        g.active = True

        # Mira no chefe e dispara tiros básicos + golpe ativo
        for i in range(42):
            g.cursor = g.spot(boss.pos + V(0, -24))
            if i in (6, 22):
                g.synchro.fire_basic(g)
            if i == 15:
                g.cast(0)
            g.step(1 / FPS, V(0, -0.35) if i < 24 else V(0.25, 0.35))
            push_frame(g, 'MIRA DIRECIONAL (Mouse / Clique Esq.) • Trava automática no cone + golpes livres em movimento!', 'ffe45c')

        # Chefe prepara ataque telegrafado no chão -> Pikachu dá Dash no timing exato -> ESQUIVA PERFEITA!
        run.hazards.clear()
        run._launch_phase_hazard(g, g.t)
        hz = run.hazards[0]
        hz.impact = g.t + 0.95
        dashed = False
        for i in range(62):
            g.cursor = g.spot(boss.pos + V(0, -24))
            if not dashed and hz.impact - g.t <= 0.16:
                g.synchro.dash(g, V(-0.9, -0.35))
                dashed = True
            if i == 42:
                g.cast(1 if len(g.book) > 1 else 0)
            if i == 50:
                g.synchro.fire_basic(g)
            g.step(1 / FPS, V())
            cap = (
                'ESQUIVA PERFEITA! • +25 Stamina, -1,2s de recarga e contra-ataque imediato!'
                if g.synchro.perfect_count > 0
                else 'CHEFE DIMENSIONAL • Telegráfico no chão — prepare o Dash no timing exato!'
            )
            push_frame(g, cap, '66f6ff' if g.synchro.perfect_count > 0 else 'ff7a59')

        # Encerramento: sai do Synchro voltando suavemente ao Kaio
        g.keydown(pg.K_LALT)
        for _ in range(30):
            g.step(1 / FPS, V())
            push_frame(g, 'ALT novamente retorna suavemente ao Modo Treinador — alterne quando quiser!', '7aff92')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Synchro preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
