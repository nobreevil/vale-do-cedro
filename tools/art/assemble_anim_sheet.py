"""Export locked 5-view idle references and assemble true multi-frame pixel-art spritesheets."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
SPRITES_DIR = ROOT / 'assets' / 'sprites'
VIEW_ORDER = ('front', 'down', 'side', 'up', 'back')
OUTLINE_RGB = (24, 15, 21)


def remove_background(arr: np.ndarray, tol: float = 82.0) -> np.ndarray:
    """Remove flat solid background via border flood-fill and magenta despill."""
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
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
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


def build_idle_palette(idle_row: Image.Image) -> Image.Image:
    """Build a locked Pillow palette image from the approved idle row so frames never color-flicker."""
    arr = np.array(idle_row)
    fg_pixels = arr[arr[:, :, 3] > 200, :3]
    # Remove pure outline color from clustering slightly or include all; quantizing whole foreground keeps exact ramp!
    side = max(16, int(np.ceil(np.sqrt(len(fg_pixels)))))
    pad = np.zeros((side * side, 3), dtype=np.uint8)
    pad[:len(fg_pixels)] = fg_pixels
    if len(fg_pixels) < len(pad):
        pad[len(fg_pixels):] = fg_pixels[0]
    sample = Image.fromarray(pad.reshape((side, side, 3)), mode='RGB')
    return sample.quantize(colors=40, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def pixelize_locked(
    crop: np.ndarray,
    target_h: int,
    step: int,
    palette_img: Image.Image,
    max_w: int,
    max_target_w: int | None = None,
) -> Image.Image:
    """Downscale crop to exact idle height (and optional width mass cap), snap to pixel grid, quantize to locked idle palette, and outline."""
    im = Image.fromarray(crop, mode='RGBA')
    cw, ch = im.size
    low_h = max(14, round(target_h / step))
    low_w = max(8, round(cw * low_h / ch))
    cap_w = max_w - 14 if max_target_w is None else min(max_w - 14, max_target_w)
    max_low_w = max(8, cap_w // step - 2)
    if low_w > max_low_w:
        scale = max_low_w / low_w
        low_w = max_low_w
        low_h = max(14, round(low_h * scale))

    small = im.resize((low_w, low_h), resample=Image.Resampling.LANCZOS)
    sarr = np.array(small)
    fg = sarr[:, :, 3] >= 115

    # Keep main connected silhouette
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        fg = labeled == (int(np.argmax(sizes)) + 1)

    rgb_img = Image.fromarray(sarr[:, :, :3], mode='RGB')
    qarr = np.array(rgb_img.quantize(palette=palette_img, dither=Image.Dither.NONE).convert('RGB'))

    out_arr = np.zeros((low_h + 2, low_w + 2, 4), dtype=np.uint8)
    fg_pad = np.zeros((low_h + 2, low_w + 2), dtype=bool)
    fg_pad[1:-1, 1:-1] = fg
    outline_mask = ndimage.binary_dilation(fg_pad, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & (~fg_pad)
    out_arr[outline_mask, :3] = OUTLINE_RGB
    out_arr[outline_mask, 3] = 255
    out_arr[1:-1, 1:-1][fg, :3] = qarr[fg]
    out_arr[1:-1, 1:-1][fg, 3] = 255

    small_out = Image.fromarray(out_arr, mode='RGBA')
    return small_out.resize((small_out.width * step, small_out.height * step), resample=Image.Resampling.NEAREST)


def place_in_cell(sprite: Image.Image, cell_w: int, cell_h: int, anchor: int, step: int) -> Image.Image:
    canvas = Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))
    sw, sh = sprite.size
    x = ((cell_w - sw) // 2 // step) * step
    y = ((anchor - sh) // step) * step
    x = max(4, min(cell_w - sw - 4, x))
    y = max(4, min(cell_h - sh - 4, y))
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def make_grounded_inhale(idle_cell: Image.Image, step: int) -> Image.Image:
    """Grounded idle breathing frame: feet stay strictly planted on anchor while upper body lifts 1 pixel step."""
    arr = np.array(idle_cell)
    h, w, _ = arr.shape
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) == 0:
        return idle_cell.copy()
    top_y, bot_y = int(ys.min()), int(ys.max())
    cut_y = top_y + int((bot_y - top_y) * 0.72)

    out = np.zeros_like(arr)
    # Copy planted lower body (feet/legs) untouched
    out[cut_y:bot_y + 1] = arr[cut_y:bot_y + 1]
    # Shift upper torso/head up by 1 pixel step (fill seam cleanly from cut_y row)
    shift = step
    for y in range(top_y, cut_y + shift):
        src_y = min(cut_y, max(top_y, y))
        ny = max(4, y - shift)
        out[ny] = np.where(arr[src_y, :, 3:4] > 0, arr[src_y], out[ny])
    # Bridge the tiny 1-step gap at cut_y so torso stays solidly connected to hips/legs
    for y in range(max(4, cut_y - shift), cut_y):
        out[y] = np.where(out[y, :, 3:4] > 0, out[y], arr[cut_y])

    return _ensure_single_component(out)


def make_passing_frame(idle_cell: Image.Image, side_sign: int, step: int) -> Image.Image:
    """Grounded mid-step passing frame connecting walk0 <-> walk2 smoothly."""
    arr = np.array(idle_cell)
    h, w, _ = arr.shape
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) == 0:
        return idle_cell.copy()
    top_y, bot_y = int(ys.min()), int(ys.max())
    span_h = max(1, bot_y - top_y)
    knee_y = top_y + int(span_h * 0.76)

    out = np.zeros_like(arr)
    # Lift upper body slightly (1 pixel step) for natural walk apex/passing
    for y in range(top_y, bot_y + 1):
        ny = max(4, min(h - 4, y - step if y < knee_y else y))
        if y < knee_y:
            out[ny] = arr[y]
        else:
            # Slightly compress one half horizontally to suggest passing foot beneath body
            out[ny] = arr[y]
            # Erase bottom-most outer pixels of the passing side slightly? Keep connected & subtle:
    # Fill seam at knee_y
    for y in range(max(4, knee_y - step), knee_y):
        out[y] = np.where(out[y, :, 3:4] > 0, out[y], arr[knee_y])
    # Subtle 1px horizontal swing on very top head/ear/scarf region
    head_end = top_y + int(span_h * 0.45)
    head = out[:head_end].copy()
    out[:head_end] = 0
    dx = side_sign * step
    if dx > 0:
        out[:head_end, dx:] = head[:, :-dx]
    elif dx < 0:
        out[:head_end, :dx] = head[:, -dx:]
    else:
        out[:head_end] = head
    # Reconnect neck seam cleanly
    neck_y = head_end
    for y in range(max(4, neck_y - step), min(h - 4, neck_y + step)):
        if (out[y, :, 3] > 0).sum() == 0:
            out[y] = arr[y]
    return _ensure_single_component(out)


def make_hurt_frame(idle_cell: Image.Image, view: str, step: int) -> Image.Image:
    arr = np.array(idle_cell)
    h, w, _ = arr.shape
    ys = np.where(arr[:, :, 3] > 80)[0]
    if len(ys) == 0:
        return idle_cell.copy()
    top_y, bot_y = int(ys.min()), int(ys.max())
    span_h = max(1, bot_y - top_y)
    out = np.zeros_like(arr)
    lean = 0 if view in ('front', 'back') else -1
    for y in range(top_y, bot_y + 1):
        frac = 1.0 - (y - top_y) / span_h
        dx = lean * int(round(frac * 2)) * step
        ny = max(4, min(h - 4, y + (step if frac > 0.55 else 0)))
        if dx == 0:
            out[ny] = np.where(arr[y, :, 3:4] > 0, arr[y], out[ny])
        elif dx > 0:
            src = arr[y, :-dx]
            out[ny, dx:] = np.where(src[:, 3:4] > 0, src, out[ny, dx:])
        else:
            src = arr[y, -dx:]
            out[ny, :dx] = np.where(src[:, 3:4] > 0, src, out[ny, :dx])
    return _ensure_single_component(out)


def _ensure_single_component(arr: np.ndarray) -> Image.Image:
    fg = arr[:, :, 3] > 80
    labeled, n = ndimage.label(fg, structure=np.ones((3, 3)))
    if n > 1:
        sizes = ndimage.sum(fg, labeled, range(1, n + 1))
        main_idx = int(np.argmax(sizes)) + 1
        arr = arr.copy()
        arr[labeled != main_idx, 3] = 0
    return Image.fromarray(arr, mode='RGBA')


def verify_sockets(cell_a: Image.Image, cell_b: Image.Image | None, sockets: list, anchor: int) -> list:
    """Keep sockets strictly inside the foreground mask of both idle and attack frames."""
    a_arr = np.array(cell_a)
    fg = a_arr[:, :, 3] > 80
    if cell_b is not None:
        fg_b = np.array(cell_b)[:, :, 3] > 80
        both = fg & fg_b
        mask = both if both.sum() > 20 else fg
    else:
        mask = fg
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return sockets
    fixed = []
    for sx, sy in sockets:
        px = max(0, min(w - 1, int(round(sx + w / 2))))
        py = max(0, min(h - 1, int(round(sy + anchor))))
        if not mask[py, px]:
            dists = (xs - px) ** 2 + (ys - py) ** 2
            idx = int(np.argmin(dists))
            px, py = int(xs[idx]), int(ys[idx])
        fixed.append([int(px - w // 2), int(py - anchor)])
    return fixed


def cmd_export_ref(actor_id: str, out_path: Path):
    d = SPRITES_DIR / actor_id
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    sheet = Image.open(d / 'sheet.png').convert('RGBA')
    cw, ch = meta['cell_size']
    canvas = Image.new('RGB', (1280, 720), (255, 0, 255))
    slot_w = 1280 // 5
    for col in range(5):
        cell = sheet.crop((col * cw, 0, (col + 1) * cw, ch))
        bbox = cell.getbbox()
        if not bbox:
            continue
        crop = cell.crop(bbox)
        # Upscale crisp nearest-neighbor so AI sees every exact pixel detail clearly!
        scale = min((slot_w - 48) / crop.width, 300 / crop.height)
        scale = max(1, int(scale)) if scale >= 2 else scale
        big = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.NEAREST)
        x = col * slot_w + (slot_w - big.width) // 2
        y = 540 - big.height
        canvas.paste(big, (x, y), big)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    print(f'Exported idle ref for {actor_id} -> {out_path}')


def render_qc(actor_id: str, sheet: Image.Image, meta: dict, out_path: Path):
    grass = Image.open(ROOT / 'assets' / 'maps' / 'cedro.png').convert('RGBA').crop((420, 420, 620, 620))
    cw, ch = meta['cell_size']
    rows = meta['rows']
    show_rows = [('IDLE', 'idle'), ('WALK A', 'walk0'), ('WALK B', 'walk2'), ('ATTACK', 'attack')]
    show_views = [('SE (down)', 'down'), ('L (side)', 'side')]
    scale = 2 if ch <= 120 else 1.5
    tw = round(cw * scale)
    th = round(ch * scale)
    canvas = Image.new('RGBA', (tw * 4 + 30, th * 2 + 80), (16, 26, 38, 255))
    draw = ImageDraw.Draw(canvas)
    for r_idx, (v_lbl, v_name) in enumerate(show_views):
        col = meta['views'].index(v_name)
        for c_idx, (f_lbl, f_name) in enumerate(show_rows):
            row_num = rows.index(f_name)
            cell = sheet.crop((col * cw, row_num * ch, (col + 1) * cw, (row_num + 1) * ch))
            big = cell.resize((tw, th), Image.Resampling.NEAREST)
            gx = 10 + c_idx * (tw + 3)
            gy = 38 + r_idx * (th + 26)
            tile = grass.resize((tw, th), Image.Resampling.NEAREST)
            canvas.alpha_composite(tile, (gx, gy))
            canvas.alpha_composite(big, (gx, gy))
            draw.text((gx + 6, gy - 18), f'{v_lbl} - {f_lbl}', fill=(200, 240, 255, 255))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert('RGB').save(out_path)
    print(f'Saved anim QC -> {out_path}')


def cmd_assemble(args):
    d = SPRITES_DIR / args.actor_id
    meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
    old_sheet = Image.open(d / 'sheet.png').convert('RGBA')
    cw, ch = meta['cell_size']
    anchor = meta['anchor']
    step = meta['pixel_step']

    # Keep approved idle row 0 intact
    idle_row_img = old_sheet.crop((0, 0, cw * 5, ch))
    palette_img = build_idle_palette(idle_row_img)

    # Measure exact target height and width per view from idle row (minus 2px outline)
    idle_cells = []
    target_hs = []
    target_ws = []
    for col in range(5):
        cell = old_sheet.crop((col * cw, 0, (col + 1) * cw, ch))
        idle_cells.append(cell)
        bbox = cell.getbbox()
        target_hs.append((bbox[3] - bbox[1]) - step * 2 if bbox else ch // 2)
        target_ws.append((bbox[2] - bbox[0]) if bbox else cw // 2)

    def load_strip(path: Path | None, flips: tuple[str, ...], width_cap_mult: float | None = None) -> list[Image.Image] | None:
        if path is None:
            return None
        arr = np.array(Image.open(path).convert('RGBA'))
        clean = remove_background(arr, tol=args.tol)
        crops = segment_five_views(clean)
        cells = []
        for col, (view, crop) in enumerate(zip(VIEW_ORDER, crops)):
            if view in flips:
                crop = np.ascontiguousarray(crop[:, ::-1, :])
            wcap = round(target_ws[col] * width_cap_mult) if width_cap_mult is not None else None
            spr = pixelize_locked(crop, target_hs[col], step, palette_img, cw, max_target_w=wcap)
            cells.append(place_in_cell(spr, cw, ch, anchor, step))
        return cells

    walk_a = load_strip(args.walk_a, tuple(v.strip() for v in args.flip_walk_a.split(',') if v.strip()), width_cap_mult=1.22)
    walk_b = load_strip(args.walk_b, tuple(v.strip() for v in args.flip_walk_b.split(',') if v.strip()), width_cap_mult=1.22)
    attack = load_strip(args.attack, tuple(v.strip() for v in args.flip_attack.split(',') if v.strip()), width_cap_mult=1.36)

    rows = ['idle', 'idle_b', 'walk0', 'walk1', 'walk2', 'walk3', 'attack', 'hurt']
    sheet = Image.new('RGBA', (cw * 5, ch * len(rows)), (0, 0, 0, 0))
    new_muzzles = {}

    for col, view in enumerate(VIEW_ORDER):
        idle_c = idle_cells[col]
        idle_b_c = make_grounded_inhale(idle_c, step)
        w0 = walk_a[col] if walk_a is not None else make_passing_frame(idle_c, -1, step)
        w1 = make_passing_frame(idle_c, -1, step)
        w2 = walk_b[col] if walk_b is not None else make_passing_frame(idle_c, 1, step)
        w3 = make_passing_frame(idle_c, 1, step)
        atk = attack[col] if attack is not None else idle_c
        hrt = make_hurt_frame(idle_c, view, step)

        for r_idx, cell_img in enumerate((idle_c, idle_b_c, w0, w1, w2, w3, atk, hrt)):
            sheet.alpha_composite(cell_img, (col * cw, r_idx * ch))

        existing_sockets = meta.get('muzzles', {}).get(view, [])
        if existing_sockets:
            new_muzzles[view] = verify_sockets(idle_c, atk, existing_sockets, anchor)
        else:
            new_muzzles[view] = []

    sheet.save(d / 'sheet.png')
    meta['rows'] = rows
    meta['muzzles'] = new_muzzles
    (d / 'meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(f'Assembled {args.actor_id}: sheet={sheet.size}, rows={rows}')

    if args.inspect:
        render_qc(args.actor_id, sheet, meta, args.inspect)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    p_exp = sub.add_parser('export-ref')
    p_exp.add_argument('actor_id')
    p_exp.add_argument('out', type=Path)

    p_asm = sub.add_parser('assemble')
    p_asm.add_argument('actor_id')
    p_asm.add_argument('--walk-a', type=Path, default=None)
    p_asm.add_argument('--walk-b', type=Path, default=None)
    p_asm.add_argument('--attack', type=Path, default=None)
    p_asm.add_argument('--flip-walk-a', default='')
    p_asm.add_argument('--flip-walk-b', default='')
    p_asm.add_argument('--flip-attack', default='')
    p_asm.add_argument('--tol', type=float, default=82.0)
    p_asm.add_argument('--inspect', type=Path, default=None)

    args = ap.parse_args()
    if args.cmd == 'export-ref':
        cmd_export_ref(args.actor_id, args.out)
    else:
        cmd_assemble(args)


if __name__ == '__main__':
    main()
