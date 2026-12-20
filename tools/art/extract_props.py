"""Extract crisp pixel-exact foreground prop cutouts from map backgrounds for 2.5D Y-sorting."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / 'assets' / 'maps'
OUT = MAPS / 'props'


def extract_rect(img: Image.Image, box: tuple, out_name: str, mask_fn=None):
    crop = img.crop(box).convert('RGBA')
    w, h = crop.size
    if mask_fn is not None:
        mask = Image.new('L', (w, h), 0)
        mask_fn(mask, w, h)
        crop.putalpha(mask)
    OUT.mkdir(parents=True, exist_ok=True)
    crop.save(OUT / out_name)
    print(f'Saved {out_name}: box={box}, size=({w},{h})')


def soft_poly(mask: Image.Image, pts: list, feather: int = 1):
    draw = ImageDraw.Draw(mask)
    draw.polygon(pts, fill=255)
    if feather > 0:
        blurred = mask.filter(ImageFilter.GaussianBlur(radius=feather))
        mask.paste(blurred)


def main():
    cedro = Image.open(MAPS / 'cedro.png').convert('RGBA')
    praca = Image.open(MAPS / 'praca_norte.png').convert('RGBA')
    interno = Image.open(MAPS / 'interno.png').convert('RGBA').resize((1100, 733), Image.Resampling.LANCZOS)

    # 1. Trilha do Cedro — Signpost at (1048, 364)
    extract_rect(
        cedro,
        (1018, 314, 1084, 392),
        'cedro_signpost.png',
        lambda m, w, h: soft_poly(m, [
            (4, 10), (w - 4, 10), (w - 2, 34), (40, 38),
            (40, h - 4), (20, h - 4), (20, 38), (4, 34),
        ], feather=1),
    )

    # 2. Trilha do Cedro — Tree stump at (1058, 633)
    def _stump(m, w, h):
        d = ImageDraw.Draw(m)
        d.ellipse((14, 8, w - 14, h - 10), fill=255)
        m.paste(m.filter(ImageFilter.GaussianBlur(radius=2)))
    extract_rect(cedro, (1012, 590, 1106, 666), 'cedro_stump.png', _stump)

    # 3. Trilha do Cedro — Mossy rock SE at (1022, 804)
    def _rock_se(m, w, h):
        soft_poly(m, [
            (22, 10), (74, 12), (96, 40), (96, 76), (62, 86), (14, 82), (8, 42)
        ], feather=2)
    extract_rect(cedro, (974, 756, 1076, 848), 'cedro_rock_se.png', _rock_se)

    # 4. Praça do Cedro — Stone fountain (upper spout & bowl above walk line)
    def _fountain(m, w, h):
        d = ImageDraw.Draw(m)
        # Upper column & spout
        d.ellipse((62, 4, w - 62, 88), fill=255)
        # Basin rim & lower front wall
        d.ellipse((8, 62, w - 8, h - 8), fill=255)
        m.paste(m.filter(ImageFilter.GaussianBlur(radius=1)))
    extract_rect(praca, (280, 550, 476, 732), 'praca_fountain.png', _fountain)

    # 5. Praça do Cedro — Right lamp post (foreground depth pillar)
    def _lamp(m, w, h):
        soft_poly(m, [
            (18, 4), (w - 4, 4), (w - 4, 58), (w - 10, h - 4), (24, h - 4), (16, 58)
        ], feather=1)
    extract_rect(praca, (1266, 524, 1344, 718), 'praca_lamp.png', _lamp)

    # 6. Centro Pokémon — Reception counter front (Lia stands behind it naturally!)
    def _counter(m, w, h):
        soft_poly(m, [
            (2, 6), (w - 2, 6), (w - 2, h - 4), (2, h - 4)
        ], feather=1)
    extract_rect(interno, (280, 244, 822, 348), 'interno_counter.png', _counter)


if __name__ == '__main__':
    main()
