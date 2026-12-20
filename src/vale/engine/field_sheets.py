"""Whole-pose animation from the two field packs. Anchors refer to 64 px cells."""

from functools import lru_cache
from math import pi
import pygame as pg
from pygame import Vector2 as V
from vale.paths import ASSETS_DIR
from vale.catalog import get_catalog

ROOT = ASSETS_DIR / "field"
ROWS = (3, 3, 0, 2, 2, 2, 1, 3)
# Side seat x, y from the left-facing drawing. The three y values register
# wing beats to the torso instead of the moving tips of the wings.
FLIGHT = {
    "charizard": (32, (33, 31, 34), 31, 32),
    "pidgeot": (30, (32, 29, 34), 28, 32),
    "fearow": (30, (33, 29, 35), 29, 32),
    "articuno": (29, (32, 29, 35), 30, 32),
    "moltres": (30, (32, 29, 34), 31, 32),
    "zapdos": (29, (32, 29, 35), 28, 31),
    "aerodactyl": (30, (32, 30, 34), 30, 32),
    "dragonite": (31, (32, 31, 33), 27, 32),
    "golbat": (31, (32, 30, 32), 26, 32),
    "farfetchd": (30, (32, 30, 34), 30, 32),
}
# West saddle, south and north saddle heights. Positions in source space.
LAND = {
    "arcanine": (37, 32, 24, 32),
    "rapidash": (35, 31, 13, 32),
    "tauros": (35, 25, 21, 26),
    "rhyhorn": (34, 21, 17, 26),
    "venusaur": (30, 18, 12, 17),
    "onix": (30, 25, 14, 21),
    "dodrio": (31, 34, 16, 32),
    "snorlax": (35, 15, 14, 18),
    "nidoking": (31, 23, 18, 23),
    "nidoqueen": (35, 21, 15, 22),
    "kangaskhan": (33, 19, 16, 23),
    "rhydon": (33, 23, 16, 21),
}


@lru_cache(None)
def exists(mode, sid):
    return (ROOT / mode.lower() / (sid + ".png")).is_file()


@lru_cache(64)
def sheet(mode, sid):
    image = pg.image.load(ROOT / mode.lower() / (sid + ".png"))
    return tuple(
        image.subsurface((x, y, 64, 64))
        for y in range(0, image.get_height(), 64)
        for x in range(0, image.get_width(), 64)
    )


@lru_cache(384)
def scaled(mode, sid, index, size):
    return pg.transform.scale(sheet(mode, sid)[index], (size, size))


def cycle(actor, mode, t):
    if mode == "Ride":
        if not actor.walking:
            return 0
        phase = actor.phase / (2 * pi)
    else:
        phase = t * (2.05 if mode == "Fly" else 1.65 if actor.walking else 0.8)
    return (0, 1, 0, 2)[int(4 * phase) % 4]


def extent(sid):
    return get_catalog().species[sid]["field"]["span"]


def pose(mode, sid, row, col):
    size = round(extent(sid) * {"Fly": 1.21, "Ride": 1.08, "Surf": 1.0}[mode])
    im = scaled(mode, sid, 3 * row + col, size)
    if mode == "Fly":
        x, beats, front, back = FLIGHT[sid]
        y = beats[col] if row >= 2 else (front, back)[row]
        # The body, not the transparent frame, stays at the same altitude.
        floor = y + 19
    elif mode == "Ride":
        x, y, front, back = LAND[sid]
        y = y if row >= 2 else (front, back)[row]
        y += (0, -1, 1)[col]
        floor = im.get_bounding_rect().bottom * 64 / size
    else:
        return im, V(size / 2, im.get_bounding_rect().bottom - 6), V()
    if row == 0 and mode == "Ride" and sid not in ("arcanine", "tauros"):
        # Reserve room for the trainer above the foreground silhouette.
        y = min(y, (im.get_bounding_rect().top + 9) * 64 / size)
    x = 32 if row < 2 else x if row == 2 else 64 - x
    return im, V(32, floor) * size / 64, V(x, y) * size / 64


def teleport(sid, phase):
    index = min(3, int(phase * 8)) if phase < 0.5 else min(3, int((1 - phase) * 8))
    hu = scaled("Teleport", "player", index, 88)
    size = round(extent(sid) * 1.3)
    pet = scaled("Teleport", sid, index, size)
    # Keep stationary feet during charge and discharge. Hide the partner
    # only at the instant the world camera switches to the destination.
    if abs(phase - 0.5) < 0.12:
        pet = pet.copy()
        pet.set_alpha(round(255 * abs(phase - 0.5) / 0.12))
    return hu, pet


@lru_cache(None)
def animation(sid):
    return next(
        (key for key in ("Ride", "Fly", "Surf", "Teleport") if exists(key, sid)), None
    )


def preview(mode, sid, face, t):
    if mode == "Teleport":
        index = (0, 1, 2, 3, 2, 1)[int(t * 5) % 6]
    else:
        index = 3 * ROWS[face] + (0, 1, 0, 2)[int(t * 7) % 4]
    return scaled(mode, sid, index, 182)
