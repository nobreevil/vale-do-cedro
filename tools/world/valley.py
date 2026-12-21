"""Pallet's forest floor and stone. Work in half-resolution terrain coordinates."""

from functools import lru_cache
import numpy as np
import pygame as p
from vale.paths import MAPS_DIR
from vale.world.library import sprite
from terrain import noise


def stamp(im, name, x, y, width, flip=False):
    art = sprite(name, 100, flip)
    tile = p.transform.smoothscale(art, (width, round(width * art.height / art.width)))
    im.blit(tile, tile.get_rect(midbottom=(x, y)))


def footpaths():
    # The through road joins the two bridges and the mine. A loop visits
    # the Cut clearing and the orchard before returning to the junction.
    paths = [
        [
            (686, 186),
            (688, 267),
            (658, 338),
            (675, 413),
            (790, 425),
            (893, 424),
            (973, 455),
            (1098, 439),
            (1170, 398),
            (1280, 429),
            (1470, 430),
            (1610, 465),
            (1710, 471),
            (1830, 455),
            (1975, 477),
            (2072, 477),
        ],
        [
            (675, 413),
            (570, 396),
            (454, 425),
            (392, 478),
            (324, 559),
            (318, 635),
            (395, 693),
            (510, 737),
            (602, 783),
            (683, 762),
            (712, 670),
            (687, 574),
            (670, 497),
            (675, 413),
        ],
        [
            (2350, 476),
            (2478, 477),
            (2556, 448),
            (2600, 379),
            (2669, 329),
            (2738, 285),
            (2760, 218),
        ],
    ]
    return paths


def trail(im, pt):
    top = pt(0, 0)
    area = im.subsurface((*top, 1488, 512))
    roads = p.Surface(area.get_size())
    for path in footpaths():
        points = np.array(path, float) / 2
        for _ in range(3):
            a, b = points[:-1], points[1:]
            points = np.vstack(
                (
                    points[0],
                    np.stack(
                        (0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b), axis=1
                    ).reshape(-1, 2),
                    points[-1],
                )
            )
        for x, y in points:
            p.draw.circle(roads, "white", (int(x), int(y)), 18)
        p.draw.lines(roads, "white", False, points.tolist(), 28)
    x, y = np.indices(roads.get_size())
    n = noise(x, y, 21, 25) + noise(x, y, 5, 41) * 0.5 + noise(x, y, 2, 52) * 0.32
    edge = (
        p.surfarray.array_red(p.transform.gaussian_blur(roads, 8)).astype(float) / 255
    )
    a = np.clip((edge - 0.2 + n * 0.19) * 1.8, 0, 1)[..., None]
    dirt = [194, 147, 86] + (np.round(2 * n) + noise(x, y, 1, 3))[..., None] * [6, 6, 5]
    pixels = p.surfarray.pixels3d(area)
    pixels[:] = pixels * (1 - a) + dirt * a
    del pixels
    r = np.random.default_rng(55)
    for i, j in zip(*np.where((edge > 0.13) & (r.random(edge.shape) < 0.031))):
        size = int(r.integers(1, 4))
        if edge[i, j] > 0.5:
            p.draw.line(area, "#a77347", (i, j), (i + size, j))
            p.draw.line(area, "#e9bd78", (i, j - 1), (i + size - 1, j - 1))
        else:
            p.draw.line(area, "#688d41", (i, j), (i - 1, j - size))
            p.draw.line(area, "#98bb56", (i + 1, j), (i + 2, j - 2))


def cliff(im, pt):
    # Keep the original lintel, both lamps and the mouth of the waterfall
    # registered to the actual door. Blend the banks into the coastal grass.
    art = p.transform.smoothscale(p.image.load(MAPS_DIR / "queda.png"), (768, 512))
    dest = im.subsurface((*pt(1440, 0), 768, 512))
    x, y = np.indices(art.get_size())
    n = noise(x, y, 11, 23) + noise(x, y, 3, 43) * 0.44
    lower = np.interp(
        x,
        [0, 195, 260, 305, 420, 492, 558, 635, 672, 715, 767],
        [10, 60, 104, 169, 175, 135, 162, 142, 137, 170, 200],
    )
    mask = np.minimum(x - 193, lower - y) + n * 12
    # Fade into the eastern grove before the source image ends.
    mask = np.minimum(mask, 147 - y + np.maximum(710 - x, 0) + n * 6)
    mask = np.minimum(mask, 737 - x + n * 7)
    # Preserve the banks and the actual rope bridge as a connected feature.
    channel = np.minimum(112 - abs(x - 385), 320 - y) + n * 6
    bridge = np.minimum(np.where(x > 385, 170, 188) - abs(x - 385), 60 - abs(y - 241))
    mask = np.maximum(mask, np.maximum(channel, bridge))
    alpha = np.clip((mask + 14) / 29, 0, 1)[..., None]
    a = p.surfarray.array3d(art).astype(float)
    green = (a[:, :, 1] > a[:, :, 0] * 1.07) & (a[:, :, 1] > a[:, :, 2] * 1.25)
    a[green] = a[green] * [0.65, 0.81, 0.9] + [24, 46, 51]
    a = np.clip(np.round((a * 0.94 + 9) / 6) * 6, 0, 255)
    # The falling stream turns turquoise before it reaches the bridge.
    shallow = np.clip((y - 130) / 72, 0, 1) * np.clip((74 - abs(x - 390)) / 21, 0, 1)
    shallow *= a[:, :, 2] > a[:, :, 0]
    a[:, :, 1] += shallow * 34
    a[:, :, 0] += shallow * 18
    a = np.clip(a, 0, 255)
    dst = p.surfarray.pixels3d(dest)
    dst[:] = alpha * a + (1 - alpha) * dst
    del dst


