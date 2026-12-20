"""Extract clean 5-view pixel-art spritesheets from generated turnaround images."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
VIEW_ORDER = ('front', 'down', 'side', 'up', 'back')
OUTLINE_RGB = (24, 15, 21)


def remove_background(arr: np.ndarray, tol: float = 78.0) -> np.ndarray:
    """Remove flat solid background via border flood-fill and gentle anti-halo despill."""
    rgb = arr[:, :, :3].astype(np.float32)
    h, w, _ = rgb.shape

    # Sample background color from the four corners
    corners = np.concatenate([
        rgb[:12, :12].reshape(-1, 3),
        rgb[:12, -12:].reshape(-1, 3),
        rgb[-12:, :12].reshape(-1, 3),
        rgb[-12:, -12:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(corners, axis=0)

    dist = np.linalg.norm(rgb - bg, axis=2)
    is_bg_cand = dist < tol

    # Flood-fill from outer border only (preserves enclosed colors inside sprites!)
    border_seed = np.zeros((h, w), dtype=bool)
    border_seed[0, :] = is_bg_cand[0, :]
    border_seed[-1, :] = is_bg_cand[-1, :]
    border_seed[:, 0] = is_bg_cand[:, 0]
    border_seed[:, -1] = is_bg_cand[:, -1]

    bg_mask = ndimage.binary_propagation(border_seed, mask=is_bg_cand)

    # Also remove interior magenta/bg holes if background is vivid magenta
    is_magenta_bg = (bg[0] > 180 and bg[2] > 180 and bg[1] < 90)
    if is_magenta_bg:
        magenta_like = (rgb[:, :, 0] > 150) & (rgb[:, :, 2] > 150) & (rgb[:, :, 1] < 110) & (dist < 115)
        bg_mask |= magenta_like

    out = arr.copy()
    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)

    # Despill 2px halo ring along foreground border if magenta background
    if is_magenta_bg:
        edge = ndimage.binary_dilation(bg_mask, iterations=2) & (~bg_mask)
        er, eg, eb = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        # Remove purple/magenta spill on edge pixels where R and B strongly exceed G
        spill = edge & ((er - eg) > 45) & ((eb - eg) > 45)
        # Drop pure fringe pixels that are closer to bg than neutral
        fringe = spill & (dist < 135)
        alpha[fringe] = 0
        # Pull remaining mild fringe pixels toward green/neutral
        mild = spill & (~fringe)
        out[mild, 0] = np.clip((er[mild] * 0.55 + eg[mild] * 0.45), 0, 255).astype(np.uint8)
        out[mild, 2] = np.clip((eb[mild] * 0.55 + eg[mild] * 0.45), 0, 255).astype(np.uint8)

    out[:, :, 3] = alpha
    return out


def segment_five_views(rgba: np.ndarray) -> list[np.ndarray]:
    """Segment horizontal turnaround sheet into exactly 5 ordered sprites."""
    h, w, _ = rgba.shape
    fg = rgba[:, :, 3] > 80

    # Group connected components vertically projected across columns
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

    # Merge tiny gap splits (e.g. disconnected antler tips or floating sparkles) if > 5 spans
    while len(spans) > 5:
        gaps = [spans[i + 1][0] - spans[i][1] for i in range(len(spans) - 1)]
        idx = int(np.argmin(gaps))
        spans[idx:idx + 2] = [(spans[idx][0], spans[idx + 1][1])]

    if len(spans) != 5:
        # Fallback: split image into 5 equal horizontal slices
        print(f'  [warn] Found {len(spans)} spans; falling back to equal 5-column split.')
        slice_w = w / 5.0
        spans = [(int(round(i * slice_w)), int(round((i + 1) * slice_w))) for i in range(5)]

    crops = []
    for x0, x1 in spans:
        pad_x0 = max(0, x0 - 4)
        pad_x1 = min(w, x1 + 4)
        sub = rgba[:, pad_x0:pad_x1].copy()
        # Keep tight vertical bounds too
        ys = np.where(sub[:, :, 3] > 80)[0]
        if len(ys) == 0:
            raise ValueError(f'Empty sprite slice at x={x0}..{x1}')
        y0 = max(0, int(ys.min()) - 4)
        y1 = min(h, int(ys.max()) + 4)
        crops.append(keep_main_component(sub[y0:y1]))
    return crops


def keep_main_component(rgba: np.ndarray) -> np.ndarray:
    """Drop stray floating pixels so silhouette is strictly one connected component."""
    fg = rgba[:, :, 3] > 80
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
    if n <= 1:
        return rgba
    sizes = ndimage.sum(fg, labeled, range(1, n + 1))
    main_idx = int(np.argmax(sizes)) + 1
    out = rgba.copy()
    # Keep components >= 15% of main area? No, keep only connected main silhouette for test_silhouette.py
    keep = labeled == main_idx
    out[~keep, 3] = 0
    # Tight crop around kept silhouette
    ys, xs = np.where(keep)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()


def pixelize_sprite(
    crop: np.ndarray,
    target_h: int,
    step: int = 2,
    colors: int = 36,
) -> Image.Image:
    """Convert high-res sprite crop into crisp pixel art on a pixel_step grid with clean dark outline."""
    im = Image.fromarray(crop, mode='RGBA')
    cw, ch = im.size
    low_h = max(16, round(target_h / step))
    low_w = max(8, round(cw * low_h / ch))

    # Crisp downscale preserving silhouette alpha
    small = im.resize((low_w, low_h), resample=Image.Resampling.LANCZOS)
    sarr = np.array(small)
    fg = sarr[:, :, 3] >= 115

    # Remove any isolated pixel specks after resize
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        main_idx = int(np.argmax(sizes)) + 1
        fg = labeled == main_idx

    # Quantize foreground colors into a cohesive crisp pixel-art palette
    rgb_img = Image.fromarray(sarr[:, :, :3], mode='RGB')
    quant = rgb_img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    qarr = np.array(quant)

    # Pad by 1 pixel on each side for clean 1-step dark contact outline
    out_arr = np.zeros((low_h + 2, low_w + 2, 4), dtype=np.uint8)
    fg_pad = np.zeros((low_h + 2, low_w + 2), dtype=bool)
    fg_pad[1:-1, 1:-1] = fg

    # 4-connected dark outline matching Vale do Cedro pixel-art aesthetic
    outline_mask = ndimage.binary_dilation(fg_pad, structure=np.array([[0,1,0],[1,1,1],[0,1,0]])) & (~fg_pad)
    out_arr[outline_mask, 0] = OUTLINE_RGB[0]
    out_arr[outline_mask, 1] = OUTLINE_RGB[1]
    out_arr[outline_mask, 2] = OUTLINE_RGB[2]
    out_arr[outline_mask, 3] = 255

    # Place crisp quantized foreground pixels
    out_arr[1:-1, 1:-1][fg, :3] = qarr[fg]
    out_arr[1:-1, 1:-1][fg, 3] = 255

    # Darken internal edge slightly only? No, keep crisp pixel-art contrast!
    small_out = Image.fromarray(out_arr, mode='RGBA')
    return small_out.resize((small_out.width * step, small_out.height * step), resample=Image.Resampling.NEAREST)


def place_in_cell(sprite: Image.Image, cell_w: int, cell_h: int, anchor: int, step: int) -> Image.Image:
    """Center sprite horizontally with feet planted at anchor, inside >=4px safety margin."""
    canvas = Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))
    sw, sh = sprite.size
    x = ((cell_w - sw) // 2 // step) * step
    y = ((anchor - sh) // step) * step
    x = max(6, min(cell_w - sw - 6, x))
    y = max(6, min(cell_h - sh - 6, y))
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def make_walk_variant(idle_cell: Image.Image, frame_idx: int, step: int) -> Image.Image:
    """Generate crisp pixel-snapped 4-phase walk cycle variants without tearing or disconnecting."""
    arr = np.array(idle_cell)
    h, w, _ = arr.shape
    out = np.zeros_like(arr)
    # 0: left foot forward/contact, 1: passing/bob up, 2: right foot forward/contact, 3: passing/bob up
    bob_y = -step if frame_idx in (1, 3) else 0
    # Slight lower-body pixel stride shift (smoothly clamped to stay connected!)
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) == 0:
        return idle_cell
    top_y, bot_y = int(ys.min()), int(ys.max())
    span_h = max(1, bot_y - top_y)
    split_y = top_y + int(span_h * 0.70)

    # Upper body shifts with bob
    for y in range(top_y, bot_y + 1):
        ny = max(4, min(h - 4, y + bob_y))
        if y < split_y:
            out[ny] = arr[y]
        else:
            # Gentle horizontal sway on legs for alternating stride feel
            dx = 0
            if frame_idx == 0:
                dx = -step if (y - split_y) > span_h * 0.14 else 0
            elif frame_idx == 2:
                dx = step if (y - split_y) > span_h * 0.14 else 0
            row = arr[y]
            if dx == 0:
                out[ny] = row
            elif dx > 0:
                out[ny, dx:] = row[:-dx]
            else:
                out[ny, :dx] = row[-dx:]

    # Re-ensure single connected component & crisp 1-step outline
    return _ensure_connected_cell(out, step)


def make_action_variant(idle_cell: Image.Image, kind: str, view: str, step: int) -> Image.Image:
    """Create crisp attack/hurt pose variant anchored to feet."""
    arr = np.array(idle_cell)
    h, w, _ = arr.shape
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) == 0:
        return idle_cell
    top_y, bot_y = int(ys.min()), int(ys.max())
    span_h = max(1, bot_y - top_y)
    out = np.zeros_like(arr)

    lean_dir = 0 if view in ('front', 'back') else 1
    if kind == 'attack':
        for y in range(top_y, bot_y + 1):
            frac = 1.0 - (y - top_y) / span_h  # 1 at head, 0 at feet
            dx = int(round(lean_dir * frac * 3 * step / step)) * step
            ny = max(4, min(h - 4, y + (step if frac > 0.45 else 0)))
            if dx == 0:
                out[ny] = np.maximum(out[ny], arr[y])
            elif dx > 0:
                out[ny, dx:] = arr[y, :-dx]
            else:
                out[ny, :dx] = arr[y, -dx:]
        return _ensure_connected_cell(out, step)
    else:  # hurt
        for y in range(top_y, bot_y + 1):
            frac = 1.0 - (y - top_y) / span_h
            dx = -int(round(lean_dir * frac * 2)) * step
            ny = max(4, min(h - 4, y - (step if frac < 0.3 else 0)))
            if dx == 0:
                out[ny] = arr[y]
            elif dx > 0:
                out[ny, dx:] = arr[y, :-dx]
            else:
                out[ny, :dx] = arr[y, -dx:]
        return _ensure_connected_cell(out, step)


def _ensure_connected_cell(arr: np.ndarray, step: int) -> Image.Image:
    h, w, _ = arr.shape
    fg = arr[:, :, 3] > 80
    # Keep largest component
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        main_idx = int(np.argmax(sizes)) + 1
        arr = arr.copy()
        arr[labeled != main_idx, 3] = 0
    return Image.fromarray(arr, mode='RGBA')


def auto_muzzles(cell: Image.Image, view: str, anchor: int, kind: str = 'mouth') -> list[list[int]]:
    """Compute sensible default emission socket(s) strictly inside the sprite alpha mask."""
    arr = np.array(cell)
    h, w, _ = arr.shape
    fg = arr[:, :, 3] > 80
    ys, xs = np.where(fg)
    if len(ys) == 0:
        return [[0, -40]]
    top_y, bot_y = int(ys.min()), int(ys.max())
    span_h = bot_y - top_y

    def snap_inside(tx: int, ty: int) -> list[int]:
        tx = max(0, min(w - 1, tx))
        ty = max(0, min(h - 1, ty))
        if not fg[ty, tx]:
            # Find nearest opaque pixel
            dists = (xs - tx) ** 2 + (ys - ty) ** 2
            idx = int(np.argmin(dists))
            tx, ty = int(xs[idx]), int(ys[idx])
        return [int(tx - w // 2), int(ty - anchor)]

    if kind == 'dual_cannon':
        cy = top_y + int(span_h * 0.28)
        row_xs = xs[np.abs(ys - cy) <= 4]
        if len(row_xs) >= 2:
            if view in ('front', 'back'):
                return [
                    snap_inside(int(row_xs.min()) + 6, cy),
                    snap_inside(int(row_xs.max()) - 6, cy),
                ]
            else:
                return [
                    snap_inside(int(row_xs.max()) - 10, cy - 2),
                    snap_inside(int(row_xs.min()) + 16, cy + 4),
                ]
        return [snap_inside(w // 2 - 16, cy), snap_inside(w // 2 + 16, cy)]
    elif kind == 'antlers':
        cy = top_y + int(span_h * 0.14)
        row_xs = xs[np.abs(ys - cy) <= 6]
        if len(row_xs) >= 2:
            return [
                snap_inside(int(row_xs.min()) + 8, cy),
                snap_inside(int(row_xs.max()) - 8, cy),
            ]
        return [snap_inside(w // 2, cy)]
    else:  # mouth
        cy = top_y + int(span_h * 0.34)
        row_xs = xs[np.abs(ys - cy) <= 4]
        if len(row_xs) >= 1:
            tx = int(row_xs.max()) - 4 if view in ('down', 'side', 'up') else w // 2
            return [snap_inside(tx, cy)]
        return [snap_inside(w // 2, cy)]


def render_inspection_sheet(actor_id: str, sheet: Image.Image, meta: dict, out_path: Path):
    """Compose a visual QC sheet showing all 8 directions on cedro.png grass at 1x and 2x."""
    grass = Image.open(ROOT / 'assets' / 'maps' / 'cedro.png').convert('RGBA').crop((420, 420, 420 + 180, 420 + 180))
    cw, ch = meta['cell_size']
    dirs = [('S', 'front', False), ('SE', 'down', False), ('L', 'side', False), ('NE', 'up', False),
            ('N', 'back', False), ('NO', 'up', True), ('O', 'side', True), ('SO', 'down', True)]
    tw = max(cw, 140)
    canvas = Image.new('RGBA', (tw * 4 + 20, (ch + 36) * 2 + 20), (18, 28, 36, 255))
    for i, (label, vname, flip) in enumerate(dirs):
        col = meta['views'].index(vname)
        cell = sheet.crop((col * cw, 0, (col + 1) * cw, ch))
        if flip:
            cell = cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        gx = 10 + (i % 4) * tw
        gy = 10 + (i // 4) * (ch + 36)
        tile = grass.resize((tw - 6, ch + 26), Image.Resampling.NEAREST)
        canvas.alpha_composite(tile, (gx, gy))
        canvas.alpha_composite(cell, (gx + (tw - 6 - cw) // 2, gy + 12))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert('RGB').save(out_path)


def process(
    src_path: Path,
    actor_id: str,
    target_h: int,
    cell_w: int,
    cell_h: int,
    anchor: int,
    step: int = 2,
    colors: int = 36,
    muzzle_kind: str = 'mouth',
    tol: float = 78.0,
    inspect_out: Path | None = None,
    flip_views: tuple[str, ...] = (),
):
    arr = np.array(Image.open(src_path).convert('RGBA'))
    clean = remove_background(arr, tol=tol)
    crops = segment_five_views(clean)
    rows = ['idle', 'walk0', 'walk1', 'walk2', 'walk3', 'attack', 'hurt']

    sheet = Image.new('RGBA', (cell_w * 5, cell_h * len(rows)), (0, 0, 0, 0))
    muzzles = {}
    for col, (view, crop) in enumerate(zip(VIEW_ORDER, crops)):
        if view in flip_views:
            crop = np.ascontiguousarray(crop[:, ::-1, :])
        spr = pixelize_sprite(crop, target_h=target_h, step=step, colors=colors)
        idle_cell = place_in_cell(spr, cell_w, cell_h, anchor, step)
        sheet.alpha_composite(idle_cell, (col * cell_w, 0))
        for wi in range(4):
            wf = make_walk_variant(idle_cell, wi, step)
            sheet.alpha_composite(wf, (col * cell_w, (1 + wi) * cell_h))
        sheet.alpha_composite(make_action_variant(idle_cell, 'attack', view, step), (col * cell_w, 5 * cell_h))
        sheet.alpha_composite(make_action_variant(idle_cell, 'hurt', view, step), (col * cell_w, 6 * cell_h))
        if muzzle_kind == 'none':
            muzzles[view] = []
        else:
            muzzles[view] = auto_muzzles(idle_cell, view, anchor, muzzle_kind)

    out_dir = ROOT / 'assets' / 'sprites' / actor_id
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet.save(out_dir / 'sheet.png')
    meta = {
        'id': actor_id,
        'cell_size': [cell_w, cell_h],
        'anchor': anchor,
        'pixel_step': step,
        'views': list(VIEW_ORDER),
        'rows': rows,
        'muzzles': muzzles,
    }
    (out_dir / 'meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    if inspect_out is not None:
        render_inspection_sheet(actor_id, sheet, meta, inspect_out)
    print(f'Extracted {actor_id}: sheet={sheet.size}, cell=({cell_w},{cell_h}), anchor={anchor}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src', type=Path)
    ap.add_argument('actor_id')
    ap.add_argument('--target-h', type=int, required=True)
    ap.add_argument('--cell-w', type=int, default=160)
    ap.add_argument('--cell-h', type=int, default=180)
    ap.add_argument('--anchor', type=int, default=156)
    ap.add_argument('--step', type=int, default=2)
    ap.add_argument('--colors', type=int, default=36)
    ap.add_argument('--muzzles', default='mouth', choices=('mouth', 'dual_cannon', 'antlers', 'none'))
    ap.add_argument('--tol', type=float, default=78.0)
    ap.add_argument('--flip-views', default='')
    ap.add_argument('--inspect', type=Path, default=None)
    args = ap.parse_args()
    flips = tuple(v.strip() for v in args.flip_views.split(',') if v.strip())
    process(
        args.src, args.actor_id, args.target_h, args.cell_w, args.cell_h, args.anchor,
        step=args.step, colors=args.colors, muzzle_kind=args.muzzles, tol=args.tol,
        inspect_out=args.inspect, flip_views=flips,
    )


if __name__ == '__main__':
    main()
