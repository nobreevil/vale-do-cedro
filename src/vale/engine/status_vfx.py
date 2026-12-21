"""Looping 4-frame PokeXGames-style status & battle VFX spritesheets (assets/vfx/*.png)."""
from functools import lru_cache
import pygame as p
from pygame import Vector2 as V
from vale.paths import vfx_path

FRAME_SIZE = 64
FRAME_COUNT = 4
VFX_IDS = (
    'poison',
    'burn',
    'freeze',
    'paralyze',
    'sleep',
    'confusion',
    'stun',
    'heal_buff',
)

# Map gameplay status kinds to asset filenames
STATUS_TO_VFX = {
    'poison': 'poison',
    'burn': 'burn',
    'freeze': 'freeze',
    'paralysis': 'paralyze',
    'paralyze': 'paralyze',
    'sleep': 'sleep',
    'confusion': 'confusion',
    'stun': 'stun',
    'heal_buff': 'heal_buff',
}

# Playback speed (frames per second) per effect
_FPS = {
    'poison': 6.0,
    'burn': 9.0,
    'freeze': 5.0,
    'paralyze': 10.0,
    'sleep': 4.5,
    'confusion': 7.5,
    'stun': 8.0,
    'heal_buff': 6.5,
}

# Effects rendered above the head rather than around the body
_OVERHEAD = {'confusion', 'stun', 'sleep'}


@lru_cache(None)
def frames(name: str) -> tuple:
    key = STATUS_TO_VFX.get(name, name)
    raw = p.image.load(str(vfx_path(key)))
    if p.display.get_surface() is not None:
        raw = raw.convert_alpha()
    return tuple(raw.subsurface((i * FRAME_SIZE, 0, FRAME_SIZE, FRAME_SIZE)).copy() for i in range(FRAME_COUNT))


@lru_cache(64)
def scaled_frame(name: str, idx: int, size: int):
    im = frames(name)[idx % FRAME_COUNT]
    if size != FRAME_SIZE:
        return p.transform.smoothscale(im, (size, size))
    return im


def draw(surface, kind: str, pos_sc: V, ht: float, t: float, alpha: int = 255) -> bool:
    """Draw the looping status VFX anchored cleanly to the actor screen position."""
    key = STATUS_TO_VFX.get(kind)
    if key is None:
        return False
    fps = _FPS.get(key, 7.0)
    idx = int(t * fps) % FRAME_COUNT
    if key in _OVERHEAD:
        size = max(48, min(76, round(ht * 0.72)))
        offset = V(12, -ht - 10) if key == 'sleep' else V(0, -ht - 4)
    else:
        size = max(58, min(112, round(ht * 1.12)))
        offset = V(0, -ht * 0.44)
    im = scaled_frame(key, idx, size)
    if alpha < 255:
        im = im.copy()
        im.set_alpha(alpha)
    surface.blit(im, im.get_rect(center=(round(pos_sc.x + offset.x), round(pos_sc.y + offset.y))))
    return True
