"""Luz da Mega Evolução: o clarão ao transformar e a energia que sobe do chão enquanto dura."""
from math import cos, sin, tau

import pygame as pg

from vale.catalog import get_catalog
from vale.engine.stage import along
from vale.gameplay.combat import fade, unit

RISE = .7


def tones(form):
    return [pg.Color('#' + c) for c in get_catalog().megas[form]['colors']]


def glow(image, form, age):
    """O corpo nasce branco e ganha as cores próprias."""
    k = 1 - fade(age, .12, RISE)
    if not 0 <= age < RISE or k <= .02:
        return image

    def change(im, _):
        out = im.copy()
        out.fill((round(230 * k), round(225 * k), round(240 * k)), special_flags=pg.BLEND_RGB_ADD)
        return out
    return along(change(image, 1), image, change)


def ground(s, at, form, age, width, left=99.):
    """Anel no chão, por baixo do Pokémon. Pisca nos três segundos finais."""
    a, b = tones(form)
    if left < 3 and int(left * 5) % 2:
        return
    w = round(width * 2 + 26)
    ring = pg.Surface((w + 8, w // 3 + 8), pg.SRCALPHA)
    pg.draw.ellipse(ring, (*a[:3], 60), (4, 4, w, w // 3))
    pg.draw.ellipse(ring, (*b[:3], 150), (4, 4, w, w // 3), 2)
    s.blit(ring, ring.get_rect(center=(round(at.x), round(at.y))))
    if age < RISE:
        k = unit(age / RISE)
        r = pg.Rect(0, 0, round(w * (1 + k)), round(w * (1 + k) / 3))
        r.center = round(at.x), round(at.y)
        pg.draw.ellipse(s, b, r, max(1, round(5 * (1 - k))))


def sparks(s, at, form, t, age, width, tall):
    """Fagulhas que sobem em volta do corpo."""
    pair = tones(form)
    many = 16 if age < RISE else 7
    for i in range(many):
        k = (t * .8 + i * .618) % 1
        turn = i * tau / many + t * 1.3
        x, y = at.x + cos(turn) * (width + 10), at.y + sin(turn) * width * .3 - k * tall * .8
        r = 3.4 * (1 - k)
        if r > .7:
            c = pair[i % 2]
            pg.draw.circle(s, tuple(v // 2 for v in c[:3]), (x, y), r + 1.2)
            pg.draw.circle(s, c, (x, y), r)
