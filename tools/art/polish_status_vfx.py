"""Generate crisp, organic 4-frame 64x64 RGBA pixel-art loops for burn, freeze, paralyze and poison.

Replaces the rigid square/ring placeholder shapes in assets/vfx/ while preserving
sleep.png, confusion.png, stun.png and heal_buff.png from the pack.
"""
from math import cos, pi, sin
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
VFX_DIR = ROOT / 'assets' / 'vfx'
S = 64


def _new_strip() -> list[Image.Image]:
    return [Image.new('RGBA', (S, S), (0, 0, 0, 0)) for _ in range(4)]


def _save_strip(name: str, imgs: list[Image.Image]):
    strip = Image.new('RGBA', (S * 4, S), (0, 0, 0, 0))
    for i, im in enumerate(imgs):
        strip.paste(im, (i * S, 0))
    strip.save(VFX_DIR / f'{name}.png')


def make_freeze() -> list[Image.Image]:
    """Translucent faceted ice crystal encasement rising from the ground + sweeping specular glint."""
    out = _new_strip()
    # Organic hexagonal/crystalline silhouette anchored at the bottom (feet)
    outer = [(18, 56), (11, 44), (13, 25), (24, 13), (35, 11), (48, 18), (53, 33), (50, 49), (44, 57), (31, 59)]
    # Ground ice shards flanking the base
    shard_l = [(7, 54), (13, 40), (19, 55)]
    shard_r = [(45, 55), (52, 38), (57, 53)]
    shard_top = [(29, 13), (33, 5), (38, 13)]

    for f, im in enumerate(out):
        d = ImageDraw.Draw(im)
        # Soft frost mist at base
        d.ellipse((8, 49, 56, 61), fill=(155, 232, 255, 58))
        # Main translucent ice body
        d.polygon(outer, fill=(92, 198, 245, 92))
        # Upper-left lit facet
        d.polygon([(13, 25), (24, 13), (35, 11), (31, 34), (16, 39)], fill=(182, 244, 255, 86))
        # Lower-right cool shadow facet
        d.polygon([(31, 34), (53, 33), (50, 49), (44, 57), (31, 59)], fill=(45, 132, 196, 82))
        # Internal crystal ridge lines
        d.line([(24, 13), (31, 34), (44, 57)], fill=(215, 250, 255, 145), width=1)
        d.line([(13, 25), (31, 34), (53, 33)], fill=(190, 244, 255, 130), width=1)
        d.line([(18, 56), (31, 34), (48, 18)], fill=(175, 238, 255, 110), width=1)

        # Sweeping diagonal specular sheen (masked to crystal interior)
        glint = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glint)
        mask = Image.new('L', (S, S), 0)
        ImageDraw.Draw(mask).polygon(outer, fill=255)
        shift = -14 + f * 14
        gd.polygon(
            [(10 + shift, 58), (18 + shift, 58), (40 + shift, 10), (32 + shift, 10)],
            fill=(245, 253, 255, 120),
        )
        glint.putalpha(Image.fromarray(np.minimum(np.array(glint.getchannel('A')), np.array(mask))))
        im.alpha_composite(glint)

        # Crisp crystalline rim & ground shards
        d = ImageDraw.Draw(im)
        d.polygon(outer, outline=(218, 250, 255, 215))
        d.polygon(shard_l, fill=(132, 224, 255, 165), outline=(228, 252, 255, 230))
        d.polygon(shard_r, fill=(116, 214, 252, 165), outline=(228, 252, 255, 230))
        d.polygon(shard_top, fill=(175, 242, 255, 170), outline=(238, 254, 255, 235))

        # 4 twinkling pixel frost sparkles around the crystal
        sparks = [(12, 18), (52, 14), (8, 36), (55, 42)]
        for j, (sx, sy) in enumerate(sparks):
            phase = (f + j) % 4
            if phase in (0, 1):
                r = 2 if phase == 0 else 1
                col = (240, 253, 255, 235 if phase == 0 else 160)
                d.line([(sx - r, sy), (sx + r, sy)], fill=col, width=1)
                d.line([(sx, sy - r), (sx, sy + r)], fill=col, width=1)
    return out


def _draw_flame_tongue(d: ImageDraw.ImageDraw, bx: float, by: float, h: float, w: float, sway: float):
    """Draw a layered pixel-art flame tongue (crimson -> orange -> yellow -> white core)."""
    tx = bx + sway
    ty = by - h
    # Outer dark-red/crimson silhouette
    outer = [
        (bx - w, by),
        (bx - w * 0.9, by - h * 0.42),
        (tx, ty),
        (bx + w * 0.9, by - h * 0.42),
        (bx + w, by),
        (bx, by + w * 0.35),
    ]
    d.polygon(outer, fill=(210, 48, 20, 220))
    # Mid bright orange body
    mid = [
        (bx - w * 0.68, by - 1),
        (bx - w * 0.55, by - h * 0.44),
        (bx + sway * 0.85, by - h * 0.80),
        (bx + w * 0.55, by - h * 0.44),
        (bx + w * 0.68, by - 1),
    ]
    d.polygon(mid, fill=(255, 128, 24, 235))
    # Inner golden-yellow core
    core = [
        (bx - w * 0.36, by - 2),
        (bx + sway * 0.45, by - h * 0.54),
        (bx + w * 0.36, by - 2),
    ]
    d.polygon(core, fill=(255, 224, 82, 245))
    # White-hot base glint
    d.ellipse((bx - 2, by - 5, bx + 2, by - 1), fill=(255, 252, 210, 240))


