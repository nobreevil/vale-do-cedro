"""Vagão visto de lado, para o trilho reto do Monte Lua. O minério vem da peça 135."""
from pathlib import Path
import pygame as pg

D = Path(__file__).resolve().parents[2] / 'assets/maps/vale'
INK, WOOD, IRON = '#1d1518', pg.Color('#7a4a2c'), pg.Color('#6d7078')


def main():
    pg.init()
    src = pg.image.load(D / '135.png')
    k = src.get_width() / 120
    s = pg.Surface((108, 84), pg.SRCALPHA)
    ore = pg.transform.smoothscale(src, (112, round(112 * src.get_height() / src.get_width())))
    heap = pg.Surface((88, 30), pg.SRCALPHA)
    heap.blit(ore, (-14, -13))
    mask = pg.Surface(heap.get_size(), pg.SRCALPHA)
    pg.draw.ellipse(mask, 'white', (12, 3, 64, 50))
    heap.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MIN)
    s.blit(heap, (10, 2))
    body = [(6, 26), (102, 26), (92, 66), (16, 66)]
    pg.draw.polygon(s, INK, [(4, 24), (104, 24), (94, 68), (14, 68)])
    for y in range(26, 67):
        a = 6 + (y - 26) * .25
        row = (y - 26) % 10
        c = WOOD.lerp('black', .16 + .012 * (y - 26)) if row else pg.Color(INK)
        if row == 1:
            c = WOOD.lerp('white', .2)
        pg.draw.line(s, c, (a, y), (107 - a, y))
    for x in range(12, 98, 7):
        for y in range(29, 66, 10):
            if x + y % 5 + 3 > 104 - (y - 26) * .25:
                continue
            pg.draw.line(s, WOOD.lerp('black', .38), (x + y % 5, y), (x + y % 5 + 3, y))
    for x0, x1 in ((6, 16), (51, 51), (95, 85)):
        pg.draw.polygon(s, INK, [(x0 - 1, 24), (x0 + 8, 24), (x1 + 8, 67), (x1 - 1, 67)])
        pg.draw.polygon(s, IRON, [(x0 + 1, 26), (x0 + 6, 26), (x1 + 6, 66), (x1 + 1, 66)])
        for i in range(4):
            f = (i + .5) / 4
            pg.draw.circle(s, IRON.lerp('white', .5), (x0 + (x1 - x0) * f + 4, 26 + 40 * f), 1)
    pg.draw.rect(s, INK, (2, 21, 104, 7), border_radius=2)
    pg.draw.rect(s, IRON, (3, 22, 102, 5), border_radius=2)
    pg.draw.line(s, IRON.lerp('white', .5), (4, 22), (102, 22))
    pg.draw.rect(s, INK, (14, 65, 80, 6))
    pg.draw.rect(s, IRON.lerp('black', .4), (15, 66, 78, 4))
    for x in (30, 78):
        pg.draw.circle(s, INK, (x, 73), 11)
        pg.draw.circle(s, IRON.lerp('black', .25), (x, 73), 9)
        pg.draw.circle(s, IRON.lerp('black', .6), (x, 73), 6)
        pg.draw.line(s, IRON, (x - 6, 73), (x + 5, 73), 2)
        pg.draw.line(s, IRON, (x, 67), (x, 78), 2)
        pg.draw.circle(s, IRON.lerp('white', .4), (x, 73), 2)
    pg.image.save(s, D / '219.png')


if __name__ == '__main__':
    main()