def grotto():
    # Reuse the authored gallery, with a calmer floor at gameplay scale.
    art = p.image.load(MAPS_DIR / "gruta.png")
    art = p.transform.smoothscale(art, (550, 330))
    rgb = p.surfarray.array3d(art).astype(float)
    rgb = np.clip(np.round((rgb * [0.95, 0.98, 0.96] + [6, 5, 9]) / 5) * 5, 0, 255)
    return p.transform.scale(p.surfarray.make_surface(rgb.astype("uint8")), (1100, 660))


def mill(stage, x, y):
    # Lower storey from the village atlas. Rebuild the cap and drum under
    # the swept area so there are never painted blades behind the rotor.
    src = sprite("mill")
    b = stage.box
    for j in range(18):
        w = 59 - j
        v = y - 13 - 7 * j
        b("#372234", x - w - 2, v - 1, 2 * w + 4, 10)
        for i in range(-w, w, 12):
            size = min(w - i, 12)
            c = ["#765044", "#a47654", "#c49164", "#dbb180", "#edc993"][
                max(
                    0,
                    min(
                        4, round(2.7 - 2 * abs(i / w) - i / w + stage.r.uniform(-1, 1))
                    ),
                )
            ]
            b(c, x + i, v, size - 1, 6, 2)
    lower = src.copy()
    alpha = p.surfarray.pixels_alpha(lower)
    u, v = np.indices(alpha.shape)
    alpha[(v < 197) | ((v < 262) & (abs(u - 150) > 43 + (v - 197) * 0.28))] = 0
    del alpha
    stage.im.blit(p.transform.smoothscale(lower, (152, 180)), (x - 75, y - 180))
    for j in range(3):
        b(["#311f28", "#85502e", "#e09854"][j], x - 52, y - 108 - j * 3, 104, 3)
    for i in range(-45, 46, 15):
        b("#42242a", x + i, y - 110, 6, 14)
        b("#ad6940", x + i + 1, y - 108, 2, 10)
    for j in range(14):
        w = 56 - j * 4
        v = y - 117 - j * 5
        b("#371d2c", x - w - 2, v, 2 * w + 4, 8, 2)
        for i in range(-w, w, 8):
            size = min(w - i, 8)
            c = ["#742638", "#993339", "#bb4034", "#dc5535", "#e0793c"][
                max(0, min(4, round(2 - 2 * i / w + stage.r.uniform(-1, 1))))
            ]
            b(c, x + i, v, size - 1, 6, 2)
            b("#f09647" if i < 0 else "#a24436", x + i, v + 4, max(1, size - 2), 1)
    stage.oval("#422536", x, y - 185, 6, 9)
    stage.oval("#f4b557", x - 1, y - 187, 4, 5)
    stamp(stage.im, "hay", x + 73, y, 55)
    stamp(stage.im, "reeds", x - 65, y, 47)


def rotor():
    # The mill in the atlas has four complete cloth sails. Rebuild
    # their radial frame from one sail with its own transparency.
    src = sprite("mill")
    mask = p.Surface(src.get_size(), p.SRCALPHA)
    p.draw.polygon(
        mask,
        "white",
        [
            (154, 132),
            (172, 108),
            (247, 11),
            (260, 11),
            (302, 60),
            (298, 71),
            (209, 121),
            (183, 125),
        ],
    )
    src = src.copy()
    src.blit(mask, (0, 0), special_flags=p.BLEND_RGBA_MULT)
    image = p.Surface((360, 360), p.SRCALPHA)
    image.blit(src, (26, 48))
    p.draw.line(image, "#38202a", (180, 180), (220, 149), 13)
    p.draw.line(image, "#a16a3a", (180, 177), (220, 146), 6)
    out = p.Surface(image.get_size(), p.SRCALPHA)
    for a in range(0, 360, 90):
        out.blit(p.transform.rotate(image, a), (0, 0))
    hub = sprite("mill").subsurface((135, 114, 38, 38))
    p.draw.circle(out, "#422130", (180, 180), 20)
    out.blit(hub, (161, 161))
    p.image.save(out, MAPS_DIR / "pallet/rotor.png")


