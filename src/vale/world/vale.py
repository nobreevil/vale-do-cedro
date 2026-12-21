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
    "home": (9, 13, 104, 286),
    "care": (16, 11, 92, 340),
    "shop": (22, 13, 94, 298),
    "lab": (21, 23, 96, 360),
    "herbs": (5, 21, 102, 278),
    "inn": (11, 23, 100, 279),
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
    guide=(12.8, 14.9, "Guia de Pallet"),
    ranger=(51, 15, "Treinador da rota"),
    scout=(44.5, -13, "Guarda de Viridian"),
    miner=(13, -58, "Mineiro"),
    angler=(-7, 31, "Pescador"),
    cave_in=(57, 9, "Entrar na gruta"),
    cave_out=(81, 22, "Voltar à Rota 1"),
    chest=(81, 5, "Estojo da Lia"),
    well=(16, 15, "Poço da praça"),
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
    g.pet = next(
        (
            g.pos + d
            for d in (V(52, 6), V(-52, 6), V(0, 48), V(0, -48))
            if g.field.free(g.pos + d)
        ),
        g.pos.copy(),
    )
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
    arrive(g, point(16, 12.8))
    g.msg(
        "Pallet   •   Centro ao norte, laboratório ao sul e Rota 1 pela ponte a leste"
    )


@lru_cache(None)
def sprite(i, w):
    if i < 0:
        return pg.transform.flip(sprite(-i, w), True, False)
    a = pg.image.load(ROOT / f"{i}.png").convert_alpha()
    return pg.transform.scale(a, (w, round(w * a.height / a.width)))


@lru_cache(12)
def ground(i, j):
    file = ROOT / "ground" / f"{i}-{j}.png"
    if i < 0 or j < 0 or i >= 8 or j >= 8 or not file.exists():
        a = pg.Surface((1024, 1024))
        a.fill("#131019")
        return a
    return pg.transform.scale_by(pg.image.load(file).convert(), 2)


