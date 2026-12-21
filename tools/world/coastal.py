"""Pallet C. Compose one continuous pixel grid before cutting stream sectors."""

from random import Random
from math import cos, sin, pi
import pygame as p
import numpy as np
from studies import Ward, STONE, WOOD, LEAVES, ROOF, colors
from terrain import noise
from vale.world.shore import WEST, STREETS, DOCKS, PLACES, LIGHTS, shore
from vale.paths import MAPS_DIR
from vale.world.east import MAPS


def pt(x, y):
    return (round((x + WEST) / 2), round((y + 923) / 2))


def water(x, y, d):
    # Bathymetry, refracted light on sand and two intersecting wave fronts.
    n = noise(x, y, 38, 201) + 0.5 * noise(x, y, 13, 115)
    crest = np.sin(x * 0.029 + y * 0.12 + n * 4) + np.sin(-x * 0.055 + y * 0.13 + n * 2)
    z = np.clip(((d + 18 * n + crest * 6) / 42).astype(int), 0, 9)
    ramp = np.array(
        [
            (117, 222, 197),
            (68, 205, 188),
            (41, 187, 182),
            (27, 170, 173),
            (24, 150, 165),
            (21, 133, 157),
            (21, 117, 151),
            (21, 101, 144),
            (23, 91, 137),
            (22, 79, 127),
        ]
    )
    rgb = ramp[z] + np.round(n * 1.6)[..., None] * [3, 5, 6]
    rgb[crest > 1.58] += [13, 19, 17]
    rgb[(crest > 1.84) & (d < 130)] += [36, 20, 16]
    rgb[(d < 6 + n * 4)] = [205, 249, 215]
    return rgb


