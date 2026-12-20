"""Data-driven 2D pixel-art spritesheet loader integrated with Rig, Motion, and Behavior."""
from functools import lru_cache
import json
from math import sin, tau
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
    rows = meta['rows']  # e.g. ['idle', 'walk0', 'walk1', 'walk2', 'walk3', 'attack', 'hurt']
    frames = {}
    for col, view in enumerate(meta.get('views', VIEW_ORDER)):
        frames[view] = {}
        for r_idx, row_name in enumerate(rows):
            rect = pg.Rect(col * cw, r_idx * ch, cw, ch)
            frames[view][row_name] = sheet.subsurface(rect).copy()
    return meta, frames


def _pick_frame_name(rows: list, phase: float, walking: bool, attack_val: float, hurt_val: float) -> str:
    if hurt_val > 0.35 and 'hurt' in rows:
        return 'hurt'
    if attack_val > 0.25 and 'attack' in rows:
        return 'attack'
    if walking:
        idx = int(((phase % tau) / tau) * 4) % 4
        name = f'walk{idx}'
        if name in rows:
            return name
    return 'idle'


def _apply_pixel_transform(
    src: pg.Surface,
    dx: int,
    dy: int,
    scale_x: float,
    scale_y: float,
    anchor: int,
    step: int,
    flash: float = 0.0,
) -> pg.Surface:
    """Apply crisp pixel-snapped squash/stretch, offset, and hurt flash without clipping."""
    w, h = src.get_size()
    # Snap offset to pixel_step so pixel-art grid remains razor sharp
    dx = round(dx / step) * step
    dy = round(dy / step) * step
    if abs(scale_x - 1.0) > 0.015 or abs(scale_y - 1.0) > 0.015:
        tw = max(step, round((w * scale_x) / step) * step)
        th = max(step, round((h * scale_y) / step) * step)
        # Keep within canvas minus 2px safety margin for test_silhouette.py
        tw = min(tw, w - 4) if tw >= w else tw
        th = min(th, h - 4) if th >= h else th
        sprite = pg.transform.scale(src, (tw, th))
    else:
        sprite = src

    out = pg.Surface((w, h), pg.SRCALPHA)
    ox = (w - sprite.get_width()) // 2 + dx
    oy = anchor - round(anchor * sprite.get_height() / h) + dy
    # Clamp strictly inside a 3px border to guarantee zero clipping
    ox = max(3, min(w - sprite.get_width() - 3, ox))
    oy = max(3, min(h - sprite.get_height() - 3, oy))
    # Ensure sprite fits vertically when stretched
    bounds = sprite.get_bounding_rect()
    if bounds.width and bounds.height:
        if oy + bounds.bottom > h - 3:
            oy -= (oy + bounds.bottom) - (h - 3)
        if oy + bounds.top < 3:
            oy += 3 - (oy + bounds.top)
        if ox + bounds.right > w - 3:
            ox -= (ox + bounds.right) - (w - 3)
        if ox + bounds.left < 3:
            ox += 3 - (ox + bounds.left)

    out.blit(sprite, (ox, oy))
    if flash > 0.05:
        amt = min(220, round(220 * flash))
        tint_layer = pg.Surface((w, h), pg.SRCALPHA)
        tint_layer.fill((amt, amt, amt, 0))
        # Apply flash only on opaque sprite pixels
        mask = pg.mask.from_surface(out, 80)
        white = mask.to_surface(setcolor=(255, 248, 240, amt), unsetcolor=(0, 0, 0, 0))
        out.blit(white, (0, 0))
    return out


def make_spritesheet_draw(actor_id: str):
    """Return a Motion/Rig-compatible draw function backed by assets/sprites/<actor_id>/."""
    meta, _ = load_spritesheet(actor_id)
    cw, ch = meta['cell_size']
    anchor = meta['anchor']
    step = meta.get('pixel_step', 2)
    rows = meta['rows']
    sockets_map = meta.get('muzzles', {})
    # Pre-convert socket lists to Vector2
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

        frame_name = _pick_frame_name(rows, phase, walking, attack_val, hurt_val)
        base_img = frames[view][frame_name]

        f = lean_map.get(view, 0.0)
        stride = sin(phase) if walking else 0.0
        # Subtle pixel-snapped motion dynamics so sprites feel alive like classic RPG+
        dx = int(round(f * (brace * 3 + ram * 4 - kick * 4 - hurt_val * 5 + order * 3)))
        dy = 0
        if walking:
            dy -= int(round(abs(stride) * 2))
        else:
            dy += int(round(-e.breath * 1.2 + e.rest * 2.5 + e.tired * 1.5))
        if hurt_val > 0.2:
            dy += 2

        scale_y = 1.0 + e.breath * 0.015 - e.rest * 0.025
        scale_x = 1.0 - e.breath * 0.01 + e.rest * 0.02
        if attack_val > 0.3:
            scale_x += 0.03 * f
            scale_y -= 0.02
        if walking:
            scale_y += 0.015 * abs(stride)

        # Keep transformation gentle if frame already baked; no blur, crisp nearest pixels
        flash = max(0.0, (hurt_val - 0.35) / 0.65)
        img = _apply_pixel_transform(base_img, dx, dy, scale_x, scale_y, anchor, step, flash=flash)

        # Clamp sockets gently alongside offset
        raw_sockets = vec_sockets.get(view, [])
        offset = V(round(dx / step) * step, round(dy / step) * step)
        sockets = [pt + offset for pt in raw_sockets]
        return img, sockets

    return draw, meta
