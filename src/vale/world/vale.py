"""Novo Vale. Cada célula mede 64 px. Origem no canto NO da planta do pack."""

from functools import lru_cache
from random import Random
from math import floor, sin
from collections import defaultdict
import pygame as pg
from pygame import Vector2 as V
from vale.paths import MAPS_DIR, DATA_DIR

ROOT = MAPS_DIR / "vale"
ORIGIN = V(-16000, 5120)
SIZE = 64


def point(x, y):
    return ORIGIN + V(x, y) * SIZE


def cell(pos):
    x, y = (pos - ORIGIN) / SIZE
    return floor(x + 0.5), floor(y + 0.5)


def here(pos):
    return pos.x < -8000


# Porta, fachada, largura. As coordenadas indicam o pé da fachada.
BUILDINGS = {
    "home": (5, 12, 98, 258),
    "care": (16, 10, 92, 345),
    "shop": (23, 13, 94, 288),
    "lab": (22, 25, 96, 330),
    "herbs": (5, 22, 102, 260),
    "inn": (11, 25, 100, 250),
    "tailor": (-4, 12, 104, 254),
    "mill": (-11, 12, 100, 259),
    "baker": (-4, 21, 98, 256),
    "school": (-11, 21, 96, 306),
    "archive": (-18, 12, 102, 271),
    "beacon": (-18, 26, 104, 260),
    "net": (-10, 28, 100, 241),
    "wharf": (-3, 28, 102, 245),
    "guild": (5, 30, 104, 265),
    "vr_guard": (39, -18, 104, 254),
    "vr_forge": (32, -18, 100, 260),
    "vr_dojo": (47, -18, 142, 321),
    "vr_bees": (54, -18, 102, 247),
    "vr_inn": (32, -9, 98, 253),
    "vr_care": (39, -9, 92, 342),
    "vr_shop": (47, -9, 94, 279),
    "vr_garden": (54, -9, 102, 241),
    "pw_museum": (12, -65, 96, 373),
    "pw_mason": (4, -65, 100, 282),
    "pw_care": (6, -56, 92, 318),
    "pw_shop": (18, -56, 94, 280),
    "gym": (20, -65, 142, 354),
}
HUNTS = dict(
    campina=(14, 27),
    pomar=(18, 29),
    capim=(-17, 20),
    margem=(24, 30),
    cristais=(78, 10),
    galeria=(85, 15),
    r1_campo=(41, 7),
    r1_capim=(42, 22),
    r2_folhas=(39, -26),
    r2_moita=(48, -26),
    vf_casulo=(32, -33),
    vf_flores=(21, -33),
    vf_ninho=(30, -42),
    vf_colmeia=(19, -41),
    pw_pedra=(8, -48),
    pw_areia=(18, -49),
)
SPECIAL = dict(
    gym_out=(81.5, -8, "Voltar a Pewter"),
    leader=(81, -27, "Líder do ginásio"),
    guide=(14.75, 15, "Guia de Pallet"),
    ranger=(51, 15, "Treinador da rota"),
    scout=(44.5, -13, "Guarda de Viridian"),
    miner=(13, -58, "Mineiro"),
    angler=(-7, 31, "Pescador"),
    cave_in=(57, 9, "Entrar na gruta"),
    cave_out=(81, 22, "Voltar à Rota 1"),
    chest=(81, 5, "Estojo da Lia"),
    well=(13, 19, "Poço da praça"),
    hive=(2, 25, "Colmeias"),
    wreck=(-14, 31, "Barco encalhado"),
    harbor=(9, 35, "Píer dos pescadores"),
)
TITLES = dict(
    care="Centro Pokémon de Pallet", shop="Poké Mart de Pallet", gym="Ginásio de Pewter"
)
CITIES = [
    ("Pallet", "care", "shop"),
    ("Viridian", "vr_care", "vr_shop"),
    ("Pewter", "pw_care", "pw_shop"),
]


def door(key):
    return point(*BUILDINGS[key][:2]) + V(0, 39)


