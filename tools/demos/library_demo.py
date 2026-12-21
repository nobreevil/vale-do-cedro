"""Art direction lab. Draw a continuous sample and light it at different hours."""

import sys
from pathlib import Path
from random import Random
from math import sin, cos
import pygame as pg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from world.terrain import paint, road, river
from vale.world.library import layers, prop, rapids, Current
from vale.engine.render import draw_group
from vale.gameplay.combat import light
from vale.ui import design as ux

V = pg.Vector2
W, H = 3600, 800


class Garden:
    def __init__(self):
        rand = Random(36)
        self.floor = pg.Surface((W, H))
        self.objects = []
        self.lights = []
        self.bridge = None
        self.fall = None
        for x in range(0, W, 320):
            for y in range(0, H, 320):
                rect = pg.Rect(x, y, 320, 320).clip(self.floor.get_rect())
                self.floor.blit(
                    paint(
                        rect,
                        [
                            (0, "campina"),
                            (1190, "bosque"),
                            (1640, "floresta"),
                            (2140, "pântano"),
                            (2420, "campina"),
                        ],
                    ),
                    rect,
                )

        def add(name, x, y, z=100, mirror=False):
            obj = prop(name, (x, y), z, mirror)
            self.objects.extend(layers(name,obj))
            if name == "lantern":
                self.lights.append(V(x + 19, y - 81))
            if name == "falls":
                self.fall = (x, y)
            if name == "bridge":
                self.bridge = obj

        for y in (84, 178, 803, 912):
            x = -20
            while x < W + 100:
                kind = rand.choice(
                    ["oak", "maple", "apple"]
                    if x < 1200
                    else (
                        ["oak", "fir", "fir", "maple"]
                        if x < 2300
                        else ["oak", "maple", "oak"]
                    )
                )
                add(
                    kind,
                    x,
                    y + rand.randint(-38, 42),
                    rand.randrange(83, 120),
                    bool(rand.randrange(2)),
                )
                x += rand.randrange(95, 170)
        for _ in range(530):
            x = rand.randrange(W)
            y = rand.randrange(100, 820)
            if abs(x - river(y)) < 104 or abs(y - road(x)) < 80:
                continue
            name = rand.choice(
                ["fern", "sunflowers", "fern", "hydrangea"]
                if x < 1200
                else ["fern", "moss", "fern"]
            )
            add(name, x, y, rand.randint(31, 73), bool(rand.randrange(2)))
        for x in (20, 114, 211, 315, 410, 506, 606, 698, 805, 921, 1007):
            add("fence", x, 362 + round(8 * sin(x * 0.01)), 98)
        for x in (118, 343, 508, 711, 908):
            add("apple", x, 319, rand.randint(91, 111), x % 2 == 0)
        add("mill", 677, 376, 93)
        for x, y in [(280, 409), (375, 396), (460, 423)]:
            add("hives", x, y, 78)
        add("cart", 916, 395)
        add("hay", 814, 403)
        add("sign", 1018, 464)
        add("oak", 105, 631)
        for x in (382, 640, 800, 1011):
            add("sunflowers", x, 650, 106)
        add("maple", 1152, 340)
        for x in (1330, 1530, 1930, 2110):
            add("cliff", x, 277, 110, x > 1800)
        add("falls", 1743, 320, 116)
        for y in range(295, 810, 36):
            if 356 < y < 556:
                continue
            for dx in (-1, 1):
                x = river(y) + dx * rand.randint(97, 126)
                add(
                    rand.choice(["moss", "reeds", "reeds"]),
                    x,
                    y,
                    rand.randint(72, 121),
                    dx == 1,
                )
        add("willow", 1515, 384, 91)
        add("fir", 1320, 396, 104)
        for y in range(300, 795, 22):
            if 393 < y < 517:
                continue
            for sign in [-1, 1]:
                x = river(y) + sign * rand.randint(85, 108)
                add(
                    rand.choice(["moss", "reeds", "fern"]),
                    x,
                    y,
                    rand.randrange(32, 61),
                    sign < 0,
                )
        add("bridge", 1750, 530, 115)
        add("willow", 1972, 362)
        add("sign", 1948, 405)
        add("willow", 2074, 712, 114)
        add("fir", 1343, 698, 113)
        add("tower", 2278, 346)
        add("cottage", 2583, 387)
        add("well", 2784, 400, 90)
        add("apothecary", 3026, 372)
        add("market", 3342, 352, 109)
        add("barrels", 3182, 367)
        add("bench", 2640, 626)
        add("cart", 3163, 599)
        add("apple", 3357, 677)
        for x, y in [
            (173, 427),
            (1094, 400),
            (1570, 421),
            (2013, 437),
            (2392, 411),
            (2860, 428),
            (3204, 422),
            (2800, 630),
            (3441, 592),
        ]:
            add("lantern", x, y)
        for x in (2370, 2466, 2510, 2933, 3026, 3400, 3475):
            add("hydrangea", x, 390, rand.randint(71, 122))
        self.objects.sort(key=lambda item: item[2])
        self.current = Current(river, 294, 800, 64, self.bridge)

    def draw(self, s, x, t, night=0, actors=()):
        cam = V(round(x), 76)
        s.blit(self.floor, -cam)
        visible = [
            (a, q - cam, z - cam.y)
            for a, q, z in self.objects
            if q.x - cam.x < 1100 and q.x + a.get_width() > cam.x
        ]
        if 460 < x < 2000:
            self.current.draw(s, cam, t)
        images = [(q - cam, actor.pose(t)[0], actor) for q, actor in actors]
        draw_group(s, images, props=visible)
        if 480 < x < 1900:
            rapids(s, V(self.fall) - cam, t, 325)
        if night:
            s.fill(
                tuple(round(255 - night * v) for v in (159, 133, 72)),
                special_flags=pg.BLEND_RGB_MULT,
            )
            for pt in self.lights + [V(2580, 317), V(3006, 282), V(3352, 305)]:
                light(
                    s,
                    pt - cam,
                    156,
                    (255, 143, 47),
                    night * (0.91 + 0.07 * sin(t * 4 + pt.x)),
                )
        for i in range(45):
            xx = (i * 593 + t * 15) % 1200 - 50
            yy = (i * 233 + 12 * sin(t * 1.5 + i)) % 660
            if sin(4 * i + t) > 0:
                pg.draw.circle(s, (253, 227, 112), (xx, yy), 1 + i % 2)


