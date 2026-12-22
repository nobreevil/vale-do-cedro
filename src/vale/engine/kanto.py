"""Lazy, shared playback of the supplied skill art in combat and Pokédex."""

from functools import lru_cache
import pygame as pg
from vale.paths import ASSETS_DIR
from vale.catalog import get_catalog
from vale.engine.stage import give, shrink

ROOT = ASSETS_DIR / "kanto"
ICONS = {v["name"]: v["vfx"] for v in get_catalog().moves.values() if "vfx" in v}


@lru_cache(160)
def icon(key, size):
    source = 32 if size <= 32 else 64
    out = pg.transform.smoothscale(pg.image.load(ROOT / "icons" / f"{key}_{source}.png"), (size, size))
    return give(out, lambda k: pg.transform.smoothscale(pg.image.load(ROOT / "icons" / f"{key}_64.png"), (round(size * k),) * 2))


@lru_cache(96)
def strip(key, large):
    size = 128 if large else 64
    im = pg.image.load(ROOT / "vfx" / f"{key}_{size}.png")
    return tuple(im.subsurface((i * size, 0, size, size)) for i in range(4))


def effect(surface, move, center, progress, size):
    if move.vfx and 0 <= progress < 1:
        im = strip(move.vfx, move.large)[int(progress * 4)]
        frame = shrink(im, (size, size))
        surface.blit(frame, frame.get_rect(center=center))
