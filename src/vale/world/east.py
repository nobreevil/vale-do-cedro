"""East trail, bridge and crystal grotto. Coordinates in the catalog are local."""

from functools import lru_cache
from math import sin, pi
import pygame as p
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.paths import map_path
from vale.world import vale
from vale.gameplay.combat import star, light, fade, ripple

MAPS = get_catalog().maps
ORIGIN = V(MAPS["queda"]["offset"])
DOOR = ORIGIN + V(MAPS["queda"]["door"])
CHEST = V(MAPS["gruta"]["chest"])
FALL = ORIGIN + V(782, 266)
SEAM = ORIGIN.x + 40


CAVE = V(MAPS["gruta"]["offset"])
LIP = CAVE.y + 660


def inside(q):
    """Interior em que o ponto está, ou False na rua. Dois pontos estão juntos quando os valores são iguais."""
    if vale.here(q):return vale.area(q) or False
    return q.x >= CAVE.x and q.y < LIP


def roofed(q):
    """Lugar sem céu: sem chuva, sem montaria e com a luz de dentro."""
    a = inside(q)
    return bool(a) and not getattr(a, 'sky', False)


def waterfall_specs():
    return [
        dict(sp, route=[tuple(ORIGIN + V(pt)) for pt in sp["route"]])
        for sp in MAPS["queda"]["extra_spawns"]
    ]


def cave_specs():
    return [
        dict(spec, route=[tuple(CAVE + V(pt)) for pt in spec["route"]])
        for spec in MAPS["gruta"]["extra_spawns"]
    ]


def approach(q):
    return 0 if inside(q) else q.distance_to(DOOR)


def region(g):
    if vale.here(g.pos):return vale.region(g.pos)
    if g.pos.x < 0:
        from vale.world.shore import region as district

        return district(g.pos.x, g.pos.y)
    if inside(g.pos):
        return MAPS["gruta"]["name"]
    if g.area:
        return MAPS["centro_pokemon"]["name"]
    if g.pos.x >= SEAM:
        return MAPS["queda"]["name"]
    return MAPS["praca_cedro" if g.pos.y < 0 else "trilha_cedro"]["name"]


@lru_cache(2)
def ground(key):
    data = MAPS[key]
    mask = p.Surface((1536, 1024) if key == "queda" else (1100, 660))
    p.draw.polygon(mask, "white", data["walkable_polygon"])
    for x, y, a, b in data["obstacles"]:
        p.draw.ellipse(mask, "black", (x - a, y - b, 2 * a, 2 * b))
    return mask


def allowed(key, q):
    mask = ground(key)
    return mask.get_rect().collidepoint(q) and mask.get_at(q).r == 255


@lru_cache(2)
def landscape(key):
    src = p.image.load(map_path(MAPS[key]["image"])).convert()
    if key == "gruta":
        return p.transform.smoothscale(src, (1100, 660))
    # Bend only the incoming trail to meet the old path, fading across the trees.
    out = src.convert_alpha()
    for x in range(235):
        dy = round(38 * (1 - fade(x, 40, 234)))
        col = src.subsurface((x, 0, 1, 1024)).convert_alpha()
        col.set_alpha(round(255 * fade(x, 0, 94)))
        out.fill((0, 0, 0, 0), (x, 0, 1, 1024))
        out.blit(col, (x, -dy))
        out.blit(col, (x, 1024 - dy), (0, 1024 - dy, 1, dy))
    return out


def water_volume(pos):
    return (1 - fade(pos.distance_to(FALL), 195, 710)) * 0.38


