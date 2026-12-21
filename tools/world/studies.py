"""Pallet, west ward. Modular pixel pieces painted at two display pixels per unit."""

from math import sin
from random import Random
import numpy as np
import pygame as pg
from terrain import noise


def colors(s):
    return ["#" + c for c in s.split()]


WOOD = colors("31202a 54312c 824735 ae6940 d69759 f3c481")
STONE = colors("403941 665354 907974 b59983 e2c4a0 ffe2b0")
LEAVES = [
    colors("163334 164739 236040 43833b 72a739 a6c848 d6dc61"),
    colors("18383d 265444 39764b 5b9950 8ab64b b3d758 e5eb83"),
    colors("122f40 16494a 216557 328558 59a85b 93bf59 cddc73"),
]
ROOF = [
    colors("331f2c 662e30 963a31 bd4a31 df6435 f48d46"),
    colors("3e2926 754331 975931 c48539 e4ae50 fbd675"),
    colors("20273f 294160 305a7c 387897 519cbb 88cfda"),
]


def coast(x):
    return 385 + 10 * np.sin(x / 37) + 5 * np.cos(x / 18)


class Ward:
    def __init__(self, kind):
        self.k = kind
        self.im = pg.Surface((832, 688))
        self.r = Random(83)
        self.leaf = LEAVES[kind]
        self.ground()
        self.layout()

    def box(self, c, x, y, w, h, rad=0):
        pg.draw.rect(self.im, c, (x, y, w, h), border_radius=rad)

    def oval(self, c, x, y, w, h):
        pg.draw.ellipse(self.im, c, (x - w, y - h, w * 2, h * 2))

    def line(self, c, x, y, u, v, n=1):
        pg.draw.line(self.im, c, (x, y), (u, v), n)

    def shadow(self, x, y, w, h):
        self.shadows.blit(self.shade(w, h), (x - w, y - h))

    def shade(self, w, h):
        f = pg.Surface((2 * w, 2 * h), pg.SRCALPHA)
        pg.draw.ellipse(f, (21, 28, 49, 92), f.get_rect())
        return f

    def ground(self):
        k = self.k
        x, y = np.indices(self.im.get_size())
        n = noise(x, y, 22, 17) + 0.45 * noise(x, y, 6, 4) + 0.23 * noise(x, y, 2, 32)
        edge = n * [3, 7, 2][k] + noise(x, y, 3, 13) * 2
        d = np.minimum(abs(y - 260 - ([2, 5, 0][k]) * np.sin(x / 41)), abs(x - 490))
        d = np.minimum(d, np.maximum(abs(x - 280) + 10, abs(y - 232) - 15))
        dist = y - coast(x) + edge
        base = np.array([[118, 157, 63], [145, 182, 79], [103, 173, 99]][k], float)
        grass = base + (n * 2).round()[..., None] * [7, 7, 2]
        road = d + edge < 26
        ground = grass.copy()
        ground[road] = np.array(
            [[166, 129, 91], [219, 170, 99], [186, 153, 115]][k]
        ) + np.round(n[road, None] * 2) * [4, 5, 4]
        sand = dist > -23
        ground[sand] = [230, 191, 127] + np.round(n[sand, None] * 2) * [4, 5, 5]
        water = dist >= 0
        sea = np.clip((dist / 24).astype(int), 0, 6)
        ground[water] = [74, 193, 181] - sea[water, None] * [10, 15, 8]
        ground[(dist > 0) & (dist < 2)] = [221, 249, 209]
        pg.surfarray.blit_array(self.im, ground.astype("uint8"))
        b = self.box
        r = self.r
        for _ in range(9500):
            i = r.randrange(832)
            j = r.randrange(688)
            if water[i, j]:
                if j % 3 == 0 and j < 514:
                    b(r.choice(["#59bdb8", "#84d9c4"]), i, j, r.randint(2, 10), 1)
            elif sand[i, j] or road[i, j]:
                b(r.choice(["#b88857", "#f2ce86", "#cc995d"]), i, j, r.randint(1, 4), 1)
            else:
                shade = r.choice([self.leaf[3], self.leaf[5], self.leaf[4]])
                b(shade, i, j, 3, 1)
                if r.random() < 0.4:
                    self.line(shade, i, j, i - 1, j - 2)
                    b(shade, i + 2, j - 3, 1, 3)
        if k != 1:
            w, h = [(12, 8), (0, 0), (19, 12)][k]
            for j in range(0, 360, h):
                for i in range(-w + (j // h % 2) * (w // 2), 832, w):
                    a = max(0, min(831, i + w // 2))
                    if d[a, j + h // 2] + edge[a, j + h // 2] > 23 or (
                        k == 0 and r.random() < 0.08
                    ):
                        continue
                    m = r.randrange(3)
                    pal = (
                        colors("806350 ab8d72 b39576 bea17e d4b38c e4c699")
                        if not k
                        else colors("9d7964 d2b590 d6be99 dec9a5 e8d4aa f9e1b8")
                    )
                    b(pal[0], i, j, w, h, 3)
                    b(pal[4], i, j, w - 1, h - 2, 2)
                    b(pal[m + 1], i + 1, j + 1, w - 2, h - 3, 2)
                    b(pal[5], i + 2, j, r.randint(2, 6), 1)
        self.shadows = pg.Surface(self.im.get_size(), pg.SRCALPHA)

    def post(self, x, y, h=23):
        b = self.box
        for dx, c, w in [(0, 0, 9), (1, 2, 7), (2, 4, 3), (5, 3, 1)]:
            b(WOOD[c], x + dx, y - h, w, h)
        b(WOOD[1], x, y - h, 9, 6, 2)
        b(WOOD[5], x + 1, y - h, 7, 4, 2)
        b(WOOD[3], x + 3, y - h + 1, 3, 2)
        b(WOOD[1], x + 1, y - 5, 7, 2)

    def fence(self, x, y, count):
        for i in range(count):
            u = x + 24 * i
            if self.k == 2:
                for j in range(2):
                    self.box(STONE[1], u, y - 10 - j * 8, 24, 10, 2)
                    self.box(STONE[4 - j], u + 1, y - 10 - j * 8, 22, 7, 2)
                    self.box(STONE[5], u + 2, y - 10 - j * 8, 21, 2)
            else:
                for dy in (8, 17):
                    self.box(WOOD[0], u, y - dy, 27, 7)
                    self.box(WOOD[3], u, y - dy + 1, 26, 4)
                    self.line(WOOD[5], u, y - dy + 1, u + 25, y - dy + 1)
        for i in range(count + 1):
            self.post(x + i * 24, y, 24 + i % 2)

    def crown(self, x, y, w, h, flower=False):
        r = self.r
        p = self.leaf
        self.oval(p[0], x, y, w, h)
        for i in range(4):
            self.oval(
                p[i + 1], x - i, y - i * h // 5, w - i * w // 7 - 1, h - i * h // 6 - 1
            )
        for _ in range(w * h // 2):
            u = r.randint(-w, w)
            v = r.randint(-h, h)
            if (u / w) ** 2 + (v / h) ** 2 > 0.92:
                continue
            m = max(1, min(6, round(3.7 - 2 * v / h - u / w + r.uniform(-1.2, 1.2))))
            self.box(p[m], x + u, y + v, r.randint(2, 5), r.choice([1, 2, 3]), 1)
            if flower and r.random() < 0.028:
                self.oval("#952936", x + u, y + v, 3, 3)
                self.box("#ff6953", x + u - 2, y + v - 2, 4, 3, 1)
                self.box("#ffdb87", x + u - 1, y + v - 2, 1, 1)

    def tree(self, x, y):
        p = self.leaf
        k = self.k
        self.oval(p[2], x + 8, y, 25, 7)
        for i in [-1, 1]:
            self.line(WOOD[0], x, y - 28, x + i * 14, y, 7)
            self.line(WOOD[3], x, y - 25, x + i * 14, y - 2, 3)
        for dx, c, w in [(-8, 0, 17), (-7, 2, 12), (-5, 4, 3), (-1, 3, 3)]:
            self.box(WOOD[c], x + dx, y - 66, w, 64)
        if k == 2:
            for i in range(6):
                self.crown(x, y - 30 - i * 15, 21 - i * 3, 21)
        else:
            for u, v, w in [
                (0, 41, 32),
                (21, 52, 22),
                (-21, 49, 22),
                (10, 69, 25),
                (-14, 68, 22),
                (0, 84, 21),
            ]:
                self.crown(x + u, y - v, w, w - 2, k == 1 and y > 145)

    def window(self, x, y):
        b = self.box
        b(WOOD[0], x - 2, y - 2, 28, 34, 3)
        for i in range(2):
            for j in range(2):
                a = x + 13 * i
                d = y + 15 * j
                b("#37617a", a, d, 11, 13)
                b("#77b0b2", a, d + 4, 11, 9)
                self.line("#c9e6d8", a, d + 10, a + 7, d + 3, 2)
                b("#ffdca0", a, d + 10, 11, 3)
        for i in [-10, 26]:
            b(WOOD[0], x + i, y, 8, 31)
            b(ROOF[self.k][3], x + i + 1, y + 1, 6, 29)
            for j in range(4, 30, 5):
                b(ROOF[self.k][1], x + i + 1, y + j, 6, 2)
        b(WOOD[1], x - 6, y + 30, 36, 9)
        b(WOOD[4], x - 6, y + 31, 36, 3)
        self.flowers(x - 4, y + 31, 34, 14)

    def flowers(self, x, y, w, count):
        r = self.r
        for _ in range(count):
            u = x + r.randrange(w)
            v = y - r.randrange(6)
            self.line(self.leaf[1], u, v, u, v - 6, 2)
            self.oval(self.leaf[3], u - 2, v - 2, 3, 2)
            self.oval(
                r.choice(
                    ["#fff3c5", "#ffbe40", "#ed5053"]
                    if self.k != 2
                    else ["#f8f2ff", "#956eda", "#c1acfa"]
                ),
                u,
                v - 6,
                3,
                2,
            )
            self.box("#ffbc3e", u, v - 7, 1, 2)

    def house(self, x, y, shop=False):
        b = self.box
        l = self.line
        k = self.k
        r = self.r
        w = 79
        pal = ROOF[k]
        wall = ["#ebc481", "#f7da92", "#fff1cd"][k]
        b(WOOD[0], x - w, y - 89, 158, 90)
        b(wall, x - w + 3, y - 83, 152, 74)
        for u in range(-78, 77, 13):
            for j in (0, 7):
                b(STONE[1], x + u, y - 14 + j, 13, 7)
                b(STONE[r.randint(2, 4)], x + u + 1, y - 14 + j, 12, 5, 1)
        for u in ((-77, -26, 20, 70) if k != 2 else (-77, 70)):
            b(WOOD[1], x + u, y - 75, 8, 62)
            b(WOOD[3], x + u + 1, y - 68, 3, 54)
        for i in (-1, 1):
            if not k:
                l(WOOD[2], x + i * 23, y - 37, x + i * 49, y - 74, 6)
            if k == 2:
                self.oval(STONE[3], x + 49 * i, y - 50, 17, 12)
                self.oval(STONE[1], x + 49 * i, y - 50, 14, 10)
                self.oval("#69b6c4", x + 49 * i, y - 50, 10, 8)
            if shop:
                u = x + 49 * i - 19
                b(WOOD[0], u, y - 54, 38, 40)
                for j in range(4):
                    b(WOOD[3], u + 1, y - 19 - j * 4, 36, 3)
                    for t in range(6):
                        self.oval(
                            ["#f3bd36", "#99be4d", "#d84e34"][(j + t // 3) % 3],
                            u + 5 + t * 6,
                            y - 34 - 4 * j,
                            3,
                            3,
                        )
            else:
                self.window(x + 49 * i - 12, y - 54)
        for j in range(4):
            b(STONE[1], x - 22 - j * 2, y - 9 + j * 5, 44 + j * 4, 6, 2)
            b(STONE[4], x - 21 - j * 2, y - 9 + j * 5, 42 + j * 4, 3, 1)
        for j, c in enumerate([0, 3, 1]):
            b(
                WOOD[c],
                x - 19 + j * 2,
                y - 56 + j * 2,
                38 - 4 * j,
                48 - j * 2,
                13 - j * 2,
            )
        for i in range(-2, 3):
            b(WOOD[2 + (i % 2)], x + 5 * i - 2, y - 41, 4, 32)
        for i in (14, 33):
            b(WOOD[0], x - 13, y - i, 26, 3)
        self.oval(WOOD[5], x + 8, y - 23, 2, 2)
        b("#402933", x - 7, y - 48, 14, 12, 3)
        b("#ffc95d", x - 5, y - 46, 10, 8, 3)
        # Masonry chimney and overhanging courses.
        if not shop:
            b(STONE[0], x - 57, y - 147, 21, 53)
        for j in range(0 if shop else 8):
            b(STONE[3], x - 55, y - 145 + j * 6, 15, 5)
            b(STONE[1], x - 51 + (j % 2) * 7, y - 145 + j * 6, 2, 5)
        if not shop:
            b(STONE[0], x - 60, y - 150, 26, 8)
        if not shop:
            b(STONE[4], x - 59, y - 149, 23, 4)
        b(WOOD[1], x - 81, y - 78, 162, 17)
        for j in range(7 if shop else 10):
            v = y - 75 - 6 * j
            a = 90 - j * [1, 4, 3][k]
            b(pal[0], x - a - 2, v - 3, 2 * a + 4, 10)
            for u in range(-a, a, 9):
                width = min(9, a - u)
                b(pal[1], x + u, v - 2, width, 8, 2)
                b(pal[r.choice([2, 3, 3, 4])], x + u, v - 2, width - 1, 6, 1)
                if k == 1:
                    for z in range(4):
                        b(
                            pal[r.randint(3, 4)],
                            x + u + z * 2,
                            v - 2,
                            1,
                            r.randint(7, 9),
                        )
                else:
                    b(pal[5], x + u, v + 2, max(1, width - 3), 1)
        b(pal[1], x - a - 3, v - 7, 2 * a + 6, 8, 3)
        b(pal[5], x - a - 1, v - 6, 2 * a + 2, 3)
        if k == 0 and not shop:
            for j in range(38):
                b(WOOD[1], x - j, y - 105 + j, j * 2 + 1, 1)
                if j > 7:
                    b(wall, x - j + 7, y - 105 + j, j * 2 - 13, 1)
            for i in (-1, 1):
                l(pal[0], x, y - 107, x + i * 40, y - 67, 7)
                l(pal[4], x, y - 109, x + i * 40, y - 69, 3)
            b(WOOD[1], x - 36, y - 70, 72, 6)
        for color, radius in [(WOOD[0], 12), (WOOD[5], 10), ("#f7e5be", 8)]:
            pg.draw.circle(self.im, color, (x, y - 81), radius)
        pg.draw.circle(
            self.im, "#cf3834", (x, y - 81), 8, draw_top_left=True, draw_top_right=True
        )
        b(WOOD[0], x - 8, y - 82, 17, 3)
        pg.draw.circle(self.im, WOOD[0], (x, y - 81), 4)
        pg.draw.circle(self.im, "#fff3d0", (x, y - 81), 2)
        if shop:
            for i in range(14):
                b(WOOD[1], x - 84 + 12 * i, y - 66, 12, 24, 3)
                b(["#fff0ba", "#c6343b"][i % 2], x - 84 + 12 * i, y - 66, 12, 21, 3)
                b(["#ecd294", "#ee6550"][i % 2], x - 84 + 12 * i, y - 63, 12, 11)

    def layout(self):
        b = self.box
        r = self.r
        trees = [
            (i, r.randrange(65, 123)) for i in range(0, 856, 54) if abs(i - 490) > 63
        ] + [
            (47, 190),
            (114, 204),
            (416, 175),
            (568, 181),
            (798, 206),
            (67, 345),
            (175, 351),
            (759, 353),
            (710, 333),
        ]
        for x, y in trees:
            self.shadow(x + 18, y, 37, 13)
        for x in (280, 673):
            pg.draw.polygon(
                self.shadows,
                (26, 28, 46, 91),
                [
                    (x - 79, 206),
                    (x - 72, 218),
                    (x + 100, 218),
                    (x + 116, 150),
                    (x + 64, 116),
                ],
            )
        for x, y, n in [
            (83, 222, 6),
            (337, 220, 4),
            (558, 223, 3),
            (224, 332, 6),
            (575, 330, 4),
        ]:
            for i in range(n):
                self.shadow(x + 17 + i * 24, y, 18, 4)
        self.im.blit(self.shadows, (0, 0))
        for x, y in trees:
            if y < 190:
                self.tree(x, y)
        self.house(280, 207)
        self.house(673, 207, True)
        for x, y, n in [
            (83, 222, 6),
            (337, 220, 4),
            (558, 223, 3),
            (224, 332, 6),
            (575, 330, 4),
        ]:
            self.fence(x, y, n)
            self.flowers(x + 4, y + 7, n * 24, 15)
        for x, y in trees:
            if y >= 190:
                self.tree(x, y)
        for x, y in [
            (147, 221),
            (172, 224),
            (390, 228),
            (410, 221),
            (587, 227),
            (723, 225),
            (214, 345),
            (363, 334),
            (575, 336),
            (687, 332),
        ]:
            self.crown(x, y, 15, 11, True)
        # Direction post at the bend.
        self.post(431, 332, 46)
        for j in range(2):
            board_y = 290 + 13 * j
            for z, c in enumerate([WOOD[0], WOOD[4], WOOD[3]]):
                u = 412 + z
                v = board_y + z
                b(c, u, v, 44 - 2 * z, 13 - 2 * z, 2)
            u = 434
            v = board_y + 6
            self.line("#ffe9ac", u - 9, v, u + 9, v, 2)
            for i in [-1, 1]:
                self.line(
                    "#ffe9ac", u + (1 - 2 * j) * 9, v, u + (1 - 2 * j) * 5, v + 4 * i, 2
                )
        self.flowers(414, 337, 27, 6)
        # Pier
        for x in (463, 509):
            b(WOOD[0], x, 356, 9, 159)
        for j in range(14):
            y = 355 + 11 * j
            b(WOOD[0], 455, y, 70, 13, 1)
            b(WOOD[3], 456, y, 68, 10, 1)
            b(WOOD[4], 456, y, 68, 2)
            for _ in range(5):
                b(
                    r.choice(WOOD[2:5]),
                    r.randint(456, 506),
                    y + r.randint(2, 8),
                    r.randint(5, 17),
                    1,
                )
            for x in (462, 516):
                b(WOOD[1], x, y + 4, 2, 2)
        for x in (451, 520):
            for j in range(4):
                self.post(x, 373 + j * 47, 22)
                b("#e7c57c", x, 360 + j * 47, 9, 3)
        for x in [117, 259, 370, 573, 641, 737]:
            for i in range(5):
                u = x + r.randint(-17, 17)
                v = int(coast(u)) + r.randint(-8, 8)
                w = r.randint(4, 12)
                for j in range(3):
                    self.oval(STONE[1 + j], u - j, v - j * 2, w - j, w // 2)
