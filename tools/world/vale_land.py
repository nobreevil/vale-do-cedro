"""Bake Vale's pixel-art ground and matching material map. PYTHONPATH=src python tools/world/vale_land.py [3-3 4-3 ...]

Com blocos na linha de comando refaz só eles e aproveita o resto da máscara."""

from functools import lru_cache
from random import Random
import sys
import numpy as np
import pygame as pg
from vale.world.vale import ROOT, BUILDINGS, OPEN
from vale.world import depths, leste, moon, route3, sul

OUT = ROOT / "ground"
COLUMNS = 10        # blocos de 16 casas: os andares de depths.py ficam nos dois últimos
ROWS = 20           # 8..13 leste de Kanto (leste.py); 14..19 Centro-Sul & Planalto (sul.py)
# Radius and points in world cells. Junctions share endpoints with the door walks.
PAVING = [
    (1.23, (-18, 16), (27, 16)),
    (1.1, (16, 11), (16, 15), (16, 18)),
    (0.85, (9, 13), (9, 16)),
    (0.88, (22, 13), (22, 16)),
    (1.02, (-15, 23), (8, 23)),
    (0.62, (0.95, 16), (0.95, 23)),
    (0.62, (8.08, 23), (8.08, 16)),
    (3.36, (16, 15), (16, 15)),
    (1.28, (43, -24), (43, -4)),
    (1.03, (31, -16), (55, -16)),
    (1.12, (31, -6), (55, -6)),
    (2.2, (43, -16), (43, -16)),
    (1.45, (12, -64), (12, -52)),
    (1.08, (3, -63), (21, -63)),
    (1.08, (5, -54), (19, -54)),
    (3.0, (12, -60.7), (12, -60.7)),
]
TRAILS = [
    (
        0.85,
        (-18, 12),
        (-18, 16),
        (-15, 20),
        (-15, 29),
        (-10, 30),
        (-3, 30),
        (2, 31),
        (9, 32),
        (9, 35),
    ),
    (0.6, (6.2, 16), (6.2, 10.6), (8, 8.4), (8, 5)),
    (0.84, (16, 17), (15.5, 20), (16, 24), (14, 26), (9, 28), (9, 32)),
    (0.75, (8, 23.4), (11, 24.2), (16, 24), (21, 25), (24, 24), (25, 18), (24, 16)),
    (0.66, (0.95, 23), (0.95, 25), (1.5, 28.4), (0, 30.4)),
    (1.1, (23, 16), (57, 16), (57, 9)),
    (1.05, (43, 22), (43, 17), (43, 5), (42.6, 2), (43, -7)),
    (
        0.83,
        (43, -23),
        (43, -29),
        (35, -29),
        (32, -36),
        (24, -36),
        (24, -39),
        (13, -44),
        (13, -54),
    ),
    (0.67, (10, -48), (13, -47), (17, -48)),
]
TRAILS += route3.TRAILS
PAVING += route3.YARD
PAVING += [(0.74, (x - w / 150, y + 0.52), (x + w / 150, y + 0.52)) for name, (x, y, i, w) in BUILDINGS.items() if name.startswith('vr_')]
for name, (x, y, _, _) in BUILDINGS.items():
    if name in ("home", "care", "shop") or name.startswith("r3_"):
        continue
    dest = 16 if y == 12 else 23 if y == 21 else y + 1.8
    if y < 0:
        dest = -6 if y == -9 else y + 2
    (PAVING if y < 22 else TRAILS).append((0.77, (x, y - 0.4), (x, dest)))


def distance(x, y, lines):
    d = np.full(x.shape, 100, np.float32)
    x0, x1 = x.min() - 5, x.max() + 5
    y0, y1 = y.min() - 5, y.max() + 5
    for width, *pts in lines:
        for (u, v), (a, b) in zip(pts, pts[1:]):
            if min(a, u) > x1 or max(a, u) < x0 or min(b, v) > y1 or max(b, v) < y0:
                continue
            dx, dy = a - u, b - v
            t = np.clip(
                ((x - u) * dx + (y - v) * dy) / max(0.001, dx * dx + dy * dy), 0, 1
            )
            d = np.minimum(
                d, np.sqrt((x - u - t * dx) ** 2 + (y - v - t * dy) ** 2) - width
            )
    return d


def hash2(i, j):
    h = (i * 23743 + j * 15485863).astype(np.int64)
    h = (h ^ (h >> 13)) * 1274126177
    return (((h ^ (h >> 16)) & 65535) / 32768 - 1).astype("f")


def noise(x, y, s):
    a, b = x / s, y / s
    i, j = np.floor(a).astype("i"), np.floor(b).astype("i")
    u, v = a - i, b - j
    return (
        ((1 - u) * hash2(i, j) + u * hash2(i + 1, j)) * (1 - v)
        + ((1 - u) * hash2(i, j + 1) + u * hash2(i + 1, j + 1)) * v
    ).astype("f")


def palette(color, luma):
    return np.array(color, dtype="f") + luma[..., None]


def roundel(x, y, paving, grain, m):
    """Praça de Pallet: pedras em leque ao redor do chafariz, com duas faixas de borda."""
    dx, dy = (x - 16) * 32, (y - 15) * 32
    r = np.hypot(dx, dy)
    ring = np.floor(r / 9)
    count = np.maximum(6, np.round(ring * 9 * 6.2832 / 15))
    a = (np.arctan2(dy, dx) / 6.2832 + 0.5) * count + (ring % 2) * 0.5
    part = np.floor(a) % count
    u, v = (a - np.floor(a)) * r * 6.2832 / count, r % 9
    tone = 15 * hash2(ring * 131, part) + 7 * grain + 6 * m
    joint = (u < 1) | (v < 1)
    # A luz vem de cima: a aresta clara muda de lado conforme o ângulo.
    lit = np.where(dy > 0, v < 2, v >= 8)
    tone = tone + np.where(lit, 15, np.where(np.where(dy > 0, v >= 8, v < 2), -14, 0))
    band = (ring == 4) | (ring == 10)
    inner = ring < 4
    stone = palette((206, 201, 190), tone * .8)
    stone[inner] = palette((214, 208, 196), tone * .8)[inner]
    stone[band] = palette((112, 148, 170), tone * .8)[band]
    stone[joint] = palette((142, 139, 133), tone * 0.35)[joint]
    disc = r < 99
    paving[disc] = stone[disc]


@lru_cache(1)
def tiles():
    a = pg.image.load(ROOT / "viridian" / "calcada.png")
    return pg.surfarray.array3d(pg.transform.smoothscale(a.convert_alpha() if pg.display.get_surface() else a, (192, 192))).swapaxes(0, 1).astype("f")


def sidewalk(x, y, X, Y, field, mat, m, grain, lines=PAVING, tone=(1, 1, 1), d=None):
    """Calçada das cidades: lajotas claras com meio-fio, sem as beiradas gastas das vilas."""
    d = distance(x, y, lines) if d is None else d
    if d.min() > 1:
        return d
    lawn = (d < .16) & (d >= .07)
    field[lawn] *= .74
    stone = tiles()[Y.astype(int) % 192, X.astype(int) % 192] * .93 * np.array(tone, "f") + (4 * m + 2 * grain)[..., None]
    field[d < -.1] = stone[d < -.1]
    edge = (d < .07) & (d >= -.1)
    # Meio-fio em blocos, claro em cima e com a face sombreada do lado de fora.
    seam = ((X.astype(int) % 24 == 0) | (Y.astype(int) % 24 == 0)) * 26
    field[edge] = palette((198, 197, 194), 3 * grain - seam)[edge]
    field[(d < .07) & (d >= .015)] = (134, 134, 138)
    field[(d < -.07) & (d >= -.1)] = (150, 147, 142)
    mat[d < .06] = 2
    return d


