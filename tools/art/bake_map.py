"""Gera assets/ui/regiao.png a partir do cenário real do Vale. Rode depois de mudar o mapa."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, p, ensure_display
from vale.gameplay.progress import Growth
from vale.ui import atlas
from vale.world import vale


def main():
    ensure_display()
    g = Game(Growth.begin(None, 'squirtle'), tactical=True)
    vale.start(g)
    g.effects = False
    g.pos = g.pet = vale.point(-2000, 0)
    left, top, cols, rows = atlas.BOUNDS
    out = p.Surface((cols * atlas.CELL, rows * atlas.CELL))
    w, h = 16, 10
    for j in range(0, rows, h):
        for i in range(0, cols, w):
            view = p.Surface((w * 64, h * 64))
            cam = vale.point(left + i, top + j) - V(32, 32)
            view.fill('#1a3a2c')
            vale.world().paint(g, view, cam)
            for image, at, _ in sorted(g.vale_props, key=lambda q: q[2]):
                view.blit(image, at)
            out.blit(p.transform.smoothscale(view, (w * atlas.CELL, h * atlas.CELL)),
                     (i * atlas.CELL, j * atlas.CELL))
    p.image.save(out, str(atlas.IMAGE))
    print(atlas.IMAGE, out.get_size())


if __name__ == '__main__':
    main()
