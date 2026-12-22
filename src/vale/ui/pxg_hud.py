"""PokeXGames-style gunmetal/gold/cyan UI kit loader (assets/ui/pxg/*.png).

Provides lazy-cached metallic action icons (Fly, Ride, Surf, Teleport),
3-slice riveted progress bars (HP green, danger red, Mana blue, XP gold),
and cropped frames (pokebar, hotkeybar, pokedex).
"""
from functools import lru_cache
import pygame as p
from vale.engine.stage import shrink
from vale.paths import ASSETS_DIR

PXG_UI_DIR = ASSETS_DIR / 'ui' / 'pxg'
ACTION_KEYS = ('Fly', 'Ride', 'Surf', 'Teleport')
FRAME_NAMES = ('pokebar_frame', 'hotkeybar_frame', 'pokedex_frame')

# Cap width in the 310x32 source bar sprites (riveted left/right end-caps)
_CAP = 26
_BAR_H = 32


def _load(name: str):
    im = p.image.load(str(PXG_UI_DIR / f'{name}.png'))
    if p.display.get_surface() is not None:
        im = im.convert_alpha()
    return im


@lru_cache(32)
def action_icon(key: str, size: int = 34, dimmed: bool = False):
    """Return the metallic pixel-art icon for Fly/Ride/Surf/Teleport, or None."""
    if key not in ACTION_KEYS:
        return None
    im = _load(f'icon_{key.lower()}')
    if im.get_size() != (size, size):
        im = shrink(im, (size, size))
    if dimmed:
        im = im.copy()
        im.fill((140, 150, 168, 175), special_flags=p.BLEND_RGBA_MULT)
    return im


@lru_cache(16)
def frame(name: str, size: tuple[int, int] | None = None):
    """Return a cached frame Surface (pokebar_frame, hotkeybar_frame, pokedex_frame)."""
    im = _load(name)
    if size is not None and im.get_size() != tuple(size):
        im = shrink(im, size)
    return im


@lru_cache(16)
def _raw_bar(kind: str):
    if kind == 'danger':
        # Shift only green glass fill pixels to crimson, leaving gunmetal rivets intact
        src = _load('bar_hp').copy()
        w, h = src.get_size()
        px = p.PixelArray(src)
        for y in range(h):
            for x in range(w):
                r, g, b, a = src.unmap_rgb(px[x, y])
                if a > 40 and g > r + 18 and g > b + 12:
                    px[x, y] = src.map_rgb((min(255, g + 18), max(0, r // 2 + 28), max(0, b // 2 + 42), a))
        del px
        return src
    file_map = {
        'empty': 'bar_empty',
        'hp': 'bar_hp',
        'mana': 'bar_mana',
        'xp': 'bar_xp',
    }
    return _load(file_map.get(kind, 'bar_hp'))


@lru_cache(96)
def _bar_surface(kind: str, w: int, h: int):
    """3-slice horizontal scale so riveted end-caps stay crisp at any width."""
    src = _raw_bar(kind)
    sw, sh = src.get_size()
    cw = max(5, min(w // 3, round(_CAP * h / _BAR_H)))
    out = p.Surface((w, h), p.SRCALPHA)
    left = p.transform.smoothscale(src.subsurface((0, 0, _CAP, sh)), (cw, h))
    right = p.transform.smoothscale(src.subsurface((sw - _CAP, 0, _CAP, sh)), (cw, h))
    mid_w = max(0, w - 2 * cw)
    out.blit(left, (0, 0))
    if mid_w:
        mid = p.transform.smoothscale(src.subsurface((_CAP, 0, sw - 2 * _CAP, sh)), (mid_w, h))
        out.blit(mid, (cw, 0))
    out.blit(right, (w - cw, 0))
    return out


def bar(surface, x: int, y: int, w: int, h: int, ratio: float, kind: str = 'hp'):
    """Draw a riveted gunmetal track with a clipped glossy fill (hp, danger, mana, xp)."""
    ratio = max(0.0, min(1.0, float(ratio)))
    x, y, w, h = round(x), round(y), max(14, round(w)), max(6, round(h))
    track = _bar_surface('empty', w, h)
    surface.blit(track, (x, y))
    if ratio <= 0.001:
        return
    cw = max(5, min(w // 3, round(_CAP * h / _BAR_H)))
    pad = max(2, round(cw * 0.58))
    inner_w = max(1, w - 2 * pad)
    fill_w = max(1, round(inner_w * ratio))
    fill = _bar_surface(kind, w, h)
    surface.blit(fill, (x + pad, y), (pad, 0, fill_w, h))
