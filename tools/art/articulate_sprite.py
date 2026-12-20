"""Clean low-res pixel-grid articulated limb animator (zero interior seam lines).

Operates on the native low-resolution pixel grid (cell_size // pixel_step), strips outer
1px dark outline, performs solid block limb/scarf/tail articulation, inpaints any 1px
interior gaps BEFORE re-baking the crisp 1px #180f15 outline, and guarantees single
connected silhouettes + valid emission sockets.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
SPRITES_DIR = ROOT / 'assets' / 'sprites'
VIEW_ORDER = ('front', 'down', 'side', 'up', 'back')
OUTLINE_RGB = np.array([24, 15, 21], dtype=np.uint8)
FOUR_CONN = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])
EIGHT_CONN = np.ones((3, 3), dtype=bool)


def downscale_cell(cell: Image.Image, step: int) -> np.ndarray:
    return np.array(cell)[::step, ::step].copy()


def strip_outer_outline(low: np.ndarray) -> np.ndarray:
    fg = low[:, :, 3] > 120
    eroded = ndimage.binary_erosion(fg, structure=FOUR_CONN)
    border = fg & (~eroded)
    dist_ink = np.linalg.norm(low[:, :, :3].astype(np.float32) - OUTLINE_RGB.astype(np.float32), axis=2)
    remove = border & (dist_ink < 32.0)
    out = low.copy()
    out[remove, 3] = 0
    return out


def inpaint_1px_gaps(body: np.ndarray) -> np.ndarray:
    """Close any 1px interior cracks left by limb shifting so outline never leaks inside!"""
    out = body.copy()
    fg = out[:, :, 3] > 120
    # Close tiny horizontal/vertical 1px gaps between solid neighbors
    closed = ndimage.binary_closing(fg, structure=np.ones((3, 3)))
    holes = closed & (~fg)
    # Also fill strictly enclosed holes inside torso
    enclosed = ndimage.binary_fill_holes(fg) & (~fg)
    fill_mask = holes | enclosed
    if not np.any(fill_mask):
        return out
    # Nearest-neighbor color fill from existing foreground pixels
    _, indices = ndimage.distance_transform_edt(~fg, return_indices=True)
    ys, xs = np.where(fill_mask)
    for y, x in zip(ys, xs):
        # Only bridge narrow cracks (<= 2 neighbors missing)
        nb = int(fg[max(0, y - 1):y + 2, max(0, x - 1):x + 2].sum())
        if nb >= 4 or enclosed[y, x]:
            sy, sx = int(indices[0, y, x]), int(indices[1, y, x])
            out[y, x] = out[sy, sx]
            out[y, x, 3] = 255
    return out


def keep_largest_and_outline(body: np.ndarray) -> np.ndarray:
    body = inpaint_1px_gaps(body)
    fg = body[:, :, 3] > 120
    labeled, n = ndimage.label(fg, structure=EIGHT_CONN)
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        fg = labeled == (int(np.argmax(sizes)) + 1)
    fg[:2, :] = False
    fg[-2:, :] = False
    fg[:, :2] = False
    fg[:, -2:] = False

    out = np.zeros_like(body)
    outline = ndimage.binary_dilation(fg, structure=FOUR_CONN) & (~fg)
    out[outline, :3] = OUTLINE_RGB
    out[outline, 3] = 255
    out[fg] = body[fg]
    out[fg, 3] = 255
    return out


def upscale_cell(low: np.ndarray, step: int) -> Image.Image:
    im = Image.fromarray(low, mode='RGBA')
    return im.resize((im.width * step, im.height * step), resample=Image.Resampling.NEAREST)


def _blit(dst: np.ndarray, y: int, x: int, rgba: np.ndarray):
    h, w, _ = dst.shape
    if 2 <= y < h - 2 and 2 <= x < w - 2 and rgba[3] > 120:
        dst[y, x] = rgba


def _bbox(body: np.ndarray):
    fg = body[:, :, 3] > 120
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _is_scarf_mask(body: np.ndarray, top_y: int, bot_y: int) -> np.ndarray:
    r = body[:, :, 0].astype(np.int16)
    g = body[:, :, 1].astype(np.int16)
    b = body[:, :, 2].astype(np.int16)
    a = body[:, :, 3] > 120
    y_idx = np.arange(body.shape[0])[:, None]
    y_lo = top_y + int((bot_y - top_y) * 0.28)
    y_hi = top_y + int((bot_y - top_y) * 0.58)
    return a & (y_idx >= y_lo) & (y_idx <= y_hi) & (r > 125) & ((r - g) > 48) & ((r - b) > 35)


def make_grounded_inhale(body: np.ndarray) -> np.ndarray:
    """Feet stay 100% locked to ground while upper body breathes up 1 low-res pixel."""
    bb = _bbox(body)
    if bb is None:
        return body.copy()
    x0, y0, x1, y1 = bb
    cut_y = y0 + int((y1 - y0) * 0.72)
    out = np.zeros_like(body)
    out[cut_y:y1 + 1] = body[cut_y:y1 + 1]
    for y in range(y0, cut_y):
        ny = max(2, y - 1)
        mask = body[y, :, 3] > 120
        out[ny, mask] = body[y, mask]
    # Solidly fill the 1px lift row so zero seam exists
    out[cut_y - 1] = np.where(out[cut_y - 1, :, 3:4] > 0, out[cut_y - 1], body[cut_y])
    return out


def _shift_rows_smooth(body: np.ndarray, y_lo: int, y_hi: int, dx: int, dy: int = 0) -> np.ndarray:
    """Shift a horizontal band solidly without creating holes."""
    if dx == 0 and dy == 0:
        return body.copy()
    out = body.copy()
    band = body[y_lo:y_hi].copy()
    out[y_lo:y_hi] = 0
    for r in range(band.shape[0]):
        ny = y_lo + r + dy
        for x in range(band.shape[1]):
            if band[r, x, 3] > 120:
                _blit(out, ny, x + dx, band[r, x])
    return out


def _wave_scarf(body: np.ndarray, top_y: int, bot_y: int, dy: int, dx: int) -> np.ndarray:
    mask = _is_scarf_mask(body, top_y, bot_y)
    ys, xs = np.where(mask)
    if len(xs) < 4:
        return body
    out = body.copy()
    cx = int(np.median(xs))
    tail = mask & (np.arange(body.shape[1])[None, :] < cx - 3)
    tys, txs = np.where(tail)
    if len(txs) == 0:
        return body
    out[tail] = 0
    for y, x in zip(tys, txs):
        dist = max(1, (cx - 3) - x)
        wave = dy if dist >= 3 else 0
        sx = dx if dist >= 5 else 0
        _blit(out, y + wave, x + sx, body[y, x])
        if dist <= 2:
            _blit(out, y, x, body[y, x])
    return out


def _wag_tail(body: np.ndarray, view: str, x0: int, x1: int, y0: int, y1: int, dy: int) -> np.ndarray:
    if view not in ('down', 'side', 'up'):
        return body
    span_w = x1 - x0
    span_h = y1 - y0
    ty_lo = y0 + int(span_h * 0.36)
    ty_hi = y0 + int(span_h * 0.86)
    tx_max = x0 + int(span_w * 0.28)
    region = np.zeros(body.shape[:2], dtype=bool)
    region[ty_lo:ty_hi, x0:tx_max] = body[ty_lo:ty_hi, x0:tx_max, 3] > 120
    if region.sum() < 4:
        return body
    out = body.copy()
    out[region] = 0
    rys, rxs = np.where(region)
    for y, x in zip(rys, rxs):
        frac = max(0.0, (tx_max - x) / max(1, tx_max - x0))
        ny = y + int(round(dy * frac * 1.4))
        _blit(out, ny, x, body[y, x])
        if frac < 0.4:
            _blit(out, y, x, body[y, x])
    return out


def articulate_walk(body: np.ndarray, view: str, phase_idx: int, actor_id: str) -> np.ndarray:
    """Clean, tear-free 4-frame walk cycle on the native low-res pixel grid."""
    bb = _bbox(body)
    if bb is None:
        return body.copy()
    x0, y0, x1, y1 = bb
    span_w = max(1, x1 - x0)
    span_h = max(1, y1 - y0)
    cx = (x0 + x1) // 2

    # Passing frames (1 & 3): grounded apex lift + secondary scarf/tail wave
    if phase_idx in (1, 3):
        out = make_grounded_inhale(body)
        if actor_id == 'trainer':
            out = _wave_scarf(out, y0, y1, dy=-1 if phase_idx == 1 else 1, dx=-1)
        elif actor_id in ('squirtle', 'wartortle'):
            out = _wag_tail(out, view, x0, x1, y0, y1, dy=1 if phase_idx == 1 else -1)
        return out

    # Contact stride frames (0 & 2) — solid opposite leg lift/swing!
    sign = 1 if phase_idx == 0 else -1
    hip_y = y0 + int(span_h * 0.72)
    head_y = y0 + int(span_h * 0.42)
    out = np.zeros_like(body)

    # 1. Copy solid upper body (only 1px bob on side/diag so torso stays crisp & unified!)
    torso_dy = 0
    torso_dx = 1 if (view in ('down', 'side', 'up') and sign == 1) else 0
    for y in range(y0, hip_y):
        for x in range(x0, x1 + 1):
            rgba = body[y, x]
            if rgba[3] > 120:
                nx = x + (torso_dx if y < head_y else 0)
                _blit(out, y + torso_dy, nx, rgba)

    # Keep outer shoulder/hand silhouette swinging vertically WITHOUT tearing interior torso
    if actor_id != 'attendant':
        sh_lo = y0 + int(span_h * 0.48)
        sh_hi = y0 + int(span_h * 0.70)
        if view in ('front', 'back'):
            arm_lim = max(3, int(span_w * 0.30))
            for side_s in (-1, 1):
                xs_band = range(x0, cx - arm_lim) if side_s == -1 else range(cx + arm_lim, x1 + 1)
                ady = side_s * sign
                for y in range(sh_lo, sh_hi):
                    for x in xs_band:
                        if body[y, x, 3] > 120:
                            out[y, x] = 0
                for y in range(sh_lo, sh_hi):
                    for x in xs_band:
                        if body[y, x, 3] > 120:
                            _blit(out, y + ady, x, body[y, x])
                            _blit(out, y, x, body[y, x]) if abs(x - cx) == arm_lim else None

    # 2. Articulated legs (solid halves, zero cracks!)
    if view in ('front', 'back'):
        for side_s in (-1, 1):
            lift = 0 if (side_s == -1 and sign == 1) or (side_s == 1 and sign == -1) else 2
            xs_leg = range(x0, cx) if side_s == -1 else range(cx, x1 + 1)
            for y in range(hip_y, y1 + 1):
                t_l = (y - hip_y) / max(1, y1 - hip_y)
                dy = -int(round(lift * t_l)) if lift > 0 else (1 if t_l > 0.78 else 0)
                for x in xs_leg:
                    if body[y, x, 3] > 120:
                        _blit(out, min(y1, y + dy), x, body[y, x])
    else:
        # Profile / 3/4 facing RIGHT: solid horizontal stride shift per leg half!
        leg_cols = np.where((body[hip_y:y1 + 1, :, 3] > 120).any(axis=0))[0]
        leg_mid = int(np.median(leg_cols)) if len(leg_cols) else cx
        for y in range(hip_y, y1 + 1):
            t_l = (y - hip_y) / max(1, y1 - hip_y)
            # Clear step separation cleanly along vertical center seam
            for is_front in (True, False):
                go_fwd = (is_front and sign == 1) or ((not is_front) and sign == -1)
                dx = int(round(2.0 * t_l)) if go_fwd else -int(round(2.0 * t_l))
                dy = 0 if go_fwd else -int(round(1.6 * t_l))
                xs_half = range(leg_mid, x1 + 1) if is_front else range(x0, leg_mid)
                for x in xs_half:
                    if body[y, x, 3] > 120:
                        _blit(out, y + dy, x + dx, body[y, x])
                        # Fill pelvis connector row so hip never splits
                        if t_l < 0.35:
                            _blit(out, y, x, body[y, x])

    # 3. Secondary animation: scarf wave / tail wag
    if actor_id == 'trainer':
        out = _wave_scarf(out, y0, y1, dy=sign, dx=-1 if phase_idx == 0 else 1)
    elif actor_id in ('squirtle', 'wartortle'):
        out = _wag_tail(out, view, x0, x1, y0, y1, dy=-sign)

    return out


def articulate_attack(body: np.ndarray, view: str, actor_id: str) -> np.ndarray:
    """Clean, solid battle/command/greeting pose per character (zero vertical leg split)."""
    bb = _bbox(body)
    if bb is None:
        return body.copy()
    x0, y0, x1, y1 = bb
    span_h = max(1, y1 - y0)
    cx = (x0 + x1) // 2
    out = np.zeros_like(body)

    if actor_id == 'blastoise':
        # Solid battle crouch/lean forward (no leg split!)
        lean = 0 if view in ('front', 'back') else 2
        hip_y = y0 + int(span_h * 0.72)
        for y in range(y0, y1 + 1):
            frac = max(0.0, (hip_y - y) / max(1, hip_y - y0))
            dx = int(round(lean * frac))
            dy = 2 if y < hip_y else 0
            for x in range(x0, x1 + 1):
                if body[y, x, 3] > 120:
                    _blit(out, min(y1, y + dy), x + dx, body[y, x])
        return out

    elif actor_id in ('squirtle', 'wartortle'):
        # Crisp forward lean battle stance + open shouting mouth!
        lean = 0 if view in ('front', 'back') else 2
        hip_y = y0 + int(span_h * 0.70)
        for y in range(y0, y1 + 1):
            frac = max(0.0, (hip_y - y) / max(1, hip_y - y0))
            dx = int(round(lean * frac))
            dy = 1 if y < hip_y else 0
            for x in range(x0, x1 + 1):
                if body[y, x, 3] > 120:
                    _blit(out, min(y1, y + dy), x + dx, body[y, x])
        if view in ('front', 'down', 'side'):
            ratio_y = 0.40 if actor_id == 'wartortle' else 0.34
            my = y0 + int(span_h * ratio_y) + 1
            mx = (cx + lean) if view == 'front' else (x1 + lean - (5 if view == 'down' else 4))
            for ox, oy, col in [
                (0, 0, (90, 22, 38, 255)),
                (1, 0, (90, 22, 38, 255)),
                (0, 1, (223, 113, 119, 255)),
                (1, 1, (223, 113, 119, 255)),
            ]:
                if 2 <= my + oy < out.shape[0] - 2 and 2 <= mx + ox < out.shape[1] - 2:
                    if out[my + oy, mx + ox, 3] > 120:
                        out[my + oy, mx + ox] = col
        return out

    elif actor_id == 'trainer':
        # Solid heroic command/Pokéball throw stance (extended arm + streaming red scarf, solid legs!)
        lean = 0 if view in ('front', 'back') else 1
        hip_y = y0 + int(span_h * 0.72)
        for y in range(y0, y1 + 1):
            frac = max(0.0, (hip_y - y) / max(1, hip_y - y0))
            dx = int(round(lean * frac))
            for x in range(x0, x1 + 1):
                if body[y, x, 3] > 120:
                    _blit(out, y, x + dx, body[y, x])
        if view in ('front', 'down', 'side'):
            sh_y = y0 + int(span_h * 0.56)
            arm_x = x1 + lean
            sleeve = np.array([48, 122, 188, 255], dtype=np.uint8)
            skin = np.array([242, 185, 138, 255], dtype=np.uint8)
            glove = np.array([45, 52, 72, 255], dtype=np.uint8)
            # Thick connected arm reaching up-forward (2px wide so outline looks crisp!)
            for i in range(4):
                col = sleeve if i < 2 else (skin if i == 2 else glove)
                _blit(out, sh_y - i, arm_x - 2 + i, col)
                _blit(out, sh_y - i + 1, arm_x - 2 + i, col)
                _blit(out, sh_y - i, arm_x - 1 + i, col)
        out = _wave_scarf(out, y0, y1, dy=-1, dx=-1)
        return out

    elif actor_id == 'attendant':
        # Warm greeting wave pose for Nurse Lia!
        out = make_grounded_inhale(body)
        if view in ('front', 'down', 'side'):
            sh_y = y0 + int(span_h * 0.44)
            rx = x1 - 1
            dress = np.array([250, 224, 228, 255], dtype=np.uint8)
            skin = np.array([232, 168, 128, 255], dtype=np.uint8)
            for i in range(4):
                col = dress if i < 2 else skin
                _blit(out, sh_y - i, rx - 1 + (1 if i >= 2 else 0), col)
                _blit(out, sh_y - i, rx + (1 if i >= 2 else 0), col)
        return out

    return body.copy()


def articulate_hurt(body: np.ndarray, view: str) -> np.ndarray:
    bb = _bbox(body)
    if bb is None:
        return body.copy()
    x0, y0, x1, y1 = bb
    span_h = max(1, y1 - y0)
    lean = 0 if view in ('front', 'back') else -2
    out = np.zeros_like(body)
    for y in range(y0, y1 + 1):
        frac = 1.0 - (y - y0) / span_h
        dx = int(round(lean * frac))
        dy = 1 if frac > 0.55 else 0
        for x in range(x0, x1 + 1):
            if body[y, x, 3] > 120:
                _blit(out, min(y1, y + dy), x + dx, body[y, x])
    return out


def verify_sockets(cell_a: Image.Image, cell_b: Image.Image, sockets: list, anchor: int) -> list:
    fg_a = np.array(cell_a)[:, :, 3] > 80
    fg_b = np.array(cell_b)[:, :, 3] > 80
    mask = (fg_a & fg_b) if (fg_a & fg_b).sum() > 20 else fg_a
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return sockets
    out = []
    for sx, sy in sockets:
        px = max(0, min(w - 1, int(round(sx + w / 2))))
        py = max(0, min(h - 1, int(round(sy + anchor))))
        if not mask[py, px]:
            idx = int(np.argmin((xs - px) ** 2 + (ys - py) ** 2))
            px, py = int(xs[idx]), int(ys[idx])
        out.append([int(px - w // 2), int(py - anchor)])
    return out


def render_qc(actor_id: str, sheet: Image.Image, meta: dict, out_path: Path):
    grass = Image.open(ROOT / 'assets' / 'maps' / 'cedro.png').convert('RGBA').crop((420, 420, 620, 620))
    cw, ch = meta['cell_size']
    rows = meta['rows']
    show_rows = [('IDLE', 'idle'), ('WALK A', 'walk0'), ('WALK B', 'walk2'), ('ACTION', 'attack')]
    show_views = [('S (front)', 'front'), ('SE (down)', 'down'), ('L (side)', 'side')]
    scale = 2 if ch <= 130 else 1.5
    tw, th = round(cw * scale), round(ch * scale)
    canvas = Image.new('RGBA', (tw * 4 + 30, th * len(show_views) + 100), (16, 26, 38, 255))
    draw = ImageDraw.Draw(canvas)
    for r_idx, (v_lbl, v_name) in enumerate(show_views):
        col = meta['views'].index(v_name)
        for c_idx, (f_lbl, f_name) in enumerate(show_rows):
            row_num = rows.index(f_name)
            cell = sheet.crop((col * cw, row_num * ch, (col + 1) * cw, (row_num + 1) * ch))
            big = cell.resize((tw, th), Image.Resampling.NEAREST)
            gx = 10 + c_idx * (tw + 3)
            gy = 32 + r_idx * (th + 24)
            canvas.alpha_composite(grass.resize((tw, th), Image.Resampling.NEAREST), (gx, gy))
            canvas.alpha_composite(big, (gx, gy))
            draw.text((gx + 6, gy - 17), f'{v_lbl} - {f_lbl}', fill=(200, 240, 255, 255))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert('RGB').save(out_path)
    print(f'Saved articulated QC -> {out_path}')


def process(actor_id: str, only_attack: bool = False, inspect_out: Path | None = None):
    d = SPRITES_DIR / actor_id
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    old_sheet = Image.open(d / 'sheet.png').convert('RGBA')
    cw, ch = meta['cell_size']
    step = meta['pixel_step']
    anchor = meta['anchor']
    rows = meta['rows']
    new_rows = ['idle', 'idle_b', 'walk0', 'walk1', 'walk2', 'walk3', 'attack', 'hurt']

    sheet = Image.new('RGBA', (cw * 5, ch * len(new_rows)), (0, 0, 0, 0))
    new_muzzles = {}

    for col, view in enumerate(VIEW_ORDER):
        idle_cell = old_sheet.crop((col * cw, 0, (col + 1) * cw, ch))
        if only_attack:
            for r_name in ('idle', 'idle_b', 'walk0', 'walk1', 'walk2', 'walk3', 'hurt'):
                old_r = rows.index(r_name)
                sheet.alpha_composite(old_sheet.crop((col * cw, old_r * ch, (col + 1) * cw, (old_r + 1) * ch)), (col * cw, new_rows.index(r_name) * ch))
            src_r = rows.index('walk2')
            src_cell = old_sheet.crop((col * cw, src_r * ch, (col + 1) * cw, (src_r + 1) * ch))
            body_src = strip_outer_outline(downscale_cell(src_cell, step))
            atk_cell = upscale_cell(keep_largest_and_outline(articulate_attack(body_src, view, actor_id)), step)
            sheet.alpha_composite(atk_cell, (col * cw, new_rows.index('attack') * ch))
        else:
            body_idle = strip_outer_outline(downscale_cell(idle_cell, step))
            idle_b = upscale_cell(keep_largest_and_outline(make_grounded_inhale(body_idle)), step)
            # Nurse Lia keeps clean standing pose behind the counter + warm greeting wave!
            if actor_id == 'attendant':
                w0 = idle_cell
                w1 = idle_b
                w2 = idle_cell
                w3 = idle_b
            else:
                w0 = upscale_cell(keep_largest_and_outline(articulate_walk(body_idle, view, 0, actor_id)), step)
                w1 = upscale_cell(keep_largest_and_outline(articulate_walk(body_idle, view, 1, actor_id)), step)
                w2 = upscale_cell(keep_largest_and_outline(articulate_walk(body_idle, view, 2, actor_id)), step)
                w3 = upscale_cell(keep_largest_and_outline(articulate_walk(body_idle, view, 3, actor_id)), step)
            atk_cell = upscale_cell(keep_largest_and_outline(articulate_attack(body_idle, view, actor_id)), step)
            hrt = upscale_cell(keep_largest_and_outline(articulate_hurt(body_idle, view)), step)
            for r_idx, c_img in enumerate((idle_cell, idle_b, w0, w1, w2, w3, atk_cell, hrt)):
                sheet.alpha_composite(c_img, (col * cw, r_idx * ch))

        existing_sockets = meta.get('muzzles', {}).get(view, [])
        new_muzzles[view] = verify_sockets(idle_cell, atk_cell, existing_sockets, anchor) if existing_sockets else []

    sheet.save(d / 'sheet.png')
    meta['rows'] = new_rows
    meta['muzzles'] = new_muzzles
    (d / 'meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(f'Articulated {actor_id} (only_attack={only_attack}): sheet={sheet.size}')
    if inspect_out is not None:
        render_qc(actor_id, sheet, meta, inspect_out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('actor_id')
    ap.add_argument('--only-attack', action='store_true')
    ap.add_argument('--inspect', type=Path, default=None)
    args = ap.parse_args()
    process(args.actor_id, only_attack=args.only_attack, inspect_out=args.inspect)


if __name__ == '__main__':
    main()
