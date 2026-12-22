"""Art library for the map compiler and the live Y-sorted renderer."""

import json
from functools import lru_cache
from math import sin
import pygame as pg
from vale.engine.stage import along, shrink
from vale.paths import MAPS_DIR, data_path

CAT = json.loads(data_path("scenery.json").read_text(encoding="utf8"))
BIOMES = CAT["biomes"]
ITEMS = {
    name: (sheet, i, size)
    for sheet, s in CAT["sheets"].items()
    for i, (name, size) in enumerate(s["items"])
}


@lru_cache(3)
def sheet(name):
    return pg.image.load(MAPS_DIR / "library" / (name + ".png"))


@lru_cache(128)
def sprite(name, scale=100, flip=False):
    source, i, span = ITEMS[name]
    atlas = sheet(source)
    row, col = divmod(i, 4)
    y = CAT["sheets"][source]["rows"]
    left = round(atlas.get_width() * col / 4)
    right = round(atlas.get_width() * (col + 1) / 4)
    tile = atlas.subsurface((left, y[row], right - left, y[row + 1] - y[row]))
    tile = tile.subsurface(tile.get_bounding_rect(16))
    ratio = span * scale / 100 / max(tile.get_size())
    size = tuple(round(v * ratio) for v in tile.get_size())
    img = shrink(tile, size)
    if flip:        # espelha depois de reduzir: é a conta que os setores do mapa guardam
        turn = lambda im, k=1: pg.transform.flip(im, True, False)
        img = along(turn(img), img, turn)
    return img


def prop(name, foot, scale=100, flip=False):
    """Anchor by the ground contact. Return a ready-to-sort draw_group tuple."""
    art = sprite(name, scale, flip)
    w, h = art.get_size()
    pad = h // 10
    img = pg.Surface((w + 12, h + pad + 4), pg.SRCALPHA)
    if name not in ("bridge", "footbridge", "falls"):
        for fraction, alpha in ((1, 44), (0.84, 69), (0.65, 112)):
            shadow = pg.Rect(0, 0, int(w * fraction), max(3, int(h * 0.22 * fraction)))
            shadow.center = (w // 2 + 7, h - pad // 2)
            pg.draw.ellipse(img, (19, 19, 13, alpha), shadow)
    img.blit(art, (6, 0))
    return img, pg.Vector2(foot) - pg.Vector2(w // 2 + 6, h - pad // 2), foot[1]


def rapids(s, foot, t, span=280):
    """Water streaks and spray follow the atlas waterfall at any display scale."""
    x, y = foot
    for i in range(70):
        age = (i * 0.618 + t * (1.2 + (i % 5) * 0.16)) % 1
        r = age * age
        a = x + span * (0.10 + 0.083 * sin(i * 41) - 0.063 * r)
        b = y - span * (0.69 - 0.53 * r)
        pg.draw.line(
            s,
            (180, 236, 250) if i % 3 else (91, 182, 230),
            (a, b),
            (a - r * 4, b + span * (0.013 + 0.036 * r)),
        )
    for i in range(50):
        a = (t * 1.8 + i * 0.381) % 1
        pg.draw.circle(
            s,
            (218, 250, 255),
            (
                x + span * (0.046 + (0.11 + 0.1 * a) * sin(i * 13)),
                y - span * (0.14 + 0.066 * sin(a * 3.14)),
            ),
            1 + i % 2,
        )


class Current:
    """Animated water surface confined to a channel in world coordinates."""

    def __init__(self, center, top, bottom, width, bridge=None):
        self.center, self.top, self.bottom, self.width = center, top, bottom, width
        self.reflection = None
        if bridge:
            art, pos, _ = bridge
            reflection = pg.transform.flip(
                pg.transform.smoothscale(art, (art.get_width(), 90)), False, True
            )
            reflection.set_alpha(86)
            self.reflection = reflection, pos.x, pos.y + art.get_height() * 0.84

    def draw(self, s, cam, t):
        if self.reflection:
            image, left, top = self.reflection
            for j in range(image.get_height()):
                y = top + j
                x = self.center(y) - self.width
                src_x = x - left + sin(j * 0.31 + t * 3) * 4
                s.blit(image, (x - cam.x, y - cam.y), (src_x, j, self.width * 2, 1))
        for i in range(170):
            y = self.top + (i * 67 + t * (50 + i % 30)) % (self.bottom - self.top)
            x = self.center(y) + (self.width - 8) * sin(31 * i) + sin(y * 0.11 + i) * 3
            a = (x - cam.x, y - cam.y)
            pg.draw.line(
                s,
                (71, 159, 173) if i % 5 else (156, 216, 210),
                a,
                (a[0] + 3 + i % 10, a[1] + 1),
            )


def layers(name, obj):
    """Place walkers above the deck and behind the south rail of an arched bridge."""
    art, pos, z = obj
    if name == "footbridge":
        return [(art, pos, pos.y)]
    if name != "bridge":
        return [obj]
    deck, rail = art.copy(), art.copy()
    w, h = art.get_size()
    for i in range(w):
        u = abs(2 * i / w - 1)
        split = round(h * (0.405 + 0.165 * u * u))
        if min(abs(u - k) for k in (0, 0.46, 0.81)) < 0.056:
            split -= round(h * 0.05)
        deck.fill((0, 0, 0, 0), (i, split, 1, h - split))
        rail.fill((0, 0, 0, 0), (i, 0, 1, split))
    return [(deck, pos, pos.y), (rail, pos, z)]
