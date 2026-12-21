"""Bake Pallet's western district into the same surface as the historical plaza."""

from random import Random
from math import sin
import numpy as np
import pygame as p
from terrain import paint, noise
from vale.world.library import prop
from vale.paths import map_path

WEST = 1920


def avenue(x):
    return -337 + 18 * np.sin(x * 0.009) - 20 * np.clip((x + 200) / 320, 0, 1)


def block(rect):
    ground = paint(rect, [(0, "campina")], seed=26, path=avenue, stream=None)
    rgb = p.surfarray.array3d(ground).astype(float)
    x, y = np.mgrid[rect.left : rect.right, rect.top : rect.bottom]
    n = noise(x, y, 2, 21)
    grain = n * 0.22 + noise(x, y, 6, 23) * 0.17 + noise(x, y, 1, 27) * 0.16
    edge = noise(x, y, 26, 3) * 14 + n * 4 + noise(x, y, 5, 1) * 6

    def blend(color, alpha):
        rgb[:] += (color - rgb) * np.clip(alpha, 0, 1)[..., None]

    road = np.abs(x + 770 - 19 * np.sin(y * 0.013))
    lane = np.maximum(np.abs(y - 193 - 17 * np.sin(x * 0.012)), np.abs(x + 1025) - 455)
    d = np.minimum(road, lane)
    blend((1 + grain[..., None]) * [161, 111, 65], (59 + edge - d) / 19)
    # Irregular cobbles around the crossroads.
    row = (y + 3 * np.sin(x * 0.034)) // 15
    u = (x + 10 * (row % 2) + 2 * np.sin(y * 0.057)) % 21
    v = (y + 3 * np.sin(x * 0.034)) % 15
    stone = (
        0.86
        + noise(x // 21, row.astype(int), 1, 61) * 0.2
        + grain * 0.6
        + 0.18 * (v < 4)
        - 0.28 * (v > 11)
    )
    dist = np.minimum(
        np.maximum(abs(y - avenue(x)), abs(x + 800) - 473),
        np.maximum(road, abs(y + 240) - 117),
    )
    blend(
        stone[..., None] * [160, 137, 108],
        (56 + edge - dist) / 17 * (((u - 10) ** 2 / 100 + (v - 7) ** 2 / 48) < 1.14),
    )
    shore = y - 486 - 41 * np.sin(x * 0.009) - 19 * np.cos(x * 0.017) + edge * 0.55
    blend((1 + grain[..., None] * 0.7) * [194, 153, 85], (shore + 72 + edge) / 44)
    deep = np.clip(shore / 200, 0, 1)
    water = [52, 169, 148] + deep[..., None] * np.array([-43, -123, -74])
    water *= 1 + noise(x // 4, y, 3, 17)[..., None] * 0.17 + grain[..., None] * 0.29
    blend(water, (shore + 6) / 9)
    blend([179, 232, 209], ((abs(shore - 8) < 4) & (n > -0.56)) * 0.81)
    return p.surfarray.make_surface(np.clip(rgb, 0, 255).astype("uint8"))


def build(base, shift):
    rnd = Random(139)
    art = p.Surface((WEST + 224, 1947))
    for x in range(-WEST, 224, 320):
        for y in range(-923, 1024, 320):
            r = p.Rect(x, y, 320, 320).clip((-WEST, -923, art.width, art.height))
            art.blit(block(r), r.move(shift).topleft)
    # Blend into the original plaza, leaving the street open to the fountain.
    for i in range(224):
        strip = base.subsurface((WEST + i, 0, 1, 1947)).copy()
        for top, bottom in ((0, 425), (425, 720), (720, 1947)):
            part = strip.subsurface((0, top, 1, bottom - top))
            part.set_alpha(min(255, i * 255 // (202 if top == 425 else 110)))
            art.blit(part, (WEST + i, top))
    # Wooden quay, aligned with the road to the north.
    for j in range(27):
        y = 419 + 11 * j
        p.draw.rect(art, "#402b1b", (WEST - 834, y + 924, 128, 11))
        p.draw.rect(
            art,
            rnd.choice(["#916036", "#996638", "#83532f"]),
            (WEST - 832, y + 923, 124, 9),
        )
        p.draw.line(art, "#c88f53", (WEST - 832, y + 923), (WEST - 709, y + 923))
        for _ in range(6):
            x = WEST + rnd.randint(-829, -748)
            p.draw.line(art, "#6d4125", (x, y + 927), (x + 28, y + 927))
    for x in (-833, -708):
        for y in range(438, 722, 66):
            for dy, r, c in [
                (7, 11, "#281e17"),
                (0, 11, "#4e311e"),
                (-3, 9, "#bd894f"),
                (-4, 6, "#88582f"),
            ]:
                p.draw.circle(art, c, (WEST + x, y + 923 + dy), r)
    props = []

    def place(name, x, y, z=100, flip=False):
        pos = p.Vector2(x, y) + shift
        if name == "lab":
            im = p.image.load(map_path("observatory.png"))
            im = p.transform.smoothscale(im, (578, 385))
            props.append((im, im.get_rect(midbottom=pos).topleft, pos.y))
        else:
            props.append(prop(name, pos, z, flip))

    for y in (-770, -639, -547):
        for x in range(-1940, 151, 124):
            if abs(x + 770) < 128:
                continue
            place(
                rnd.choice(["oak", "fir", "oak", "maple"]),
                x,
                y + rnd.randint(-28, 28),
                rnd.randint(87, 127),
                bool(x % 3),
            )
    for y in range(-585, 480, 91):
        for x in [-1850, -1690, -1545, -114, 7]:
            if -488 < y < -104 and x > -180:
                continue
            place(
                rnd.choice(["oak", "fir", "apple", "maple"]),
                x + rnd.randint(-18, 18),
                y,
                rnd.randint(91, 127),
            )
    for _ in range(410):
        x, y = rnd.randint(-1660, -80), rnd.randint(-733, 443)
        if abs(x + 770) < 132 or abs(y + 337) < 100 or abs(y - 192) < 89:
            continue
        place(
            rnd.choice(["fern", "hydrangea", "sunflowers", "fern"]),
            x,
            y,
            rnd.randint(38, 82),
            x % 2,
        )
    for x, y in ((-112, -445), (4, -421), (72, -439), (-55, -120), (88, -123)):
        place("hydrangea", x, y, 82)
    for x in (-881, -773, -665):
        place("fence", x, -751)
    place("sign", -680, -698)
    for y in range(410, 1190, 104):
        for x in (-112, 8):
            place("cliff", x, y, 107, x > 0)
    place("lab", -1155, -421)
    place("cottage", -1256, 96, 111)
    place("apothecary", -430, -442, 116)
    place("market", -435, 87, 118)
    place("well", -1016, 66, 91)
    place("barrels", -280, 92)
    place("cart", -563, 93, 92, True)
    place("bench", -1273, 346)
    place("hives", -1390, 339)
    for x in [-1430, -1323, -1216, -1109, -1002, -895]:
        place("fence", x, 410)
    for x, y in [
        (-1414, -401),
        (-1488, 115),
        (-322, 365),
        (-125, 434),
        (-599, 392),
        (-275, -166),
        (-1437, 370),
        (-211, -415),
    ]:
        place("apple", x, y, 114)
    for x, y in [
        (-862, -598),
        (-880, -414),
        (-639, -256),
        (-880, 117),
        (-651, 276),
        (-668, 412),
        (-1470, 116),
        (-232, -403),
        (-1465, -281),
    ]:
        place("lantern", x, y)
    for x, y in [(-663, -577), (-883, 391), (-191, -397)]:
        place("sign", x, y, 90)
    for x, y in [(-1440, 483), (-1030, 452), (-530, 473), (-193, 444)]:
        place("moss", x, y)
    place("log", -1212, 501)
    place("wreck", -355, 515, 121)
    for x in range(-1615, -90, 38):
        if abs(x + 770) > 129:
            place(
                "grass",
                x,
                425 + round(41 * sin(x * 0.009)) + rnd.randint(-9, 12),
                rnd.randint(41, 77),
            )
    for im, pos, z in sorted(props, key=lambda a: a[2]):
        art.blit(im, pos)
    base.blit(art, (0, 0))
