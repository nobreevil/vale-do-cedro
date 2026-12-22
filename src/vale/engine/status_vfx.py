"""Looping 4-frame PokeXGames-style status & battle VFX spritesheets (assets/vfx/*.png)."""
from functools import lru_cache
from math import sin
import pygame as p
from vale.engine.stage import shrink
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
    'burn': 9.5,
    'freeze': 4.5,
    'paralyze': 11.0,
    'sleep': 4.5,
    'confusion': 7.5,
    'stun': 8.0,
    'heal_buff': 6.5,
}

# Anchor categories: overhead (above head), grounded (midbottom at feet), body (centered on torso)
_OVERHEAD = {'confusion', 'stun', 'sleep'}
_GROUNDED = {'burn', 'freeze', 'poison', 'heal_buff'}

# Subtle colored ambient light per effect: (radius, (r, g, b), base_power)
_LIGHTS = {
    'burn': (92, (255, 118, 36), 0.52),
    'freeze': (84, (110, 224, 255), 0.42),
    'paralyze': (82, (255, 228, 76), 0.44),
    'poison': (76, (176, 68, 232), 0.36),
    'heal_buff': (88, (92, 240, 156), 0.45),
}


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
        # Crisp nearest-neighbor scaling keeps pixel-art outlines sharp
        return shrink(im, (size, size))
    return im


def light_spec(kind: str, t: float):
    """Optional (radius, rgb, power) for dynamic scene lighting under/around the Pokémon."""
    key = STATUS_TO_VFX.get(kind)
    spec = _LIGHTS.get(key)
    if spec is None:
        return None
    radius, rgb, power = spec
    pulse = 0.85 + 0.15 * sin(t * (14.0 if key in ('burn', 'paralyze') else 5.0))
    return radius, rgb, power * pulse


def draw(surface, kind: str, pos_sc: V, ht: float, t: float, alpha: int = 255) -> bool:
    """Draw the looping status VFX anchored cleanly to the actor screen position."""
    key = STATUS_TO_VFX.get(kind)
    if key is None:
        return False
    fps = _FPS.get(key, 7.0)
    idx = int(t * fps) % FRAME_COUNT

    if key in _OVERHEAD:
        size = max(48, min(72, round(ht * 0.68)))
        im = scaled_frame(key, idx, size)
        if alpha < 255:
            im = im.copy()
            im.set_alpha(alpha)
        offset = V(12, -ht - 8) if key == 'sleep' else V(0, -ht - 2)
        surface.blit(im, im.get_rect(center=(round(pos_sc.x + offset.x), round(pos_sc.y + offset.y))))
    elif key in _GROUNDED:
        scale_k = 1.06 if key == 'freeze' else 0.96
        size = max(56, min(104, round(ht * scale_k)))
        im = scaled_frame(key, idx, size)
        if alpha < 255:
            im = im.copy()
            im.set_alpha(alpha)
        surface.blit(im, im.get_rect(midbottom=(round(pos_sc.x), round(pos_sc.y + 8))))
    else:
        size = max(56, min(96, round(ht * 0.94)))
        im = scaled_frame(key, idx, size)
        if alpha < 255:
            im = im.copy()
            im.set_alpha(alpha)
        surface.blit(im, im.get_rect(center=(round(pos_sc.x), round(pos_sc.y - ht * 0.46))))
    return True
