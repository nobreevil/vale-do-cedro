"""Kanto 151 PokeXGames-style framed portrait atlases (circular pokebar & square HUD)."""
from functools import lru_cache
import pygame as p
from vale.engine.stage import shrink
from vale.catalog import get_catalog
from vale.paths import PORTRAITS_DIR

COLS = 16
CELL = 64

_ATLAS_FILES = {
    'circle': PORTRAITS_DIR / 'kanto_circular.png',
    'square': PORTRAITS_DIR / 'kanto_square.png',
}


@lru_cache(None)
def _atlas(style: str):
    path = _ATLAS_FILES.get(style)
    if path is None or not path.exists():
        return None
    surf = p.image.load(str(path))
    if p.display.get_surface() is not None:
        surf = surf.convert_alpha()
    return surf


@lru_cache(None)
def _dex_number(form: str) -> int | None:
    sp = get_catalog().species.get(form)
    if not sp:
        return None
    num = int(sp.get('dex_number', 0))
    return num if 1 <= num <= 151 else None


@lru_cache(512)
def get_portrait(form: str, style: str = 'circle', size: int = 48):
    """Return a framed 64x64-source portrait Surface for Kanto 1..151, or None."""
    num = _dex_number(form)
    if num is None:
        return None
    atlas = _atlas(style)
    if atlas is None:
        return None
    idx = num - 1
    col, row = idx % COLS, idx // COLS
    cut = atlas.subsurface((col * CELL, row * CELL, CELL, CELL)).copy()
    if size != CELL:
        return shrink(cut, (size, size))
    return cut