@lru_cache(1)
def rail():
    s = pg.Surface((592, 70), pg.SRCALPHA)
    for y in [20, 39]:
        for d, c in [(0, "#41251c"), (-3, "#8c4e28"), (-5, "#d09450")]:
            pg.draw.rect(s, c, (8, y + d, 576, 8 if not d else 5))
    for x in range(8, 585, 72):
        pg.draw.rect(s, "#3b2119", (x - 8, 8, 16, 53))
        pg.draw.rect(s, "#ae6c36", (x - 5, 8, 9, 51))
        pg.draw.rect(s, "#e6ae69", (x - 5, 8, 3, 51))
        for j in (18, 43):
            pg.draw.rect(s, "#503531", (x - 8, j, 16, 7))
            pg.draw.rect(s, "#a29777", (x - 6, j, 12, 2))
        for w, c in [(16, "#482417"), (13, "#e5b071"), (8, "#ba7136")]:
            pg.draw.ellipse(s, c, (x - w // 2, 7 - w // 3, w, w * 2 // 3))
    return s


def rails(s, props, pos, pier):
    if pier:
        for i in [0, 128]:
            for j in [-140, -42, 54, 144]:
                p = pos + V(i, j)
                pg.draw.rect(s, "#683a20", (p.x - 9, p.y - 26, 18, 36))
                pg.draw.ellipse(s, "#df9a58", (p.x - 9, p.y - 30, 18, 12))
        return
    s.blit(rail(), pos - V(8, 124))
    props.append((rail(), pos + V(-8, 10), pos.y + 70))


def camera(pos, w, h):
    """Keep the camera inside its own painted region, with room for combat shake."""
    result = pos - V(w / 2, h / 2 + 45)
    if cell(pos)[0] < 68:
        result.x = max(point(-31, 0).x, min(result.x, point(63.9, 0).x - w))
    else:
        gym = cell(pos)[1] < 0
        left, top, right, bottom = (
            (71, -32.5, 92, -6.4) if gym else (70.4, 2.5, 91.6, 24.6)
        )
        result.x = max(point(left, 0).x, min(result.x, point(right, 0).x - w))
        result.y = max(point(0, top).y, min(result.y, point(0, bottom).y - h))
    return result


@lru_cache(1)
def gym_panel():
    s = pg.Surface((64, 128))
    s.fill("#503631")
    for y in range(0, 128, 16):
        for x in range(-16 if y % 32 else 0, 64, 32):
            pg.draw.rect(s, "#806455", (x, y, 31, 15))
            pg.draw.line(s, "#a78464", (x, y), (x + 30, y))
    for y in (5, 102, 118):
        pg.draw.rect(s, "#462c28", (0, y, 64, 9))
        pg.draw.line(s, "#cb9552", (0, y), (64, y), 3)
    return s


def rim(s, cam, arena):
    # Rock and masonry have a full tile of depth beyond the walkable floor.
    if arena:
        for x in range(72, 92):
            s.blit(gym_panel(), point(x, -32.5) - cam - V(32, 0))
            s.blit(gym_panel(), point(x, -7.5) - cam - V(32, 0))
            if x in (74, 78, 85, 89):
                banner = point(x, -32.25) - cam
                for scale, color in [(1, "#e6b35a"), (0.84, "#a03c2f")]:
                    pg.draw.polygon(
                        s,
                        color,
                        [
                            banner + V(i * scale, j * scale)
                            for i, j in [
                                (-23, 0),
                                (23, 0),
                                (23, 77),
                                (0, 96),
                                (-23, 77),
                            ]
                        ],
                    )
                pg.draw.circle(s, "#edb655", banner + V(0, 44), 11, 3)
        for y in range(-32, -7, 2):
            for x in (71, 72, 91, 92):
                s.blit(gym_panel(), point(x, y) - cam - V(32, 32))
    else:
        for x in (70, 71, 91, 92):
            for y in range(3, 25):
                pos = point(x, y) - cam
                s.blit(
                    sprite(132, 91), sprite(132, 91).get_rect(midbottom=pos + V(0, 34))
                )
        for x in range(71, 92):
            pos = point(x, 24) - cam
            s.blit(sprite(132, 86), sprite(132, 86).get_rect(midbottom=pos + V(0, 56)))


class Valley:
    def __init__(self):
        self.tiles = {}
        self.props = defaultdict(list)
        self.block = defaultdict(list)
        self.rng = Random(704)
        self.mask = pg.image.load(ROOT / "ground" / "materials.png")
        self.layout()
        for c, t in self.tiles.items():
            if c[0] < 67 and t not in ("#", "H"):
                self.tiles[c] = ".:+~="[self.material(point(*c))]
        self.decorate()

    def box(self, x, y, w, h, t):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.tiles[i, j] = t

    def layout(self):
        # Bounds of the connected outdoor regions. Road and shore contours come from
        # the same baked material layer that painted the ground, not cell averages.
        self.box(-23, -6, 86, 44, ".")
        self.box(28, -24, 32, 23, ".")
        self.box(35, -31, 18, 7, ".")
        self.box(14, -45, 24, 18, ".")
        self.box(6, -52, 16, 10, ".")
        self.box(-1, -71, 28, 20, ".")
        for y, row in enumerate((DATA_DIR / "vale_pilot.txt").read_text().splitlines()):
            for x, t in enumerate(row):
                if t in "#H":
                    self.tiles[x, y] = t
        self.box(8, 4, 2, 1, "H")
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

    def material(self, pos):
        x, y = (pos - ORIGIN) / 2
        u, v = 1024 + floor(x), 2560 + floor(y)
        if not (0 <= u < 4096 and 0 <= v < 4096):
            return 0
        return self.mask.get_at((u, v)).r

    def add(self, x, y, i, w, solid=0, base=None):
        if 7 <= x <= 10 and 4 <= y <= 7:
            return
        pos = point(x, y)
        if i != 144 and self.material(pos) == 3:
            return
        self.props[cell(pos)].append((i, w, pos))
        if not solid:
            return
        rect = pg.Rect(0, 0, base or round(w * 0.81), solid)
        rect.midbottom = pos + V(0, 5)
        for j in range(cell(V(rect.topleft))[1], cell(V(rect.bottomright))[1] + 1):
            for k in range(cell(V(rect.topleft))[0], cell(V(rect.bottomright))[0] + 1):
                self.block[k, j].append(rect)

    def free(self, pos):
        c = cell(pos)
        if self.tiles.get(c) in (None, "#", "R"):
            return False
        kind = self.material(pos)
        if kind == 3:
            return False
        # Impede caminhar sobre o guarda-corpo, inclusive perto dos acessos.
        if kind == 4:
            x, y = (pos - ORIGIN) / 64
            if y < 20 and abs(y - 16) > 0.86:
                return False
            if y > 30 and (abs(x - 9) > 0.86 or y > 36.32):
                return False
        return not any(r.collidepoint(pos) for r in self.block.get(c, ()))

    def decorate(self):
        r = self.rng
        add = self.add
        for key, (x, y, i, w) in BUILDINGS.items():
            add(x, y, i, w, round(w * 0.63), round(w * 0.93))
            if key in ("care", "shop", "home", "lab"):
                continue
            add(x - w / 128 - 0.18, y, 88, 35, 13, 17)
            if y > -50:
                add(x + w / 128 - 0.26, y + 0.14, 91, 57, 18)
        # Pallet: clear sightlines along both streets, planted yards behind the curbs.
        for a in [
            (16, 15.52, 90, 124, 68, 97),
            (2, 25, 76, 98, 43),
            (-14, 31, 144, 130, 48),
            (57, 9, 130, 288, 120),
            (81, 5, 135, 88, 39),
            (81, 22, 131, 95),
            (8.45, 35.8, 145, 54, 21),
            (25.72, 17.83, 86, 60, 18, 17),
            (39, 14.75, 86, 60, 20, 18),
            (47, -15, 87, 90, 28),
            (12.8, 14.9, 2, 51, 17, 32),
            (51, 15, 9, 48, 14, 26),
            (44.5, -13, 8, 52, 14, 28),
            (13, -58, 5, 54, 14, 29),
            (-7, 31, 6, 50, 14, 26),
            (22, -37, 151, 157, 46),
            (6, -61, 139, 100, 46),
            (18, -61, 139, 100, 46),
            (20.35, 13.36, 87, 76, 19),
            (23.65, 13.27, 91, 69, 20),
            (19.2, 23.14, 129, 48, 10),
            (17.58, 11.38, 89, 84, 22),
            (14.42, 11.38, -89, 84, 22),
            (14.37, 13.56, 89, 91, 25),
            (17.63, 13.56, -89, 91, 25),
            (14.38, 16.97, -89, 91, 25),
            (17.62, 16.97, 89, 91, 25),
            (15.06, 15.49, 91, 48, 15),
            (16.94, 15.49, 91, 48, 15),
            (23.6, 24, 86, 59, 18, 19),
            (6.8, 13.44, 87, 66, 18),
            (8.2, 14.08, 91, 57, 20),
            (9.8, 14.08, 91, 57, 20),
            (81.5, -16, 138, 435),
            (81.5, -26, 141, 275, 89),
            (81, -27, 4, 60, 13),
            (43, -15, 138, 174),
            (12, -60.4, 138, 126),
        ]:
            add(*a)
        for x in (13.54, 18.46):
            for y in (14.14, 16.62):
                add(x, y, 88, 37, 15, 17)
                add(x, y + 0.15, 77, 45)
        for x in (26.77, 36.22):
            for y in (14.72, 17.37):
                add(x, y, 88, 41, 18, 18)
        for x in (76, 87):
            for y in (-24, -15):
                add(x, y, 140, 85, 34)
                add(x, y - 1.85, 134, 62)
        for x in (78, 84):
            add(x, -11, 139, 145, 55)
        for x, y in [(74, 6), (88, 6), (80, 12), (85, 19)]:
            add(x, y, 134, 66, 23)
        for x, y in [(43, -16), (12, -54), (12, -61)]:
            for side in (-1, 1):
                for offset in (-1.46, 1.46):
                    add(x + side * 2.8, y + offset, 91, 78, 20)
                    add(x + side * 3.48, y + offset, 88, 41, 12, 18)
        # Fences use shared posts. Leave openings at the actual walking lines.
        for x, y, n in [
            (5.2, 14, 3),
            (10.9, 14, 2),
            (19.68, 14.3, 2),
            (23.63, 14.47, 3),
            (24.7, 17.61, 2),
            (36.98, 14.57, 4),
            (36.85, 17.58, 3),
            (5, 18.35, 3),
            (10.1, 18.14, 4),
            (18.63, 18.23, 4),
            (34.4, -7.62, 3),
            (48.8, -7.62, 4),
            (33, -14, 3),
            (50, -14, 4),
            (-10, 14, 5),
            (-17, 18, 4),
            (4, -59, 4),
            (18, -59, 4),
        ]:
            for k in range(n):
                add(x + k * 0.83, y, 84, 63, 14, 56)
                if k % 2 == 0:
                    add(x + k * 0.83, y + 0.18, 77, 47)
        for x in (-19, -13, -6, 1, 6, 12, 17, 22):
            add(x, 32.5 + sin(x * 0.41), 146, r.randint(143, 196), 23, 30)
        for x in (-10, 1, 7.1, 14, 21):
            add(x, 35.98, 144, 135)
        # Rock faces anchor the entrance to the hillside.
        for x in (50, 51.7, 53.4, 55, 57, 59, 60.6, 62):
            add(x, 7.9 + sin(x) * 0.37, 81, r.randint(192, 254), 75)
        for x, y in [(54, 9), (59.96, 9), (61.5, 10), (56, 6), (59, 6)]:
            add(x, y, 80, 128, 55)
        for x in (6, 7.6, 9.2, 10.7, 15.5, 17, 18.6, 20.2):
            add(x, -51 + 0.35 * sin(x), 81, 139, 56)
        # Orchards, pockets of shade, flower beds and the edge of the woods.
        for x, y, which, w in [
            (12, 10.65, 72, 210),
            (19.48, 10.5, 74, 185),
            (24.8, 12.5, 72, 163),
            (5.37, 12.3, 72, 207),
            (3.4, 13, 74, 170),
            (12.35, 12.28, 73, 102),
            (19.69, 12.72, 73, 97),
            (7.32, 18.28, 74, 157),
            (12.55, 19.12, 72, 127),
            (19.1, 19.28, 74, 127),
            (23.77, 18.79, 72, 157),
            (26.2, 20.52, 73, 108),
            (37.5, 14, 72, 152),
            (39.28, 12.72, 73, 104),
            (37.5, 19.63, 74, 197),
            (40.3, 18.87, 72, 157),
            (46.6, 14.6, 72, 175),
            (46, 19, 74, 158),
            (17.84, 23.21, 72, 171),
            (24.45, 23, 73, 109),
            (12.72, 27.53, 74, 140),
            (16, 27.8, 74, 169),
            (19.95, 28, 74, 149),
            (22, 27.5, 74, 171),
            (29, -38, 149, 179),
            (28, -34, 73, 104),
            (27, -34, 149, 180),
            (24, -33, 73, 107),
            (23, -34, 72, 195),
            (33, -38, 149, 186),
            (25, -40, 72, 171),
            (31, -31, 149, 173),
        ]:
            add(x, y, which, w, 27, 37)
            add(x - 0.68, y + 0.12, 76, 63, 16, 43)
            add(x + 0.5, y + 0.14, 77, 49)
        for x, y, n in [
            (11.4, 13, 5),
            (19.28, 13.78, 4),
            (23.9, 13.92, 6),
            (10.4, 18.04, 6),
            (16.95, 18.5, 5),
            (4.14, 12.9, 4),
            (9, 9, 9),
            (37.23, 13.6, 5),
        ]:
            for j in range(n):
                add(
                    x + j * 0.41,
                    y + r.uniform(-0.18, 0.18),
                    [76, 77, 77][j % 3],
                    r.randint(39, 57),
                )
        for x, y in [
            (35, -8),
            (50.5, -8),
            (36, -18),
            (50, -18),
            (30, -12),
            (56, -11),
            (40, -12),
            (47, -12),
        ]:
            add(x, y, 74 if x < 43 else 72, 153, 27, 39)
            add(x - 0.46, y + 0.16, 77, 58)
        for x, y in [
            (38.45, -4.43),
            (50.5, -4),
            (39, -14.43),
            (47, -14.43),
            (9, -56),
            (15, -56),
        ]:
            add(x, y, 89 if x < 42 else -89, 91, 27)
        self.wilds()

    def wilds(self):
        r = self.rng
        reserved = list(BUILDINGS.values())
        for x, y in sorted(self.tiles):
            if x > 68:
                if self.tiles[x, y] == "R":
                    if y <= 4:
                        self.add(x, y + 0.5, 132, 86)
                    else:
                        # Draw a continuous outcrop over the blocked footprint.
                        self.add(
                            x,
                            y + 0.45,
                            81 if (x + y) % 3 else 80,
                            95 + int(20 * sin(x * 17 + y)),
                        )
                        if (x + 2 * y) % 4 == 0:
                            self.add(x + 0.17, y + 0.52, 136, 54)
                elif (
                    self.tiles[x, y] == "c"
                    and (x in (72, 90) or y == 5)
                    and abs(x - 81) > 2
                ):
                    self.add(
                        x, y + 0.3, r.choice([81, 82, 136]), r.randrange(77, 112), 32
                    )
                continue
            t = self.material(point(x, y))
            if t != 0:
                continue
            if any(abs(x - u) < 3.2 and v - 3.2 < y < v + 1.2 for u, v, *_ in reserved):
                continue
            if any(
                abs(x - u) < 1.95 and abs(y - v) < 1.65 for u, v, _ in SPECIAL.values()
            ):
                continue
            if 5 < x < 26 and 9 <= y < 19 or 5 <= x <= 12 and y >= 31:
                continue
            if (
                24 <= x <= 39
                and 8 <= y <= 25
                and any(
                    self.material(point(x + u, y + v)) == 3
                    for u, v in [(0, 1), (0, -1), (1, 0), (-1, 0)]
                )
            ):
                continue
            if self.block.get((x, y)):
                continue
            if any(
                abs(x - u) < 2.45 and abs(y - v) < 2.2
                for u, v in [*HUNTS.values(), (53, 20)]
            ):
                for _ in range(r.randrange(1, 4)):
                    self.add(
                        x + r.uniform(-0.44, 0.44),
                        y + r.uniform(-0.25, 0.43),
                        79 if y > -44 else 80,
                        r.randrange(20, 46),
                    )
                continue
            forest = -45 < y < -26
            edge = any(
                (x + i, y + j) not in self.tiles
                for i, j in [(0, 1), (0, -1), (-1, 0), (1, 0)]
            )
            if (edge or r.random() < (0.63 if forest else 0.175)) and not self.tiles[
                x, y
            ] == "#":
                i = r.choice(
                    [81, 80, 73, 75]
                    if y < -44
                    else [73, 149, 72] if forest else [72, 73, 74]
                )
                w = r.randint(78, 122) if i in (73, 80, 81) else r.randint(146, 211)
                if any(
                    self.material(point(x + u, y - v)) in (1, 2, 4)
                    for u in (-0.65, 0, 0.65)
                    for v in (1, 2, 3)
                ):
                    self.add(x, y, 77 if y > -44 else 80, 47)
                else:
                    self.add(x, y, i, w, 26, 43 if i != 81 else 70)
            elif r.random() < 0.35:
                self.add(
                    x,
                    y,
                    r.choice([76, 77, 78, 79] if y > -44 else [80, 83]),
                    r.randrange(37, 73),
                )

    def paint(self, g, s, cam):
        x, y = cell(cam)
        g.vale_props = []
        ox, oy = map(round, cam - ORIGIN)
        for i in range(ox // 1024, (ox + s.width) // 1024 + 1):
            for j in range(oy // 1024, (oy + s.height) // 1024 + 1):
                s.blit(ground(i + 2, j + 5), (i * 1024 - ox, j * 1024 - oy))
        if cell(g.pos)[0] > 68:
            rim(s, cam, cell(g.pos)[1] < 0)
        for j in range(y - 3, y + 15):
            for i in range(x - 1, x + 20):
                if self.tiles.get((i, j)) == "~":
                    pt = point(i, j) - cam
                    k = sin(g.t * 1.8 + i * 7.2 + j * 1.7)
                    if k > 0.2:
                        a = pt + V(
                            12 * sin(j * 24) + 6 * k, 11 * sin(i * 72 + j) + 3 * k
                        )
                        pg.draw.line(s, "#9ae0d5", a, a + V(13 * k, 0), 2)
                elif (i, j) == (8, 6):
                    s.blit(
                        pg.transform.scale(sprite(64, 128), (128, 196)),
                        point(8, 6) - cam - V(32, 164),
                    )
                elif j == 6 and self.tiles.get((i, j)) == "#":
                    height = 192 if i < 18 else 64
                    s.blit(
                        pg.transform.scale(sprite(56, 112), (66, height)),
                        point(i, j) - cam - V(33, height - 32),
                    )
                elif j == -8 and self.tiles.get((i, j)) == "H":
                    s.blit(
                        pg.transform.scale(sprite(64, 64), (64, 64)),
                        point(i, j) - cam - V(32, 32),
                    )
        for x1, y1, w, pi in [(27, 16, 576, False), (8, 34.25, 128, True)]:
            start = point(x1, y1) - cam
            if -w - 50 < start.x < 1160 and -173 < start.y < 850:
                rails(s, g.vale_props, start, pi)
        for j in range(y - 1, y + 19):
            for i in range(x - 4, x + 23):
                if (
                    (i, j) not in self.tiles
                    and i < 67
                    and j < 32
                    and self.material(point(i, j)) == 0
                ):
                    idx = [72, 73, 149, 73][(i * 7 + j * 3) % 4] if j > -44 else 81
                    self.place(
                        g,
                        s,
                        idx,
                        124 + int(32 * sin(i + j)),
                        point(i, j) - cam + V(18 * sin(i * 7 + j), 24 * sin(j * 5 + i)),
                    )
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
        if i in (77, 79, 138, 141):
            s.blit(a, rect)
        else:
            # Keep the silhouette readable without blinking an entire tree on and off.
            if w > 46:
                for at in (g.pos, g.pet):
                    local = at - g.cam
                    hole = reveal().get_rect(center=local - V(0, 34))
                    if foot.y > local.y + 5 and rect.colliderect(hole):
                        a = a.copy()
                        a.blit(
                            reveal(),
                            (hole.x - rect.x, hole.y - rect.y),
                            special_flags=pg.BLEND_RGBA_MIN,
                        )
            g.vale_props.append((a, V(rect.topleft), foot.y - 5))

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


@lru_cache(1)
def reveal():
    a = pg.Surface((158, 158), pg.SRCALPHA)
    a.fill((255, 255, 255, 255))
    for radius in range(79, 37, -1):
        pg.draw.circle(
            a, (255, 255, 255, 16 + int((radius - 38) * 5.8)), (79, 79), radius
        )
    return a


@lru_cache(100)
def shadow(w):
    a = pg.Surface((w, int(w * 0.26)), pg.SRCALPHA)
    for j in range(8):
        area = a.get_rect().inflate(-w * j * 0.065, -a.height * j * 0.08)
        pg.draw.ellipse(a, (21, 20, 21, 8 + j * 9), area)
    return a


@lru_cache(12)
def room_image(key):
    """Back walls, joinery and floors are drawn at the same 2x scale as Kaio."""
    care, shop = key.endswith("care"), key.endswith("shop")
    lab = key in ("lab", "school", "archive")
    arena = key == "vr_dojo"
    stone = key in ("pw_mason", "vr_forge", "pw_museum")
    accent = (
        "#b44737"
        if care
        else (
            "#30668e"
            if shop
            else "#23766c" if lab else "#7c4540" if stone else "#31594e"
        )
    )
    rng = Random(key)
    a = pg.Surface((550, 330))
    a.fill("#121521")

    def box(col, x, y, w, h):
        pg.draw.rect(a, col, (x, y, w, h))

    for n in range(16):
        box(
            pg.Color("#121521").lerp("#36242a", n / 15),
            42 + n,
            1 + n,
            466 - 2 * n,
            323 - 2 * n,
        )
    box("#452c2a", 62, 13, 426, 296)
    box("#9d633a", 67, 17, 416, 286)
    # Inlaid floor with sunlit and shaded edges.
    for row in range(19):
        for col in range(16):
            x, y = 75 + 25 * col, 94 + row * 11
            c = pg.Color(
                rng.choice(
                    ["#d3be98", "#e4cda2", "#d6c09a", "#dfc9a6"]
                    if care or shop or lab
                    else ["#c49562", "#bc8959", "#c69765"]
                )
            )
            c = c.lerp(
                "#3c2323", max(0, (3 - min(col, 15 - col, row, 18 - row)) * 0.07)
            )
            box(c.lerp("#362031", 0.36), x, y, 25, 11)
            box(c, x, y, 24, 10)
            box(c.lerp("#fff5cf", 0.42), x + 1, y, 22, 1)
            if not (shop or care or lab):
                for _ in range(4):
                    box(
                        c.lerp("#522e22", 0.09),
                        x + rng.randint(1, 12),
                        y + rng.randint(1, 9),
                        rng.randint(2, 10),
                        1,
                    )
    for y in range(18, 101):
        box(pg.Color("#765137").lerp("#d7aa6c", (y - 18) / 83), 74, y, 402, 1)
    for y in range(28, 84, 7):
        box("#eed5a4", 77, y, 396, 6)
        box("#f9e8bc", 77, y, 396, 1)
    for x in range(76, 472, 11):
        box("#764028", x, 81, 10, 17)
        box("#a46536", x + 1, 82, 8, 14)
    for y, h, c in [
        (19, 10, "#572f24"),
        (24, 6, accent),
        (29, 2, "#f0bc70"),
        (79, 3, "#78422b"),
        (78, 1, "#ffc673"),
        (97, 4, "#412821"),
    ]:
        box(c, 71, y, 408, h)
    for x in (96, 161, 389, 454):
        box("#522d1f", x - 25, 39, 50, 40)
        box("#c98143", x - 23, 41, 46, 36)
        for sy in (43, 60):
            for sx in (x - 21, x + 1):
                box("#274760", sx, sy, 20, 15)
                box("#8bc5ce", sx + 1, sy + 1, 19, 14)
                box("#cde7dc", sx + 1, sy + 1, 19, 6)
                pg.draw.line(a, "#f5ffe6", (sx + 3, sy + 10), (sx + 10, sy + 3), 2)
        box("#ffd598", x - 27, 75, 54, 2)
        for dx in (-26, 20):
            box(accent, x + dx, 38, 7, 37)
            box("#ecb758", x + dx, 60, 7, 2)
    for x in (68, 475):
        box("#482824", x - 2, 16, 10, 289)
        box("#925631", x, 20, 6, 280)
        box("#d79956", x, 22, 2, 274)
        for y in range(26, 300, 46):
            box("#603021", x - 2, y, 10, 4)
    for x in (205, 339):
        box("#75391c", x - 5, 29, 11, 68)
        box("#bd733a", x - 4, 30, 7, 67)
        box("#562923", x - 6, 47, 13, 20)
        box("#ed9737", x - 4, 49, 9, 15)
        box("#ffefad", x - 3, 50, 7, 12)
    for x in (74, 315):
        box("#613322", x, 298, 161, 8)
        box("#cd8c4c", x, 299, 161, 2)
    for cx, y, w, h in [(275, 233, 74, 97), (275, 185, 132, 88)]:
        for j, c in [
            (0, "#673727"),
            (1, "#d3a258"),
            (3, accent),
            (6, "#fac875"),
            (7, accent),
        ]:
            box(c, cx - w // 2 + j, y + j, w - 2 * j, h - 2 * j)
    if care or shop:
        for x in (237, 313):
            for radius, color in [
                (12, "#4a2b29"),
                (10, "#e2af69"),
                (9, accent),
                (4, "#ffd693"),
                (2, accent),
            ]:
                pg.draw.circle(a, color, (x, 54), radius)
    s = pg.transform.scale_by(a, 2)

    def put(i, w, x, y):
        art = sprite(i, w)
        sh = shadow(w)
        s.blit(sh, sh.get_rect(center=(x, y - w * 0.06)))
        s.blit(art, art.get_rect(midbottom=(x, y)))

    for x in (205, 895):
        put(129, 88, x, 558)
        put(
            109 if care else 117 if shop else 139 if arena or stone else 119,
            114,
            x,
            291,
        )
        put(
            (
                (-89 if x > 550 else 89)
                if care
                else 115 if shop else 120 if lab else 140 if arena else 126
            ),
            110,
            x,
            436,
        )
    if key == "home":
        put(122, 151, 330, 314)
        put(125, 116, 775, 284)
        put(126, 157, 550, 274)
    else:
        left, right = (
            (107, 108)
            if care
            else (
                (116, 115)
                if shop
                else (121, 120) if lab else (136, 82) if stone else (124, 125)
            )
        )
        put(left, 117, 329, 285)
        put(right, 126, 774, 285)
        npc = (
            1
            if care
            else (
                0
                if shop
                else (
                    3
                    if lab
                    else (
                        4
                        if arena
                        else (
                            10
                            if key in ("pw_museum", "herbs", "vr_garden", "tailor")
                            else (
                                8
                                if key == "vr_guard"
                                else 5 if stone else 6 if key in ("net", "wharf") else 2
                            )
                        )
                    )
                )
            )
        )
        put(npc, 80, 550, 260 if shop else 240)
        desk = (
            106
            if care
            else 114 if shop else 118 if lab or stone else 141 if arena else 118
        )
        put(desk, 204, 550, 351)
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
