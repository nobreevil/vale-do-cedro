"""Whole-pose animation from the two field packs. Anchors refer to 64 px cells."""

from functools import lru_cache
from math import pi
import pygame as pg
from pygame import Vector2 as V
from vale.paths import ASSETS_DIR
from vale.engine import detail
from vale.engine.stage import give, shrink, sketch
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
# West x and pelvis heights for neutral, extension, recovery.
# Register against the trunk of each drawing. The topmost pixels can
# belong to a raised tail, flame or horn, well above the animal's back.
LAND = {
    #               x   side          front         rear
    "arcanine": (36, (32, 32, 32), (25, 24, 25), (32, 31, 32)),
    "rapidash": (33, (30, 31, 31), (23, 24, 23), (29, 30, 30)),
    "tauros": (36, (29, 30, 30), (25, 26, 26), (27, 28, 28)),
    "rhyhorn": (34, (23, 23, 23), (24, 25, 25), (26, 27, 27)),
    "venusaur": (30, (21, 21, 21), (17, 18, 18), (19, 20, 20)),
    "onix": (30, (26, 26, 26), (20, 21, 21), (23, 24, 24)),
    "dodrio": (33, (33, 33, 33), (28, 29, 29), (32, 32, 32)),
    "snorlax": (35, (20, 19, 19), (20, 19, 19), (22, 21, 21)),
    "nidoking": (31, (24, 24, 24), (22, 23, 23), (24, 25, 25)),
    "nidoqueen": (33, (23, 23, 23), (21, 22, 22), (24, 25, 25)),
    "kangaskhan": (31, (22, 22, 22), (22, 23, 23), (24, 25, 25)),
    "rhydon": (33, (24, 24, 24), (21, 22, 22), (24, 25, 25)),
}

# Pelvis inside the trainer sheet, independent of leg extension.
RIDER_HIPS = ((44, 40, 45), (44, 40, 45), (41, 37, 42), (41, 37, 42))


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


@lru_cache(8)
def detail_sheet(mode, sid):
    path = ROOT / mode.lower() / (sid + ".png")
    return detail.atlas(path, sheet(mode, sid)[0].get_parent().get_size())


@lru_cache(384)
def scaled(mode, sid, index, size):
    cell = sheet(mode, sid)[index]
    out = pg.transform.scale(cell, (size, size)) if sid == "player" else pg.transform.smoothscale(fine(mode, sid, index), (size, size))
    return give(out, lambda k: pg.transform.smoothscale(fine(mode, sid, index), (round(size * k),) * 2))


def fine(mode, sid, index):
    """Quadro da folha com mais detalhe, quando existe."""
    cell = sheet(mode, sid)[index]
    hd = detail_sheet(mode, sid)
    if hd:
        atlas, ratio = hd
        x, y = cell.get_offset()
        cell = atlas.subsurface((x * ratio, y * ratio, 64 * ratio, 64 * ratio))
    return cell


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
    if extent(sid) > 90:        # quem carrega gente nunca fica apertado sob o treinador
        size = max(size, {"Fly": 138, "Ride": 120}.get(mode, 0))
    im = scaled(mode, sid, 3 * row + col, size)
    if mode == "Fly":
        x, beats, front, back = FLIGHT[sid]
        y = beats[col] if row >= 2 else (front, back)[row]
        # The body, not the transparent frame, stays at the same altitude.
        floor = y + 19
    elif mode == "Ride":
        x, side, front, back = LAND[sid]
        y = (front, back, side, side)[row][col]
        # A tucked hoof is not a new ground plane. Limit the vertical
        # excursion relative to the standing pelvis to one source pixel.
        neutral = sheet(mode, sid)[3 * row].get_bounding_rect().bottom
        rest = neutral - (front, back, side, side)[row][0]
        support = sheet(mode, sid)[3 * row + col].get_bounding_rect().bottom - y
        floor = y + max(rest - 1, min(rest + 1, support))
    else:
        return im, V(size / 2, im.get_bounding_rect().bottom - 6), V()
    x = 32 if row < 2 else x if row == 2 else 64 - x
    return im, V(32, floor) * size / 64, V(x, y) * size / 64


@lru_cache(None)
def moves(name, i):
    """Cell of the shared action art: the empty board or the teleport effect."""
    im = pg.image.load(ASSETS_DIR / "field_moves" / (name + ".png"))
    out = pg.Surface((128, 128), pg.SRCALPHA, 32)
    out.blit(im, (0, 0), (128 * i, 0, 128, 128))
    return out


@lru_cache(64)
def board(row, size=74):
    return shrink(moves("prancha", row), (size, size))


@lru_cache(None)
def teleport_fx(i):
    """One of the four effect frames, with its ring on the ground line (112) of a 130 px canvas."""
    ring, size = ((58, 72), (95, 96), (95, 100), (103, 96))[i]
    im = shrink(moves("teleporte", i), (size, size))
    return sketch((130, 130), lambda out: out.blit(im, (65 - size // 2, 110 - round(ring * size / 128))))


def teleport(sid, phase, look=None, face=2, human=None, anchor=0):
    index = min(3, int(phase * 8)) if phase < 0.5 else min(3, int((1 - phase) * 8))
    from vale.actors import looks

    hu = looks.warp(look, ROWS[face], phase, human, anchor)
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
