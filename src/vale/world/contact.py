"""Contato das peças com o chão e fogo em movimento, para salas e para a rua."""
from functools import lru_cache
from math import pi, sin

import numpy as np
import pygame as pg
from vale.engine.stage import along

LEAN = 0.72          # inclinação máxima de uma base em diagonal


def base(a):
    """Pontos em que a peça toca o chão, medidos na própria silhueta.

    Beirais, tampos e galhos terminam alto demais para a distância até a quina
    mais baixa e ficam de fora.
    """
    solid = pg.surfarray.array_alpha(a) > 190
    cols = np.flatnonzero(solid.any(1))
    if not len(cols):
        return []
    low = a.get_height() - 1 - np.argmax(solid[cols][:, ::-1], axis=1)
    floor = low.max()
    feet = cols[low >= floor - 1]
    gap = np.maximum(0, np.maximum(feet.min() - cols, cols - feet.max()))
    ok = floor - low <= LEAN * gap + 2
    return list(zip(cols[ok].tolist(), low[ok].tolist()))


def hull(points):
    points = sorted(set(points))
    if len(points) < 3:
        return points
    def half(seq):
        out = []
        for q in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) <= (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]):
                out.pop()
            out.append(q)
        return out[:-1]
    return half(points) + half(points[::-1])


PAD = 14


def footing(a, dark=112):
    """Sombra colada à base de `a`. Cole em (x - PAD, y - PAD) da peça, antes dela."""
    w, h = a.get_size()
    out = pg.Surface((w + 2 * PAD, h + 2 * PAD), pg.SRCALPHA)
    pts = hull(base(a))
    if len(pts) < 2:
        return out
    wide = max(x for x, _ in pts) - min(x for x, _ in pts)
    reach = max(2, min(7, round(wide * .05)))
    # Luz vem do alto à esquerda: a sombra sai para baixo e para a direita.
    for grow, push, alpha in ((reach, reach, dark * .55), (1, 1, dark)):
        m = pg.Surface(out.get_size(), pg.SRCALPHA)
        q = [(x + PAD + push, y + PAD + push * .4) for x, y in pts]
        ink = (18, 14, 12, round(alpha))
        if len(q) > 2:
            pg.draw.polygon(m, ink, q)
        pg.draw.lines(m, ink, len(q) > 2, q, 2 * grow + 1)
        m = pg.transform.box_blur(m, max(1, grow // 2 + 1))
        out.blit(m, (0, 0))
    return out


def sway(a, box, t, reach=2.4):
    """Um quadro do fogo pintado dentro de `box`: a ponta balança, a brasa fica."""
    def change(im, k):
        if k == 1:
            return _sway(im, pg.Rect(box), t, reach)
        return _sway(im, pg.Rect([round(v * k) for v in box]), t, reach * k, k)

    return along(change(a, 1), a, change)


def _sway(a, box, t, reach, dots=1):
    out = a.copy()
    for j in range(box.h):
        free = 1 - j / box.h
        k = free * min(1, 5 * j / box.h + .3)
        dx = reach * k * (sin(t * 2 * pi + j / dots * .33) + .5 * sin(t * 4 * pi - j / dots * .61))
        dy = round(reach * .9 * k * sin(t * 4 * pi + j / dots * .2))
        row = a.subsurface((box.x, min(box.bottom - 1, max(box.y, box.y + j + dy)), box.w, 1))
        out.fill((0, 0, 0, 0), (box.x, box.y + j, box.w, 1))
        out.blit(row, (box.x, box.y + j))
        edge = max(3, round(reach * 2))
        out.blit(row.subsurface((edge, 0, box.w - 2 * edge, 1)), (box.x + edge + round(dx), box.y + j))
    return out


FRAMES = 14


def frame(t):
    return int(t * 11) % FRAMES
