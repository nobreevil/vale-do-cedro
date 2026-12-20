"""Re-bake all 6 spritesheets from original 1344x756 paintings into native 1x PXG HD pixel art.

Fixes every root cause of the "Ragnarok Online billboard" look while preserving 100% of the
hand-painted Pokémon and trainer artistry:
  1. Native 1x fine pixel density (pixel_step=1, matching cedro.png / praca_norte.png / interno.png)
  2. Crisp 1px selective colored outline ('sel-out') instead of chunky 2px pitch-black #180f15 borders
  3. Subtle 45-degree oblique foreshortening (aspect_y=0.87) + compact PXG world scale
  4. Warm top-left sunlight bias + bottom ground-contact ambient occlusion + 1px sunlit top rim
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
SPRITES_DIR = ROOT / 'assets' / 'sprites'
RAW_DIR = Path('/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/e4ad7919-77a1-4a8c-b88b-6535f9acfea4')

VIEW_ORDER = ('front', 'down', 'side', 'up', 'back')
ROW_ORDER = ('idle', 'idle_b', 'walk0', 'walk1', 'walk2', 'walk3', 'attack', 'hurt')
FOUR_CONN = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
EIGHT_CONN = np.ones((3, 3), dtype=bool)
ASPECT_Y = 0.87  # Subtle 45-degree oblique top-down compression

SPECS = {
    'squirtle': {
        'target_h': 52, 'cell': (84, 92), 'anchor': 82,
        'shadow': [20, 7], 'tag': 62, 'stride': 34,
        'idle': 'squirtle_sheet_raw_1797786217789.jpg',
        'flip_views': (),
    },
    'trainer': {
        'target_h': 66, 'cell': (80, 88), 'anchor': 78,
        'shadow': [18, 7], 'tag': 76, 'stride': 38,
        'idle': 'kaio_sheet_raw_1797786241144.jpg',
        'flip_views': (),
    },
    'attendant': {
        'target_h': 66, 'cell': (76, 88), 'anchor': 78,
        'shadow': [16, 6], 'tag': 76, 'stride': 36,
        'idle': 'lia_sheet_raw_1797786219312.jpg',
        'flip_views': (),
    },
    'wartortle': {
        'target_h': 72, 'cell': (104, 108), 'anchor': 96,
        'shadow': [26, 9], 'tag': 84, 'stride': 40,
        'idle': 'wartortle_sheet_raw_1797786218303.jpg',
        'flip_views': ('side',),
    },
    'blastoise': {
        'target_h': 92, 'cell': (132, 124), 'anchor': 110,
        'shadow': [38, 13], 'tag': 106, 'stride': 46,
        'idle': 'blastoise_sheet_raw_1797786214336.jpg',
        'walk0': 'blastoise_walk_a_1797787207706.jpg',
        'walk2': 'blastoise_walk_b_1797787219661.jpg',
        'attack': 'blastoise_walk_b_1797787219661.jpg',
        'flip_views': (),
    },
    'stantler': {
        'target_h': 96, 'cell': (128, 132), 'anchor': 118,
        'shadow': [31, 10], 'tag': 110, 'stride': 52,
        'idle': 'stantler_sheet_raw_1797786170202.jpg',
        'walk0': 'stantler_walk_a_1797787074573.jpg',
        'walk2': 'stantler_walk_b_v2_1797787119474.jpg',
        'attack': 'stantler_attack_1797787084090.jpg',
        'flip_views': (),
    },
}


def remove_background(arr: np.ndarray, tol: float = 82.0) -> np.ndarray:
    rgb = arr[:, :, :3].astype(np.float32)
    h, w, _ = rgb.shape
    corners = np.concatenate([
        rgb[:12, :12].reshape(-1, 3),
        rgb[:12, -12:].reshape(-1, 3),
        rgb[-12:, :12].reshape(-1, 3),
        rgb[-12:, -12:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(rgb - bg, axis=2)
    is_bg_cand = dist < tol

    border_seed = np.zeros((h, w), dtype=bool)
    border_seed[0, :] = is_bg_cand[0, :]
    border_seed[-1, :] = is_bg_cand[-1, :]
    border_seed[:, 0] = is_bg_cand[:, 0]
    border_seed[:, -1] = is_bg_cand[:, -1]
    bg_mask = ndimage.binary_propagation(border_seed, mask=is_bg_cand)

    is_magenta_bg = (bg[0] > 175 and bg[2] > 175 and bg[1] < 95)
    if is_magenta_bg:
        magenta_like = (rgb[:, :, 0] > 145) & (rgb[:, :, 2] > 145) & (rgb[:, :, 1] < 115) & (dist < 122)
        bg_mask |= magenta_like

    out = arr.copy()
    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    if is_magenta_bg:
        edge = ndimage.binary_dilation(bg_mask, iterations=2) & (~bg_mask)
        er, eg, eb = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        spill = edge & ((er - eg) > 40) & ((eb - eg) > 40)
        fringe = spill & (dist < 140)
        alpha[fringe] = 0
        mild = spill & (~fringe)
        out[mild, 0] = np.clip(er[mild] * 0.5 + eg[mild] * 0.5, 0, 255).astype(np.uint8)
        out[mild, 2] = np.clip(eb[mild] * 0.5 + eg[mild] * 0.5, 0, 255).astype(np.uint8)

    out[:, :, 3] = alpha
    return out


def keep_main_component(rgba: np.ndarray) -> np.ndarray:
    fg = rgba[:, :, 3] > 80
    labeled, n = ndimage.label(fg, structure=EIGHT_CONN)
    if n <= 1:
        ys, xs = np.where(fg)
        if len(ys) == 0:
            return rgba
        return rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    sizes = ndimage.sum(fg, labeled, range(1, n + 1))
    main_idx = int(np.argmax(sizes)) + 1
    out = rgba.copy()
    keep = labeled == main_idx
    out[~keep, 3] = 0
    ys, xs = np.where(keep)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()


def segment_five_views(rgba: np.ndarray) -> list[np.ndarray]:
    h, w, _ = rgba.shape
    fg = rgba[:, :, 3] > 80
    col_has = fg.sum(axis=0) > 2
    spans = []
    in_span = False
    start = 0
    for x in range(w):
        if col_has[x] and not in_span:
            start = x
            in_span = True
        elif not col_has[x] and in_span:
            if x - start > 18:
                spans.append((start, x))
            in_span = False
    if in_span and w - start > 18:
        spans.append((start, w))

    while len(spans) > 5:
        gaps = [spans[i + 1][0] - spans[i][1] for i in range(len(spans) - 1)]
        idx = int(np.argmin(gaps))
        spans[idx:idx + 2] = [(spans[idx][0], spans[idx + 1][1])]

    if len(spans) != 5:
        print(f'  [warn] Found {len(spans)} spans; falling back to equal 5-column split.')
        slice_w = w / 5.0
        spans = [(int(round(i * slice_w)), int(round((i + 1) * slice_w))) for i in range(5)]

    crops = []
    for x0, x1 in spans:
        sub = rgba[:, max(0, x0 - 4):min(w, x1 + 4)].copy()
        ys = np.where(sub[:, :, 3] > 80)[0]
        if len(ys) == 0:
            raise ValueError(f'Empty sprite slice at x={x0}..{x1}')
        crops.append(keep_main_component(sub[max(0, int(ys.min()) - 4):min(h, int(ys.max()) + 4)]))
    return crops


def strip_raw_dark_outline(rgba: np.ndarray) -> np.ndarray:
    """Strip thick dark painted outer border before downscaling so 1px sel-out stays razor-clean."""
    out = rgba.copy()
    for _ in range(3):
        fg = out[:, :, 3] > 120
        if not np.any(fg):
            break
        eroded = ndimage.binary_erosion(fg, structure=FOUR_CONN)
        border = fg & (~eroded)
        rgb = out[:, :, :3].astype(np.float32)
        lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        drop = border & (lum < 42.0)
        if not np.any(drop):
            break
        out[drop, 3] = 0
    return out


def downscale_oblique_1x(crop: np.ndarray, target_h: int, max_w: int, actor_id: str = '', max_target_w: int | None = None) -> np.ndarray:
    """Downscale high-res painting straight to native 1x with subtle 45-degree oblique compression."""
    clean = strip_raw_dark_outline(crop)
    im = Image.fromarray(clean, mode='RGBA')
    cw, ch = im.size

    new_h = max(16, int(round(target_h)))
    # Subtle vertical compression makes sprites feel grounded in 45° top-down view instead of tall standees
    new_w = max(10, int(round(cw * (new_h / ASPECT_Y) / max(1, ch))))
    cap_w = max_w - 10 if max_target_w is None else min(max_w - 10, max_target_w)
    if new_w > cap_w:
        scale = cap_w / new_w
        new_w = cap_w
        new_h = max(16, int(round(new_h * scale)))

    # Premultiplied-alpha safe resize via PIL LANCZOS
    small = im.resize((new_w, new_h), resample=Image.Resampling.LANCZOS)
    # Crisp painterly micro-contrast on RGB only (keeps alpha razor-clean!)
    r, g, b, a = small.split()
    rgb_sharp = Image.merge('RGB', (r, g, b)).filter(
        ImageFilter.UnsharpMask(radius=1.1, percent=90, threshold=2)
    )
    arr = np.array(Image.merge('RGBA', (*rgb_sharp.split(), a)))
    fg = arr[:, :, 3] >= 120

    # Keep largest connected component
    labeled, n = ndimage.label(fg, structure=EIGHT_CONN)
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        fg = labeled == (int(np.argmax(sizes)) + 1)
    arr[~fg, 3] = 0
    arr[fg, 3] = 255
    return apply_world_lighting(arr, actor_id=actor_id)


def apply_world_lighting(arr: np.ndarray, actor_id: str = '') -> np.ndarray:
    """World-match luminance range, warm sunlight balance, saturation & grass-bounce foot AO."""
    out = arr.copy()
    fg = out[:, :, 3] > 120
    ys, _ = np.where(fg)
    if len(ys) == 0:
        return out
    y0, y1 = int(ys.min()), int(ys.max())
    span = max(1, y1 - y0)
    rgb = out[:, :, :3].astype(np.float32) / 255.0

    # 1. Adaptive painterly tone curve matching cedro.png / praca_norte.png / interno.png dynamic range
    gamma = 1.04 if actor_id == 'trainer' else 1.34
    rgb = np.power(np.clip(rgb, 0.0, 1.0), gamma)

    # Gentle highlight roll-off so whites/creams become warm golden-ivory instead of neon studio white
    if actor_id != 'trainer':
        lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        hi_knee = np.clip((lum - 0.62) / 0.38, 0.0, 1.0)
        roll = 1.0 - 0.14 * hi_knee
        rgb *= roll[:, :, None]
        # Subtle midtone saturation lift (+6%) so colors stay rich and vivid after gamma deepening
        lum2 = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2])[:, :, None]
        rgb = np.clip(lum2 + (rgb - lum2) * 1.06, 0.0, 1.0)

    # 2. Warm sunlit world white-balance (golden afternoon light matching cedro.png)
    rgb[:, :, 0] *= 1.04
    rgb[:, :, 1] *= 1.01
    rgb[:, :, 2] *= 0.89

    # 3. Directional top-left sunlit lift + deeper bottom ground-contact AO with subtle olive grass-bounce
    y_rel = (np.arange(out.shape[0], dtype=np.float32)[:, None] - y0) / span
    top_t = np.clip((0.35 - y_rel) / 0.35, 0.0, 1.0)
    rgb[:, :, 0] *= 1.0 + 0.05 * top_t
    rgb[:, :, 1] *= 1.0 + 0.035 * top_t
    rgb[:, :, 2] *= 1.0 - 0.01 * top_t

    bot_t = np.clip((y_rel - 0.82) / 0.18, 0.0, 1.0)
    rgb[:, :, 0] *= 1.0 - 0.24 * bot_t
    rgb[:, :, 1] *= 1.0 - 0.20 * bot_t  # subtle warm-olive bounce from grass near feet
    rgb[:, :, 2] *= 1.0 - 0.24 * bot_t

    out[:, :, :3] = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    return out


def build_locked_palette(idle_bodies: list[np.ndarray], colors: int = 48) -> Image.Image:
    fg_list = [b[b[:, :, 3] > 200, :3] for b in idle_bodies]
    fg_pixels = np.concatenate(fg_list, axis=0)
    side = max(16, int(np.ceil(np.sqrt(len(fg_pixels)))))
    pad = np.zeros((side * side, 3), dtype=np.uint8)
    pad[:len(fg_pixels)] = fg_pixels
    if len(fg_pixels) < len(pad):
        pad[len(fg_pixels):] = fg_pixels[0]
    sample = Image.fromarray(pad.reshape((side, side, 3)), mode='RGB')
    return sample.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def quantize_body(body: np.ndarray, palette_img: Image.Image) -> np.ndarray:
    out = body.copy()
    fg = out[:, :, 3] > 120
    if not np.any(fg):
        return out
    rgb_img = Image.fromarray(out[:, :, :3], mode='RGB')
    qarr = np.array(rgb_img.quantize(palette=palette_img, dither=Image.Dither.NONE).convert('RGB'))
    out[fg, :3] = qarr[fg]
    out[fg, 3] = 255
    out[~fg, 3] = 0
    return out


def inpaint_1px_gaps(body: np.ndarray) -> np.ndarray:
    """Close any 1px interior cracks left by limb shifting so sel-out never leaks inside."""
    out = body.copy()
    fg = out[:, :, 3] > 120
    closed = ndimage.binary_closing(fg, structure=np.ones((3, 3)))
    holes = closed & (~fg)
    enclosed = ndimage.binary_fill_holes(fg) & (~fg)
    fill_mask = holes | enclosed
    if not np.any(fill_mask):
        return out
    _, indices = ndimage.distance_transform_edt(~fg, return_indices=True)
    ys, xs = np.where(fill_mask)
    for y, x in zip(ys, xs):
        nb = int(fg[max(0, y - 1):y + 2, max(0, x - 1):x + 2].sum())
        if nb >= 4 or enclosed[y, x]:
            sy, sx = int(indices[0, y, x]), int(indices[1, y, x])
            out[y, x] = out[sy, sx]
            out[y, x, 3] = 255
    return out


def apply_sel_out_and_place(body: np.ndarray, cell_w: int, cell_h: int, anchor: int) -> Image.Image:
    """Apply crisp 1px Selective Colored Outline + subtle top rim light, anchored in cell."""
    body = inpaint_1px_gaps(body)
    fg = body[:, :, 3] > 120
    labeled, n = ndimage.label(fg, structure=EIGHT_CONN)
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        fg = labeled == (int(np.argmax(sizes)) + 1)

    ys, xs = np.where(fg)
    if len(ys) == 0:
        return Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))

    # Place body centered horizontally, feet flush at (anchor - 1) so 1px sel-out bottom lands on anchor
    # Clamp strictly with >=3px margin on all 4 sides
    by0, by1 = int(ys.min()), int(ys.max())
    bx0, bx1 = int(xs.min()), int(xs.max())
    bw = bx1 - bx0 + 1
    bh = by1 - by0 + 1

    # Inner canvas placement
    dest_x = (cell_w - bw) // 2
    dest_y = (anchor - 1) - bh
    dest_x = max(4, min(cell_w - bw - 4, dest_x))
    dest_y = max(4, min(cell_h - bh - 4, dest_y))

    canvas = np.zeros((cell_h, cell_w, 4), dtype=np.uint8)
    sub = body[by0:by1 + 1, bx0:bx1 + 1]
    sub_fg = fg[by0:by1 + 1, bx0:bx1 + 1]
    canvas[dest_y:dest_y + bh, dest_x:dest_x + bw][sub_fg] = sub[sub_fg]
    canvas[dest_y:dest_y + bh, dest_x:dest_x + bw][sub_fg, 3] = 255

    cfg = canvas[:, :, 3] > 120
    cfg[:2, :] = False
    cfg[-2:, :] = False
    cfg[:, :2] = False
    cfg[:, -2:] = False

    # Vectorized 4-neighbor 1px selective colored outline
    n_up = np.zeros_like(cfg); n_up[1:] = cfg[:-1]
    n_dn = np.zeros_like(cfg); n_dn[:-1] = cfg[1:]
    n_lt = np.zeros_like(cfg); n_lt[:, 1:] = cfg[:, :-1]
    n_rt = np.zeros_like(cfg); n_rt[:, :-1] = cfg[:, 1:]
    outline = (n_up | n_dn | n_lt | n_rt) & (~cfg)

    if np.any(outline):
        adj = np.zeros((cell_h, cell_w, 3), dtype=np.float32)
        filled = np.zeros((cell_h, cell_w), dtype=bool)
        for shifted, src_sl, dst_sl in (
            (n_dn, (slice(1, None), slice(None)), (slice(None, -1), slice(None))),
            (n_up, (slice(None, -1), slice(None)), (slice(1, None), slice(None))),
            (n_rt, (slice(None), slice(1, None)), (slice(None), slice(None, -1))),
            (n_lt, (slice(None), slice(None, -1)), (slice(None), slice(1, None))),
        ):
            take = outline & shifted & (~filled)
            if np.any(take):
                tmp = np.zeros((cell_h, cell_w, 3), dtype=np.float32)
                tmp[dst_sl] = canvas[src_sl + (slice(0, 3),)]
                adj[take] = tmp[take]
                filled |= take
        oy, ox = np.where(outline)
        sel = adj[oy, ox]
        canvas[oy, ox, 0] = np.clip(sel[:, 0] * 0.20 + 4.0, 10, 56).astype(np.uint8)
        canvas[oy, ox, 1] = np.clip(sel[:, 1] * 0.18 + 3.0, 9, 48).astype(np.uint8)
        canvas[oy, ox, 2] = np.clip(sel[:, 2] * 0.22 + 7.0, 12, 62).astype(np.uint8)
        canvas[oy, ox, 3] = 255

    # Subtle warm sunlit 1px inner top rim for crisp figure-ground pop on grass & night
    interior_top = cfg & (~np.roll(cfg, 1, axis=0))
    interior_top[:3, :] = False
    if np.any(interior_top):
        rgb = canvas[interior_top, :3].astype(np.float32)
        canvas[interior_top, 0] = np.clip(rgb[:, 0] * 1.07 + 10, 0, 255).astype(np.uint8)
        canvas[interior_top, 1] = np.clip(rgb[:, 1] * 1.05 + 8, 0, 255).astype(np.uint8)
        canvas[interior_top, 2] = np.clip(rgb[:, 2] * 1.02 + 3, 0, 255).astype(np.uint8)

    return Image.fromarray(canvas, mode='RGBA')


# --- Clean native 1x interior limb/tail/scarf/wave/attack articulation ---
def _pad_body(body: np.ndarray, pad: int = 8) -> np.ndarray:
    h, w, _ = body.shape
    out = np.zeros((h + pad * 2, w + pad * 2, 4), dtype=np.uint8)
    out[pad:pad + h, pad:pad + w] = body
    return out


def _bbox(body: np.ndarray):
    fg = body[:, :, 3] > 120
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _blit(dst: np.ndarray, y: int, x: int, rgba: np.ndarray):
    h, w, _ = dst.shape
    if 1 <= y < h - 1 and 1 <= x < w - 1 and rgba[3] > 120:
        dst[y, x] = rgba


def _is_scarf_mask(body: np.ndarray, top_y: int, bot_y: int) -> np.ndarray:
    r = body[:, :, 0].astype(np.int16)
    g = body[:, :, 1].astype(np.int16)
    b = body[:, :, 2].astype(np.int16)
    a = body[:, :, 3] > 120
    y_idx = np.arange(body.shape[0])[:, None]
    y_lo = top_y + int((bot_y - top_y) * 0.28)
    y_hi = top_y + int((bot_y - top_y) * 0.58)
    return a & (y_idx >= y_lo) & (y_idx <= y_hi) & (r > 125) & ((r - g) > 48) & ((r - b) > 35)


def make_inhale(body: np.ndarray, lift: int = 1) -> np.ndarray:
    b = _pad_body(body, 6)
    bb = _bbox(b)
    if bb is None:
        return b
    x0, y0, x1, y1 = bb
    cut_y = y0 + int((y1 - y0) * 0.72)
    out = np.zeros_like(b)
    out[cut_y:y1 + 1] = b[cut_y:y1 + 1]
    for y in range(y0, cut_y):
        ny = max(1, y - lift)
        m = b[y, :, 3] > 120
        out[ny, m] = b[y, m]
    for k in range(1, lift + 1):
        out[cut_y - k] = np.where(out[cut_y - k, :, 3:4] > 0, out[cut_y - k], b[cut_y])
    return out


def _wave_scarf(b: np.ndarray, top_y: int, bot_y: int, dy: int, dx: int) -> np.ndarray:
    mask = _is_scarf_mask(b, top_y, bot_y)
    ys, xs = np.where(mask)
    if len(xs) < 8:
        return b
    out = b.copy()
    cx = int(np.median(xs))
    tail = mask & (np.arange(b.shape[1])[None, :] < cx - 5)
    tys, txs = np.where(tail)
    if len(txs) == 0:
        return b
    out[tail] = 0
    for y, x in zip(tys, txs):
        dist = max(1, (cx - 5) - x)
        wave = dy if dist >= 5 else 0
        sx = dx if dist >= 9 else 0
        _blit(out, y + wave, x + sx, b[y, x])
        if dist <= 4:
            _blit(out, y, x, b[y, x])
    return out


def _wag_tail(b: np.ndarray, view: str, x0: int, x1: int, y0: int, y1: int, dy: int) -> np.ndarray:
    if view not in ('down', 'side', 'up'):
        return b
    span_w = x1 - x0
    span_h = y1 - y0
    ty_lo = y0 + int(span_h * 0.36)
    ty_hi = y0 + int(span_h * 0.86)
    tx_max = x0 + int(span_w * 0.28)
    region = np.zeros(b.shape[:2], dtype=bool)
    region[ty_lo:ty_hi, x0:tx_max] = b[ty_lo:ty_hi, x0:tx_max, 3] > 120
    if region.sum() < 8:
        return b
    out = b.copy()
    out[region] = 0
    rys, rxs = np.where(region)
    for y, x in zip(rys, rxs):
        frac = max(0.0, (tx_max - x) / max(1, tx_max - x0))
        ny = y + int(round(dy * frac * 1.6))
        _blit(out, ny, x, b[y, x])
        if frac < 0.38:
            _blit(out, y, x, b[y, x])
    return out


def articulate_walk_1x(body: np.ndarray, view: str, phase_idx: int, actor_id: str) -> np.ndarray:
    b = _pad_body(body, 6)
    bb = _bbox(b)
    if bb is None:
        return b
    x0, y0, x1, y1 = bb
    span_w = max(1, x1 - x0)
    span_h = max(1, y1 - y0)
    cx = (x0 + x1) // 2

    if phase_idx in (1, 3):
        out = make_inhale(body, lift=1)
        obb = _bbox(out)
        if obb:
            ox0, oy0, ox1, oy1 = obb
            if actor_id == 'trainer':
                out = _wave_scarf(out, oy0, oy1, dy=-2 if phase_idx == 1 else 2, dx=-1)
            elif actor_id in ('squirtle', 'wartortle'):
                out = _wag_tail(out, view, ox0, ox1, oy0, oy1, dy=2 if phase_idx == 1 else -2)
        return out

    sign = 1 if phase_idx == 0 else -1
    hip_y = y0 + int(span_h * 0.72)
    head_y = y0 + int(span_h * 0.42)
    out = np.zeros_like(b)

    torso_dx = 1 if (view in ('down', 'side', 'up') and sign == 1) else 0
    for y in range(y0, hip_y):
        for x in range(x0, x1 + 1):
            rgba = b[y, x]
            if rgba[3] > 120:
                nx = x + (torso_dx if y < head_y else 0)
                _blit(out, y, nx, rgba)

    if actor_id != 'attendant' and view in ('front', 'back'):
        sh_lo = y0 + int(span_h * 0.48)
        sh_hi = y0 + int(span_h * 0.70)
        arm_lim = max(5, int(span_w * 0.30))
        for side_s in (-1, 1):
            xs_band = range(x0, cx - arm_lim) if side_s == -1 else range(cx + arm_lim, x1 + 1)
            ady = side_s * sign * 2
            for y in range(sh_lo, sh_hi):
                for x in xs_band:
                    if b[y, x, 3] > 120:
                        out[y, x] = 0
            for y in range(sh_lo, sh_hi):
                for x in xs_band:
                    if b[y, x, 3] > 120:
                        _blit(out, y + ady, x, b[y, x])
                        if abs(x - cx) == arm_lim:
                            _blit(out, y, x, b[y, x])

    if view in ('front', 'back'):
        for side_s in (-1, 1):
            lift = 0 if (side_s == -1 and sign == 1) or (side_s == 1 and sign == -1) else 3
            xs_leg = range(x0, cx) if side_s == -1 else range(cx, x1 + 1)
            for y in range(hip_y, y1 + 1):
                t_l = (y - hip_y) / max(1, y1 - hip_y)
                dy = -int(round(lift * t_l)) if lift > 0 else (1 if t_l > 0.78 else 0)
                for x in xs_leg:
                    if b[y, x, 3] > 120:
                        _blit(out, min(y1, y + dy), x, b[y, x])
    else:
        leg_cols = np.where((b[hip_y:y1 + 1, :, 3] > 120).any(axis=0))[0]
        leg_mid = int(np.median(leg_cols)) if len(leg_cols) else cx
        for y in range(hip_y, y1 + 1):
            t_l = (y - hip_y) / max(1, y1 - hip_y)
            for is_front in (True, False):
                go_fwd = (is_front and sign == 1) or ((not is_front) and sign == -1)
                dx = int(round(3.5 * t_l)) if go_fwd else -int(round(3.5 * t_l))
                dy = 0 if go_fwd else -int(round(2.6 * t_l))
                xs_half = range(leg_mid, x1 + 1) if is_front else range(x0, leg_mid)
                for x in xs_half:
                    if b[y, x, 3] > 120:
                        _blit(out, y + dy, x + dx, b[y, x])
                        if t_l < 0.35:
                            _blit(out, y, x, b[y, x])

    if actor_id == 'trainer':
        out = _wave_scarf(out, y0, y1, dy=sign * 2, dx=-2 if phase_idx == 0 else 1)
    elif actor_id in ('squirtle', 'wartortle'):
        out = _wag_tail(out, view, x0, x1, y0, y1, dy=-sign * 2)
    return out


def articulate_attack_1x(body: np.ndarray, view: str, actor_id: str) -> np.ndarray:
    b = _pad_body(body, 8)
    bb = _bbox(b)
    if bb is None:
        return b
    x0, y0, x1, y1 = bb
    span_h = max(1, y1 - y0)
    cx = (x0 + x1) // 2
    out = np.zeros_like(b)

    if actor_id in ('squirtle', 'wartortle'):
        lean = 0 if view in ('front', 'back') else 3
        hip_y = y0 + int(span_h * 0.70)
        for y in range(y0, y1 + 1):
            frac = max(0.0, (hip_y - y) / max(1, hip_y - y0))
            dx = int(round(lean * frac))
            dy = 2 if y < hip_y else 0
            for x in range(x0, x1 + 1):
                if b[y, x, 3] > 120:
                    _blit(out, min(y1, y + dy), x + dx, b[y, x])
        if view in ('front', 'down', 'side'):
            ratio_y = 0.40 if actor_id == 'wartortle' else 0.34
            my = y0 + int(span_h * ratio_y) + 2
            mx = (cx + lean) if view == 'front' else (x1 + lean - (8 if view == 'down' else 6))
            for ox in range(-1, 2):
                for oy in range(-1, 2):
                    col = (90, 22, 38, 255) if oy < 0 else (223, 113, 119, 255)
                    yy, xx = my + oy, mx + ox
                    if 1 <= yy < out.shape[0] - 1 and 1 <= xx < out.shape[1] - 1 and out[yy, xx, 3] > 120:
                        out[yy, xx] = col
        return out

    elif actor_id == 'trainer':
        lean = 0 if view in ('front', 'back') else 2
        hip_y = y0 + int(span_h * 0.72)
        for y in range(y0, y1 + 1):
            frac = max(0.0, (hip_y - y) / max(1, hip_y - y0))
            dx = int(round(lean * frac))
            for x in range(x0, x1 + 1):
                if b[y, x, 3] > 120:
                    _blit(out, y, x + dx, b[y, x])
        if view in ('front', 'down', 'side'):
            sh_y = y0 + int(span_h * 0.56)
            arm_x = x1 + lean
            sleeve = np.array([48, 122, 188, 255], dtype=np.uint8)
            skin = np.array([242, 185, 138, 255], dtype=np.uint8)
            glove = np.array([45, 52, 72, 255], dtype=np.uint8)
            for i in range(7):
                col = sleeve if i < 4 else (skin if i == 4 else glove)
                for oy in range(3):
                    for ox in range(2):
                        _blit(out, sh_y - i + oy, arm_x - 3 + i + ox, col)
        out = _wave_scarf(out, y0, y1, dy=-2, dx=-2)
        return out

    elif actor_id == 'attendant':
        out = make_inhale(body, lift=1)
        obb = _bbox(out)
        if obb and view in ('front', 'down', 'side'):
            _, oy0, ox1, oy1 = obb
            sh_y = oy0 + int((oy1 - oy0) * 0.44)
            rx = ox1 - 1
            dress = np.array([250, 224, 228, 255], dtype=np.uint8)
            skin = np.array([232, 168, 128, 255], dtype=np.uint8)
            for i in range(7):
                col = dress if i < 4 else skin
                for ox in range(3):
                    _blit(out, sh_y - i, rx - 1 + (2 if i >= 3 else 0) + ox, col)
        return out

    return b


def articulate_hurt_1x(body: np.ndarray, view: str) -> np.ndarray:
    b = _pad_body(body, 6)
    bb = _bbox(b)
    if bb is None:
        return b
    x0, y0, x1, y1 = bb
    span_h = max(1, y1 - y0)
    lean = 0 if view in ('front', 'back') else -3
    out = np.zeros_like(b)
    for y in range(y0, y1 + 1):
        frac = 1.0 - (y - y0) / span_h
        dx = int(round(lean * frac))
        dy = 2 if frac > 0.55 else 0
        for x in range(x0, x1 + 1):
            if b[y, x, 3] > 120:
                _blit(out, min(y1, y + dy), x + dx, b[y, x])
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


def load_views(filename: str, flip_views: tuple[str, ...]) -> list[np.ndarray]:
    path = RAW_DIR / filename
    arr = np.array(Image.open(path).convert('RGBA'))
    rgba = remove_background(arr)
    crops = segment_five_views(rgba)
    for vi, vname in enumerate(VIEW_ORDER):
        if vname in flip_views:
            crops[vi] = crops[vi][:, ::-1].copy()
    return crops


def bake_actor(actor_id: str, spec: dict):
    out_dir = SPRITES_DIR / actor_id
    out_dir.mkdir(parents=True, exist_ok=True)
    old_meta = json.loads((out_dir / 'meta.json').read_text(encoding='utf-8'))
    old_anchor = old_meta['anchor']
    old_cw, old_ch = old_meta['cell_size']
    old_sheet = Image.open(out_dir / 'sheet.png').convert('RGBA')
    old_idle_bb = old_sheet.crop((0, 0, old_cw, old_ch)).getbbox()
    old_h = max(1, old_idle_bb[3] - old_idle_bb[1]) if old_idle_bb else old_anchor

    cw, ch = spec['cell']
    anchor = spec['anchor']
    target_h = spec['target_h']
    flip_views = spec.get('flip_views', ())

    print(f'Baking {actor_id}: target_h={target_h}, cell={cw}x{ch}, anchor={anchor} (1x sel-out oblique)...')
    idle_crops = load_views(spec['idle'], flip_views)
    idle_bodies = [downscale_oblique_1x(c, target_h, cw, actor_id=actor_id) for c in idle_crops]
    pal = build_locked_palette(idle_bodies, colors=48)
    idle_q = [quantize_body(b, pal) for b in idle_bodies]

    # Measure idle width caps so crouched attack/walk strips keep matching body mass
    idle_widths = []
    for b in idle_q:
        bb = _bbox(b)
        idle_widths.append((bb[2] - bb[0] + 1) if bb else cw // 2)

    has_ai_walk = 'walk0' in spec and 'walk2' in spec
    walk0_q = walk2_q = attack_q = None
    if has_ai_walk:
        w0_crops = load_views(spec['walk0'], flip_views)
        w2_crops = load_views(spec['walk2'], flip_views)
        atk_crops = load_views(spec['attack'], flip_views) if spec['attack'] != spec['walk2'] else w2_crops
        walk0_q = [
            quantize_body(downscale_oblique_1x(c, target_h, cw, actor_id=actor_id, max_target_w=min(cw - 10, int(round(iw * 1.16)))), pal)
            for c, iw in zip(w0_crops, idle_widths)
        ]
        walk2_q = [
            quantize_body(downscale_oblique_1x(c, target_h, cw, actor_id=actor_id, max_target_w=min(cw - 10, int(round(iw * 1.16)))), pal)
            for c, iw in zip(w2_crops, idle_widths)
        ]
        if actor_id == 'stantler':
            # Charging antler pose is crouched lower; cap height slightly to preserve body mass
            atk_q = [
                quantize_body(downscale_oblique_1x(c, int(round(target_h * 0.88)), cw, actor_id=actor_id, max_target_w=min(cw - 10, int(round(iw * 1.24)))), pal)
                for c, iw in zip(atk_crops, idle_widths)
            ]
        else:
            atk_q = [
                quantize_body(downscale_oblique_1x(c, target_h, cw, actor_id=actor_id, max_target_w=min(cw - 10, int(round(iw * 1.16)))), pal)
                for c, iw in zip(atk_crops, idle_widths)
            ]

    sheet = Image.new('RGBA', (cw * len(VIEW_ORDER), ch * len(ROW_ORDER)), (0, 0, 0, 0))
    cells = {}
    for vi, view in enumerate(VIEW_ORDER):
        ib = idle_q[vi]
        row_bodies = {
            'idle': ib,
            'idle_b': make_inhale(ib, lift=1),
            'walk0': walk0_q[vi] if has_ai_walk else articulate_walk_1x(ib, view, 0, actor_id),
            'walk1': ib if has_ai_walk else articulate_walk_1x(ib, view, 1, actor_id),
            'walk2': walk2_q[vi] if has_ai_walk else articulate_walk_1x(ib, view, 2, actor_id),
            'walk3': ib if has_ai_walk else articulate_walk_1x(ib, view, 3, actor_id),
            'attack': atk_q[vi] if has_ai_walk else articulate_attack_1x(ib, view, actor_id),
            'hurt': articulate_hurt_1x(ib, view),
        }
        cells[view] = {}
        for ri, rname in enumerate(ROW_ORDER):
            cell_img = apply_sel_out_and_place(row_bodies[rname], cw, ch, anchor)
            cells[view][rname] = cell_img
            sheet.alpha_composite(cell_img, (vi * cw, ri * ch))

    sheet.save(out_dir / 'sheet.png')
    sarr = np.array(sheet)
    sfg = sarr[sarr[:, :, 3] > 200, :3].astype(np.float32)
    slum = 0.299 * sfg[:, 0] + 0.587 * sfg[:, 1] + 0.114 * sfg[:, 2]

    # Scale old muzzle sockets proportionally to new compact 1x oblique dimensions and verify on silhouette
    scale_y = target_h / old_h
    scale_x = scale_y / ASPECT_Y
    new_muzzles = {}
    for view in VIEW_ORDER:
        pts = old_meta.get('muzzles', {}).get(view, [])
        scaled = [[round(pt[0] * scale_x), round(pt[1] * scale_y)] for pt in pts]
        new_muzzles[view] = verify_sockets(cells[view]['idle'], cells[view]['attack'], scaled, anchor)

    meta = {
        'id': actor_id,
        'cell_size': [cw, ch],
        'anchor': anchor,
        'pixel_step': 1,
        'views': list(VIEW_ORDER),
        'rows': list(ROW_ORDER),
        'muzzles': new_muzzles,
    }
    (out_dir / 'meta.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print(f'  -> saved {out_dir / "sheet.png"} ({sheet.size[0]}x{sheet.size[1]}) lum p10={np.percentile(slum, 10):.1f} p50={np.percentile(slum, 50):.1f} p90={np.percentile(slum, 90):.1f}')


def main():
    for actor_id, spec in SPECS.items():
        bake_actor(actor_id, spec)


if __name__ == '__main__':
    main()
