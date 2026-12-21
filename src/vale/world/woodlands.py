"""World-space paths, clearings and water for the Viridian woods."""

from functools import lru_cache
from math import sin
import pygame as pg

from vale.world import pewter

TOP = 9883
EDGE = -4600
FORK = (-1370, -4750)
GLADE = (-1370, -6070)
APPROACH = [
    (-1370, -3260),
    (-1370, -3950),
    (-1490, -4180),
    (-1490, -4310),
    (-1370, -4500),
    FORK,
]
WEST_PATH = [
    FORK,
    (-1630, -4830),
    (-1880, -4880),
    (-2110, -4890),
    (-2280, -5060),
    (-2330, -5300),
    (-2210, -5510),
    (-2010, -5710),
    (-1740, -5790),
    (-1550, -5990),
    GLADE,
]
EAST_PATH = [
    FORK,
    (-1110, -4780),
    (-885, -4920),
    (-780, -5120),
    (-555, -5340),
    (-545, -5560),
    (-710, -5770),
    (-1020, -5870),
    (-1170, -6030),
    GLADE,
]
PATHS = (APPROACH, WEST_PATH, EAST_PATH, pewter.PASS, *pewter.STREETS)
# Habitat centres stay off the through road. World units are native pixels.
MEADOWS = [(-754, -1185, 115, 96), (-1265, -1590, 108, 99)]
CLEARINGS = [
    *pewter.HUNTS,
    (-1350, -4070, 155, 110),
    (-1590, -4360, 151, 112),
    (-1740, -4820, 156, 99),
    (-2185, -5520, 199, 160),
    (-854, -5070, 150, 120),
    (-600, -5510, 186, 143),
    (-1380, -6050, 237, 145),
]
POOL = (-1940, -5030, 408)
LAMPS = [(-1490, -3730), (-1250, -3730), (-1480, -4660), (-1260, -4660)]
ORIGIN = (-3200, -9400)


@lru_cache(2)
def track(wide=False):
    mask = pg.Surface((3200, 6200), depth=8)
    mask.set_palette_at(1, (255, 255, 255))

    def local(x, y):
        return x - ORIGIN[0], y - ORIGIN[1]

    for path in PATHS:
        radius = (
            (76 if path == APPROACH else 62)
            if wide
            else (52 if path == APPROACH else 38)
        )
        if path in pewter.STREETS:
            radius = 74 if wide else 82
        for a, b in zip(path, path[1:]):
            n = int(pg.Vector2(a).distance_to(b) / 13) + 1
            for j in range(n + 1):
                point = pg.Vector2(a).lerp(b, j / n)
                pg.draw.circle(mask, 1, local(*point), radius)
    if wide:
        for x, y, w, h in CLEARINGS:
            pg.draw.ellipse(mask, 1, (*local(x - w, y - h), 2 * w, 2 * h))
    return mask


def allowed(x, y):
    if y >= -2180:
        return any(
            ((x - u) / w) ** 2 + ((y - v) / h) ** 2 < 1 for u, v, w, h in MEADOWS
        )
    if y > -3260:
        return False
    if y < -8000 and any(
        abs(x - u) < 110 and v - 100 < y < v + 14 for u, v, *_ in pewter.DOORS.values()
    ):
        return False
    point = (round(x - ORIGIN[0]), round(y - ORIGIN[1]))
    mask = track(True)
    return mask.get_rect().collidepoint(point) and bool(mask.get_at_mapped(point))


def region(x, y):
    if y <= -7800:
        return "Pewter"
    if y < -6560:
        return "Rota 2 • Encostas de Pewter"
    if y > EDGE:
        return "Rota 2"
    if y < -5900:
        return "Floresta de Viridian • Arco de pedra"
    if y > -4850:
        return "Floresta de Viridian"
    return (
        "Floresta de Viridian • Nascente"
        if x < -1370
        else "Floresta de Viridian • Colmeia"
    )


def ripples(s, cam, t):
    x, y, w = POOL
    u = x - cam.x
    v = y - cam.y - 126
    if not (-220 < u < s.width + 220 and -120 < v < s.height + 120):
        return
    for i in range(14):
        k = (t * 0.38 + i * 0.618) % 1
        a = u + 89 * sin(i * 3.95) + k * 14
        b = v + 41 * sin(i * 1.37) + 2 * sin(t * 2 + i)
        length = round(14 * sin(3.14159 * k) ** 3)
        if length:
            pg.draw.line(s, "#9aeadd", (a, b), (a + length, b), 2)