def make_burn() -> list[Image.Image]:
    """Organic flickering tongues of fire rising from the feet & flanks + rising glowing embers."""
    out = _new_strip()
    # (base_x, base_y, base_height, width, phase_offset)
    flames = [
        (16, 54, 22, 5.5, 0),
        (25, 57, 17, 5.0, 2),
        (39, 57, 18, 5.0, 1),
        (48, 54, 23, 5.5, 3),
        (12, 46, 15, 4.0, 1),
        (52, 46, 16, 4.0, 2),
    ]
    embers = [
        (18, 0.0), (28, 0.25), (37, 0.50), (47, 0.75), (22, 0.60), (43, 0.15),
    ]

    for f, im in enumerate(out):
        d = ImageDraw.Draw(im)
        # Warm ground heat glow under the feet
        d.ellipse((10, 49, 54, 60), fill=(255, 96, 24, 72))
        d.ellipse((16, 51, 48, 58), fill=(255, 184, 52, 62))

        for bx, by, bh, bw, ph in flames:
            ang = (f + ph) * pi / 2
            h = bh + 4.5 * sin(ang)
            sway = 3.2 * cos(ang)
            _draw_flame_tongue(d, bx, by, h, bw, sway)

        # Rising glowing embers (smooth continuous loop)
        for ex, off in embers:
            u = (f / 4.0 + off) % 1.0
            ey = round(50 - u * 38)
            x = round(ex + 3 * sin(u * 2 * pi + ex))
            a = int(245 * sin(u * pi))
            if a > 35:
                d.rectangle((x, ey, x + 1, ey + 1), fill=(255, 230, 110, a))
                if u < 0.65:
                    d.point((x, ey + 2), fill=(255, 115, 32, a // 2))
    return out


def make_paralyze() -> list[Image.Image]:
    """Crisp yellow-white electric bolts crackling tightly around the body on all 4 frames."""
    out = _new_strip()
    # 4 distinct jagged bolt sets so every frame crackles energetically (never blank)
    bolt_sets = [
        [
            [(14, 22), (21, 27), (17, 34), (24, 41)],
            [(49, 18), (42, 25), (47, 31), (40, 39)],
            [(24, 51), (32, 47), (39, 52)],
        ],
        [
            [(16, 15), (23, 21), (19, 28), (27, 33)],
            [(51, 26), (44, 32), (48, 39), (42, 46)],
            [(18, 46), (26, 42), (31, 48)],
        ],
        [
            [(13, 30), (20, 35), (16, 42), (23, 49)],
            [(46, 14), (40, 21), (45, 27), (38, 34)],
            [(31, 16), (36, 21), (32, 26)],
        ],
        [
            [(18, 18), (13, 25), (19, 32), (14, 39)],
            [(48, 22), (53, 29), (46, 36), (51, 43)],
            [(26, 48), (34, 44), (41, 49)],
        ],
    ]
    for f, im in enumerate(out):
        d = ImageDraw.Draw(im)
        for pts in bolt_sets[f]:
            # Soft yellow electric glow
            d.line(pts, fill=(255, 200, 30, 115), width=4)
            # Crisp electric yellow body
            d.line(pts, fill=(255, 232, 72, 235), width=2)
            # White-hot core
            d.line(pts, fill=(255, 255, 230, 250), width=1)
        # Small snapping sparks
        for j in range(4):
            ang = f * 1.57 + j * 1.57 + 0.4
            sx = round(32 + 20 * cos(ang))
            sy = round(34 + 16 * sin(ang))
            d.rectangle((sx, sy, sx + 1, sy + 1), fill=(255, 245, 150, 225))
    return out


def make_poison() -> list[Image.Image]:
    """Smoothly staggered glossy purple toxic bubbles + base miasma (zero blank frames)."""
    out = _new_strip()
    # (x, radius, phase_offset)
    bubbles = [
        (20, 4.5, 0.00),
        (33, 5.0, 0.25),
        (44, 4.0, 0.50),
        (27, 3.5, 0.75),
        (39, 3.5, 0.12),
    ]
    for f, im in enumerate(out):
        d = ImageDraw.Draw(im)
        # Subtle toxic mist around feet
        d.ellipse((14, 49, 50, 59), fill=(142, 46, 198, 66))
        for bx, r0, off in bubbles:
            u = (f / 4.0 + off) % 1.0
            y = round(52 - u * 38)
            x = round(bx + 2.5 * sin(u * 2 * pi + bx))
            if u < 0.78:
                r = max(2, round(r0 * (0.75 + 0.35 * sin(u * pi / 0.78))))
                d.ellipse((x - r, y - r, x + r, y + r), fill=(168, 58, 224, 215), outline=(88, 22, 132, 235))
                # Glossy lavender highlight
                hx, hy = x - max(1, r // 3), y - max(1, r // 3)
                d.rectangle((hx, hy, hx + 1, hy + 1), fill=(242, 206, 255, 245))
            else:
                # Popping bubble ring
                r = round(r0 + 2)
                d.ellipse((x - r, y - r, x + r, y + r), outline=(214, 132, 255, 165))
                d.point((x - r - 1, y - 1), fill=(238, 190, 255, 180))
                d.point((x + r + 1, y + 1), fill=(238, 190, 255, 180))
    return out


def main():
    _save_strip('freeze', make_freeze())
    _save_strip('burn', make_burn())
    _save_strip('paralyze', make_paralyze())
    _save_strip('poison', make_poison())
    print('Polished VFX strips written to', VFX_DIR)


if __name__ == '__main__':
    main()