def nearest(pos):
    if cell(pos)[0] > 68:
        return CITIES[2] if cell(pos)[1] < 0 else CITIES[0]
    return min(CITIES, key=lambda c: pos.distance_squared_to(door(c[1])))


def region(pos):
    x, y = cell(pos)
    if x > 68:
        return "Ginásio de Pewter" if y < 0 else "Gruta dos Cristais"
    if y < -51:
        return "Pewter"
    if y < -44:
        return "Encostas da Rota 2"
    if y < -29:
        return "Floresta de Viridian"
    if y < -23:
        return "Rota 2"
    if y < -1 and x >= 28:
        return "Viridian"
    if x >= 37:
        return "Rota 1"
    if y >= 30:
        return "Costa de Pallet"
    return "Pallet"


def patrol_route(x, y):
    return [
        tuple(point(x + dx, y + dy))
        for dx, dy in [(0, 0), (1, 0), (1, 1), (-1, 1), (-1, 0)]
    ]


def arrive(g, pos):
    g.footsteps = []
    g.target_locked = False
    if g.spawns.selected:
        g.spawns.release(g)
    g.pos = pos.copy()
    g.pet = g.pos + V(52, 6)
    g.goal = None
    g._cam_pos = g._cam_target()
    g.world_state = g.observers.snapshot(g)


def start(g):
    from vale.gameplay.spawns import SpawnManager
    from vale.world import east

    specs = [
        dict(s, route=patrol_route(*HUNTS[s["id"]]))
        for k in ("trilha_cedro", "queda", "gruta", "woodlands")
        for s in east.MAPS[k]["extra_spawns"]
    ]
    g.spawns = SpawnManager(specs, g.roll)
    g.route = [V(p) for p in patrol_route(53, 20)]
    g.initial_route = g.route.copy()
    g.foe = g.route[-1].copy()
    g.ai = g.primary_ai(g.foe)
    g.spawns.restore(g)
    arrive(g, point(16, 13))
    g.msg(
        "Pallet   •   Centro ao norte, laboratório ao sul e Rota 1 pela ponte a leste"
    )


@lru_cache(None)
def sprite(i, w):
    a = pg.image.load(ROOT / f"{i}.png").convert_alpha()
    return pg.transform.scale(a, (w, round(w * a.height / a.width)))