if __name__ == "__main__":
    pg.init()
    s = pg.display.set_mode((1100, 660))
    world = Garden()
    for i, x in enumerate([0, 1190, 2470, 2470]):
        world.draw(s, x, 2, int(i == 3))
        pg.image.save(s, f"/tmp/lab{i}.png")


def walk_y(x):
    u = max(0, 1 - ((x - 1750) / 152) ** 2)
    return float(road(x)) * (1 - u) + (456 - 28 * u) * u


def biome(key, other, trees, ground):
    r = Random(14)
    s = pg.Surface((1460, 660))
    for x in range(0, 1460, 320):
        rect = pg.Rect(x, 0, 320, 660).clip(s.get_rect())
        s.blit(
            paint(
                rect,
                [(0, key), (740, other)],
                seed=55,
                path=lambda x: road(x) - 85,
                stream=None,
            ),
            rect,
        )
    props = []
    for y in (105, 289, 753):
        for x in range(0, 1590, 167):
            names = trees[int(x > 708)]
            name = names[(x // 167 + y // 50) % len(names)]
            props.append(
                prop(
                    name,
                    (x + r.randint(-38, 38), y + r.randint(-50, 28)),
                    r.randrange(94, 137),
                    bool(r.randrange(2)),
                )
            )
    for _ in range(70):
        x = r.randrange(1460)
        y = r.randrange(218, 707)
        if abs(y - road(x) + 85) < 77:
            continue
        props.append(prop(r.choice(ground[int(x > 708)]), (x, y), r.randrange(27, 85)))
    draw_group(s, [], props=props)
    if key == "vulcão":
        for art, pos, z in props:
            if z > 355:
                continue
            tint = (242, 78, 16) if pos.x < 660 else (129, 38, 185)
            light(s, pos + V(70, 98), 100, tint, 0.34)
    return s


def demo(s, cue, write, bed):
    from vale.engine.motion import Motion
    from vale.actors.actors import RIGS
    from scipy.io.wavfile import read
    import numpy as np
    from vale.paths import AUDIO_DIR

    audio = np.resize(read(AUDIO_DIR / "cascata.wav")[1], len(bed)).astype(float)
    world = Garden()
    actors = [
        (V(x, walk_y(x)), Motion(RIGS[name], 0, seed=i + 7))
        for i, (x, name) in enumerate([(190, "trainer"), (110, "pikachu")])
    ]

    def caption(title):
        ux.card(s, 22, 19, 438, 69, ux.INK, 15, 234)
        ux.label(
            s,
            42,
            39,
            "1.5    /    BIBLIOTECA VISUAL    •    CENA DE TESTE",
            14,
            ux.JADE,
            "midleft",
            True,
        )
        ux.label(s, 42, 65, title, 21, ux.PAPER, "midleft", True)

    for i in range(900):
        t = i / 30
        for k, (q, actor) in enumerate(actors):
            x = min(2980 - k * 80, q.x + 3.58)
            d = V(x, walk_y(x)) - q
            actor.move(q, d, 1 / 30, lambda q: True, d.length())
            actor.react(1 / 30)
        x = actors[0][0].x
        night = min(1, max(0, (t - 23) / 4))
        world.draw(s, max(0, min(x - 520, 2500)), t, night, actors)
        caption(
            "Pomar, colmeias e moinho"
            if x < 1130
            else (
                "Barrancos, queda d’água e correnteza"
                if x < 2210
                else (
                    "Vila • luz de fim de tarde"
                    if night < 0.5
                    else "Vila • iluminação noturna"
                )
            )
        )
        sl = slice(i * 1470, (i + 1) * 1470)
        bed[sl] += audio[sl, None] * 0.46 * max(0, 1 - abs(x - 1750) / 550)
        write()
    for title, params in [
        (
            "Vegetação costeira e mata fechada",
            (
                "praia",
                "selva",
                (["palm", "palm", "wreck"], ["jungle", "oak", "arch"]),
                (["moss", "grass", "log"], ["fern", "hydrangea", "column"]),
            ),
        ),
        (
            "Montanha e floresta de neve",
            (
                "montanha",
                "geleira",
                (["fir", "cliff", "fir"], ["snowfir", "glacier", "winteroak"]),
                (["moss", "grass"], ["snowrock", "ice"]),
            ),
        ),
        (
            "Encosta vulcânica e rocha escura",
            (
                "vulcão",
                "gruta",
                (["mesa", "basalt", "ash"], ["basalt", "geode", "basalt"]),
                (["lava", "vent", "basalt"], ["fungi", "geode"]),
            ),
        ),
    ]:
        bg = biome(*params)
        for j in range(116):
            s.blit(bg, (-3 * j, 0))
            caption(title)
            write()