def draw(s, cam, t):
    base = ORIGIN - cam
    if base.x >= s.get_width():
        return
    q = FALL - cam
    if not -200 < q.x < 1300:
        return
    for j in range(9):
        k = (t * 0.86 + j * 0.381) % 1
        ripple(
            s, q + V(94 * sin(j * 15), 12 + 23 * k), 25 * sin(pi * k), "92dfef", 0.23
        )
    for j in range(78):
        k = (t * 1.64 + j * 0.618) % 1
        x = q.x + sin(82 * j) * (69 + 20 * k)
        y = q.y - 195 + 192 * k * k
        p.draw.line(
            s,
            (167, 226, 249) if j % 3 else (238, 255, 255),
            (x, y),
            (x, y + 3 + 9 * k),
            1,
        )
        v = (j * 0.37 + t * 1.42) % 1
        p.draw.circle(
            s,
            (218, 249, 255),
            (
                q.x + sin(j * 16) * (89 + 25 * v),
                q.y + 6 - 84 * v * (1 - v) + sin(j) * 9,
            ),
            1,
        )
    for j in range(35):
        v = (t * 0.48 + j * 0.27) % 1
        y = 310 + (j * 97) % 460
        if 403 < y < 565:
            continue
        pt = base + V(765 + sin(j * 4) * 86 + 7 * sin(t + j), y + 32 * v)
        p.draw.line(s, (155, 232, 249), pt, pt + V(9 * sin(pi * v), 0), 1)


@lru_cache(1)
def ridge():
    # Extend the woodland without mirroring the mine or its incoming path.
    forest = p.image.load(map_path(MAPS["trilha_cedro"]["image"])).convert()
    out = p.Surface((440, 1024), p.SRCALPHA)
    out.blit(forest, (0, 0), (0, 0, 250, 1024))
    for x in range(440):
        if x >= 185:
            strip = forest.subsurface((1535 - (x - 185), 0, 1, 1024)).convert_alpha()
            strip.set_alpha(round(255 * fade(x, 185, 247)))
            out.blit(strip, (x, 0))
        if x < 96:
            out.fill(
                (255, 255, 255, round(255 * fade(x, 0, 95))),
                (x, 0, 1, 1024),
                special_flags=p.BLEND_RGBA_MULT,
            )
    return out


def spot(g):
    if vale.here(g.pos):return vale.near(g)=="chest"
    return g.pos.distance_to(CAVE + CHEST) < 97


def interact(g):
    if spot(g):
        if g.progress.crystal_loot:
            g.msg("Baú vazio")
            return
        g.progress.crystal_loot = True
        g.progress.pack[0] += 3
        g.progress.pack[1] += 2
        g.progress.save()
        g.audio("won")
        g.msg(
            "Estojo da Lia   •   +3 Pokébolas   •   +2 Poções"
            if g.progress.starter
            else "+3 Pokébolas     •     +2 Poções"
        )
        g.loot_time = g.t
        if g.progress.error:
            g.msg("Itens recebidos, mas não foi possível salvar")


def open_chest(s, age):
    # A hinged lid with a recessed lining, over the base in the scenery.
    rise = round(16 * fade(age, 0, 0.22))
    x, y = int(CHEST.x) - 25, int(CHEST.y) - 17 - rise
    for inset, color in enumerate(("#281521", "#efaa41", "#85411d", "#411f1c")):
        i = 2 * inset
        p.draw.rect(
            s, color, (x + i, y + i, 51 - 2 * i, 18 + rise - 2 * i), border_radius=5
        )
    for i in range(8, 44, 7):
        p.draw.line(s, "#66301f", (x + i, y + 6), (x + i, 86))
    for i in (3, 46):
        p.draw.circle(s, "#fff4a6", (x + i, y + 5), 1)
    for inset, color in enumerate(("#572b16", "#ffcd5d", "#a95220", "#21121a")):
        i = 2 * inset
        p.draw.rect(
            s,
            color,
            (x - 1 + i, 78 + inset, 53 - 2 * i, 15 - 2 * inset),
            border_radius=3,
        )


