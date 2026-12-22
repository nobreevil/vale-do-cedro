"""Roupas dos jogadores. A anatomia e o desenho de Kaio não mudam, só o tecido."""
from dataclasses import replace
from functools import lru_cache, partial

import numpy as np
import pygame as pg

# nome, tecido azul do original, cachecol vermelho do original
LOOKS = (
    ('Original', None, None),
    ('Mata', (.45, .86, .5), (1, .8, .24)),
    ('Vinho', (.94, .36, .44), (.98, .94, .84)),
    ('Ametista', (.7, .46, 1), (.34, .92, .92)),
    ('Grafite', (.68, .7, .76), (1, .56, .16)),
    ('Areia', (.96, .78, .5), (.34, .6, 1)),
)
_DONE = {}


def dress(im, look):
    """Cópia da figura com a roupa trocada."""
    if not look:
        return im
    key = id(im), look
    if key in _DONE:
        return _DONE[key][1]
    out = im.copy()
    rgb = pg.surfarray.pixels3d(out)
    r, g, b = (rgb[..., i].astype(np.float32) for i in range(3))
    _, cloth, scarf = LOOKS[look]
    blue = (b > r * 1.18) & (b > g * 1.04) & (b > 34)
    red = (r > g * 2.35) & (r > 84) & (b < r * .62)
    for part, ink, light in ((blue, cloth, b), (red, scarf, r)):
        for i in range(3):
            rgb[..., i][part] = np.clip(light[part] * ink[i] * 1.04, 0, 255).astype(np.uint8)
    del rgb
    if len(_DONE) > 600:
        _DONE.clear()
    _DONE[key] = im, out        # guarda o original para o id continuar valendo
    return out


def _draw(base, look, *args, **kw):
    im, ports = base(*args, **kw)
    return dress(im, look), ports


@lru_cache(None)
def rig(look):
    from vale.actors.actors import RIGS
    base = RIGS['trainer']
    return replace(base, draw=partial(_draw, base.draw, look)) if look else base
