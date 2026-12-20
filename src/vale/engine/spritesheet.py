"""Data-driven multi-frame 2D pixel-art spritesheet player (zero sticker squash/stretch)."""
from functools import lru_cache
import json
from math import tau
import pygame as pg
from pygame import Vector2 as V
from vale.engine.behavior import Expression
from vale.paths import sprite_dir

VIEW_ORDER = ('front', 'down', 'side', 'up', 'back')


def has_spritesheet(actor_id: str) -> bool:
    d = sprite_dir(actor_id)
    return (d / 'meta.json').exists() and (d / 'sheet.png').exists()


@lru_cache(32)
def load_spritesheet(actor_id: str) -> tuple:
    d = sprite_dir(actor_id)
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    sheet = pg.image.load(str(d / 'sheet.png'))
    if pg.display.get_surface() is not None:
        sheet = sheet.convert_alpha()
    cw, ch = meta['cell_size']
    rows = meta['rows']
    frames = {}
    for col, view in enumerate(meta.get('views', VIEW_ORDER)):
        frames[view] = {}
        for r_idx, row_name in enumerate(rows):
            rect = pg.Rect(col * cw, r_idx * ch, cw, ch)
            frames[view][row_name] = sheet.subsurface(rect).copy()
    return meta, frames


def _pick_frame_name(
    rows: list,
    phase: float,
    walking: bool,
    attack_val: float,
    hurt_val: float,
    breath_val: float,
) -> str:
    if hurt_val > 0.35 and 'hurt' in rows:
        return 'hurt'
    if attack_val > 0.25 and 'attack' in rows:
        return 'attack'
    if walking:
        idx = int(((phase % tau) / tau) * 4) % 4
        name = f'walk{idx}'
        if name in rows:
            return name
    if breath_val > 0.25 and 'idle_b' in rows:
        return 'idle_b'
    return 'idle'


def _apply_crisp_offset(
    src: pg.Surface,
    dx: int,
    dy: int,
    step: int,
    flash: float = 0.0,
) -> pg.Surface:
    """Apply crisp pixel-snapped recoil offset and impact flash with zero rubbery scaling."""
    dx = round(dx / step) * step
    dy = round(dy / step) * step
    if dx == 0 and dy == 0 and flash <= 0.05:
        return src  # Zero-allocation fast path!

    w, h = src.get_size()
    out = pg.Surface((w, h), pg.SRCALPHA)
    bounds = src.get_bounding_rect()
    if bounds.width and bounds.height:
        # Clamp strictly inside 3px margin so nothing ever clips
        dx = max(3 - bounds.left, min((w - 3) - bounds.right, dx))
        dy = max(3 - bounds.top, min((h - 3) - bounds.bottom, dy))
    out.blit(src, (dx, dy))
    if flash > 0.05:
        amt = min(220, round(220 * flash))
        mask = pg.mask.from_surface(out, 80)
        white = mask.to_surface(setcolor=(255, 248, 240, amt), unsetcolor=(0, 0, 0, 0))
        out.blit(white, (0, 0))
    return out


def make_spritesheet_draw(actor_id: str):
    """Return a Motion/Rig-compatible draw function backed by true multi-frame sheets."""
    meta, _ = load_spritesheet(actor_id)
    step = meta.get('pixel_step', 2)
    rows = meta['rows']
    sockets_map = meta.get('muzzles', {})
    vec_sockets = {
        view: [V(pt[0], pt[1]) for pt in pts]
        for view, pts in sockets_map.items()
    }
    lean_map = {'front': 0.0, 'down': 0.7, 'side': 1.0, 'up': 0.7, 'back': 0.0}

    def draw(t, phase, walking, view, mood=None, **action):
        _, frames = load_spritesheet(actor_id)
        e = mood or Expression()
        brace = float(action.get('brace', 0.0))
        kick = float(action.get('kick', 0.0))
        ram = float(action.get('ram', 0.0))
        hurt = float(action.get('hurt', 0.0))
        shock = float(action.get('shock', 0.0))
        order = float(action.get('order', 0.0))

        attack_val = max(brace, kick * 0.8, ram, order)
        hurt_val = max(hurt, shock)

        frame_name = _pick_frame_name(rows, phase, walking, attack_val, hurt_val, e.breath)
        base_img = frames[view][frame_name]

        f = lean_map.get(view, 0.0)
        # No artificial walk bob or squash-stretch: the drawn multi-frame strip drives the motion!
        dx = 0
        dy = 0
        if hurt_val > 0.35:
            dx = -int(round(f * hurt_val * 4))
        elif kick > 0.2:
            dx = -int(round(f * kick * 3))
        elif ram > 0.35:
            dx = int(round(f * ram * 3))

        flash = max(0.0, (hurt_val - 0.35) / 0.65)
        img = _apply_crisp_offset(base_img, dx, dy, step, flash=flash)

        raw_sockets = vec_sockets.get(view, [])
        snapped_dx = round(dx / step) * step
        snapped_dy = round(dy / step) * step
        if snapped_dx == 0 and snapped_dy == 0:
            sockets = list(raw_sockets)
        else:
            offset = V(snapped_dx, snapped_dy)
            sockets = [pt + offset for pt in raw_sockets]
        return img, sockets

    return draw, meta
