"""4-frame PokeXGames-style HM / field interaction spritesheets (assets/hm/*.png).

Each strip contains four 64x64 RGBA frames:
  - cut:         intact bush -> diagonal slash -> splitting halves -> cut stump
  - rock_smash:  cracked boulder -> impact burst -> shattering shards -> gravel pile
  - dig:         dirt mound -> dust burst -> opening pit -> tunnel hole
  - flash_light: spark -> golden starburst -> solar flash -> soft light halo
  - headbutt:    still tree -> trunk impact -> shaking canopy -> settling leaves
"""
from functools import lru_cache
import pygame as p
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.paths import hm_path

FRAME_SIZE = 64
FRAME_COUNT = 4
HM_IDS = ('cut', 'rock_smash', 'dig', 'flash_light', 'headbutt')

# Map gameplay field action names to HM asset keys
ACTION_TO_HM = {
    'Cut': 'cut',
    'Break': 'rock_smash',
    'Dig': 'dig',
    'Flash': 'flash_light',
    'Headbutt': 'headbutt',
}

# Ground baseline Y coordinate inside each 64x64 frame so sprites stay planted
BASELINE_Y = {
    'cut': 44,
    'rock_smash': 49,
    'dig': 46,
    'flash_light': 32,
    'headbutt': 55,
}


@lru_cache(None)
def frames(name: str) -> tuple:
    key = ACTION_TO_HM.get(name, name)
    raw = p.image.load(str(hm_path(key)))
    if p.display.get_surface() is not None:
        raw = raw.convert_alpha()
    return tuple(
        raw.subsurface((i * FRAME_SIZE, 0, FRAME_SIZE, FRAME_SIZE)).copy()
        for i in range(FRAME_COUNT)
    )


@lru_cache(64)
def scaled_frame(name: str, idx: int, size: int = 128):
    key = ACTION_TO_HM.get(name, name)
    im = frames(key)[max(0, min(FRAME_COUNT - 1, int(idx)))]
    if size != FRAME_SIZE:
        return shrink(im, (size, size))
    return im


def frame_index(progress: float) -> int:
    """Map normalized progress [0..1] to HM frame index (0..3)."""
    if progress < 0.24:
        return 0
    if progress < 0.50:
        return 1
    if progress < 0.78:
        return 2
    return 3


def anchored_pos(name: str, ground_pt: V, size: int = 128) -> V:
    """Return top-left draw position so the sprite's ground baseline sits on ground_pt."""
    key = ACTION_TO_HM.get(name, name)
    base_y = BASELINE_Y.get(key, 32)
    scale = size / FRAME_SIZE
    return V(round(ground_pt.x - size / 2), round(ground_pt.y - base_y * scale))


def draw(surface, name: str, ground_pt: V, idx: int, size: int = 128, alpha: int = 255) -> bool:
    key = ACTION_TO_HM.get(name, name)
    if key not in BASELINE_Y:
        return False
    im = scaled_frame(key, idx, size)
    if alpha < 255:
        im = im.copy()
        im.set_alpha(alpha)
    surface.blit(im, anchored_pos(key, ground_pt, size))
    return True
