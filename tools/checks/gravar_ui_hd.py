"""Grava preview MP4 da reformulação UI/UX Tactical Glass (PC) + Sprites HD nítidos."""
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
from vale.gameplay import anomalies
from vale.gameplay.progress import Growth
from vale.ui import interface as ux, summary
from vale.world import vale

OUT = ROOT / 'previews' / 'ui-tactical-glass-hd.mp4'
OUT.parent.mkdir(parents=True, exist_ok=True)
FPS = 30
W, H = 1100, 660


def banner_caption(surf, text):
    bar = pg.Surface((W, 28), pg.SRCALPHA)
    bar.fill((8, 14, 24, 210))
    pg.draw.line(bar, (94, 230, 255, 160), (0, 27), (W, 27), 1)
    ux.label(bar, W // 2, 14, text, 14, ux.PAPER, 'center', True)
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

    def push(g, cap):
        g.draw(show_hud=True)
        frame = g.screen.copy()
        banner_caption(frame, cap)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.lesson = None
        pr.instances[pr.key].variant = 'pikachu_crystal'
        pr.add_captured('blastoise', 38)
        pr.add_captured('charizard', 42)
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.step(1 / FPS, V())

        # Spawna Pokémon grandes em HD nítido (Charizard, Blastoise, Gyarados normal, Gengar)
        ws_char = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(145, -12))
        ws_blas = anomalies.spawn_anomaly_rift(g, 'blastoise_abyssal', offset=V(-135, -8))
        ws_gyar = anomalies.spawn_anomaly_rift(g, 'gyarados_spectral', offset=V(-25, 118))
        ws_gyar.variant = None  # Gyarados natural para mostrar o acabamento HD sem tint!
        ws_geng = anomalies.spawn_anomaly_rift(g, 'gengar_lunar', offset=V(155, 108))
        g.spawns.focus(g, ws_char)
        g.target_locked = True
        g.duo.gauge = 78.0
        g.journal.add('Charizard Vulcânico entrou na área!')
        g.journal.add('Pikachu Cristal pronto para combate!')

        # Espera popups iniciais limparem
        for _ in range(45):
            g.step(1 / FPS, V())

        # Cena 1: HUD Tactical Glass PC + Sprites HD + Tooltip de hover no mouse (90 frames = 3s)
        skill1 = V(ux.move_rect(0, ux.places(g)).center)
        for i in range(90):
            g.cursor = skill1 if i >= 30 else V(550, 330)
            g.step(1 / FPS, V(0.35, 0) if i < 20 else V())
            push(g, 'UI/UX TACTICAL GLASS (PC) + SPRITES HD NÍTIDOS (152 Pokémon)')

        # Cena 2: Combate Synchro + golpe assinatura Raio Glacial (75 frames = 2.5s)
        g.cursor = V(550, 330)
        g.synchro.toggle(g)
        for i in range(75):
            if i == 15:
                g.cast(len(g.book) - 1)
            g.step(1 / FPS, V(0.7, -0.15) if i < 25 else V())
            push(g, 'SYNCHRO + ACTION BAR UNIFICADA + RADAR CIRCULAR DE VIDRO')
        g.synchro.toggle(g)

        # Cena 3: Menu de Pausa Tactical Glass (50 frames = 1.6s)
        g.keydown(pg.K_ESCAPE)
        for _ in range(50):
            push(g, 'MENU DE PAUSA — TACTICAL GLASS PC + CARTÃO DO TREINADOR')
        g.keydown(pg.K_ESCAPE)

        # Cena 4: Ficha Y (50 frames = 1.6s)
        summary.show(g)
        for _ in range(50):
            push(g, 'FICHA DO POKÉMON (Y) — VIDRO ESCURO + BADGES ELEMENTAIS')
        g.keydown(pg.K_ESCAPE)

        # Cena 5: Rancho Vivo (50 frames = 1.6s)
        g.ranch.toggle(g)
        for _ in range(50):
            push(g, 'RANCHO VIVO — BASE SECRETA EM TACTICAL GLASS')

    proc.stdin.close()
    proc.wait()
    print(f'Saved UI+HD preview video: {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
