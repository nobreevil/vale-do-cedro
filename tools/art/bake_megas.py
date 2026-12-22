"""Monta assets/sprites/mega_* a partir do pacote de Megas do usuário.

Uso: python tools/art/bake_megas.py PASTA_DO_PACOTE
Os desenhos entram como vieram, um por direção. Só saem os restos de fundo branco
presos entre as partes do corpo, nas formas de HOLES. Precisa de Pillow, NumPy e SciPy.
"""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label

ROOT = Path(__file__).resolve().parents[2]
VIEWS = dict(south='sul', north='norte', west='oeste', east='leste')
CELL = 128
# Onde sobrou fundo. Nas outras o branco é asa, barba, dente ou espinho.
HOLES = ('mega_charizard_y', 'mega_pidgeot', 'mega_alakazam', 'mega_kangaskhan', 'mega_gyarados')
HOVER = ('mega_beedrill', 'mega_pidgeot', 'mega_alakazam', 'mega_slowbro', 'mega_pinsir', 'mega_gyarados', 'mega_aerodactyl')


def clear(image):
    """Apaga manchas de branco puro e a borda clara em volta delas."""
    a = np.array(image)
    low = a[..., :3].min(2).astype(int)
    marks, n = label((a[..., 3] > 120) & (low >= 236))
    for i in range(1, n + 1):
        spot = marks == i
        if spot.sum() >= 12 and low[spot].mean() >= 249.5:
            for _ in range(2):
                spot |= binary_dilation(spot) & (low >= 205)
            a[spot] = 0
    return Image.fromarray(a)


def main(pack):
    folders = sorted(q for q in Path(pack).iterdir() if q.is_dir())
    for folder in folders:
        name = folder.name.split('_', 1)[1]
        sheet, bottoms, box = Image.new('RGBA', (CELL, CELL * 4)), [], [0, 0]
        for row, (view, word) in enumerate(VIEWS.items()):
            im = Image.open(folder / '128x128' / 'transparente' / f'{name}_{word}.png').convert('RGBA')
            assert im.size == (CELL, CELL), im.filename
            if name in HOLES:
                im = clear(im)
            x0, y0, x1, y1 = im.getchannel('A').point(lambda v: 255 * (v > 100)).getbbox()
            bottoms.append(y1)
            box = [max(box[0], x1 - x0), max(box[1], y1 - y0)]
            sheet.paste(im, (0, row * CELL))
        out = ROOT / 'assets' / 'sprites' / name
        out.mkdir(parents=True, exist_ok=True)
        sheet.save(out / 'sheet.png', optimize=True)
        meta = dict(id=name, layout='cardinal', cell_size=[CELL, CELL], display_size=CELL, pixel_step=1, hovering=name in HOVER,
                    winged=False, views=list(VIEWS), columns=['idle'], box=box, bottoms=bottoms)
        (out / 'meta.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        print(name, box, bottoms)
    print(len(folders), 'formas')


if __name__ == '__main__':
    main(sys.argv[1])
