"""Ícones dos itens que um Pokémon carrega, pintados por código numa grade de 32 × 32."""
from functools import lru_cache
from math import cos, pi, sin

import pygame as pg

from vale.engine.stage import sketch
from vale.gameplay import gear

DARK = '241c26'


class Brush:
    """Traços em unidades de 32 × 32, com contorno escuro comum a todos."""
    def __init__(self, s, n):
        self.s, self.k = s, n / 32

    def at(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def blob(self, c, pts, edge=1.4):
        pts = self.at(pts)
        pg.draw.polygon(self.s, '#' + DARK, pts, max(1, round(2 * edge * self.k)))
        for q in pts:
            pg.draw.circle(self.s, '#' + DARK, q, edge * self.k)
        pg.draw.polygon(self.s, '#' + c, pts)

    def fill(self, c, pts):
        pg.draw.polygon(self.s, '#' + c, self.at(pts))

    def disc(self, c, x, y, r, edge=1.4):
        if edge:
            pg.draw.circle(self.s, '#' + DARK, (x * self.k, y * self.k), (r + edge) * self.k)
        pg.draw.circle(self.s, '#' + c, (x * self.k, y * self.k), r * self.k)

    def ring(self, c, x, y, r, w=2.4):
        for q, a, b in ((DARK, r + 1.2, w + 2.4), (c, r, w)):
            pg.draw.circle(self.s, '#' + q, (x * self.k, y * self.k), a * self.k, max(1, round(b * self.k)))

    def oval(self, c, x, y, w, h, edge=1.4):
        for q, m in ((DARK, edge), (c, 0)) if edge else ((c, 0),):
            pg.draw.ellipse(self.s, '#' + q, tuple(v * self.k for v in (x - m, y - m, w + 2 * m, h + 2 * m)))

    def line(self, c, pts, w=2.4, edge=1.2):
        for q, z in ((DARK, w + 2 * edge), (c, w)) if edge else ((c, w),):
            pg.draw.lines(self.s, '#' + q, False, self.at(pts), max(1, round(z * self.k)))
            for x, y in self.at(pts):
                pg.draw.circle(self.s, '#' + q, (x, y), z * self.k / 2)


def star(x, y, r, n=4, inner=.35):
    return [(x + (r if i % 2 == 0 else r * inner) * sin(pi * i / n), y - (r if i % 2 == 0 else r * inner) * cos(pi * i / n)) for i in range(2 * n)]


def charcoal(b):
    b.blob('3d3840', [(5, 21), (9, 11), (18, 8), (26, 14), (27, 23), (18, 27), (9, 26)])
    b.fill('5a525c', [(9, 12), (18, 9), (21, 14), (13, 17)])
    b.fill('e8622c', [(12, 22), (16, 18), (20, 21), (17, 25)])
    b.fill('ffc45c', [(14, 22), (16, 20), (18, 21.5), (16.5, 23.5)])


def mystic_water(b):
    b.blob('3a94e4', [(16, 4), (22, 13), (25, 19), (23, 25), (16, 28), (9, 25), (7, 19), (10, 13)])
    b.fill('74c4ff', [(16, 7), (19, 13), (16, 20), (10, 20), (12, 13)])
    b.disc('e4f8ff', 12.5, 19, 2, 0)


def miracle_seed(b):
    b.oval('8a5c30', 9, 12, 14, 16)
    b.oval('b98348', 11, 13, 7, 10, 0)
    b.blob('56b84a', [(16, 13), (17, 6), (24, 3), (25, 9), (20, 12)])
    b.line('2c7c36', [(17, 12), (23, 5)], 1, 0)


def magnet(b):
    b.line('d83c40', [(8, 22), (8, 14), (11, 8), (16, 6), (21, 8), (24, 14), (24, 22)], 5.6)
    b.line('dfe6ee', [(8, 22), (8, 24.5)], 5.6, 0)
    b.line('dfe6ee', [(24, 22), (24, 24.5)], 5.6, 0)
    b.line('ff8a80', [(9, 13), (12, 9)], 1.4, 0)


def never_melt_ice(b):
    b.blob('8cd8f4', [(16, 3), (26, 9), (26, 22), (16, 29), (6, 22), (6, 9)])
    b.fill('c8f2ff', [(16, 5), (24, 10), (16, 15), (8, 10)])
    b.fill('66b8e0', [(16, 15), (24, 10), (24, 21), (16, 27)])
    b.fill('ffffff', [(9, 12), (12, 14), (12, 20), (9, 18)])


def poison_barb(b):
    b.blob('9a54c4', [(26, 4), (18, 22), (11, 27), (6, 26), (5, 21), (10, 14)])
    b.fill('c98cea', [(24, 7), (13, 17), (8, 23), (8, 20), (12, 14)])
    b.disc('d8f060', 7, 27, 1.8, .8)


def soft_sand(b):
    b.blob('d8b468', [(4, 26), (9, 17), (16, 10), (23, 17), (28, 26)])
    b.fill('f0d890', [(8, 22), (12, 16), (16, 12), (18, 18), (13, 23)])
    for x, y in ((20, 20), (23, 23), (17, 24), (10, 24)):
        b.disc('a87c38', x, y, .9, 0)


def sharp_beak(b):
    b.blob('f0b038', [(5, 9), (17, 6), (27, 15), (22, 18), (26, 27), (15, 21), (6, 20)])
    b.fill('ffdc80', [(7, 11), (17, 8), (23, 14), (14, 13)])
    b.line('9c6414', [(8, 15), (18, 15), (22, 18)], 1.4, 0)


def twisted_spoon(b):
    b.line('c4ccd8', [(9, 28), (12, 23), (18, 21), (17, 16), (20, 12)], 2.6)
    b.oval('e2e8f0', 16, 3, 10, 11)
    b.oval('a4aebe', 18.5, 5.5, 5, 6, 0)


def silver_powder(b):
    b.blob('b4c0d0', [(9, 13), (23, 13), (26, 22), (22, 28), (10, 28), (6, 22)])
    b.fill('dce6f0', [(10, 15), (17, 15), (13, 25), (9, 22)])
    b.blob('8a5c30', [(11, 8), (21, 8), (22, 13), (10, 13)])
    for x, y, r in ((25, 7, 3.4), (6, 6, 2.6)):
        b.fill('ffffff', star(x, y, r))


def hard_stone(b):
    b.blob('8d8478', [(5, 22), (8, 11), (17, 5), (26, 11), (28, 21), (20, 27), (10, 27)])
    b.fill('b4aa9c', [(9, 12), (17, 7), (20, 14), (12, 18)])
    b.fill('6a6258', [(20, 14), (25, 12), (26, 20), (20, 25), (17, 19)])


def spell_tag(b):
    b.blob('efe4c8', [(9, 3), (23, 3), (23, 25), (19, 28), (16, 25), (13, 28), (9, 25)])
    b.line('6c3c94', [(12, 8), (20, 8)], 1.8, 0)
    b.line('6c3c94', [(16, 8), (16, 21)], 1.8, 0)
    b.line('b03048', [(12, 14), (20, 14), (13, 20), (20, 20)], 1.5, 0)


def dragon_fang(b):
    b.blob('ece4d2', [(8, 5), (20, 5), (24, 14), (22, 28), (14, 19), (8, 12)])
    b.fill('ffffff', [(10, 7), (15, 7), (18, 18), (12, 13)])
    b.blob('6050c8', [(6, 3), (22, 3), (22, 8), (6, 8)])


def silk_scarf(b):
    b.blob('f0ece0', [(5, 9), (27, 9), (25, 16), (7, 16)])
    b.blob('dcd4c0', [(17, 14), (24, 14), (26, 28), (19, 28)])
    b.fill('ffffff', [(8, 10.5), (22, 10.5), (21, 12.5), (8.5, 12.5)])
    b.line('c8607c', [(20, 25), (25, 25)], 1.6, 0)


def glasses(b, lens, shine, frame):
    b.line(frame, [(4, 12), (28, 12)], 2)
    for x in (9.5, 22.5):
        b.disc(lens, x, 17, 5.6)
        b.fill(shine, [(x - 4, 16), (x - 1, 12.5), (x + 1, 12.5), (x - 3, 18.5)])


def black_glasses(b):
    glasses(b, '343040', '6c6888', '4c4860')


def wise_glasses(b):
    glasses(b, 'a4dcf0', 'eefbff', 'c89038')


def muscle_band(b):
    b.blob('d84848', [(4, 12), (28, 12), (28, 21), (4, 21)])
    b.fill('ff8878', [(5, 13), (27, 13), (27, 15), (5, 15)])
    b.blob('f8f0d8', [(12, 10), (20, 10), (20, 23), (12, 23)])
    b.fill('d8a030', star(16, 16.5, 4.6, 5, .45))


def scope_lens(b):
    b.line('8a5c30', [(20, 21), (27, 28)], 3.6)
    b.disc('9cdcf4', 13.5, 13.5, 8)
    b.ring('c89038', 13.5, 13.5, 9.5)
    b.line('c02c3c', [(13.5, 8), (13.5, 19)], 1.2, 0)
    b.line('c02c3c', [(8, 13.5), (19, 13.5)], 1.2, 0)


def quick_claw(b):
    for x in (4, 11, 18):
        b.blob('f4e8c4', [(x, 7), (x + 6, 5), (x + 9, 16), (x + 7, 27), (x + 4, 17)])
        b.fill('ffffff', [(x + 1.5, 8), (x + 4, 7), (x + 6, 17), (x + 5, 18)])


def vital_belt(b):
    b.blob('4a78c8', [(3, 12), (29, 12), (29, 21), (3, 21)])
    b.fill('80a8ec', [(4, 13), (28, 13), (28, 15), (4, 15)])
    b.disc('f0c040', 16, 16.5, 7)
    b.fill('e84860', [(16, 21), (11.5, 16), (12, 13.5), (14.5, 13), (16, 14.5), (17.5, 13), (20, 13.5), (20.5, 16)])


def guard_vest(b):
    b.blob('5c7850', [(7, 5), (12, 5), (16, 9), (20, 5), (25, 5), (28, 13), (24, 15), (24, 28), (8, 28), (8, 15), (4, 13)])
    b.fill('84a474', [(9, 8), (12, 8), (15, 12), (15, 26), (10, 26)])
    b.line('34482c', [(16, 10), (16, 27)], 1.4, 0)
    b.line('34482c', [(9, 19), (23, 19)], 1.2, 0)


def leftovers(b):
    b.blob('d84038', [(8, 9), (14, 11), (18, 11), (24, 9), (22, 14), (22, 20), (25, 26), (19, 28), (13, 28), (7, 26), (10, 20), (10, 14)])
    b.fill('fff0c8', [(11, 13), (21, 13), (20, 17), (21, 23), (11, 23), (12, 17)])
    b.oval('6c3c1c', 14.5, 16, 3, 5, 0)
    b.line('7a4c24', [(16, 10), (18, 4)], 1.8)
    b.blob('56b84a', [(18, 6), (23, 3), (24, 7)], .8)


def lucky_egg(b):
    b.oval('ffd860', 8, 4, 16, 24)
    b.oval('fff0a8', 11, 7, 6, 10, 0)
    b.fill('ffffff', star(23, 8, 4.5))
    b.line('d89c28', [(10, 21), (13, 19), (16, 21.5), (19, 19), (22, 21)], 1.6, 0)


def amulet_coin(b):
    b.line('b03048', [(9, 3), (16, 10), (23, 3)], 2)
    b.disc('f4c038', 16, 18.5, 9.5)
    b.disc('ffe078', 15, 17.5, 6.6, 0)
    b.fill('c8841c', star(16, 18.5, 5.5, 4, .4))


def destiny_knot(b):
    b.line('e04868', [(16, 14), (8, 6), (5, 12), (16, 14), (24, 6), (27, 12), (16, 14)], 3)
    b.line('e04868', [(16, 14), (11, 27)], 3)
    b.line('e04868', [(16, 14), (21, 27)], 3)
    b.disc('ffa0b0', 16, 14, 3.4)


def everstone(b):
    b.blob('78808c', [(6, 20), (9, 9), (18, 5), (26, 12), (27, 21), (18, 28), (9, 26)])
    b.fill('a8b0bc', [(10, 10), (18, 7), (19, 13), (12, 16)])
    b.ring('e8ecf4', 17, 18, 5, 1.6)
    b.disc('e8ecf4', 17, 18, 1.8, 0)


def gem(b, a, c):
    """Mega Pedra: joia lapidada em duas cores, a mesma forma para todas."""
    b.blob(a, [(10, 5), (22, 5), (28, 13), (16, 28), (4, 13)])
    b.fill(c, [(10, 5), (16, 13), (4, 13)])
    b.fill(c, [(16, 13), (28, 13), (16, 28)])
    b.fill('ffffff', [(12, 7), (17, 7), (15, 10)])
    b.line(DARK, [(4, 13), (28, 13)], .8, 0)
    b.line(DARK, [(10, 5), (16, 13), (22, 5)], .8, 0)
    b.line(DARK, [(16, 13), (16, 28)], .8, 0)


@lru_cache(200)
def icon(item, n):
    mega = gear.of(item, 'mega', None)
    if mega:
        from vale.catalog import get_catalog
        return sketch((n, n), lambda s: gem(Brush(s, n), *get_catalog().megas[mega]['colors']))
    paint = globals()[item]
    return sketch((n, n), lambda s: paint(Brush(s, n)))


def by_index(k, n):
    """Ícone pelo número gravado em `icon_id`, a partir de 100."""
    return icon(list(gear.slots())[k - 100], n)