class Art(Ward):
    def __init__(self, size, seed=53):
        self.k = 2
        self.leaf = LEAVES[2]
        self.r = Random(seed)
        self.im = p.Surface(size)

    def rock(self, x, y, w, h):
        for i, c in enumerate(["#343146", "#635667", "#897782", "#b19e98", "#d6c1a4"]):
            self.oval(
                c, x - i, y - h * i // 6, max(2, w - w * i // 7), max(2, h - h * i // 6)
            )
        self.line("#756575", x, y - h // 3, x + 5, y - h // 2)

    def lamp(self, x, y):
        self.box(WOOD[0], x - 3, y - 33, 7, 34)
        self.box(WOOD[3], x - 1, y - 32, 2, 32)
        self.box(WOOD[0], x - 8, y - 42, 17, 18, 4)
        self.box("#ffb854", x - 6, y - 40, 13, 13, 2)
        self.box("#fff5ad", x - 4, y - 40, 7, 10, 2)
        for j in range(10):
            self.box(ROOF[2][j // 3], x - 10 + j, y - 42 - j, 21 - 2 * j, 2)
        self.box(WOOD[0], x - 6, y - 4, 13, 5)

    def cask(self, x, y):
        self.box(WOOD[0], x - 11, y - 23, 23, 25, 5)
        self.box(WOOD[3], x - 9, y - 22, 19, 22, 4)
        for j in range(-7, 9, 5):
            self.box(WOOD[2], x + j, y - 22, 2, 20)
        for j in (-17, -6):
            self.box("#414354", x - 10, y + j, 21, 3)
        self.oval(WOOD[1], x, y - 22, 11, 4)
        self.oval(WOOD[4], x, y - 23, 9, 3)

    def paving(self, paths):
        m = p.Surface(self.im.get_size())
        for a, d, w in paths:
            p.draw.line(m, "white", pt(*a), pt(*d), w // 2)
        for j in range(0, 720, 12):
            for i in range(1 + 9 * ((j // 12) % 2), self.im.width - 20, 19):
                if not m.get_at((i + 9, j + 6)).r:
                    continue
                self.box("#977762", i, j, 19, 12, 3)
                self.box("#f9e1b8", i, j, 18, 10, 3)
                self.box(
                    self.r.choice(["#d2b590", "#d6be99", "#dec9a5"]),
                    i + 1,
                    j + 1,
                    17,
                    9,
                    2,
                )

    def jetty(self, x, y, end, width):
        b = self.box
        b("#19596b", x - width + 7, y, 2 * width + 2, end - y + 7)
        for j in range(y, end, 10):
            b(WOOD[0], x - width, j, width * 2, 11)
            b(
                self.r.choice(["#ac6543", "#c07a49", "#ae6643"]),
                x - width + 1,
                j,
                width * 2 - 2,
                9,
            )
            b(WOOD[4], x - width + 1, j, width * 2 - 3, 2)
            for i in range(4):
                b(
                    WOOD[2],
                    x + self.r.randrange(-width + 2, width - 16),
                    j + self.r.randint(3, 7),
                    self.r.randint(2, 14),
                    1,
                )
            for i in (-1, 1):
                b(WOOD[1], x + i * (width - 6), j + 4, 2, 2)
        for j in range(y + 10, end + 8, 40):
            for i in (-1, 1):
                u = x + i * width - 4
                self.post(u, j, 20)
                b("#ffe0a3", u, j - 13, 9, 3)

    def tower(self, x, y, mill):
        b = self.box
        for i in range(145):
            w = 35 - i // 12
            for a, c in [
                (0, WOOD[0]),
                (2, "#cf4a39" if i // 25 % 2 and not mill else "#d6ac83"),
                (7, "#ef6851" if i // 25 % 2 and not mill else "#fff2c4"),
            ]:
                b(c, x - w + a, y - i, w * 2 - a * 2 - 3 * a // 4, 1)
        for v in (44, 91):
            b("#18344a", x - 6, y - v, 12, 18, 5)
            b("#69aabd", x - 4, y - v + 2, 6, 11, 3)
        b(WOOD[0], x - 33, y - 151, 66, 8)
        b("#25334c", x - 22, y - 182, 44, 31)
        for dx in (-18, -5, 8):
            b("#ffe886", x + dx, y - 177, 10, 21)
        for j in range(27):
            b(
                ROOF[2 if mill else 0][1 + j // 7],
                x - 29 + j,
                y - 182 - j,
                59 - j * 2,
                1,
            )

    def building(self, key, u, v):
        x, y = pt(u, v)
        self.oval("#417e59", x + 5, y - 2, 96, 13)
        special = key in ("lab", "school", "clinic")
        if special:
            for a in (-1, 1):
                self.house(x + a * 69, y - 17)
        if key in ("mill", "beacon"):
            self.tower(x - 78, y - 21, key == "mill")
        self.k = 0 if key == "clinic" else 2
        self.house(x, y, key in ("market", "baker", "wharf"))
        self.k = 2
        if key in ("lab", "school"):
            for i, c in enumerate([WOOD[0], WOOD[5], "#164362", "#f8eece"]):
                self.oval(c, x, y - 135, 24 - i * 3, 24 - i * 3)
            self.line(WOOD[0], x, y - 135, x + 8, y - 141, 3)
            self.line(WOOD[0], x, y - 135, x, y - 146, 2)
        if key == "clinic":
            self.box("#fff8df", x - 19, y - 152, 38, 38, 8)
            for w, h in [(10, 29), (29, 10)]:
                self.box("#ce3437", x - w // 2, y - 133 - h // 2, w, h)
        if key in ("net", "wharf", "market", "baker"):
            for j in range(3):
                self.cask(x + 85 + j * 16, y - 7 + (j % 2) * 9)
        if key in ("guild", "school", "archive"):
            for a in [-1, 1]:
                self.box(WOOD[1], x + a * 83 - 2, y - 120, 5, 114)
                self.box("#be4142", x + a * 83 - 10, y - 118, 21, 54)
                self.oval("#ffca53", x + a * 83, y - 99, 6, 6)
        if key in ("net", "herbs", "home", "guild"):
            self.flowers(x - 107, y + 1, 68, 21)
            self.flowers(x + 41, y + 1, 61, 17)

    def land(self):
        for i in range(0, self.im.width, 320):
            x, y = np.indices((min(320, self.im.width - i), self.im.height))
            x = (x + i) * 2 - WEST
            y = y * 2 - 923
            n = (
                noise(x, y, 55, 24)
                + 0.5 * noise(x, y, 12, 29)
                + 0.19 * noise(x, y, 4, 49)
            )
            rgb = [99, 166, 91] + np.round(n * 2)[..., None] * [6, 8, 3]
            d = y - np.array([shore(a) for a in x[:, 0]])[:, None]
            sand = (x < -35) & (d > -58 + n * 12)
            rgb[sand] = [231, 193, 129] + np.round(n[sand, None] * 2) * [5, 6, 5]
            sea = (x < -35) & (d >= 0)
            river = (x >= -35) & (x < 1530)
            dist = 95 - abs(y - 66 - 17 * np.sin(x * 0.014) - n * 9)
            falls = np.minimum(
                151
                + 23 * np.sin(y * 0.022)
                + n * 13
                - abs(x - 2210 - 22 * np.sin(y * 0.025)),
                y - 175,
            )
            d = np.where(river, dist, np.where(x >= 1530, falls, d))
            wet = sea | ((x >= -35) & (d >= 0))
            rgb[wet] = water(x[wet], y[wet], d[wet] * np.where(x[wet] < -35, 1, 2))
            self.im.blit(
                p.surfarray.make_surface(np.clip(rgb, 0, 255).astype("uint8")), (i, 0)
            )
        for _ in range(65500):
            u = self.r.randrange(-WEST, 3310)
            v = self.r.randrange(-923, 1023)
            x, y = pt(u, v)
            if self.im.get_at((x, y)).g < self.im.get_at((x, y)).b + 30:
                continue
            if u < 0 and v > shore(u) - 62:
                continue
            c = self.r.choice(["#6ab06a", "#8dc35f", "#4b985b"])
            self.box(c, x, y, 4, 1)
            if self.r.random() < 0.48:
                self.line(c, x, y, x - 1, y - 2)
                self.box(c, x + 2, y - 3, 1, 3)

    def village(self):
        self.paving(
            [
                ((-4620, -340), (1190, -340), 124),
                ((-4550, 193), (-201, 193), 116),
                ((-4530, 365), (-1490, 365), 68),
                ((690, -510), (690, -16), 154),
                ((199, -184), (1158, -184), 121),
                ((966, -398), (966, -168), 120),
                ((154, -395), (154, -172), 91),
            ]
            + [((x, -717 if x == -770 else -359), (x, 425), 114) for x in STREETS]
        )
        for x, end in DOCKS:
            self.jetty(*pt(x, 420), pt(x, end)[1], 30)
        for u in range(-WEST, 1560, 57):
            if abs(u + 770) > 120:
                self.tree(*pt(u, self.r.randint(-808, -748)))
                if -4550 < u < -3200 or -2320 < u < -1750:
                    self.crown(*pt(u, -543), 27, 29)
            if not any(abs(u - x) < 143 for x in STREETS) and u < -1450:
                self.crown(*pt(u, -136), 27, 20)
        for key, (x, y, *_) in PLACES.items():
            self.building(key, x, y)
        for key, x, y in [
            ("lab", -1155, -411),
            ("herbs", -430, -411),
            ("home", -1256, 111),
            ("market", -435, 111),
            ("clinic", 693, -491),
        ]:
            self.building(key, x, y)
        for u in (-4830, -4780, -4705, -248, -127, -39, 37, 86, 1300, 1370, 1440):
            for v in (-509, -340, -201, 6, 202, 392):
                if -4600 < u < 1290 and (v < 0 or u > 0 or -360 < u < -205):
                    continue
                self.tree(*pt(u, v))
        for a in (-3950, -3580, -2820, -2290):
            self.fence(*pt(a, -215), 6)
            self.flowers(*pt(a, -202), 140, 29)
        for x in (-4430, -3380, -2880, -1910):
            self.flowers(*pt(x, 316), 94, 23)
        for u in range(-98, 58, 41):
            for v in range(482, 1110, 59):
                self.rock(*pt(u, v), 21, 21)
        for x, y in LIGHTS:
            self.lamp(*pt(x, y))
        x, y = pt(-1016, 39)
        for i in range(5):
            self.oval(STONE[2 + i % 3], x, y - 4 * i, 26, 14)
        self.oval("#21486a", x, y - 18, 19, 9)
        for i in (-1, 1):
            self.box(WOOD[1], x + i * 21, y - 60, 4, 54)
        for i in range(18):
            self.box(ROOF[2][i // 4], x - 32 + i, y - 52 - i, 64 - 2 * i, 2)
        x, y = pt(-1390, 334)
        for j in range(2):
            for i in range(5):
                self.box(
                    ["#ac552a", "#f7bc3d"][i % 2],
                    x - 13 + j * 18 + i,
                    y - i * 4,
                    18 - 2 * i,
                    5,
                    2,
                )
        for i in (0, 18):
            self.box(WOOD[0], x - 7 + i, y - 7, 5, 6, 2)
        x, y = pt(-1276, 343)
        for i in (-24, 21):
            self.box(WOOD[0], x + i, y - 17, 5, 25)
        for j in range(4):
            self.box(WOOD[j % 2 + 2], x - 30, y - j * 5, 60, 5)
        self.box(WOOD[4], x - 30, y - 18, 60, 3)
        x, y = pt(-355, 470)
        for j in range(18):
            self.box(WOOD[1 + (j // 6)], x - 25 - j, y - j, 50 + 2 * j, 2, 1)
        self.oval(WOOD[0], x, y - 18, 42, 7)
        for i in (-1, 0, 1):
            self.box(WOOD[4], x + i * 20, y - 25, 6, 14)
        for u, v in [
            (440, -464),
            (934, -460),
            (-1845, -428),
            (-2308, -425),
            (-3750, -433),
            (-3180, -431),
            (-4410, 110),
            (-3270, 110),
            (-1700, 110),
            (-258, -433),
            (-40, -446),
        ]:
            self.tree(*pt(u, v))
        for u, v in [(-770, -733), (-186, -413)]:
            x, y = pt(u, v)
            self.post(x - 4, y, 42)
            self.box(WOOD[0], x - 24, y - 45, 48, 18, 3)
            self.box(WOOD[3], x - 22, y - 43, 44, 14, 2)
            self.line("#ffefb5", x - 10, y - 36, x + 10, y - 36, 2)
            if u == -770:
                self.box(WOOD[3], x - 19, y - 41, 39, 11)
                self.line("#ffefb5", x, y - 40, x, y - 32, 2)
                for j in (-1, 1):
                    self.line("#ffefb5", x, y - 40, x + 5 * j, y - 36, 2)
            else:
                for j in (-1, 1):
                    self.line("#ffefb5", x + 10, y - 36, x + 6, y - 36 + 5 * j, 2)

    def woods(self):
        # Dirt paths tie together the playable clearings.
        mask = p.Surface(self.im.get_size())
        for points in [
            [(685, 129), (685, 385), (624, 902)],
            [
                (267, 624),
                (438, 431),
                (677, 395),
                (1009, 447),
                (1153, 410),
                (1490, 431),
                (1654, 475),
                (2010, 475),
            ],
            [(1750, 271), (1780, 541), (1820, 750)],
            [(2430, 476), (2647, 365), (2760, 235)],
            [(2550, 402), (2495, 710)],
        ]:
            p.draw.lines(mask, "white", False, [pt(*q) for q in points], 34)
        mat = p.surfarray.pixels3d(self.im)
        x, y = np.where(p.surfarray.array_red(mask) > 0)
        n = noise(x, y, 8, 53)
        mat[x, y] = [211, 167, 107] + np.round(n * 2)[:, None] * [6, 7, 8]
        del mat
        # Keep crowns clear of routes as well as tree trunks.
        from vale.game import get_floor
        from vale.world.east import ground

        avoid = p.Surface((3310, 1024))
        avoid.blit(get_floor(), (0, 0))
        avoid.blit(ground("queda"), (1440, 0))
        for y in range(247, 1220, 54):
            for x in range(-28, 3110, 71):
                u = x + self.r.randint(-21, 21)
                v = y + self.r.randrange(21)
                if 1990 < u < 2420 or (2630 < u < 2880 and v < 360):
                    continue
                if any(
                    avoid.get_at((u + a, v - j)).r > 0
                    for a in (-34, 0, 34)
                    for j in range(0, 196, 24)
                    if 0 <= u + a < 3310 and 0 <= v - j < 1024
                ):
                    continue
                if v < 357 and u < 1450:
                    continue
                if v > 270 and u > 1450 and v < 430:
                    continue
                self.k = 1 if 410 < u < 835 and v > 770 else self.r.choice((0, 0, 2))
                self.leaf = LEAVES[self.r.choice((0, 2))]
                self.tree(*pt(u, v))
        self.k = 2
        self.leaf = LEAVES[2]
        for zone in ["trilha_cedro", "queda"]:
            ox = 1440 if zone == "queda" else 0
            for u, v, w, h in MAPS[zone]["obstacles"]:
                if ox or u not in (1048, 1058, 288, 1196, 502):
                    self.rock(*pt(ox + u, v), w // 2, h // 2)
            if ox:
                for u, v in MAPS[zone]["lamps"]:
                    self.lamp(*pt(ox + u, v))
        for u, v in [
            (282, 521),
            (484, 603),
            (785, 722),
            (1165, 610),
            (1786, 717),
            (2460, 693),
            (2550, 579),
            (365, 455),
            (888, 387),
        ]:
            self.flowers(*pt(u, v), 42, 13)
        for u, v in [
            (1540, 284),
            (1630, 179),
            (1760, 202),
            (1920, 177),
            (1535, 710),
            (1510, 814),
            (1445, 641),
            (1360, 723),
            (381, 810),
            (692, 1007),
            (934, 808),
            (2830, 643),
        ]:
            for dx in range(-30, 64, 38):
                self.crown(*pt(u + dx, v), 20, 15, True)
        for y in range(0, 230, 37):
            for x in range(2050, 3080, 55):
                if (2114 < x < 2325 and y > 38) or (2640 < x < 2840 and y > 90):
                    continue
                self.rock(*pt(x, y), self.r.randint(23, 41), self.r.randint(16, 30))
        x, y = pt(2760, 210)
        for j, c in enumerate(["#393445", "#8d8183", "#675761", "#211f32", "#121220"]):
            self.box(
                c, x - 50 + 7 * j, y - 68 + 8 * j, 100 - 14 * j, 75 - 6 * j, 24 - 4 * j
            )
        x, y = pt(2222, 266)
        for j in range(-49, 50):
            c = self.r.choice(["#79ddea", "#68cde4", "#389abc", "#9ce9ed"])
            self.box(c, x + j, y - 102, 1, 102)
            self.box("#dff9ec", x + j, y - 102, 1, self.r.randint(2, 13))
            self.box("#c6f5ff", x + j, y - self.r.randint(11, 41), 1, 9)
        for _ in range(72):
            self.oval(
                self.r.choice(["#edfff7", "#b2f5f1", "#83dfdf"]),
                x + self.r.randint(-54, 54),
                y + self.r.randint(-6, 7),
                8,
                4,
            )
        self.jetty(*pt(686, -38), pt(686, 226)[1], 42)
        x, y = pt(2200, 476)
        self.box("#184562", x - 111, y - 19, 225, 55)
        for i in range(-110, 112, 9):
            self.box(WOOD[0], x + i, y - 23, 10, 49)
            self.box(WOOD[3], x + i + 1, y - 22, 8, 46)
            self.box(WOOD[4], x + i + 1, y - 21, 1, 44)
        for j in (-22, 26):
            for i in range(-109, 112, 35):
                self.post(x + i, y + j, 14)
        for u, v in [(521, -422), (862, -422), (1100, -161), (532, -105), (831, -101)]:
            self.flowers(*pt(u, v), 57, 18)
        for u, v in [(87, -98), (446, -66), (928, -68), (1154, -99)]:
            self.fence(*pt(u, v), 4)

    def room(self, key):
        b = self.box
        b("#372639", 0, 0, 550, 330)
        for y in range(20, 321, 11):
            for x in range(-40 + (y % 2) * 35, 550, 71):
                b(self.r.choice(["#bc794d", "#b16a43", "#b46f46"]), x, y, 70, 10)
                b("#d6965d", x, y, 70, 1)
                b("#995638", x + 9, y + 6, 34, 1)
        b("#ffe4a3", 0, 0, 550, 98)
        for i in range(0, 550, 44):
            b(WOOD[2], i, 0, 9, 102)
            b(WOOD[4], i, 0, 2, 98)
        for i in [0, 90, 96]:
            b(WOOD[1], 0, i, 550, 5)

        def shelf(x, y):
            b(WOOD[0], x, y, 76, 86)
            for i in range(4):
                for j in range(11):
                    h = self.r.randint(8, 17)
                    b(
                        self.r.choice(
                            ["#a33835", "#367396", "#ad8846", "#328276", "#faf1c0"]
                        ),
                        x + 5 + j * 6,
                        y + 19 + 20 * i - h,
                        5,
                        h,
                    )
                b(WOOD[4], x + 2, y + 19 + 20 * i, 72, 3)

        def rug(x, y, w, h):
            for j, c in enumerate(
                [WOOD[1], "#edca86", "#297783", "#95ded2", "#20536a"]
            ):
                b(c, x + j * 3, y + j * 3, w - j * 6, h - j * 6, 8)
            self.oval("#deb675", x + w // 2, y + h // 2, 32, 26)
            self.oval("#20536a", x + w // 2, y + h // 2, 28, 22)
            self.line(
                "#deb675", x + w // 2 - 32, y + h // 2, x + w // 2 + 32, y + h // 2, 4
            )
            self.oval("#deb675", x + w // 2, y + h // 2, 11, 10)

        def desk(x, y, w):
            b(WOOD[0], x, y, w, 51, 4)
            for i in range(3):
                b(WOOD[2], x + 3, y + 14 + i * 12, w - 6, 10)
            for i in range(4):
                b(WOOD[4], x + 2, y + 2 + 6 * i, w - 4, 5)

        rug(161, 168, 228, 125)
        for i in [29, 449]:
            shelf(i, 8)
        for i in (148, 373):
            self.window(i, 32)
        for i in [42, 509]:
            self.cask(i, 234)
            self.crown(i, 200, 21, 20)
            self.flowers(i - 14, 195, 26, 7)
        if key == "clinic":
            for x in (82, 466):
                desk(x - 38, 103, 76)
                b("#102e4a", x - 20, 80, 41, 35, 5)
                b("#60daca", x - 16, 84, 33, 23, 4)
            b("#fff5d6", 250, 20, 51, 49, 17)
            for w, h in [(12, 36), (36, 12)]:
                b("#d84139", 275 - w // 2, 44 - h // 2, w, h)
        elif key == "lab":
            shelf(237, 2)
            desk(41, 129, 468)
            for x in [116, 222, 328, 434]:
                self.oval(WOOD[0], x, 151, 36, 10)
                self.oval("#d74d35", x, 148, 32, 9)
                self.oval("#ffbd76", x, 146, 27, 6)
            # Professor in a lab coat behind the selection counter.
            for c, x, y, w, h in [
                ("#24364a", 259, 91, 33, 39),
                ("#fff7dc", 261, 92, 28, 36),
                ("#396a78", 272, 96, 7, 33),
                ("#45313b", 258, 69, 34, 31),
                ("#eda15d", 260, 72, 30, 26),
                ("#efe7c3", 256, 63, 38, 14),
            ]:
                b(c, x, y, w, h, 5)
            for i in (266, 281):
                b("#233344", i, 82, 4, 6)
                b("#fff6cc", i, 82, 2, 2)
            for j in range(6):
                self.oval("#f8f1d1", 260 + 6 * j, 65 - j % 2 * 4, 6, 6)
        elif key in ("home", "herbs"):
            for i, c in enumerate(
                [WOOD[1], "#f7d798", "#c34435" if key == "home" else "#58b981"]
            ):
                b(c, 57 + i * 4, 111 + i * 8, 66 - i * 8, 86 - i * 8)
            b("#fff4e1", 65, 114, 50, 16, 6)
            desk(217, 101, 116)
            b("#fff1af", 242, 104, 48, 18, 2)
            self.line("#bc5845", 250, 115, 279, 108, 2)
            self.crown(429, 131, 23, 27)
        else:
            desk(170, 100, 209)
            if key in ("inn", "tailor"):
                for u in (49, 403):
                    b(WOOD[0], u, 113, 88, 101, 4)
                    b("#2d779c" if key == "inn" else "#c94d4a", u + 4, 117, 80, 91, 3)
                    b("#fff5dc", u + 12, 121, 62, 23, 6)
                if key == "tailor":
                    for j in range(6):
                        b(ROOF[j % 3][4], 193 + j * 28, 98, 23, 22, 5)
            elif key == "archive":
                for x in (120, 346):
                    shelf(x, 78)
                b("#915237", 203, 9, 140, 80)
                b("#f2cd85", 206, 12, 134, 74)
                for j in range(5):
                    self.oval("#62965e", 225 + 23 * j, 42 + int(14 * sin(j * 3)), 12, 9)
                self.line("#377eb2", 272, 14, 248, 84, 4)
            elif key == "school":
                b(WOOD[0], 205, 9, 140, 76)
                b("#205657", 210, 14, 130, 66)
                for i in range(7):
                    b("#efefd9", 220, 20 + i * 8, self.r.randint(27, 74), 2)
                self.oval("#ead099", 313, 49, 15, 15)
                for i in [88, 398]:
                    desk(i, 133, 70)
            elif key in ("mill", "baker"):
                b("#604344", 212, 12, 126, 81, 13)
                b("#321f31", 233, 40, 84, 53, 13)
                for i in range(14):
                    self.oval(
                        self.r.choice(["#fe7726", "#ffba36"]),
                        240 + 5 * i,
                        78,
                        6,
                        self.r.randint(7, 17),
                    )
                for i in range(6):
                    self.oval("#e6a44e", 188 + i * 33, 105, 14, 7)
                if key == "mill":
                    self.oval("#817477", 275, 59, 50, 44)
                    self.oval("#c7afa1", 275, 58, 44, 38)
                    self.oval(WOOD[0], 275, 58, 14, 12)
                    for i in range(4):
                        self.cask(55 + i * 23, 148)
            else:
                for i in range(8):
                    self.cask(35 + i % 4 * 23, 141 + i // 4 * 23)
                for i in range(4):
                    self.cask(427 + i * 24, 142)
                self.oval("#173953", 275, 49, 37, 36)
                self.oval("#60d1d7", 275, 49, 32, 31)
                b("#247ba4", 250, 49, 50, 15)
                if key == "beacon":
                    self.lamp(274, 111)
                elif key == "guild":
                    shelf(214, 5)
                elif key == "wharf":
                    for i in range(7):
                        self.cask(194 + i * 27, 104)
                else:
                    for i in range(5):
                        self.oval("#497581", 198 + i * 34, 108, 13, 5)
        if key in (
            "school",
            "baker",
            "guild",
            "inn",
            "net",
            "tailor",
            "mill",
            "wharf",
            "archive",
            "beacon",
        ):
            hat = ROOF[sum(map(ord, key)) % 3]
            b(WOOD[0], 259, 64, 32, 36, 6)
            b(hat[3], 261, 76, 28, 23, 4)
            b("#edac68", 263, 64, 24, 18, 5)
            for x in [267, 279]:
                b(WOOD[0], x, 69, 3, 6)
            b(hat[0], 258, 54, 34, 12, 5)
            b(hat[4], 260, 53, 29, 8, 4)
            b(hat[2], 264, 61, 30, 4, 2)
            for x in (257, 285):
                b("#f4b36b", x, 95, 9, 8, 4)
        for u in (8, 536):
            b(WOOD[0], u, 0, 7, 330)
        return p.transform.scale(self.im, (1100, 660))

    def mine(self):
        self.im.fill("#262038")
        pts = [(x // 2, y // 2) for x, y in MAPS["gruta"]["walkable_polygon"]]
        p.draw.polygon(self.im, "#705965", pts)
        p.draw.lines(self.im, "#705965", True, pts, 31)
        for j in range(1800):
            x = self.r.randrange(550)
            y = self.r.randrange(330)
            if self.im.get_at((x, y)).r == 112:
                self.box("#896d70", x, y, 5, 2)
            elif j % 5 == 0:
                self.rock(x, y, self.r.randint(10, 22), self.r.randint(6, 16))
        self.oval("#155071", 83, 225, 63, 45)
        self.oval("#238ca1", 83, 228, 58, 38)
        for x, y, w, h in MAPS["gruta"]["obstacles"]:
            self.rock(x // 2, y // 2, w // 2, h // 2)
        for x, y in [
            (45, 107),
            (96, 57),
            (185, 38),
            (406, 59),
            (490, 122),
            (450, 233),
            (185, 265),
            (108, 280),
        ]:
            for i in range(4):
                u = x + i * 6
                v = y + self.r.randint(-8, 6)
                p.draw.polygon(
                    self.im, "#3abacc", [(u - 5, v), (u, v - 23), (u + 5, v)]
                )
                self.line("#affdf5", u, v - 21, u + 3, v)
        for i, c in enumerate([WOOD[0], WOOD[3], WOOD[5]]):
            self.box(c, 260 + 3 * i, 30 + 4 * i, 34 - i * 6, 20 - i * 4, 4)
        self.box(WOOD[1], 260, 39, 34, 3)
        self.box("#ffdb5f", 274, 38, 6, 6)
        return p.transform.scale(self.im, (1100, 660))


def draw_maps():
    m = Art(((WEST + 3310) // 2, 974))
    m.land()
    m.village()
    m.woods()
    world = p.transform.scale(m.im, (WEST + 3310, 1948)).subsurface(
        (0, 0, WEST + 3310, 1947)
    )
    return world, Art((550, 330)).mine(), Art((550, 330)).room("clinic")


def rooms():
    d = MAPS_DIR / "pallet"
    d.mkdir(exist_ok=True)
    for i, key in enumerate(["lab", "home", "herbs", *PLACES]):
        p.image.save(Art((550, 330), i).room(key), d / (key + ".png"))


def furniture():
    d = MAPS_DIR / "pallet"
    for name, w, h in [
        ("praca_fountain", 100, 80),
        ("praca_lamp", 22, 55),
        ("interno_counter", 270, 52),
        ("cedro_signpost", 34, 44),
        ("cedro_stump", 46, 37),
        ("cedro_rock_se", 54, 35),
        ("bouquet", 40, 24),
    ]:
        m = Art((w, h))
        m.im = p.Surface((w, h), p.SRCALPHA)
        if name == "praca_fountain":
            for i, c in enumerate(
                [STONE[0], STONE[2], STONE[4], STONE[1], "#1d819b", "#5bd5ca"]
            ):
                m.oval(
                    c,
                    50,
                    54 - min(7, i * 3),
                    49 - max(0, i - 2) * 3,
                    25 - max(0, i - 2) * 3,
                )
            for i, c in enumerate([STONE[0], STONE[3], STONE[5]]):
                m.box(c, 40 + i * 3, 22, 20 - i * 6, 28)
            for i, c in enumerate([STONE[1], STONE[4], "#58cdd3"]):
                m.oval(c, 50, 22 - i * 3, 27 - i * 2, 9)
            for x in (30, 38, 57, 66):
                m.box("#a9fff4", x, 18, 3, 33)
                m.oval("#d2f5ec", x, 52, 6, 2)
            m.oval("#ffe1a2", 50, 9, 7, 7)
        elif name == "praca_lamp":
            m.lamp(11, 54)
        elif name == "interno_counter":
            m.box(WOOD[0], 0, 0, w, h, 7)
            for x in range(3, 265, 22):
                m.box(WOOD[3], x, 15, 20, 35, 3)
            for i in range(4):
                m.box(WOOD[4], 2, 2 + i * 5, w - 4, 4)
            for x in [22, 243]:
                m.box("#183449", x - 12, 0, 24, 17, 3)
                m.box("#6de1d1", x - 10, 1, 20, 10)
            for i, c in enumerate([WOOD[0], "#fff6da", "#c5343e"]):
                m.oval(c, 135, 33, 15 - i * 3, 15 - i * 3)
            m.box(WOOD[0], 123, 32, 24, 3)
            m.oval("#fff3c3", 135, 33, 4, 4)
        elif name == "cedro_signpost":
            m.post(13, 42, 39)
            m.box(WOOD[0], 0, 0, 34, 17, 3)
            m.box(WOOD[3], 1, 1, 32, 15, 2)
            for dy in (-4, 4):
                m.line("#ffedbc", 25, 8, 21, 8 + dy, 2)
            m.line("#ffedbc", 9, 8, 25, 8, 2)
        elif name == "cedro_stump":
            m.cask(23, 35)
        elif name == "bouquet":
            m.flowers(3, 23, 33, 13)
        else:
            m.rock(27, 23, 24, 12)
        p.image.save(p.transform.scale(m.im, (2 * w, 2 * h)), d / (name + ".png"))
