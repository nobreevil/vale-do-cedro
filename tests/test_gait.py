"""Kaio anda com duas pernas: cada membro da passada tem um tênis só."""
import _bootstrap
from math import tau
import pygame as pg
from vale.engine.gait import VIEWS, pieces, walk
from vale.engine.spritesheet import load_spritesheet
from vale.engine.stage import Canvas, at

_, frames = load_spritesheet('trainer')


def runs(im, y):
    """Trechos opacos de uma linha."""
    row = [im.get_at((x, y)).a > 120 for x in range(im.get_width())]
    return sum(a and not b for a, b in zip(row, [False] + row))


side = frames['side']['idle']
for k in (1, 2):
    base = side if k == 1 else Canvas(at(side, k), k, side.get_size())
    legs, _, arm = pieces(base, 'side')
    foot = getattr(legs, 'real', legs).subsurface((0, 66 * k, 80 * k, 22 * k))
    assert foot.get_bounding_rect().w <= 16 * k, 'a perna do perfil leva dois tênis'
    assert len(pg.mask.from_surface(foot).connected_components(6)) == 1
    assert arm is not None

for view in VIEWS:
    base = frames[view]['idle']
    sole = base.get_bounding_rect().bottom
    for n in range(16):
        im = walk(base, view, n * tau / 16 + .01)
        assert im.get_size() == base.get_size()
        assert im.get_bounding_rect().bottom == sole, (view, n)          # um pé sempre no chão
        if view == 'side':
            assert max(runs(im, y) for y in range(63, sole)) <= 2, n     # nunca mais de duas pernas
        assert len([c for c in pg.mask.from_surface(im).connected_components(12)]) == 1, (view, n)
print('Passada do Kaio OK: duas pernas nas cinco vistas')