@lru_cache(2)
def threshold_mask(cave):
    # Keep the exterior foliage and masonry on either side of the entrance.
    mask = p.Surface((1100, 150), p.SRCALPHA)
    for x in range(1100):
        side = abs(x - 550)
        if cave:
            depth = 49 + fade(side, 68, 194) * (
                39 + 17 * sin(0.042 * x) + 9 * sin(0.13 * x)
            )
            feather = 34 + fade(side, 60, 180) * 26
        else:
            depth = 4 + fade(side, 76, 91) * (
                37 + fade(side, 140, 310) * 9 * sin(0.05 * x)
            )
            feather = 6 + fade(side, 105, 175) * 11
        for y in range(150):
            mask.set_at(
                (x, 149 - y),
                (
                    255,
                    255,
                    255,
                    round(
                        255 * fade(y, depth - feather * 0.45, depth + feather * 0.55)
                    ),
                ),
            )
    return mask


@lru_cache(2)
def opening_field():
    # A low-resolution distance field lets the roof open from the doorway
    # outwards. The center clears first, leaving the outer walls in place.
    field = p.Surface((110, 66), p.SRCALPHA)
    for x in range(110):
        for y in range(66):
            d = ((x - 54.5) ** 2 + ((y - 54) * 0.79) ** 2) ** 0.5
            field.set_at((x, y), (255, 255, 255, max(0, 255 - round(2.65 * d))))
    return field


def reveal(screen, surface, origin, alpha, cave=False):
    layer = surface.convert_alpha()
    lip = threshold_mask(cave)
    if cave and origin[1] > -130:
        lip = lip.copy()
        lip.fill(
            (0, 0, 0, round(255 * fade(origin[1], -130, -10))),
            special_flags=p.BLEND_RGBA_ADD,
        )
    layer.blit(lip, (0, 510), special_flags=p.BLEND_RGBA_MULT)
    if alpha < 1:
        field = opening_field().copy()
        # Subtract the unrevealed radius, then sharpen the feathered edge.
        field.fill((0, 0, 0, round(255 * (1 - alpha))), special_flags=p.BLEND_RGBA_SUB)
        for _ in range(2):
            field.blit(field.copy(), (0, 0), special_flags=p.BLEND_RGBA_ADD)
        layer.blit(
            p.transform.smoothscale(field, layer.get_size()),
            (0, 0),
            special_flags=p.BLEND_RGBA_MULT,
        )
    screen.blit(layer, origin)


def grotto(g, screen, cam):
    alpha = fade(approach(g.pos), 77, 16)
    if not alpha:
        return
    s = g.stream.interior("cave")
    t = g.t
    for x, y in [
        (469, 65),
        (642, 65),
        (151, 104),
        (989, 100),
        (60, 301),
        (1032, 359),
        (486, 572),
        (614, 572),
    ]:
        light(s, V(x, y), 78, (255, 117, 25), 0.32 + 0.07 * sin(6 * t + x))
    for j, (x, y) in enumerate(
        [
            (49, 190),
            (206, 116),
            (375, 68),
            (461, 186),
            (674, 179),
            (849, 104),
            (1053, 213),
            (962, 458),
            (191, 562),
            (103, 480),
            (212, 432),
            (275, 496),
        ]
    ):
        k = max(0, sin(t * 2 + j * 17))
        if k:
            star(s, V(x, y), 5 * k, "cbffff")
    age = t - getattr(g, "loot_time", -10)
    for j in range(5):
        k = (t * 0.6 + j * 0.381) % 1
        ripple(
            s, V(117 + j * 34, 398 + (j * 37) % 115), 18 * sin(pi * k), "41bcce", 0.29
        )
    if g.progress.crystal_loot:
        open_chest(s, age)
    if not g.progress.crystal_loot:
        light(s, CHEST, 65, (244, 161, 39), 0.34 + 0.16 * sin(4 * t))
        star(s, CHEST + V(11, -17), 4 + 2 * sin(5 * t), "fff6a2")
    elif age < 1:
        for j in range(15):
            star(
                s,
                CHEST + V(sin(j * 17) * 70 * age, -age * (42 + j * 3)),
                6 * (1 - age),
                "ffed94",
            )
    reveal(screen, s, CAVE - cam, alpha, True)
