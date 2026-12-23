"""Prévia da caminhada do Kaio: ampliada, em câmera lenta, e depois no mapa nas oito direções.

Uso: passada_demo.py [gait_antigo.py]   com o arquivo antigo, mostra antes e depois lado a lado.
"""
from importlib.util import module_from_spec, spec_from_file_location
from math import tau
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
import pygame as p
from gravador import FPS, Recorder
from treinadores_demo import team
from vale.engine import gait
from vale.engine.spritesheet import load_spritesheet
from vale.engine.stage import at
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.ui import design
from vale.world import vale

VIEWS = (('side', 'De lado'), ('down', 'Diagonal, de frente'), ('up', 'Diagonal, de costas'), ('front', 'De frente'), ('back', 'De costas'))


def close(rec, g, old):
    """O mesmo passo ampliado seis vezes, em meia velocidade."""
    frames = load_spritesheet('trainer')[1]
    sides = ([('Antes', old.walk)] if old else []) + [('Agora', gait.walk)]
    for view, name in VIEWS:
        base = frames[view]['idle']
        for n in range(round(FPS * (5 if view == 'side' else 2.4))):
            rec.frame.fill('#6f9150')
            for i, (label, walk) in enumerate(sides):
                x = 1650 * (2 * i + 1) // (2 * len(sides))
                im = p.transform.scale_by(at(walk(base, view, n / FPS * tau * .75), 2), 5)
                p.draw.ellipse(rec.frame, '#5a7a42', (x - 190, 860, 380, 90))
                rec.frame.blit(im, im.get_rect(midtop=(x, 130)))
                design.label(rec.frame, x, 1010, label, 44, design.PAPER, title=True)
            design.label(rec.frame, 825, 50, name, 40, design.PAPER, title=True)
            rec.push(g)


def clearing(g, x0, x1, y0, y1, r=150):
    """Lugar aberto o bastante para andar em volta."""
    ring = [V(d, 0).rotate(a) for a in range(0, 360, 30) for d in range(30, r + 1, 30)]
    for y in range(y0, y1):
        for x in range(x0, x1):
            q = vale.point(x, y)
            if all(vale.world().free(q + d) for d in ring):
                return q
    raise SystemExit('sem espaço livre')


def main():
    old = None
    if len(sys.argv) > 1:
        spec = spec_from_file_location('gait_antigo', sys.argv[1])
        old = module_from_spec(spec)
        spec.loader.exec_module(old)
    with Recorder(PREVIEWS_DIR / 'caminhada-do-kaio.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        vale.arrive(g, clearing(g, 20, 60, -30, 10))
        g.region_until = g.expire = 0
        close(rec, g, old)
        k = .7071
        for d in ((1, 0), (k, k), (0, 1), (-k, k), (-1, 0), (-k, -k), (0, -1), (k, -k)):
            rec.run(g, 'No jogo, nas oito direções', .95, V(d))
        for d in ((1, 0), (-1, 0)):
            g.sprint = True
            rec.run(g, 'Correndo', 1, V(d))
        g.sprint = False
        rec.run(g, 'Parado', 1)


if __name__ == '__main__':
    main()
