"""Bake the road and city together, preserving the pixel grid of Pallet."""

import pygame as p
import numpy as np
from random import Random
from vale.paths import MAPS_DIR
from vale.world.viridian import DOORS, ROUTE, ROADS, CENTER
from vale.world.shore import WEST
from terrain import noise
from valley import plant_art, stamp
from forest_art import expand, meadow
# Local origin of the original city layer before attaching the woods.
NORTH = 4123


def pt(x, y):
    return (round((x + WEST) / 2), round((y + NORTH) / 2))


def interiors(out):
    import highlands
    highlands.interiors(out)
    sheets = [
        p.image.load(MAPS_DIR / "library" / (name + ".png"))
        for name in ("shops", "services")
    ]
    for key, (*_, i, w) in DOORS.items():
        sheet = sheets[i // 4]
        a, b = sheet.width // 2, sheet.height // 2
        room = sheet.subsurface((i % 2 * a + 6, (i // 2 % 2) * b + 6, a - 12, b - 12))
        art = p.transform.smoothscale(room, (550, 330))
        p.image.save(p.transform.scale(art, (1100, 660)), out / (key + ".png"))


def extend(base):
    from coastal import Art

    height = NORTH - 923
    stage = Art((base.width // 2, height // 2 + 125), 17)
    s = stage.im
    rng = Random(137)
    # Same turf frequencies and world origin as the meadow to the south.
    for start in range(0, s.width, 320):
        u, v = np.indices((min(320, s.width - start), height // 2))
        x = (u + start) * 2 - WEST
        y = v * 2 - NORTH
        n = noise(x, y, 55, 24) + 0.5 * noise(x, y, 12, 29) + 0.19 * noise(x, y, 4, 49)
        rgb = [99, 166, 91] + np.round(n * 2)[:, :, None] * [6, 8, 3]
        s.blit(p.surfarray.make_surface(rgb.astype("uint8")), (start, 0))
    for _ in range(79000):
        x, y = rng.randrange(s.width), rng.randrange(height // 2)
        stage.box(rng.choice(["#6ab06a", "#8dc35f", "#4b985b"]), x, y, 3, 1)
        if rng.random() < 0.45:
            stage.line("#91bf67", x, y, x - 1, y - 3, 1)
    s.blit(
        p.transform.scale(base.subsurface((0, 0, base.width, 250)), (s.width, 125)),
        (0, height // 2),
    )
    # Worn earth with soft margins under the street pavers.
    mask = p.Surface(s.get_size())

    def road(a, b, w):
        p.draw.line(mask, "white", pt(*a), pt(*b), w)
        for pos in (a, b):
            p.draw.circle(mask, "white", pt(*pos), w // 2)

    for a, b in zip(ROUTE, ROUTE[1:]):
        road(a, b, 75)
    for a, b in ROADS:
        road(a, b, 90)
    for x, y, *_ in DOORS.values():
        road((x, y - 8), (x, y + 100), 59)
    blur = p.transform.gaussian_blur(mask, 6)
    for x0 in range(1040, 2700, 160):
        r = p.Rect(x0, 0, 160, s.height)
        x, y = np.indices(r.size)
        x += x0
        v = noise(x, y, 14, 11) + noise(x, y, 3, 8) * 0.56
        a = np.clip(
            (p.surfarray.array_red(blur.subsurface(r)) / 255 - 0.18 + v * 0.17) * 1.55,
            0,
            1,
        )[:, :, None]
        pixels = p.surfarray.pixels3d(s.subsurface(r))
        dirt = [195, 150, 91] + np.round(v[:, :, None] * 2) * [7, 6, 4]
        pixels[:] = pixels * (1 - a) + dirt * a
        del pixels
    for j in range(362, 1720, 9):
        for i in range(1140 + 7 * ((j // 9) % 2), 2600, 15):
            if not mask.get_at((i, j)).r:
                continue
            if j < 835 and rng.random() > 0.053:
                w = rng.choice([13, 14])
                stage.box("#987659", i - 7, j - 4, w, 9, 3)
                stage.box(
                    rng.choice(["#c8ae88", "#cab18e", "#cfb58e", "#bfa180"]),
                    i - 7,
                    j - 4,
                    w,
                    7,
                    3,
                )
                stage.line("#ecd1a5", i - 4, j - 4, i + 3, j - 4, 1)
            elif rng.random() < 0.33:
                stage.box("#ae7845", i, j, 3, 2)
                stage.box("#eed29a", i, j - 1, 3, 1)
    # Paired barricades framing the opening between the orchards.
    for left, right in [(-2920, -1490), (-1250, 190)]:
        y = pt(0, -2180)[1]
        lo, hi = pt(left, 0)[0], pt(right, 0)[0]
        for x in range(lo, hi, 10):
            h = rng.randrange(38, 44)
            stage.box("#372531", x, y - h, 11, h, 3)
            stage.box(
                rng.choice(["#865032", "#935630", "#a3653a"]),
                x + 1,
                y - h + 1,
                8,
                h - 4,
                2,
            )
            stage.box("#c38650", x + 2, y - h + 3, 2, h - 10)
            p.draw.polygon(
                s,
                "#edbd79",
                [(x + 1, y - h + 2), (x + 5, y - h - 5), (x + 9, y - h + 2)],
            )
        for dy in (11, 30):
            stage.box("#482732", lo, y - dy, hi - lo, 6)
            stage.box("#af7242", lo, y - dy, hi - lo, 3)
        for x in (lo, hi):
            stage.lamp(x, y - 32)
    # Single authored bands along each bend; leave gaps for clearings.
    stands = [
        (-1760, -1930, 1),
        (-1945, -1905, 2),
        (-1520, -1815, 0),
        (-1650, -1740, 4),
        (-925, -2010, 2),
        (-733, -1920, 0),
        (-887, -1810, 4),
        (-655, -1740, 3),
        (-1545, -1470, 5),
        (-1455, -1380, 3),
        (-1625, -1220, 1),
        (-1330, -1140, 0),
        (-804, -1500, 2),
        (-566, -1410, 1),
        (-499, -1230, 3),
        (-356, -1090, 0),
        (-1220, -990, 5),
        (-1415, -1010, 4),
        (-460, -991, 4),
    ]
    # Trees along Pallet's old northern boundary must span both sides
    # of the former crop. Keep a clear opening above the sign.
    for n, x in enumerate(range(-5060, 1470, 156)):
        if abs(x + 770) > 185:
            stands.append((x, -817 + int(19 * np.sin(n * 2)), (2, 5, 1, 3, 0)[n % 5]))
    for y in (-3800, -3550, -2840):
        for x in (-2920, -2110, -1370, -644, 173):
            if x == CENTER and y == -2840:
                continue
            stands.append((x, y, rng.randrange(6)))
    for x in range(-3410, 700, 165):
        stands.append((x, rng.randrange(-3860, -3770), rng.randrange(6)))
    for x in (-3080, -3240, 325, 493):
        for y in range(-3660, -2210, 207):
            stands.append((x, y + rng.randrange(-31, 32), rng.randrange(6)))
    meadow(stage, pt)
    for x, y, i in sorted(stands, key=lambda a: a[1]):
        u, v = pt(x, y)
        w = 62 if i == 4 else rng.randint(89, 117)
        if y < -3400 and abs(x - CENTER) < 200:
            continue
        img = plant_art(i, x, w)
        stage.oval("#396841", u + 5, v - 3, w // 4, 6)
        s.blit(img, img.get_rect(midbottom=(u, v)))
    for x, y in [
        (-1670, -2140),
        (-1135, -2070),
        (-948, -1650),
        (-591, -1135),
        (-1010, -954),
        (-1560, -1150),
    ]:
        stamp(s, "moss", *pt(x, y), 35)
    for x, y in [
        (-1020, -1490),
        (-1500, -1700),
        (-560, -1040),
        (-1230, -1140),
        (-1660, -2050),
    ]:
        stage.flowers(*pt(x, y), 45, 16)
    for x, y in [(-1510, -3030), (-1230, -3030), (-955, -1050), (-1345, -1440)]:
        stage.lamp(*pt(x, y))
    for x, y in [(-2070, -3510), (-2070, -2800), (-625, -3510), (-625, -2800)]:
        u, v = pt(x, y)
        stage.fence(u - 46, v, 4)
        stage.flowers(u - 44, v + 4, 90, 20)
    # The apiary and nursery grow matching beds along the city wall.
    for x in (-2260, -1980, -830, -540):
        u, v = pt(x, -2340)
        stage.fence(u - 57, v + 20, 5)
        for i in (-36, 0, 36):
            stamp(s, "hydrangea" if x < -1400 else "sunflowers", u + i, v + 9, 43)
    for x, y, name, w in [
        (-2190, -3000, "hay", 63),
        (-575, -2990, "hives", 54),
        (-1600, -2980, "well", 73),
        (-1180, -2970, "bench", 58),
    ]:
        stamp(s, name, *pt(x, y), w)
    sheet = p.image.load(MAPS_DIR / "library/viridian.png")
    for key, (x, y, _, i, _, width) in DOORS.items():
        u, v = pt(x, y)
        tile = sheet.subsurface((418 * (i % 3), 418 * (i // 3), 418, 418))
        body = p.mask.from_surface(tile, 115).connected_component()
        art = tile.subsurface(body.get_bounding_rects()[0])
        w = width // 2
        img = p.transform.smoothscale(art, (w, round(w * art.height / art.width)))
        stage.oval("#395e40", u, v - 4, w // 2, 10)
        s.blit(img, img.get_rect(midbottom=(u + (17 if i == 1 else 0), v)))
        stage.lamp(u - w // 2 - 7, v)
        if i == 4:
            stamp(s, "barrels", u + 78, v, 45)
        elif i in (1, 3, 8):
            stamp(s, "hydrangea", u + 73, v + 2, 39)
    result = p.Surface((base.width, base.height + height))
    result.blit(base, (0, height))
    result.blit(p.transform.scale_by(s, 2), (0, 0))
    return expand(result, NORTH)