# Coordinates are on the same half-size drawing grid as the waterfall.
# Each tuple locates the root, not the centre of the crown.

STANDS = [
    # overhanging canopy, staggered younger trees around the clearing
    (1522, 76, 136, 2),
    (1620, 100, 123, 1),
    (1575, 166, 111, 5),
    (1496, 151, 116, 0),
    (1531, 183, 54, 4),
    (1648, 215, 115, 3),
    (1461, 329, 88, 3),
    (1558, 312, 138, 2),
    (1648, 364, 121, 5),
    (1494, 391, 128, 0),
    (1394, 366, 94, 1),
    (1366, 405, 49, 4),
    (1572, 448, 102, 1),
    (1432, 478, 105, 5),
    (1344, 490, 107, 3),
    (1239, 518, 88, 0),
    (819, 84, 123, 0),
    (920, 94, 104, 5),
    (721, 135, 112, 2),
    (792, 166, 75, 3),
    (642, 168, 65, 4),
    (710, 349, 91, 0),
    (768, 422, 112, 1),
    (647, 414, 87, 3),
    (697, 499, 115, 5),
    (577, 513, 98, 0),
    (851, 485, 86, 4),
    (949, 515, 103, 2),
    (789, 552, 97, 3),
    (60, 178, 109, 2),
    (134, 177, 72, 3),
    (12, 236, 95, 1),
    (78, 252, 82, 5),
    (30, 343, 95, 0),
    (106, 555, 84, 4),
]
ORCHARD = [(237, 471, 76), (431, 501, 70), (157, 541, 73), (342, 556, 71)]
UNDERSTORY = [
    (205, 485),
    (901, 103),
]


@lru_cache(6)
def oak(i):
    atlas = p.image.load(MAPS_DIR / "library/mata.png")
    tile = atlas.subsurface((512 * (i % 3), 512 * (i // 3), 512, 512))
    return tile.subsurface(tile.get_bounding_rect(130))


def plant_art(kind, x, w):
    if isinstance(kind, int):
        art = oak(kind)
        tree = p.transform.smoothscale(art, (w, round(w * art.height / art.width)))
        alpha = p.surfarray.pixels_alpha(tree)
        alpha[:] = np.where(alpha > 125, 255, 0)
        del alpha
        pixels = p.surfarray.pixels3d(tree)
        green = pixels[:, :, 1] > pixels[:, :, 0]
        pixels[green] = pixels[green] * [0.82, 0.86, 0.9] + [8, 16, 19]
        del pixels
        return tree
    art = sprite(kind, 100, bool((x // 13) % 2))
    return p.transform.smoothscale(art, (w, round(w * art.height / art.width)))


def plantings():
    trees = list(STANDS)
    trees.extend((x, y, w, "apple") for x, y, w in ORCHARD)
    return trees + [(x, y, 24, "fern") for x, y in UNDERSTORY]


def woodland(im, pt):
    ox, oy = pt(0, 0)
    # A continuous band of leaf litter beneath each stand. Keep the
    # lighter turf on paths, and leave the water and cliff untouched.
    bed = im.subsurface((ox, oy, 1655, 512))
    u, v = np.indices(bed.get_size())
    density = np.zeros(bed.get_size())
    for x, y, w, kind in plantings():
        if kind == "fern":
            continue
        r = p.Rect(x - w, y - w, 2 * w, 2 * w).clip(bed.get_rect())
        cell = np.s_[r.left : r.right, r.top : r.bottom]
        distance = np.hypot(u[cell] - x, (v[cell] - y) * 1.4 + w * 0.4)
        density[cell] = np.maximum(density[cell], 1 - distance / w)
    grain = noise(u, v, 11, 32) + noise(u, v, 3, 43) * 0.68 + noise(u, v, 1, 22) * 0.43
    rgb = p.surfarray.pixels3d(bed)
    lawn = (
        (rgb[:, :, 1] > rgb[:, :, 0])
        & (rgb[:, :, 1] > rgb[:, :, 2])
        & (rgb[:, :, 1] > 119)
    )
    weight = np.clip(density * (1.35 + grain), 0, 1) * lawn
    rgb[:] = rgb * (1 - weight[:, :, None]) + weight[:, :, None] * [44, 93, 58]
    del rgb
    shadow = p.Surface(bed.get_size(), p.SRCALPHA)
    for x, y, w, i in STANDS:
        p.draw.ellipse(
            shadow, (16, 42, 36, 126), (x - w // 4, y - w // 9, w * 3 // 5, w // 6)
        )
    bed.blit(p.transform.gaussian_blur(shadow, 3), (0, 0))
    for x, y, w, kind in sorted(plantings(), key=lambda item: item[1]):
        tree = plant_art(kind, x, w)
        im.blit(tree, tree.get_rect(midbottom=(ox + x, oy + y)))
