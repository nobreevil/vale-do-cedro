"""Gera assets/ui/regiao.png e regiao-leste.png a partir do cenário real do Vale. Rode depois de mudar o mapa."""
from pathlib import Path
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, p, ensure_display
from vale.gameplay.progress import Growth
from vale.ui import atlas
from vale.world import vale

RADAR = 12


def main():
    ensure_display()
    g = Game(Growth.begin(None, 'squirtle'), tactical=True)
    vale.start(g)
    g.effects = False
    g.pos = g.pet = vale.point(-2000, 0)
    for side in [q for q in atlas.SIDES if not sys.argv[1:] or q.name.lower() in sys.argv[1:]]:      # oeste, leste ou as duas
        bake(g, side)


def bake(g, side):
    left, top, cols, rows = side.bounds
    # O atlas usa CELL por casa. O minimapa usa RADAR, a escala de interface.compass.
    outs = [(size, p.Surface((round(cols * size), round(rows * size)))) for size in (side.cell, RADAR)]
    w, h = 16, 10
    for j in range(0, rows, h):
        for i in range(0, cols, w):
            view = p.Surface((w * 64, h * 64))
            cam = vale.point(left + i, top + j) - V(32, 32)
            view.fill('#1a3a2c')
            vale.world().paint(g, view, cam)
            for image, at, _ in sorted(g.vale_props, key=lambda q: q[2]):
                view.blit(image, at)
            for size, out in outs:
                out.blit(p.transform.smoothscale(view, (round(w * size), round(h * size))), (round(i * size), round(j * size)))
    p.image.save(outs[0][1], str(side.image))
    raw = p.image.tobytes(outs[1][1], 'RGB')
    Image.frombytes('RGB', outs[1][1].get_size(), raw).quantize(200).save(side.image.with_name(side.image.name.replace('regiao', 'radar')), optimize=True)
    print(side.image, [o.get_size() for _, o in outs])


if __name__ == '__main__':
    main()
