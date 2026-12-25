"""Grava vídeo demonstrativo da Etapa 6: Anomalias & Formas do Vale (Variantes Elementais Únicas)."""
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
from vale.gameplay import anomalies
from vale.gameplay.progress import Growth
from vale.paths import PREVIEWS_DIR
from vale.ui import summary
from vale.world import vale

OUT_MP4 = PREVIEWS_DIR / 'anomalias-formas-do-vale.mp4'
FPS = 30
W, H = 1100, 660


def draw_caption(surface: pg.Surface, text: str, accent: str = '8ef5ff'):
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

    def push_frame(g: Game, caption: str, accent: str = '8ef5ff'):
        g.draw(show_hud=True)
        frame = g.ui.copy()
        draw_caption(frame, caption, accent)
        proc.stdin.write(pg.image.tobytes(frame, 'RGB'))

    with TemporaryDirectory() as td:
        pr = Growth.begin(Path(td) / 'anomalies.json', 'pikachu')
        pr.gain(32000)
        # Parceiro principal: Pikachu Cristal (Elétrico/Gelo) + Blastoise Abissal na equipe!
        pr.instances[pr.key].variant = 'pikachu_crystal'
        pr.add_captured('blastoise', 38, variant='blastoise_abyssal', location='Fenda Anômala')
        pr.save()

        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.hour = 19.2  # Crepúsculo dramático destacando as auras cristalinas das Anomalias!
        g.step(1 / FPS, V())
        g.keydown(pg.K_BACKSPACE)

        # Cena 1 (0.0s - 2.4s): Fenda Anômala se abre em Pallet revelando Charizard Vulcânico + Gengar Lunar!
        ch_anom = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(165, -8))
        anomalies.spawn_anomaly_rift(g, 'gengar_lunar', offset=V(-145, 22))
        g.stealth.start_tracking(g)
        for _ in range(72):
            g.step(1 / FPS, V(0.2, 0))
            push_frame(g, 'ETAPA 6 • ANOMALIAS DO VALE — Fendas revelam Charizard Vulcânico (Fogo/Rocha) e Gengar Lunar (Fantasma/Gelo)!', 'ff6e3d')

        # Cena 2 (2.4s - 5.4s): Pikachu Cristal (Synchro) enfrenta Charizard Vulcânico usando Raio Glacial!
        g.spawns.focus(g, ch_anom)
        g.target_locked = True
        g.foe = ch_anom.pos.copy()
        g.active = True
        g.synchro.toggle(g)
        for i in range(90):
            g.cursor = g.spot(ch_anom.pos + V(0, -24))
            if i == 18:
                # Dispara o golpe assinatura Raio Glacial (último slot do livro)
                g.cast(len(g.book) - 1)
            if i == 46:
                g.synchro.dash(g, V(-0.3, 0.8))
            if i == 62:
                g.synchro.fire_basic(g)
            g.step(1 / FPS, V(0, -0.35) if i < 36 else V())
            push_frame(g, 'PIKACHU CRISTAL (Elétrico/Gelo) • Aura prismática, Passiva Cristal Condutor e golpe Raio Glacial!', '8ef5ff')

        # Cena 3 (5.4s - 8.4s): Ficha do Pikachu Cristal mostrando tipagem alterada, passiva e Raio Glacial!
        g.synchro.exit(g)
        summary.show(g, pr.key)
        for _ in range(88):
            g.step(1 / FPS, V())
            push_frame(g, 'FICHA ANÔMALA (Y) • Tipagem Elétrico/Gelo, Passiva exclusiva e golpe assinatura Raio Glacial!', '8ef5ff')

    proc.stdin.close()
    proc.wait()
    print(f'Saved Vale Anomalies preview video: {OUT_MP4} ({OUT_MP4.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