def massif(x, y, X, Y, field, mat, tint, light, boxes=OPEN, limit=-44.6):
    """Serra ao norte: platôs em degraus, com face de pedra voltada para o sul."""
    lift = 27 / 32 + 0.3 + 0.24 * noise(X, Y * 0, 57) + 0.06 * noise(X, Y * 0, 13)

    def level(up):
        yy, YY = y - up / 32, Y - up
        d = np.full(x.shape, 99, np.float32)
        deep = d.copy()
        for bx, by, w, h in boxes:
            u = np.maximum(np.maximum(bx - 0.5 - x, x - (bx + w - 0.5)), 0)
            # A face desce sobre a casa fechada ao norte, nunca sobre o chão livre.
            v = np.maximum(np.maximum(by - 0.5 - lift - yy, yy - (by + h - 0.5)), 0)
            d = np.minimum(d, np.hypot(u, v))
            deep = np.minimum(deep, np.hypot(u * 0.12, v))   # só sobe para o norte, sem lascas verticais
        rise = 1 + deep * 0.42 + 0.8 * noise(X, YY, 190) + 0.1 * noise(X, YY, 37)
        return np.where((d > 0.02) & (yy < limit), np.clip(np.floor(rise), 1, 9), 0), d

    ground = field.copy()
    here, d = level(0)
    if not here.any() and not level(26)[0].any():
        return
    shut = np.ones(x.shape, bool)
    for bx, by, w, h in boxes:
        shut &= (x < bx - 0.6) | (x > bx + w - 0.4) | (y < by - 0.6) | (y > by + h - 0.4)
    drop = np.full(x.shape, 99, np.float32)
    for k in range(26, 0, -2):
        drop[level(k)[0] > here] = k
    rock = (here > 0) | (drop < 27) & shut
    face = rock & (drop < 27)
    top = rock & ~face

    def lay(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    crack = abs(noise(X, Y, 23) + 0.5 * noise(X, Y, 9))
    flat = tint * 0.7 + 5 * here + np.where(crack < 0.035, -26, np.where(crack < 0.075, 8, 0))
    lay(top, palette((150, 138, 112), flat - 12))
    green = top & (noise(X, Y, 61) + 0.35 * noise(X, Y, 13) > 0.18)
    lay(green, palette((112, 130, 66), tint * 0.8))
    # Nas laterais o chão muda aos poucos, sem emenda reta.
    mix = np.clip(d / 2.2 + 0.45 * noise(X, Y, 37) + 0.25 * noise(X, Y, 11), 0, 1)[..., None]
    field[top] = (ground * (1 - mix) + field * mix)[top]
    # Sombra no platô logo abaixo de cada face.
    near = np.full(x.shape, 99, np.float32)
    for k in (34, 30, 27):
        near[(level(k)[0] > here) & ~face] = k
    field[top & (near < 40)] *= 0.72
    bend = X + 6 * noise(X, Y, 15) + 3 * noise(X, Y, 5)
    slab = np.floor(bend / 17)
    split = 5 + 5 * (hash2(slab, 4) + 1)
    u = bend - slab * 17
    part = slab * 2 + (u > split)
    gap = np.minimum(u, abs(u - split))
    v = (Y + 9 * hash2(part, 7) + 3 * noise(X, Y, 9)) % 15
    tone = 15 * hash2(part, 2) + light + np.where(gap < 1, -36, np.where(gap < 2.1, 13, 0))
    tone = tone + np.where(v < 1.1, -20, np.where(v < 2.4, 11, 0)) + 22 - 1.9 * drop
    lay(face, palette((134, 121, 101), tone))
    lay(face & (drop <= 2), palette((211, 200, 160), light))
    tuft = hash2(np.floor(X / 13), 15) > 0.1
    lay(face & tuft & (drop < 5 + 3 * hash2(np.floor(X / 3), 12)), palette((110, 138, 60), tint * 0.8))
    mat[shut & (y < limit)] = 5


def cliff(line, climb, x, y, X, Y, layer, field, mat, tint, light, lip=route3.lip):
    """Paredão voltado para o sul, com a subida em degraus onde a trilha cruza."""
    ends = np.clip(np.minimum(x - line[0][0], line[-1][0] - x) / 1.3, 0, 1)
    wobble = 0.15 * noise(X, Y * 0, 21) + 0.03 * hash2(np.floor(X / 4), 8)
    high = route3.RISE * ends + 0.07 * noise(X, Y * 0 + 40, 9) * ends
    d = y - lip(line, x) - wobble
    way = abs(x - climb) < route3.STEP
    face = (d >= 0) & (d < high) & (ends > 0.05)
    # Sombra no chão ao pé da rocha.
    foot = (d >= high) & (d < high + 0.34) & (ends > 0.05) & ~way
    field[foot] *= (0.62 + 0.38 * np.clip((d - high) / 0.34, 0, 1))[foot][:, None]
    wall = face & ~way
    # Lajes verticais tortas: fendas longas, poucas quebras e faces em tons distintos.
    warp = X + 5 * noise(X, Y, 13) + 3 * noise(X, Y, 5)
    slab = np.floor(warp / 19)
    split = 6 + 6 * (hash2(slab, 4) + 1)
    u = warp - slab * 19
    part = slab * 2 + (u > split)
    near = np.minimum(u, abs(u - split))
    ledge = np.floor((Y + 9 * hash2(part, 7) + 3 * noise(X, Y, 9)) / 17)
    v = (Y + 9 * hash2(part, 7) + 3 * noise(X, Y, 9)) % 17
    broken = hash2(part, ledge) > 0.05
    tone = 13 * hash2(part, 2) + 6 * hash2(part, ledge) + 11 * noise(X, Y, 7) + light * 0.8
    tone = tone + np.where(near < 1, -37, np.where(near < 2.2, 13, 0))
    tone = tone + np.where(broken & (v < 1.2), -27, np.where(broken & (v < 2.6), 14, 0))
    tone = tone + 20 - 58 * np.clip(d / route3.RISE, 0, 1)
    layer(wall, palette((139, 122, 98), tone))
    layer(wall & (d > high - 0.07), palette((62, 52, 46), light * 0.3))
    # Borda iluminada e tufos de capim caindo sobre a pedra.
    layer(wall & (d < 0.07), palette((214, 199, 150), light * 0.5))
    hang = 0.1 + 0.13 * np.clip(hash2(np.floor(X / 3), 12), 0, 1)
    tuft = hash2(np.floor(X / 17), 15) > -0.1
    layer(wall & tuft & (d < hang), palette((104, 137, 58), tint * 0.8))
    layer(wall & tuft & (d < 0.035), palette((158, 180, 86), tint * 0.5))
    # Degraus largos de terra batida presos por toras.
    ramp = face & way
    k = np.floor(d / route3.RISE * 7)
    rise = d / route3.RISE * 7 - k
    layer(ramp, palette((198, 157, 98), tint * 0.6 + 12 - 7 * k))
    layer(ramp & (rise > 0.6), palette((133, 88, 51), light - 4 * k))
    layer(ramp & (rise > 0.6) & (rise < 0.74), palette((196, 141, 84), light * 0.6))
    layer(ramp & (rise > 0.9), (70, 46, 34))
    side = face & (abs(abs(x - climb) - route3.STEP) < 0.075)
    layer(side, palette((92, 77, 62), light))
    mat[wall] = 5
    mat[ramp] = 1


def cavern(x, y, X, Y, field, mat, tint, light):
    """Monte Lua: piso, trilha, água, parede voltada para o sul e teto de rocha."""
    def edge(lift=0.):
        v = Y + 32 * lift
        return distance(x, y + lift, moon.FLOOR) + .2 * noise(X, v, 23) + .34 * noise(X, v, 64) + .07 * noise(X, v, 7)

    def lay(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    gap = edge()
    if gap.min() > 6:
        return
    floor = gap < 0
    north = -y - 62.5                   # o último salão tem pedra azulada
    hall = np.clip(north / 2.5, 0, 1)[..., None]
    broad, m = noise(X, Y, 61), noise(X, Y, 17)
    # Lajes gastas de tamanhos irregulares.
    warp, wide = X + 6 * noise(X, Y, 19), Y + 5 * noise(X + 90, Y, 15)
    row = np.floor(wide / 22)
    col = np.floor((warp + 17 * hash2(row, 3)) / 31)
    seam = ((wide % 22) < 1.1) | (((warp + 17 * hash2(row, 3)) % 31) < 1.1)
    tone = tint * .55 + 7 * hash2(row, col) + 9 * broad
    base = palette((126, 112, 108), tone) * (1 - hall) + palette((112, 118, 146), tone) * hall
    base[seam] *= .8
    lay(floor, base)
    way = distance(x, y, moon.PATH) + .1 * m + .05 * noise(X, Y, 5)
    lay(floor & (way < .1), palette((126, 102, 82), tint * .6))
    lay(floor & (way < 0), palette((176, 143, 103), tint * .7 - 10 * np.clip(way + .3, 0, .3) / .3))
    # Trilho da mina: dormentes e dois perfis de ferro.
    x0, x1, ry = moon.RAIL
    dy = (y - ry) * 32
    rail = floor & (x > x0) & (x < x1)
    tie = rail & (abs(dy) < 11) & (X % 15 < 6)
    lay(tie, palette((98, 66, 46), light + np.where(X % 15 < 1, 24, 0)))
    for side in (-7, 6):
        lay(rail & (dy > side + 1) & (dy < side + 3), (44, 38, 44))
        lay(rail & (dy >= side - 1) & (dy <= side + 1), palette((146, 150, 162), 9 * m))
        lay(rail & (dy >= side - 1) & (dy < side), (206, 212, 222))
    # Clareira redonda sob a abertura do teto, com musgo na borda.
    r = np.hypot(x - moon.RING.x, (y - moon.RING.y) * 1.32)
    lay(floor & (r < 2.75 + .3 * m), palette((92, 122, 104), tint * .9))
    lay(floor & (r < 2.35 + .2 * m), palette((150, 156, 176), tone))
    ring = floor & ((abs(r - 1.98) < .05) | (abs(r - 1.2) < .04))
    lay(ring, palette((104, 110, 140), light))
    # Lago: margem clara, água funda azul-esverdeada e brilho nas ondas.
    lake = distance(x, y, moon.LAKE) + .3 * noise(X, Y, 37) + .1 * m
    lay(floor & (lake < .34), palette((112, 104, 116), tint * .5))
    lay(floor & (lake < .1), palette((80, 80, 98), light))
    deep = np.clip(-lake * .8, 0, 1)[..., None]
    wave = noise(X, Y * 3, 12) + .5 * noise(X, Y * 3, 5)
    water = palette((66, 156, 168), wave * 14) - deep * [38, 76, 52]
    water[lake > -.08] = [150, 214, 214]
    lay(floor & (lake < 0), water)
    # Parede: a menor distância até o piso ao sul dá a altura em cada ponto.
    high = np.full(x.shape, 9., np.float32)
    for k in np.linspace(moon.FACE, 0, 34):
        high[edge(k) < 0] = k
    wall = ~floor & (high < moon.FACE)
    up = high / moon.FACE               # 0 no pé, 1 na borda
    bend = X + 5 * noise(X, Y, 13) + 3 * noise(X, Y, 5)
    slab = np.floor(bend / 21)
    split = 7 + 6 * (hash2(slab, 4) + 1)
    u = bend - slab * 21
    part = slab * 2 + (u > split)
    near = np.minimum(u, abs(u - split))
    v = (Y + 9 * hash2(part, 7) + 3 * noise(X, Y, 9)) % 19
    rock = 12 * hash2(part, 2) + 10 * m + light * .7 + 40 * up - 22
    rock += np.where(near < 1, -30, np.where(near < 2.2, 11, 0)) + np.where(v < 1.2, -20, np.where(v < 2.6, 10, 0))
    lay(wall, palette((112, 98, 98), rock) * (1 - hall) + palette((98, 102, 130), rock) * hall)
    lay(wall & (up < .06), (40, 33, 42))
    lay(wall & (up > .93), palette((178, 164, 156), light * .5))
    foot = floor & (edge(-.32) > 0)
    field[foot] *= .72
    # Teto: rocha escura que se perde no fundo, com um fio de luz na borda.
    roof = ~floor & ~wall
    depth = np.clip(gap / 2.6, 0, 1)[..., None]
    lay(roof, palette((58, 50, 66), 8 * hash2(slab, np.floor(Y / 15)) + 9 * m + light * .4) * (1 - depth) + np.array([19, 16, 25]) * depth)
    lay(roof & (gap < .09), palette((120, 108, 118), light * .5))
    mat[...] = np.where(floor, np.where(lake < .04, 3, np.where(way < 0, 1, 0)), 5)


# Cores de cada andar fundo: laje, terra da trilha, borda da trilha, parede, teto e fundo do teto.
TONES = dict(
    mina=((124, 100, 86), (184, 142, 92), (120, 90, 66), (112, 88, 80), (58, 44, 52), (18, 13, 20)),
    gelo=((112, 140, 166), (190, 208, 214), (120, 150, 172), (90, 118, 152), (42, 58, 84), (10, 16, 30)),
    fogo=((92, 72, 72), (146, 104, 80), (84, 58, 52), (92, 64, 60), (48, 32, 36), (16, 8, 12)),
    cume=((152, 154, 146), (196, 178, 140), (128, 122, 104), (132, 128, 130), (0, 0, 0), (0, 0, 0)),
)


def terrace(f, x, y, X, Y, field, mat, tint, light):
    """Andar de depths.py. No cume a rocha desce para as nuvens em vez de subir até o teto."""
    slate, dirt, rim, stone, shade, abyss = TONES[f.mood]
    peak = f.mood == 'cume'

    def edge(lift=0.):
        v = Y + 32 * lift
        return distance(x, y + lift, f.floor) + .2 * noise(X, v, 23) + .34 * noise(X, v, 64) + .07 * noise(X, v, 7)

    def lay(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    gap = edge()
    floor = gap < 0
    broad, m = noise(X, Y, 61), noise(X, Y, 17)
    if f.mood == 'gelo':
        # Placas de gelo grandes, com trincas claras e manchas de neve.
        warp, wide = X + 11 * noise(X, Y, 33), Y + 9 * noise(X + 90, Y, 27)
        row = np.floor(wide / 41)
        col = np.floor((warp + 29 * hash2(row, 3)) / 57)
        seam = ((wide % 41) < 1.2) | (((warp + 29 * hash2(row, 3)) % 57) < 1.2)
        tone = tint * .4 + 6 * hash2(row, col) + 10 * broad
        lay(floor, palette(slate, tone))
        gleam = abs(noise(X + Y * .7, Y, 37)) < .035
        lay(floor & gleam, palette((160, 192, 214), tone))
        lay(floor & seam, palette((172, 206, 224), light * .5))
        snow = noise(X, Y, 71) + .4 * noise(X, Y, 15)
        lay(floor & (snow > .3), palette((196, 210, 220), tint * .5))
        lay(floor & (snow > .42), palette((218, 230, 236), tint * .4))
    elif f.mood == 'fogo':
        # Basalto em placas, com fendas que ainda brilham.
        warp, wide = X + 9 * noise(X, Y, 21), Y + 8 * noise(X + 90, Y, 19)
        row = np.floor(wide / 27)
        col = np.floor((warp + 21 * hash2(row, 3)) / 35)
        u, v = (warp + 21 * hash2(row, 3)) % 35, wide % 27
        tone = tint * .5 + 8 * hash2(row, col) + 8 * broad
        lay(floor, palette(slate, tone))
        seam = (u < 1.4) | (v < 1.4)
        lay(floor & ((u >= 1.4) & (u < 2.8) | (v >= 1.4) & (v < 2.8)), palette((112, 90, 86), tone))
        lay(floor & seam, (44, 30, 34))
        hot = noise(X, Y, 53) + .3 * noise(X, Y, 11)
        lay(floor & seam & (hot > .34), palette((206, 84, 32), light))
        lay(floor & seam & (hot > .5), palette((246, 158, 60), light))
    elif peak:
        turf = noise(X, Y, 83) + .4 * noise(X, Y, 19)
        warp, wide = X + 8 * noise(X, Y, 23), Y + 7 * noise(X + 90, Y, 17)
        row = np.floor(wide / 25)
        col = np.floor((warp + 19 * hash2(row, 3)) / 36)
        seam = ((wide % 25) < 1.1) | (((warp + 19 * hash2(row, 3)) % 36) < 1.1)
        tone = tint * .6 + 8 * hash2(row, col) + 8 * broad
        lay(floor, palette(slate, tone))
        lay(floor & seam, palette((112, 112, 110), tone * .5))
        lay(floor & (turf > -.04), palette((104, 126, 84), tint * .8))
        lay(floor & (turf > .02), palette((116, 146, 82), tint))
        # Neve onde o cume é mais alto.
        snow = turf * -1 + np.clip((-y - 66) / 9, -.7, .8)
        lay(floor & (snow > .3), palette((190, 200, 210), tint * .5))
        lay(floor & (snow > .38), palette((232, 238, 242), tint * .35))
    else:
        warp, wide = X + 6 * noise(X, Y, 19), Y + 5 * noise(X + 90, Y, 15)
        row = np.floor(wide / 22)
        col = np.floor((warp + 17 * hash2(row, 3)) / 31)
        seam = ((wide % 22) < 1.1) | (((warp + 17 * hash2(row, 3)) % 31) < 1.1)
        tone = tint * .55 + 7 * hash2(row, col) + 9 * broad
        lay(floor, palette(slate, tone))
        lay(floor & seam, palette([c * .78 for c in slate], tone * .8))
        # Veios de ametista na rocha.
        vein = abs(noise(X + 40, Y, 47) + .25 * noise(X, Y, 9))
        lay(floor & (vein < .025), palette((150, 108, 178), light))
    way = distance(x, y, f.path) + .1 * m + .05 * noise(X, Y, 5)
    lay(floor & (way < .1), palette(rim, tint * .6))
    lay(floor & (way < 0), palette(dirt, tint * .7 - 10 * np.clip(way + .3, 0, .3) / .3))
    pool = np.full(x.shape, 9., np.float32)
    if f.pool:
        pool = distance(x, y, f.pool) + .3 * noise(X, Y, 37) + .1 * m
        if f.mood == 'fogo':
            lay(floor & (pool < .42), palette((60, 40, 42), tint * .5))
            lay(floor & (pool < .16), palette((34, 22, 26), light))
            lay(floor & (pool < .05), palette((176, 62, 26), light))
            crust = noise(X, Y * 1.6, 19) + .4 * noise(X, Y, 7)
            lava = palette((232, 104, 28), 20 * crust)
            lava[crust > .38] = (252, 186, 74)
            lava[(crust < -.34) & (pool < -.25)] = (128, 40, 26)
            lay(floor & (pool < 0), lava)
        else:
            lay(floor & (pool < .34), palette((132, 158, 176) if not peak else (128, 124, 106), tint * .5))
            lay(floor & (pool < .1), palette((84, 110, 140) if not peak else (90, 92, 92), light))
            deep = np.clip(-pool * .8, 0, 1)[..., None]
            water = palette((84, 178, 204), 14 * noise(X, Y * 3, 12)) - deep * [46, 82, 50]
            water[pool > -.08] = (176, 228, 236)
            lay(floor & (pool < 0), water)
    # Parede ao norte do piso, ou barranco ao sul dele quando o andar é um cume.
    high = np.full(x.shape, 9., np.float32)
    tall = depths.DEEP * (1.25 if peak else 1)
    for k in np.linspace(tall, 0, 34):
        high[edge(-k if peak else k) < 0] = k
    wall = ~floor & (high < tall)
    up = high / tall
    if peak:
        up = 1 - up
    bend = X + 5 * noise(X, Y, 13) + 3 * noise(X, Y, 5)
    slab = np.floor(bend / 21)
    split = 7 + 6 * (hash2(slab, 4) + 1)
    u = bend - slab * 21
    part = slab * 2 + (u > split)
    near = np.minimum(u, abs(u - split))
    v = (Y + 9 * hash2(part, 7) + 3 * noise(X, Y, 9)) % 19
    rock = 12 * hash2(part, 2) + 10 * m + light * .7 + 40 * up - 22
    rock += np.where(near < 1, -30, np.where(near < 2.2, 11, 0)) + np.where(v < 1.2, -20, np.where(v < 2.6, 10, 0))
    lay(wall, palette(stone, rock))
    if f.mood == 'gelo':
        # Pingentes de gelo na beira da parede.
        icicle = 1 - up < .16 + .22 * np.clip(hash2(np.floor(X / 7), 5), 0, 1) * (1 - abs(X % 7 - 3) / 4)
        lay(wall & icicle, palette((188, 222, 240), light))
    if peak:
        cap = wall & (1 - up < .05 + .07 * np.clip(hash2(np.floor(X / 4), 12), 0, 1))
        lay(cap, palette((206, 210, 196), light * .5))
    else:
        lay(wall & (up < .06), tuple(round(c * .34) for c in stone))
        lay(wall & (up > .93), palette([min(255, c * 1.55) for c in stone], light * .5))
        foot = floor & (edge(-.32) > 0)
        field[foot] *= .72
    rest = ~floor & ~wall
    if peak:
        # Mar de nuvens: três camadas, mais claras perto do cume, com a serra azulada por baixo.
        puff = noise(X, Y * 1.7, 97) + .55 * noise(X, Y * 1.6, 41) + .3 * noise(X, Y * 1.5, 17) + .1 * noise(X, Y, 7)
        sky = palette((118, 146, 178), 8 * noise(X, Y, 50))
        for level, tone in ((-.5, (146, 172, 200)), (-.2, (178, 198, 218)), (.1, (208, 222, 234)), (.42, (232, 240, 246))):
            sky[puff > level] = palette(tone, 5 * m)[puff > level]
        lit = (puff > -.2) & (np.roll(puff, 4, 0) <= -.2) | (puff > .1) & (np.roll(puff, 4, 0) <= .1)
        sky[lit] = palette((244, 249, 252), 3 * m)[lit]
        lay(rest, sky)
        # Neblina que sobe pelo pé do barranco.
        haze = np.clip(1.25 - up * 2.6 + .5 * noise(X, Y, 29), 0, 1)[..., None]
        field[wall] = (field * (1 - haze) + np.array([206, 220, 232]) * haze)[wall]
    else:
        depth = np.clip(gap / 2.6, 0, 1)[..., None]
        lay(rest, palette(shade, 8 * hash2(slab, np.floor(Y / 15)) + 9 * m + light * .4) * (1 - depth) + np.array(abyss) * depth)
        lay(rest & (gap < .09), palette([c * 1.9 for c in shade], light * .5))
    mat[...] = np.where(floor, np.where(pool < .04, 3, np.where(way < 0, 1, 0)), 5)



def planks(rect, u, v, half, grain, layer):
    """Tábuas atravessadas, com vigas nas beiras e pregos."""
    tone = hash2(np.floor(u / 9), 1) * 17 + grain * 6 + noise(u * 5, v, 14) * 15
    light = tone + np.where(u % 9 == 0, -60, np.where(u % 9 == 1, 28, 0))
    layer(rect, palette((166, 112, 66), light))
    layer(rect & (abs(v) > half - 4), palette((102, 62, 38), tone))
    layer(rect & (abs(v) == int(half) - 3), palette((218, 162, 92), tone))
    layer(rect & (u % 9 == 5) & (abs(v) == int(half) - 6), (59, 45, 35))


def seabed(shore, X, Y, tint, m):
    """Fundo de areia e pedra. A superfície viva é desenhada no jogo por vale.world.water."""
    deep = np.clip(-shore * 0.51, 0, 1)[..., None]
    dune = noise(X + 9 * m, Y * 2.6, 13)
    ripple = np.sin((Y + 5 * noise(X, Y, 29) + X * 0.22) * 0.62) > 0.72
    bed = palette((206, 182, 126), tint * 0.5 + 9 * dune - 13 * ripple) - deep * [142, 96, 22]
    weed = (noise(X, Y, 23) > 0.42) & (shore < -0.75) & (shore > -3.6)
    bed[weed] = bed[weed] * [0.62, 0.84, 0.74]
    pebble = (noise(X, Y * 1.4, 5) > 0.66) & (shore < -0.16) & (shore > -1.7)
    bed[pebble] = bed[pebble] * 0.74
    return bed


def east_side(x, y, X, Y, tint, grain, fleck, m, broad):
    """Rota 4 até o porto de Vermilion, lido de leste.py."""
    field = palette((107, 152, 67), tint)
    mat = np.zeros(x.shape, "uint8")
    light = 9 * grain + 6 * m

    def layer(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    # Rota 4 ainda é pé de serra: terra clara e capim ralo até a entrada de Cerulean.
    dry = np.clip((7.5 - x) / 5, 0, 1) * np.clip((80 - y) / 4, 0, 1) * np.clip(.55 + 1.5 * noise(X, Y, 118) + .35 * m, 0, .92)
    # Perto do mar o gramado fica mais claro e quente.
    warm = np.clip((y - 104) / 8, 0, 1)[..., None]
    field = field + warm * [13, 6, -4]
    field = field * (1 - dry[..., None]) + palette((158, 142, 102), tint) * dry[..., None]
    path = distance(x, y, leste.TRAILS) + m * .14 + fleck * .07 + grain * .037
    layer(path < .13, palette((139, 139, 63), tint))
    layer(path < .04, palette((169, 135, 74), tint * .83))
    layer(path < 0, palette((206, 164, 99), tint * .68 - np.clip((path + .3) * 65, 0, 19)))
    mat[path < 0] = 1
    # Água: rio, lago dos pedalinhos, poça da Rota 6 e o mar com cais reto.
    river = abs(x - (leste.RIVER + .5 * np.sin(y * .41))) - (3.5 + .5 * np.cos(y * .63))
    lake = distance(x, y, leste.LAKES)
    left, right, top, edge = leste.QUAY
    beyond = np.maximum(np.maximum(left - x, x - right), 0)
    coast = edge + .55 + np.clip(beyond / 2.5, 0, 1) * (1.6 + np.sin(x * .41) * 1.06 + .45 * np.sin(x * .89))
    sea = coast - y
    soft = .23 * broad + .16 * m + .057 * fleck
    sea = sea + soft * np.clip(beyond / 1.5, 0, 1)
    shore = np.minimum(np.minimum(river, lake) + soft, sea)
    quay = (x > left) & (x < right) & (y > top) & (y < edge)
    front = (x > left) & (x < right) & (y >= edge) & (y < edge + .6)
    sand = (shore < 1.05 + .26 * m) & (path > 0) & ((sea > 1.2) | (beyond > 0)) & ~quay
    town = distance(x, y, leste.STREETS)
    sand &= town > .15
    layer(sand, palette((230, 195, 130), tint * .65))
    layer((shore < .21) & sand, palette((194, 158, 101), tint * .54))
    water = shore < 0
    layer(water, seabed(shore, X, Y, tint, m))
    mat[water] = 3
    # Calçadas: brancas em Cerulean, cor de areia em Vermilion.
    for lines, tone, part in ((leste.STREETS + DOORS_EAST, (.97, 1.01, 1.05), y < 95), (leste.STREETS + DOORS_EAST, (1.05, 1., .9), y >= 95)):
        if part.any():
            canvas, kind = field.copy(), mat.copy()
            d = distance(x, y, lines)
            harbor = np.maximum(np.maximum(left - x, x - right), np.maximum(top - y, y - edge))
            sidewalk(x, y, X, Y, canvas, kind, m, grain, tone=tone, d=np.minimum(d, harbor))
            field[part], mat[part] = canvas[part], kind[part]
    # Face do cais: blocos molhados, faixa de limo e a borda de concreto.
    row = np.floor((Y - 5) / 8)
    u = X + 11 * (row % 2)
    rock = palette((132, 128, 124), 10 * hash2(np.floor(u / 23), row) + light)
    rock[(u % 23 == 0) | ((Y - 5) % 8 == 0)] *= .66
    layer(front, rock)
    layer(front & (y > edge + .4), palette((74, 96, 78), light))
    layer((x > left) & (x < right) & (abs(y - edge) < .1), palette((232, 190, 74), np.where(X % 32 < 16, -120, 6)))
    layer((x > left) & (x < right) & (y > edge + .1) & (y < edge + .16), (70, 66, 66))
    mat[front] = 5
    for cx0, cy0, rx, ry in leste.MOLHES:
        pier = rx < ry
        dx, dy = X - round((cx0 + 32) * 32), Y - round((cy0 + 80) * 32)
        rect = (abs(dx) <= rx * 32) & (abs(dy) <= ry * 32)
        shade = (mat == 3) & (abs(dx + 2) <= rx * 32 + 1) & (abs(dy - 9) <= ry * 32 + 1)
        field[shade] *= [.54, .61, .68]
        planks(rect, *((dy, dx) if pier else (dx, dy)), min(rx, ry) * 32, grain, layer)
        mat[rect] = 4
    # Sob a ponte só fica a sombra: o tabuleiro é o desenho do pacote.
    cx0, cy0, rx, ry = leste.BRIDGE
    span = (abs(x - cx0) <= rx) & (abs(y - cy0) <= ry)
    under = (mat == 3) & (abs(x - cx0) <= rx) & (abs(y - cy0 - .8) <= ry + .7)
    field[under] *= [.5, .58, .66]
    mat[span] = 4
    cliff(leste.LEDGE, leste.CLIMB, x, y, X, Y, layer, field, mat, tint, light, lip=lambda _, u: leste.lip(u))
    limit = np.where(x < 9, 66, np.where(x < 47.5, 59, 0)) + 1.2 * noise(X, Y, 90)
    massif(x, y, X, Y, field, mat, tint, 8 * grain + 6 * m, leste.OPEN, limit)
    return field, mat, sand, dry


DOORS_EAST = [(.77, (x, y - .4), (x, y + 2)) for key, (x, y, *_) in leste.BUILDINGS.items() if key != "bill"]


def halls(x, y, X, Y, grain, m):
    """Pisos dos ginásios de Cerulean e Vermilion. Fora deles, escuro."""
    field = np.zeros((*x.shape, 3), "f") + [19, 16, 25]
    mat = np.full(x.shape, 5, "uint8")

    def lay(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    def room(box):
        x0, y0, x1, y1 = box
        return (x >= x0) & (x < x1) & (y >= y0) & (y < y1)

    light = 4 * grain + 5 * m
    inside = room(leste.POOL_HALL)
    mat[inside] = 2
    cell = (np.floor(X / 16) + np.floor(Y / 16)) % 2
    lay(inside, palette((206, 226, 232), light + 9 * cell))
    lay(inside & ((X % 16 == 0) | (Y % 16 == 0)), palette((172, 200, 212), light))
    for box in leste.POOLS:
        x0, y0, x1, y1 = box
        d = np.hypot(np.maximum(np.maximum(x0 + 1 - x, x - x1 + 1), 0), np.maximum(np.maximum(y0 + 1 - y, y - y1 + 1), 0)) - 1
        lay(d < .34, palette((58, 142, 184), light + np.where((X + Y) % 16 < 8, 10, -8)))
        lay(d < .2, palette((238, 246, 248), light))
        wet = d < 0
        lay(wet, palette((66, 172, 204), 9 * (((X // 8) + (Y // 8)) % 2) + light) - np.clip(-d, 0, 1)[..., None] * [34, 48, 26])
        lay(wet & (d > -.14), (150, 214, 226))
        mat[d < .04] = 3
    ax, ay = leste.MISTY
    r = np.hypot(x - ax, (y - ay) * 1.15)
    lay(inside & (abs(x - ax) < 3.92) & (abs(y - ay) < 4.6) & (mat == 2), palette((150, 204, 222), light + 7 * cell))
    lay(inside & (abs(abs(x - ax) - 1.3) < .045) & (abs(y - ay) < 4.6), (242, 250, 252))
    lay(inside & (((abs(abs(x - ax) - 3.92) < .06) & (abs(y - ay) < 4.6)) | ((abs(abs(y - ay) - 4.6) < .06) & (abs(x - ax) < 3.92))), (242, 250, 252))
    lay(inside & (abs(r - 1.5) < .07), (242, 250, 252))
    lay(inside & (r < 1.43), palette((86, 164, 206), light))
    lay(inside & (r < .5), (242, 250, 252))
    # Vermilion: chapas de aço, faixas de cobre e bordas de aviso.
    inside = room(leste.POWER_HALL)
    mat[inside] = 2
    u, v = X % 32, Y % 32
    lay(inside, palette((92, 98, 110), light + 5 * hash2(X // 32, Y // 32)))
    lay(inside & ((u == 0) | (v == 0)), (58, 62, 74))
    lay(inside & ((u == 1) | (v == 1)), (124, 132, 146))
    lay(inside & np.isin(u, (4, 27)) & np.isin(v, (4, 27)), (150, 158, 170))
    ax, ay = leste.SURGE
    arena = inside & (abs(x - ax) < leste.STRIP * 3) & (abs(y - ay) < 4.6)
    lane = np.floor((x - ax) / leste.STRIP)
    lay(arena, palette((70, 74, 86), light))
    copper = arena & (abs((x - ax) / leste.STRIP - lane - .5) < .36)
    lay(copper, palette((186, 112, 62), light + np.where(Y % 12 < 2, -26, 0)))
    lay(copper & (abs(abs((x - ax) / leste.STRIP - lane - .5) - .33) < .03), (232, 168, 104))
    rim = inside & ~arena & (abs(x - ax) < leste.STRIP * 3 + .3) & (abs(y - ay) < 4.9)
    lay(rim, palette((236, 188, 56), light))
    lay(rim & ((X + Y) % 20 < 10), (44, 44, 52))
    return field, mat


def bake_east(cx, cy):
    yy, xx = np.indices((512, 512), dtype="f")
    X, Y = xx + cx * 512, yy + cy * 512
    x, y = X / 32 - 32, Y / 32 - 80
    grain, broad = hash2(X, Y), noise(X, Y, 67)
    fleck, m = noise(X, Y, 4), noise(X, Y, 17)
    tint = 9 * grain + 13 * fleck + 14 * m + 16 * broad
    bare = np.zeros(x.shape, bool)
    if cx < 7:
        field, mat, sand, dry = east_side(x, y, X, Y, tint, grain, fleck, m, broad)
        bare = sand | (dry > .5)
    else:
        field, mat = halls(x, y, X, Y, grain, m)
        for f in depths.ALL.values():
            x0, y0, x1, y1 = depths.bounds(f)
            part = (y >= y0) & (y < y1) & (x >= x0)
            if part.any():
                canvas, kind = field.copy(), mat.copy()
                terrace(f, x, y, X, Y, canvas, kind, tint, 9 * grain + 6 * m)
                field[part], mat[part] = canvas[part], kind[part]
    return finish(cx, cy, field, mat, bare, cx < 7)


DOORS_SOUTH = [(.77, (x, y - .4), (x, y + 2.2)) for _, (x, y, *_) in sul.BUILDINGS.items()]


def south_side(x, y, X, Y, tint, grain, fleck, m, broad):
    """Centro-Sul & Planalto de Kanto (Celadon, Saffron, Lavender, Safári, Fuchsia, Cinnabar, Liga)."""
    field = palette((104, 152, 68), tint)
    mat = np.zeros(x.shape, "uint8")

    def layer(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    # Bioma 1: Lavender fantasmagórica (solo violeta-cinzento sombrio + manchas de névoa fria)
    lav = np.clip((x - 59) / 3.5, 0, 1) * np.clip((175 - y) / 3.5, 0, 1)
    lav_patch = np.clip(.5 + .8 * noise(X, Y, 48) + .3 * m, 0, 1)
    lav_rgb = palette((74, 68, 94), tint * .75) * (1 - .35 * lav_patch[..., None]) + palette((56, 52, 78), tint * .6) * (.35 * lav_patch[..., None])
    field = field * (1 - lav[..., None]) + lav_rgb * lav[..., None]

    # Bioma 2: Ilha Cinnabar vulcânica (placas de basalto escuro com fendas incandescentes de magma!)
    volc = np.clip((13.2 - x) / 2.2, 0, 1) * np.clip((y - 205.5) / 2.5, 0, 1)
    if (volc > 0.01).any():
        light = 9 * grain + 6 * m
        warp, wide = X + 9 * noise(X, Y, 21), Y + 8 * noise(X + 90, Y, 19)
        row = np.floor(wide / 27)
        col = np.floor((warp + 21 * hash2(row, 3)) / 35)
        u, v = (warp + 21 * hash2(row, 3)) % 35, wide % 27
        btone = tint * .45 + 7 * hash2(row, col) + 7 * broad
        basalt = palette((76, 54, 54), btone)
        seam = (u < 1.5) | (v < 1.5)
        basalt[seam] = (38, 24, 28)
        hot = noise(X, Y, 53) + .35 * noise(X, Y, 11)
        glow_mid = seam & (hot > .24)
        glow_hi = seam & (hot > .44)
        basalt[glow_mid] = palette((218, 86, 30), light)[glow_mid]
        basalt[glow_hi] = palette((252, 168, 58), light)[glow_hi]
        field = field * (1 - volc[..., None]) + basalt * volc[..., None]

    # Bioma 3: Caminho da Vitória & Planalto Índigo rochoso (sudeste)
    indigo = np.clip((x - 53) / 4, 0, 1) * np.clip((y - 206) / 4, 0, 1)
    field = field * (1 - indigo[..., None]) + palette((136, 126, 108), tint) * indigo[..., None]

    # Trilhas de terra/cascalho
    path = distance(x, y, sul.TRAILS) + m * .14 + fleck * .07 + grain * .037
    layer(path < .13, palette((142, 134, 72), tint))
    layer(path < .04, palette((170, 138, 80), tint * .84))
    layer(path < 0, palette((204, 166, 106), tint * .70 - np.clip((path + .3) * 65, 0, 19)))
    mat[path < 0] = 1

    # Água: lagoas (Celadon + Safári), enseada sob a Ponte do Silêncio (Rota 12) e canal marinho da Ilha Cinnabar
    soft = .22 * broad + .15 * m + .055 * fleck
    lake = distance(x, y, sul.LAKES) + soft
    # Enseada da Rota 12 sob a ponte vertical (x=70, y=177..195)
    bay12 = np.maximum(np.abs(y - 186.0) - 6.8, np.abs(x - 70.0) - 5.2) + soft
    # Canal marítimo entre Fuchsia e Ilha Cinnabar (x=12..24, y=204..238)
    sea19 = np.maximum(12.2 - x, x - 23.8)
    sea19 = np.maximum(sea19, 206.0 - y) + soft
    shore = np.minimum(np.minimum(lake, bay12), sea19)

    town = distance(x, y, sul.STREETS)
    sand = (shore < 1.05 + .25 * m) & (path > 0) & (town > .18)
    # Areia vulcânica mais quente perto de Cinnabar
    sand_rgb = palette((228, 194, 134), tint * .65) * (1 - .45 * volc[..., None]) + palette((156, 114, 92), tint * .55) * (.45 * volc[..., None])
    layer(sand, sand_rgb)
    layer((shore < .22) & sand, palette((192, 158, 102), tint * .55))
    water = shore < 0
    layer(water, seabed(shore, X, Y, tint, m))
    mat[water] = 3

    # Crateras de lava incandescente nos extremos da Ilha Cinnabar (fora das ruas e hunts!)
    lava_pools = [
        (1.65, (-10.8, 232.8), (-9.2, 232.8)),
        (1.65, (6.8, 232.8), (8.4, 232.8)),
    ]
    lpool = distance(x, y, lava_pools) + .18 * m + .08 * fleck
    in_cinnabar = (x < 12.0) & (y > 226.0)
    if (in_cinnabar & (lpool < .55)).any():
        light = 9 * grain + 6 * m
        layer(in_cinnabar & (lpool < .42), palette((56, 34, 38), tint * .5))
        layer(in_cinnabar & (lpool < .16), palette((32, 18, 22), light))
        layer(in_cinnabar & (lpool < .05), palette((188, 66, 26), light))
        crust = noise(X, Y * 1.6, 19) + .4 * noise(X, Y, 7)
        lava = palette((236, 104, 28), 20 * crust)
        lava[crust > .34] = (255, 196, 78)
        lava[(crust < -.34) & (lpool < -.25)] = (132, 42, 26)
        layer(in_cinnabar & (lpool < 0), lava)
        mat[in_cinnabar & (lpool < .04)] = 3

    # Calçadas das cidades: Saffron azul-gelo, Lavender violeta-frio, Cinnabar basalto-quente, Liga pedra dourada
    for tone, part in (
        ((.98, 1.02, 1.06), (y < 174) & (x >= 28) & (x < 56)),   # Saffron branco-azulado
        ((.88, .86, .98),   (y < 175) & (x >= 60)),              # Lavender pedra fria fantasmagórica
        ((.94, .78, .72),   (y >= 205) & (x < 14)),              # Ilha Cinnabar basalto-terracota quente
        ((1.04, 1.02, .94), (y >= 206) & (x >= 54)),             # Planalto Índigo pedra dourada
        ((1.01, 1.00, .96), ~(((y < 174) & (x >= 28) & (x < 56)) | ((y < 175) & (x >= 60)) | ((y >= 205) & (x < 14)) | ((y >= 206) & (x >= 54)))),
    ):
        if part.any():
            canvas, kind = field.copy(), mat.copy()
            d = distance(x, y, sul.STREETS + DOORS_SOUTH)
            sidewalk(x, y, X, Y, canvas, kind, m, grain, tone=tone, d=d)
            field[part], mat[part] = canvas[part], kind[part]

    # Pontes de madeira sobre a água (Rota 12 + Rota 19/20)
    for cx0, cy0, rx, ry in sul.BRIDGES:
        vert = rx < ry
        dx, dy = X - round((cx0 + 32) * 32), Y - round((cy0 + 80) * 32)
        rect = (abs(dx) <= rx * 32) & (abs(dy) <= ry * 32)
        shade = (mat == 3) & (abs(dx + 2) <= rx * 32 + 2) & (abs(dy - 8) <= ry * 32 + 2)
        field[shade] *= [.54, .61, .68]
        planks(rect, *((dy, dx) if vert else (dx, dy)), min(rx, ry) * 32, grain, layer)
        mat[rect] = 4

    # Mantém borda da mata/rocha fora de sul.OPEN sem bloquear nada dentro
    return field, mat, sand, np.maximum(volc, indigo)


def south_halls(x, y, X, Y, grain, m):
    """Pisos temáticos dos 5 novos salões (Erika, Sabrina, Koga, Blaine, Campeão Lance)."""
    field = np.zeros((*x.shape, 3), "f") + [19, 16, 25]
    mat = np.full(x.shape, 5, "uint8")

    def lay(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    light = 4 * grain + 5 * m
    cell = (np.floor(X / 16) + np.floor(Y / 16)) % 2
    specs = (
        (sul.ERIKA_HALL,   sul.ERIKA_CENTER,   (176, 218, 174), (112, 178, 114), (236, 252, 224)),
        (sul.SABRINA_HALL, sul.SABRINA_CENTER, (132, 108, 176), (92, 66, 148),   (236, 194, 255)),
        (sul.KOGA_HALL,    sul.KOGA_CENTER,    (96, 84, 112),   (68, 56, 86),    (186, 232, 128)),
        (sul.BLAINE_HALL,  sul.BLAINE_CENTER,  (124, 72, 64),   (94, 48, 42),    (255, 206, 98)),
        (sul.LANCE_HALL,   sul.LANCE_CENTER,   (108, 114, 142), (76, 84, 116),   (246, 208, 92)),
    )
    for (x0, y0, x1, y1), (ax, ay), floor_c, arena_c, line_c in specs:
        inside = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        if not inside.any():
            continue
        mat[inside] = 2
        lay(inside, palette(floor_c, light + 8 * cell))
        lay(inside & ((X % 16 == 0) | (Y % 16 == 0)), palette(arena_c, light))
        arena = inside & (abs(x - ax) < 3.92) & (abs(y - ay) < 4.4)
        lay(arena, palette(arena_c, light + 6 * cell))
        lay(inside & (abs(abs(x - ax) - 1.3) < .05) & (abs(y - ay) < 4.4), line_c)
        lay(inside & (((abs(abs(x - ax) - 3.92) < .06) & (abs(y - ay) < 4.4)) | ((abs(abs(y - ay) - 4.4) < .06) & (abs(x - ax) < 3.92))), line_c)
        r = np.hypot(x - ax, (y - ay) * 1.15)
        lay(inside & (abs(r - 1.45) < .07), line_c)
    return field, mat


def bake_south(cx, cy):
    yy, xx = np.indices((512, 512), dtype="f")
    X, Y = xx + cx * 512, yy + cy * 512
    x, y = X / 32 - 32, Y / 32 - 80
    grain, broad = hash2(X, Y), noise(X, Y, 67)
    fleck, m = noise(X, Y, 4), noise(X, Y, 17)
    tint = 9 * grain + 13 * fleck + 14 * m + 16 * broad
    bare = np.zeros(x.shape, bool)
    if cx < 7:
        field, mat, sand, dry = south_side(x, y, X, Y, tint, grain, fleck, m, broad)
        bare = sand | (dry > .5)
    else:
        field, mat = south_halls(x, y, X, Y, grain, m)
    return finish(cx, cy, field, mat, bare, cx < 7)


def bake(cx, cy):
    if cy >= 14:
        return bake_south(cx, cy)
    if cy >= 8:
        return bake_east(cx, cy)
    yy, xx = np.indices((512, 512), dtype="f")
    X, Y = xx + cx * 512, yy + cy * 512
    x, y = X / 32 - 32, Y / 32 - 80
    grain = hash2(X, Y)
    broad = noise(X, Y, 67)
    fleck = noise(X, Y, 4)
    m = noise(X, Y, 17)
    tint = 9 * grain + 13 * fleck + 14 * m + 16 * broad
    field = palette((107, 152, 67), tint)
    woods = np.clip((-y - 26) / 4, 0, 1)
    field -= woods[..., None] * [42, 42, 22]
    stone = np.clip((-y - 43 + m) / 3, 0, 1)
    # A leste de Pewter o capim volta em manchas sobre a rocha.
    if cx * 16 - 32 >= 16 and cy < 2:
        turf = np.clip((x - 25.5) / 4, 0, 1) * np.clip((-y - 50) / 3, 0, 1)
        turf *= np.clip(0.62 + 1.5 * noise(X, Y, 118) + 0.35 * m, 0, 0.9)
        stone = stone * (1 - turf)
    field = (
        field * (1 - stone[..., None])
        + palette((142, 128, 99), tint) * stone[..., None]
    )
    mat = np.zeros(x.shape, "uint8")
    path = distance(x, y, TRAILS) + m * 0.14 + fleck * 0.07 + grain * 0.037
    road = distance(x, y, PAVING) + m * 0.043 + fleck * 0.026

    def layer(cond, rgb):
        field[cond] = rgb[cond] if isinstance(rgb, np.ndarray) else rgb

    layer(path < 0.13, palette((139, 139, 63), tint))
    layer(path < 0.04, palette((169, 135, 74), tint * 0.83))
    layer(
        path < 0,
        palette((206, 164, 99), tint * 0.68 - np.clip((path + 0.3) * 65, 0, 19)),
    )
    mat[path < 0] = 1
    # Rounded stones with varied lengths, bevels and grass creeping over the curb.
    row = np.floor(Y / 8)
    u = X + np.floor(hash2(row, 9) * 9)
    col = np.floor(u / 12)
    a = u % 12
    b = Y % 8
    var = hash2(row, col)
    joint = (a == 0) | (b == 0) | ((abs(a - 6) + abs(b - 4)) > 8)
    light = (
        7 * grain + 6 * m + var * 13 + np.where(b == 1, 18, np.where(b == 7, -17, 0))
    )
    paving = palette((191, 170, 134), light)
    paving[joint] = palette((136, 119, 91), light * 0.42)[joint]
    layer((road < 0.13) & (path > 0), palette((114, 119, 55), tint))
    layer(road < 0.07, palette((118, 100, 71), tint * 0.62))
    layer(road < 0.035, palette((215, 189, 144), light))
    layer(road < 0, paving)
    mat[road < 0.06] = 2
    if cx < 6:
        sidewalk(x, y, X, Y, field, mat, m, grain)
        roundel(x, y, field, grain, m)
    # River banks narrow at the crossing, then fan out into the southern bay.
    width = (
        3.65
        + 1.05 * np.cos((y - 9) * 0.43)
        + 0.48 * np.sin(y * 0.87)
        + 1.5 * np.exp(-(((y - 11) / 2) ** 2))
    )
    river = abs(x - (31.45 + 0.42 * np.sin(y * 0.61))) - width
    sea = 33.4 + np.sin(x * 0.41) * 1.06 + 0.45 * np.sin(x * 0.89) - y
    shore = (
        np.minimum(np.maximum(river, -y - 5), sea)
        + 0.23 * broad
        + 0.16 * m
        + 0.057 * fleck
    )
    shore = np.maximum(shore, x - 65)
    sand = (shore < 1.05 + 0.26 * m) & (road > 0.15) & (path > 0)
    layer(sand, palette((230, 195, 130), tint * 0.65))
    layer(shore < 0.21, palette((194, 158, 101), tint * 0.54))
    water = shore < 0
    deep = np.clip(-shore * 0.51, 0, 1)[..., None]
    # Só o fundo: a superfície viva é desenhada no jogo por vale.world.water.
    dune = noise(X + 9 * m, Y * 2.6, 13)
    ripple = np.sin((Y + 5 * noise(X, Y, 29) + X * 0.22) * 0.62) > 0.72
    lake = palette((206, 182, 126), tint * 0.5 + 9 * dune - 13 * ripple) - deep * [
        142,
        96,
        22,
    ]
    weed = (noise(X, Y, 23) > 0.42) & (shore < -0.75) & (shore > -3.6)
    lake[weed] = lake[weed] * [0.62, 0.84, 0.74]
    pebble = (noise(X, Y * 1.4, 5) > 0.66) & (shore < -0.16) & (shore > -1.7)
    lake[pebble] = lake[pebble] * 0.74
    lake[pebble & ~np.roll(pebble, 1, 0)] *= 1.38
    layer(water, lake)
    mat[water] = 3
    # The deck and its shadow are aligned to the same two banks.
    for cx0, cy0, rx, ry in [(31.5, 16, 4.5, 1.1), (9, 34.25, 1.03, 2.25)]:
        pier = rx < ry
        dx = X - round((cx0 + 32) * 32)
        dy = Y - round((cy0 + 80) * 32)
        rect = (abs(dx) <= rx * 32) & (abs(dy) <= ry * 32)
        field[water & (abs(dx + 2) <= rx * 32 + 1) & (abs(dy - 9) <= ry * 32 + 1)] *= [
            0.54,
            0.61,
            0.68,
        ]
        u, v = (dy, dx) if pier else (dx, dy)
        tone = hash2(np.floor(u / 9), 1) * 17 + grain * 6 + noise(u * 5, v, 14) * 15
        light = tone + np.where(u % 9 == 0, -60, np.where(u % 9 == 1, 28, 0))
        layer(rect, palette((154, 97, 52), light))
        layer(rect & (abs(v) > min(rx, ry) * 32 - 4), palette((93, 53, 33), tone))
        layer(
            rect & (abs(v) == int(min(rx, ry) * 32) - 3), palette((209, 149, 79), tone)
        )
        layer(rect & (u % 9 == 5) & (abs(v) == int(min(rx, ry) * 32) - 6), (59, 45, 35))
        mat[rect] = 4
    if cx * 16 - 32 >= 16 and cy < 2:
        for line, climb in route3.LEDGES:
            cliff(line, climb, x, y, X, Y, layer, field, mat, tint, light=9 * grain + 6 * m)
    if cy < 3 and cx * 16 - 32 < 67:
        massif(x, y, X, Y, field, mat, tint, 8 * grain + 6 * m)
    # Mine and gym floor
    layer(x > 67, (19, 16, 25))
    gym = (x >= 72.5) & (x < 90.5) & (y >= -30.5) & (y < -7.5)
    layer(gym, paving * 0.79)
    dr = np.hypot(x - 81.5, y + 19)
    layer(
        gym
        & (
            (abs(dr - 6) < 0.11)
            | (abs(dr - 5.6) < 0.09)
            | (abs(x - 81.5) < 1.55) & (dr > 6)
        ),
        palette((137, 45, 36), light * 0.57),
    )
    layer(
        gym
        & ((abs(dr - 6.17) < 0.064) | (abs(abs(x - 81.5) - 1.55) < 0.062) & (dr > 6)),
        palette((233, 168, 74), tint * 0.5),
    )
    mine = (x >= 71.5) & (x < 90.5) & (y >= 2.5) & (y < 23.5)
    layer(mine, palette((78, 64, 67), tint * 0.86 + np.cos(X * 0.2 + Y * 0.04) * 3))
    if cx >= 6 and cy < 3:
        if cx < 8:
            cavern(x, y, X, Y, field, mat, tint, 9 * grain + 6 * m)
    if cx >= 8:
        whole = np.zeros(mat.shape, bool)
        for f in depths.FLOORS.values():
            x0, y0, x1, y1 = depths.bounds(f)
            part = (y >= y0) & (y < y1) & (x >= x0)
            if part.any():
                canvas, kind = field.copy(), mat.copy()
                terrace(f, x, y, X, Y, canvas, kind, tint, 9 * grain + 6 * m)
                field[part], mat[part] = canvas[part], kind[part]
                whole |= part
        mat[~whole] = 5
    return finish(cx, cy, field, mat, sand | (stone > 0.5), x <= 67)


def finish(cx, cy, field, mat, bare, lawn):
    """Folhas e pedrinhas soltas por cima, e o bloco gravado."""
    lawn = np.broadcast_to(lawn, mat.shape)
    # Irregular grass blades and pebbles are stationary at any frame rate.
    a = pg.surfarray.make_surface(np.clip(field.swapaxes(0, 1), 0, 255).astype("uint8"))
    rng = Random(cx * 100 + cy)
    for _ in range(3900):
        i, j = rng.randrange(512), rng.randrange(512)
        if not lawn[j, i] or mat[j, i] > 1:
            continue
        if mat[j, i] == 1 or bare[j, i]:
            if rng.random() < 0.74:
                continue
            base = a.get_at((i, j))
            pg.draw.line(a, base.lerp("black", 0.21), (i, j), (i + 2, j))
            pg.draw.line(a, base.lerp("white", 0.23), (i, j - 1), (i + 1, j - 1))
        else:
            base = a.get_at((i, j))
            color = base.lerp("#26341a", 0.34)
            pg.draw.line(a, color, (i - 1, j), (i + 1, j))
            for k in (-1, 1):
                h = rng.randint(1, 3)
                pg.draw.line(a, base.lerp("#ece277", 0.31), (i, j - 1), (i + k, j - h))
    pg.image.save(a, OUT / f"{cx}-{cy}.png")
    return mat


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    atlas = np.zeros((512 * ROWS, 512 * COLUMNS), "uint8")
    blocks = [(i, j) for i in range(COLUMNS) for j in range(8) if (i < 6 or i > 7 or j < 7) and (j >= 3 or i >= 1)]
    blocks += [(i, j) for i in (1, 2, 3, 4, 5, 6, 8, 9) for j in range(8, ROWS)]
    if sys.argv[1:]:
        old = pg.surfarray.pixels2d(pg.image.load(OUT / "materials.png")).T.copy()
        atlas[:old.shape[0], :old.shape[1]] = old
        blocks = [tuple(map(int, q.split("-"))) for q in sys.argv[1:]]
    from concurrent.futures import ThreadPoolExecutor

    def block(c):
        i, j = c
        atlas[512 * j : 512 * (j + 1), 512 * i : 512 * (i + 1)] = bake(i, j)

    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                block,
                blocks,
            )
        )
    surf = pg.Surface((512 * COLUMNS, 512 * ROWS), depth=8)
    surf.set_palette([(i, i, i) for i in range(256)])
    pg.surfarray.blit_array(surf, atlas.T)
    pg.image.save(surf, OUT / "materials.png")
