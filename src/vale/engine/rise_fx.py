"""Luz de quem sobe de nível: anel no chão, coluna clara e fagulhas. Tudo sai da idade da comemoração."""
from functools import lru_cache
from math import cos, pi, sin, tau

import pygame as pg

from vale.engine.stage import along, sketch
from vale.gameplay.combat import fade, unit

TIME = 1.9
GOLD, WARM, WHITE = (255, 206, 84), (255, 232, 160), (255, 253, 240)


def sources(g, b):
    """(pé na tela, idade, meia largura, altura) de cada parceiro que acabou de subir de nível."""
    from vale.gameplay import rise
    out = []
    q = rise.cheer(g)
    if q and q.uid == g.progress.key and g.t - q.born < TIME and not (g.swapping or g.field.busy or g.pet_down):
        out.append((b, g.t - q.born, g.companion.rig.shadow[0], g.companion.rig.tag))
    if g.net:
        from vale.net.online import place
        for peer in g.net.peers.values():
            age = g.net.t - peer.rose
            if 0 <= age < TIME and peer.pet and peer.state and peer.state['a'] and peer.room == place(g):
                out.append((peer.pet_pos - g.cam, age, peer.pet.rig.shadow[0], peer.pet.rig.tag))
    return out


@lru_cache(64)
def beam(w, h, level):
    """Coluna que nasce no chão e some no alto e nos lados."""
    def paint(im):
        n = im.get_width()
        for x in range(n):
            side = 1 - abs(2 * (x + .5) / n - 1)
            foot = round(im.get_height() - .34 * n * (1 - (1 - (1 - side) ** 2) ** .5) / 2 * 1.6)      # base redonda, como o anel
            for y in range(foot):
                k = y / foot * min(1, (foot - y) / 5)
                a = 245 * level / 8 * side ** 1.1 * k ** .8
                im.fill((*(WHITE if side > .86 else WARM if side > .4 else GOLD), round(a)), (x, y, 1, 1))
    small = pg.Surface((max(8, w // 3), max(8, h // 3)), pg.SRCALPHA)
    paint(small)
    from vale.engine.stage import give
    return give(pg.transform.smoothscale(small, (w, h)), lambda k: pg.transform.smoothscale(small, (round(w * k), round(h * k))))


@lru_cache(64)
def ring(w, level):
    h = max(6, round(w * .36))

    def paint(im):
        a = round(235 * level / 8)
        pg.draw.ellipse(im, (*GOLD, a // 4), (2, 2, w, h))
        pg.draw.ellipse(im, (*GOLD, a), (2, 2, w, h), 3)
        pg.draw.ellipse(im, (*WHITE, a), (3, 3, w - 2, h - 2), 1)
    return sketch((w + 4, h + 4), paint)


def ground(s, scene, g, b):
    """Por baixo do Pokémon."""
    if not g.effects:
        return
    for at, age, half, tag in sources(g, b):
        scene.add(at - (0, tag * .4), 150, GOLD, .75 * (1 - unit(age / TIME)) * unit(age / .12), casts=False)
        for late in (0, .28):
            k = unit((age - late) / .8)
            if 0 < k < 1:
                im = ring(2 * round(half * (1 + 1.3 * k) + 6), round(8 * (1 - k)))
                s.blit(im, im.get_rect(center=(round(at.x), round(at.y))))


def glow(image, age):
    """O corpo clareia por um instante."""
    n = round(8 * (1 - fade(age, .1, .75)))
    if not 0 <= age < .75 or n <= 0:
        return image

    def change(im, _):
        out = im.copy()
        out.fill((15 * n, 13 * n, 8 * n), special_flags=pg.BLEND_RGB_ADD)
        return out
    return along(change(image, 1), image, change)


def over(s, g, b):
    """Por cima: a coluna e o que sobe com ela."""
    if not g.effects:
        return
    for at, age, half, tag in sources(g, b):
        level = round(8 * unit(age / .12) * (1 - fade(age, .5, 1.45)))
        if level:
            im = beam(2 * round(half * 1.3 + 14), round(tag * 1.7 + 70), level)
            s.blit(im, im.get_rect(midbottom=(round(at.x), round(at.y + half * .3))))
        for i in range(22):
            k = unit((age - .05 * (i % 6)) / 1.35)
            if not 0 < k < 1:
                continue
            turn = i * tau / 22 + age * 2.2
            x, y = at.x + cos(turn) * (half + 9) * (1 - .3 * k), at.y + sin(turn) * half * .32 - (tag + 34) * k ** .8
            r = 1 + 3.2 * sin(pi * k)
            pg.draw.circle(s, GOLD, (x, y), r)
            pg.draw.circle(s, WHITE, (x, y), r * .5)