class Valley:
    def __init__(self):
        self.tiles = {}
        self.props = defaultdict(list)
        self.block = defaultdict(list)
        self.rng = Random(704)
        self.layout()
        self.decorate()

    def box(self, x, y, w, h, t):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.tiles[i, j] = t

    def road(self, *pts, width=1, t=":"):
        for (x, y), (a, b) in zip(pts, pts[1:]):
            n = max(abs(x - a), abs(y - b), 1)
            for j in range(n + 1):
                i = round(x + (a - x) * j / n)
                k = round(y + (b - y) * j / n)
                self.box(i - width, k - width, 2 * width + 1, 2 * width + 1, t)

    def layout(self):
        # A margem acompanha o lago da planta. O braço oeste se abre para o mar.
        for y in range(-6, 38):
            for x in range(-23, 63):
                edge = 33 + round(1.4 * sin(x * 0.37))
                self.tiles[x, y] = "~" if y > edge else "s" if y >= edge - 1 else "."
        for y, row in enumerate((DATA_DIR / "vale_pilot.txt").read_text().splitlines()):
            for x, t in enumerate(row):
                self.tiles[x, y] = t
        self.box(26, 32, 10, 6, "~")
        self.box(26, -6, 11, 6, "~")
        self.road((-19, 16), (11, 16), t="+")
        self.road((-15, 16), (-15, 29), (9, 29), (9, 32))
        self.box(8, 32, 3, 5, "=")
        self.road((9, 16), (9, 20), (16, 20), (16, 26), t="+")
        self.road((51, 16), (57, 16), (57, 10))
        self.road((43, 16), (43, -6))
        self.box(28, -24, 32, 23, ".")
        self.road((43, -5), (43, -25), t="+")
        for y in (-16, -6):
            self.road((31, y), (55, y), t="+")
        self.box(35, -31, 18, 7, ".")
        self.box(14, -45, 24, 18, "f")
        self.box(6, -52, 16, 10, "r")
        self.box(-1, -71, 28, 20, "r")
        self.road(
            (43, -23),
            (43, -29),
            (35, -29),
            (32, -36),
            (24, -36),
            (24, -39),
            (13, -44),
            (13, -54),
        )
        for y in (-63, -54):
            self.road((3, y), (21, y), t="+")
        self.road((12, -63), (12, -54), t="+")
        for key, (x, y, _, _) in BUILDINGS.items():
            self.box(x - 1, y, 3, 3, "+")
        for x, y in HUNTS.values():
            if x < 68:
                self.box(x - 2, y - 1, 5, 4, "*" if y > -44 else "r")
        # Arena 20 × 24 da planta do ginásio, com entrada dupla ao sul.
        self.box(73, -30, 18, 22, "+")
        self.box(81, -8, 2, 1, "H")
        self.box(72, 3, 19, 21, "c")
        self.box(72, 3, 19, 2, "#")
        for x, y in [(75, 13), (82, 11), (87, 8), (77, 18), (87, 19)]:
            self.box(x, y, 3, 2, "#")
        for c in self.tiles:
            if c[0] > 68 and self.tiles[c] == "#":
                self.tiles[c] = "R"
        self.box(27, 15, 10, 3, "=")
        self.box(26, 15, 1, 3, "s")
        self.box(37, 15, 1, 3, "s")
        self.box(47, 15, 5, 3, ":")

    def add(self, x, y, i, w, solid=0):
        pos = point(x, y)
        self.props[cell(pos)].append((i, w, pos))
        if solid:
            rect = pg.Rect(0, 0, int(w * 0.84), solid)
            rect.midbottom = pos
            for j in range(floor(y - solid / 64) - 1, round(y) + 2):
                for k in range(floor(x - w / 128) - 1, round(x + w / 128) + 2):
                    self.block[k, j].append(rect)

    def free(self, pos):
        c = cell(pos)
        return self.tiles.get(c) in (
            ".",
            "f",
            "r",
            "s",
            "+",
            ":",
            "*",
            "=",
            "H",
            "c",
        ) and not any(r.collidepoint(pos) for r in self.block.get(c, ()))

    def decorate(self):
        r = self.rng
        for key, (x, y, i, w) in BUILDINGS.items():
            self.add(x, y, i, w, round(w * 0.65))
            self.add(x - 2, y + 0.12, 88, 39, 15)
            self.add(x + 2, y + 0.12, 91, 68, 21)
        for item in [
            (13, 19, 90, 107, 58),
            (2, 25, 76, 98, 43),
            (-14, 31, 144, 130, 48),
            (57, 9, 130, 275, 118),
            (81, 5, 135, 88, 39),
            (81, 22, 131, 95),
            (9, 35, 145, 61),
            (12, 13, 89, 98, 31),
            (20, 13, 89, 98, 31),
            (25, 17.5, 86, 63),
            (39, 15, 86, 60),
            (46, -15, 87, 90, 28),
            (14.75, 15, 2, 58, 15),
            (51, 15, 9, 57, 16),
            (44.5, -13, 8, 64, 17),
            (13, -58, 5, 60, 14),
            (-7, 31, 6, 56, 14),
            (22, -37, 151, 157, 49),
            (6, -61, 139, 100, 46),
            (18, -61, 139, 100, 46),
        ]:
            self.add(*item)
        self.add(81.5, -16, 138, 435)
        self.add(81.5, -26, 141, 275, 90)
        self.add(81, -27, 4, 72, 12)
        for x in (76, 87):
            for y in (-24, -15):
                self.add(x, y, 140, 80, 35)
                self.add(x, y - 2, 134, 62)
        for x in (78, 84):
            self.add(x, -11, 139, 145, 52)
        for x, y in [(16, 16), (43, -16), (12, -54)]:
            self.add(x, y + 1.46, 138, 207)
            for side in (-1, 1):
                for offset in (-2, 2):
                    self.add(x + side * 3, y + offset, 91, 86, 22)
                    self.add(x + side * 3.65, y + offset, 88, 43, 13)
        for x, y in [
            (10, 11),
            (19, 11),
            (7, 19),
            (-8, 19),
            (35, -11),
            (51, -11),
            (9, -59),
            (16, -59),
        ]:
            self.add(x, y, 74 if y > 0 else 75, 161, 31)
        for x, y in [(26, 15), (26, 18), (37, 15), (37, 18), (9, 32), (11, 32)]:
            self.add(x, y, 88, 47, 14)
        for x in range(-19, 22, 4):
            if x not in (9, 5):
                self.add(x, 33.5, 146, r.randint(128, 177), 26)
        for x in (-10, 1, 15, 20):
            self.add(x, 36, 144, 135)
        for x, y in [
            (10, 13),
            (21, 18),
            (1, 14),
            (-7, 14),
            (36, -15),
            (50, -15),
            (8, -62),
            (16, -62),
        ]:
            for j in range(3):
                self.add(x + j * 0.8, y, 84, 56, 13)
                self.add(x + j * 0.8, y - 0.25, 77, 51)
        for x, y in [(74, 6), (88, 6), (80, 12), (85, 19)]:
            self.add(x, y, 134, 66, 22)
        for x, y in [
            (29, -38),
            (28, -34),
            (27, -34),
            (24, -33),
            (23, -34),
            (33, -38),
            (25, -40),
            (31, -31),
        ]:
            self.add(x, y, 149, 176, 32)
        for x, y in sorted(self.tiles):
            t = self.tiles[x, y]
            if t == "*":
                self.add(x + r.uniform(-0.3, 0.3), y + 0.26, 79, r.randint(32, 63))
            if (
                t not in ".frc"
                or self.block.get((x, y))
                or any(abs(x - a) < 3 and abs(y - b) < 3 for a, b in HUNTS.values())
            ):
                continue
            if any(abs(x - a) < 3 and abs(y - b) < 3 for a, b, _ in SPECIAL.values()):
                continue
            if abs(x - 53) < 3 and abs(y - 20) < 3:
                continue
            edge = any(
                (x + i, y + j) not in self.tiles
                for i, j in [(0, 1), (0, -1), (-1, 0), (1, 0)]
            )
            if edge or r.random() < (0.58 if t == "f" else 0.18):
                i = r.choice(
                    {
                        "r": [80, 81, 73, 75],
                        "c": [81, 82, 136, 137],
                        "f": [73, 149, 72],
                        ".": [72, 73, 74, 75],
                    }[t]
                )
                self.add(
                    x,
                    y,
                    i,
                    (
                        r.randint(116, 193)
                        if i in (72, 73, 74, 75, 149)
                        else r.randint(76, 117)
                    ),
                    32,
                )
            elif r.random() < 0.17:
                self.add(
                    x,
                    y,
                    r.choice(
                        [76, 77, 78]
                        if t == "."
                        else [80, 150] if t in "fc" else [80, 83]
                    ),
                    r.randint(33, 66),
                )

    def terrain(self, x, y):
        t = self.tiles.get((x, y))
        if t:
            return t
        if x >= 68:
            return "X"
        if y >= 32 or (26 <= x <= 36 and -20 < y < 0):
            return "~"
        return "r" if y < -44 else "f" if y < -26 else "."

    @lru_cache(640)
    def tile(self, t, edges, variant):
        r = Random(variant)
        a = pg.Surface((64, 64))
        if t in ".f*~sr":
            i = {
                ".": 16,
                "*": 16,
                "f": 157,
                "~": 32 + variant // 4,
                "s": 156,
                "r": 157,
            }[t]
            a.blit(pg.transform.scale(sprite(i, 64), (64, 64)), (0, 0))
            if t == "~":
                # Normalize the vertical light gradient of the supplied water frames.
                import numpy as np

                pixels = pg.surfarray.pixels3d(a)
                light = pixels.mean(axis=0, keepdims=True)
                pixels[:] = np.clip(
                    pixels.astype(float) - light + [33, 133, 162], 0, 255
                )
                del pixels
                a = pg.transform.flip(a, bool(variant % 2), bool((variant // 2) % 2))
            if t == "r":
                a.fill((125, 125, 125), special_flags=pg.BLEND_RGB_MULT)
                a.fill((95, 86, 74), special_flags=pg.BLEND_RGB_ADD)
            elif t in ".*":
                a.fill((0, 14, 13), special_flags=pg.BLEND_RGB_ADD)
                a = pg.transform.flip(a, bool(variant % 2), bool(variant // 2))
        elif t == "=":
            for j in range(4):
                x = j * 16
                pg.draw.rect(a, "#623e29", (x, 0, 16, 64))
                pg.draw.rect(
                    a, r.choice(["#b87643", "#bf8850", "#c98e55"]), (x + 1, 0, 14, 64)
                )
                for _ in range(5):
                    pg.draw.line(
                        a,
                        "#a56c43",
                        (x + r.randrange(3, 13), r.randrange(30)),
                        (x + 8, r.randrange(33, 64)),
                    )
                for k in (4, 60):
                    pg.draw.circle(a, "#634536", (x + 7, k), 2)
        elif t in "+c":
            a.fill("#958571" if t == "+" else "#332933")
            for j in range(4):
                for i in range(-1, 3):
                    rect = (32 * i + (j % 2) * 16, 16 * j, 31, 15)
                    c = r.choice(
                        ["#cabb9d", "#d3c2a4", "#c4b499", "#cdbda4"]
                        if t == "+"
                        else ["#554751", "#61505a", "#493d46"]
                    )
                    pg.draw.rect(a, c, rect, border_radius=4)
                    pg.draw.line(
                        a,
                        "#e5d5b4" if t == "+" else "#756570",
                        (rect[0] + 4, rect[1] + 1),
                        (rect[0] + 26, rect[1] + 1),
                    )
        elif t == "R":
            a.fill("#362f32")
            a.blit(pg.transform.scale(sprite(132, 64), (64, 64)), (0, 0))
        elif t == "#" or t == "H":
            a.fill("#4a4539")
            a.blit(
                pg.transform.scale(sprite(64 if t == "H" else 56, 64), (64, 64)), (0, 0)
            )
        else:
            a.fill("#c49157" if t == ":" else "#191724")
        if t in ".+:rs":
            for _ in range(145):
                x, y = r.randrange(64), r.randrange(64)
                k = r.randint(-19, 19)
                c = tuple(max(0, min(255, b + k)) for b in a.get_at((x, y))[:3])
                pg.draw.rect(a, c, (x, y, r.randrange(2, 6), 2))
        for side, adj in enumerate(edges):
            if adj == t:
                continue
            a = pg.transform.rotate(a, 90 * side)
            if t in ":+s" and adj in ".*fr":
                for x in range(0, 64, 2):
                    h = round(5 + 3 * sin(x / 10)) + r.randrange(5)
                    pg.draw.line(a, "#886c41", (x, 0), (x, h + 3), 3)
                    pg.draw.line(
                        a,
                        r.choice(
                            ["#558130", "#6d9134", "#81a040"]
                            if adj in ".*"
                            else ["#665639", "#524b2d"]
                        ),
                        (x, 0),
                        (x, h),
                        3,
                    )
            if t == "~" and adj not in "~=":
                for x in range(64):
                    h = round(6 + 3 * sin(x / 5))
                    pg.draw.line(a, "#81dcd5", (x, 0), (x, h))
                    a.set_at((x, h), (235, 255, 245))
            if t == "=" and adj == "~":
                for j, c in enumerate(["#4b3028", "#93542e", "#ffc378"]):
                    pg.draw.line(a, c, (0, j * 3), (64, j * 3), 3)
                pg.draw.circle(a, "#553327", (31, 5), 7)
                pg.draw.circle(a, "#cc965c", (31, 4), 5)
            a = pg.transform.rotate(a, -90 * side)
        return a

    def paint(self, g, s, cam):
        x, y = cell(cam)
        g.vale_props = []
        for j in range(y - 1, y + 13):
            for i in range(x - 1, x + 20):
                t = self.terrain(i, j)
                edges = tuple(
                    self.terrain(i + u, j + v)
                    for u, v in [(0, -1), (1, 0), (0, 1), (-1, 0)]
                )
                pt = point(i, j) - cam - V(32, 32)
                phase = (
                    (i % 2) + 2 * (j % 2) + 4 * (int(g.t * 2) % 4)
                    if t == "~"
                    else (i * 17 + j * 13 + i * j) % 4
                )
                s.blit(self.tile(t, edges, phase), pt)
                if t == "~" and (i + j) % 3 == 0:
                    ripple = pt + V(30 + 10 * sin(g.t + i), 26 + 6 * sin(g.t * 2 + j))
                    pg.draw.line(
                        s,
                        "#8ed6dc",
                        ripple,
                        ripple + V(10 + 6 * sin(i + g.t * 2), 0),
                        2,
                    )
                if (i, j) not in self.tiles and t in ".fr":
                    self.place(g, s, 73 if t != "r" else 81, 150, pt + V(32, 75))
        for j in range(y - 1, y + 18):
            for i in range(x - 3, x + 22):
                for idx, w, pos in self.props.get((i, j), ()):
                    self.place(g, s, idx, w, pos - cam)

    def place(self, g, s, i, w, foot):
        a = sprite(i, w)
        rect = a.get_rect(midbottom=foot)
        if not rect.colliderect(s.get_rect()):
            return
        if i not in (77, 79, 84, 138):
            shade = shadow(w)
            s.blit(shade, shade.get_rect(center=foot - V(0, w * 0.05)))
        if i in (77, 79, 138):
            s.blit(a, rect)
        else:
            if (
                i not in (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11)
                and rect.collidepoint(g.pos - g.cam - V(0, 40))
                and foot.y > (g.pos - g.cam).y + 6
            ):
                a = a.copy()
                a.set_alpha(137)
            g.vale_props.append((a, V(rect.topleft), foot.y - 6))

    @lru_cache(1)
    def chart(self):
        a = pg.Surface((120 * 12, 125 * 12))
        a.fill("#19392e")
        for (x, y), t in self.tiles.items():
            color = {
                "~": "#3784aa",
                "s": "#e2ba76",
                "+": "#b9ae95",
                ":": "#c4935b",
                "=": "#92532c",
                "r": "#927964",
                "f": "#255634",
                "c": "#584254",
            }.get(t, "#618c43")
            pg.draw.rect(a, color, ((x + 25) * 12, (y + 75) * 12, 12, 12))
        for x, y, i, w in BUILDINGS.values():
            pg.draw.rect(
                a,
                "#8d3934" if i == 92 else "#563e36",
                ((x + 23) * 12, (y + 72) * 12, 48, 36),
            )
        return a


@lru_cache(1)
def world():
    return Valley()


@lru_cache(100)
def shadow(w):
    a = pg.Surface((w, int(w * 0.26)), pg.SRCALPHA)
    pg.draw.ellipse(a, (15, 18, 22, 73), a.get_rect())
    return a


@lru_cache(28)
def room_image(key):
    care = key.endswith("care")
    shop = key.endswith("shop")
    lab = key in ("lab", "pw_museum", "school", "archive")
    arena = key in ("gym", "vr_dojo")
    color = (
        "#306077" if shop else "#a74638" if care else "#40604d" if lab else "#694639"
    )
    s = pg.Surface((1100, 660))
    s.fill("#191721")
    pg.draw.rect(s, color, (145, 28, 810, 586), border_radius=18)
    for y in range(175, 608, 36):
        for x in range(155, 944, 60):
            pg.draw.rect(s, "#decba7" if (x + y) % 8 else "#cdb893", (x, y, 59, 35))
    for x in range(165, 916, 48):
        pg.draw.rect(s, "#ecdaba" if not care else "#e4ebe7", (x, 62, 47, 100))
        pg.draw.rect(s, "#8b6444", (x, 139, 47, 22))
    for x in (329, 771):
        pg.draw.rect(s, "#644338", (x - 52, 76, 104, 76), border_radius=7)
        for j in range(2):
            for k in range(2):
                pg.draw.rect(
                    s,
                    "#7dbdc5" if k else "#b5e1d9",
                    (x - 46 + 48 * j, 82 + 33 * k, 44, 30),
                )
    pg.draw.rect(s, "#d8a461", (150, 47, 800, 7))
    pg.draw.rect(s, "#53362d", (150, 158, 800, 20))
    pg.draw.rect(s, color, (487, 427, 126, 220))

    def put(i, w, x, y):
        a = sprite(i, w)
        s.blit(a, a.get_rect(midbottom=(x, y)))

    put(138 if arena else 128, 265, 550, 542)
    for x in (206, 895):
        put(129, 90, x, 555)
        put(109 if care else 117 if shop else 139 if arena else 119, 125, x, 296)
        put(
            108 if care else 115 if shop else 120 if lab else 140 if arena else 126,
            125,
            x,
            438,
        )
    put(1 if care else 0 if shop else 3 if lab else 4 if arena else 2, 89, 550, 209)
    put(
        106 if care else 114 if shop else 118 if lab else 141 if arena else 123,
        240,
        550,
        350,
    )
    if key == "home":
        put(122, 155, 331, 309)
    elif shop:
        put(116, 132, 331, 285)
        put(115, 144, 769, 285)
    elif care:
        put(107, 115, 331, 294)
        put(108, 137, 769, 294)
    elif lab:
        put(121, 100, 331, 290)
        put(120, 147, 769, 290)
    else:
        put(124, 118, 331, 286)
        put(125, 125, 769, 282)
    return s


def near(g):
    if g.active or g.field.busy or g.attempt:
        return None
    for k in BUILDINGS:
        if door(k).distance_to(g.pos) < 90:
            return k
    for k, (x, y, _) in SPECIAL.items():
        if point(x, y).distance_to(g.pos) < 100:
            return k


def title(key):
    from vale.world.pallet import SITES

    if key in SPECIAL:
        return SPECIAL[key][2]
    return TITLES[key] if key in TITLES else SITES[key][1]


def interact(g, key):
    if key in ("cave_in", "cave_out"):
        g.fishing.cancel()
        arrive(g, point(81, 21) if key == "cave_in" else point(57, 10))
        g.msg(region(g.pos))
    elif key == "chest":
        from vale.world.east import interact

        interact(g)
    elif key in ("gym", "gym_out"):
        g.fishing.cancel()
        arrive(g, point(81, -10) if key == "gym" else door("gym"))
        g.msg(region(g.pos))
    elif key in DIALOG:
        g.msg(DIALOG[key])
    elif key == "harbor":
        g.msg("Use K perto da água para pescar.")
    else:
        return False
    return True


DIALOG = {
    "leader": "A arena está aberta para visitas. Os desafios ainda não começaram.",
    "guide": "A rua a leste cruza o lago. Para o cais, siga ao sul.",
    "ranger": "A gruta fica a nordeste. Para Viridian, volte à placa e siga ao norte.",
    "scout": "Siga ao norte e vire a oeste na floresta para chegar a Pewter.",
    "miner": "O museu fica ao norte. O ginásio está à direita dele.",
    "angler": "Use K perto da água. Com U você escolhe a isca.",
}
