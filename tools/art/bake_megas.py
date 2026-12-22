"""Monta assets/sprites/mega_* a partir do pacote de Megas do usuário.

Uso: python tools/art/bake_megas.py PASTA_DO_PACOTE
Colunas parado, passo A e passo B, como nas outras folhas de quatro direções. Os desenhos
são os do pacote. O programa só:
- tira os restos de fundo branco presos entre as partes do corpo (HOLES);
- iguala o tamanho do corpo entre os quadros (FIT), porque no pacote cada um foi ajustado
  à largura das asas e o tronco crescia e encolhia a cada batida;
- mantém no lugar a cauda do Charizard X e a pluma do Pidgeot, que mudavam de lado (`tail`, `plume`).
Precisa de Pillow, NumPy e SciPy.
"""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, label

ROOT = Path(__file__).resolve().parents[2]
VIEWS = dict(south='sul', north='norte', west='oeste', east='leste')
SRC, CELL = 128, 160            # a folga recebe as asas depois de igualar o corpo
PAD = (CELL - SRC) // 2
# Onde sobrou fundo: menor pedaço a tirar e o branco médio dele. Nas outras formas, e nos pedaços
# que não passam, o branco é asa, barba, dente ou espinho.
HOLES = dict(mega_charizard_y=(5, 249.5), mega_pidgeot=(12, 249.5), mega_alakazam=(12, 249.5), mega_kangaskhan=(12, 249.5),
             mega_gyarados=(12, 249.5), mega_pinsir=(11, 249.5), mega_aerodactyl=(3, 250.5), mega_gengar=(5, 247.5),
             mega_beedrill=(9, 250.9), mega_blastoise=(9, 250))
HOVER = ('mega_beedrill', 'mega_pidgeot', 'mega_alakazam', 'mega_slowbro', 'mega_pinsir', 'mega_gyarados', 'mega_aerodactyl')
# (forma, direção, passo): escala e deslocamento que põem o tronco no mesmo lugar do parado.
FIT = {
    ('mega_venusaur', 'sul', 1): (1, 0, 1),
    ('mega_charizard_y', 'oeste', 2): (1, 0, 3), ('mega_charizard_y', 'leste', 2): (1, 0, 3),
    ('mega_blastoise', 'sul', 1): (1.04, 1, 0), ('mega_blastoise', 'sul', 2): (1.03, 0, 0),
    ('mega_blastoise', 'oeste', 1): (.99, -1, -1), ('mega_blastoise', 'leste', 1): (.99, 0, -1),
    ('mega_beedrill', 'sul', 1): (1.01, -1, -4), ('mega_beedrill', 'sul', 2): (1.03, 0, 1),
    ('mega_beedrill', 'norte', 1): (1.01, -1, -4), ('mega_beedrill', 'norte', 2): (1, 0, 1),
    ('mega_beedrill', 'oeste', 1): (1.01, -1, -1), ('mega_beedrill', 'leste', 1): (1.01, 0, -1),
    ('mega_beedrill', 'oeste', 2): (.98, -1, 1), ('mega_beedrill', 'leste', 2): (.98, 0, 1),
    ('mega_pidgeot', 'sul', 1): (.93, 0, -1), ('mega_pidgeot', 'sul', 2): (.93, 0, 0),
    ('mega_pidgeot', 'norte', 1): (.93, 0, -2), ('mega_pidgeot', 'norte', 2): (.94, 0, -2),
    ('mega_pidgeot', 'oeste', 1): (1.02, 0, -2), ('mega_pidgeot', 'leste', 1): (1.02, 0, -2),
    ('mega_pidgeot', 'oeste', 2): (1.03, -1, 10), ('mega_pidgeot', 'leste', 2): (1.03, 1, 10),
    ('mega_slowbro', 'sul', 1): (.99, 0, -1), ('mega_slowbro', 'sul', 2): (.99, -1, -1),
    ('mega_slowbro', 'norte', 1): (.99, 0, -1), ('mega_slowbro', 'norte', 2): (.97, 0, -1),
    ('mega_slowbro', 'oeste', 1): (1, -3, -1), ('mega_slowbro', 'leste', 1): (1, 2, -1),
    ('mega_slowbro', 'oeste', 2): (.98, 0, -1), ('mega_slowbro', 'leste', 2): (.98, -1, -1),
    ('mega_gengar', 'sul', 1): (1.05, -1, 1), ('mega_gengar', 'sul', 2): (1.08, 4, 0),
    ('mega_gengar', 'norte', 2): (1.05, -1, 0), ('mega_gengar', 'oeste', 1): (1.03, -3, 0),
    ('mega_gengar', 'oeste', 2): (1.02, -3, -1), ('mega_gengar', 'leste', 1): (1.09, 2, -6),
    ('mega_gengar', 'leste', 2): (1.01, 0, -1),
    ('mega_pinsir', 'sul', 1): (.91, 0, 0), ('mega_pinsir', 'sul', 2): (.97, 0, 0),
    ('mega_pinsir', 'norte', 1): (.91, 0, 0),
    ('mega_pinsir', 'oeste', 1): (.95, -3, 0), ('mega_pinsir', 'leste', 1): (.95, 3, 0),
    ('mega_gyarados', 'norte', 2): (1.05, 0, 1),
    ('mega_gyarados', 'oeste', 2): (1.01, 1, 0), ('mega_gyarados', 'leste', 2): (1.01, -2, 0),
    ('mega_aerodactyl', 'sul', 1): (1, 0, -1), ('mega_aerodactyl', 'sul', 2): (.79, 0, 4),
    ('mega_aerodactyl', 'norte', 1): (1.16, 0, 0), ('mega_aerodactyl', 'norte', 2): (.93, 0, 0),
    ('mega_aerodactyl', 'oeste', 1): (1.01, 0, -3), ('mega_aerodactyl', 'leste', 1): (1.01, -1, -3),
    ('mega_aerodactyl', 'oeste', 2): (1.06, 3, 19), ('mega_aerodactyl', 'leste', 2): (1.06, -3, 19),
}
# De frente o Aerodactyl veio menor que nas outras direções e encolhia ao virar.
TURN = {('mega_aerodactyl', 'sul'): 1.17}


def clear(image, least, white):
    """Apaga manchas de branco puro e a borda clara em volta delas."""
    a = np.array(image)
    low = a[..., :3].min(2).astype(int)
    marks, n = label((a[..., 3] > 120) & (low >= 236))
    for i in range(1, n + 1):
        spot = marks == i
        if spot.sum() >= least and low[spot].mean() >= white:
            for light in (205, 205, 150):
                spot |= binary_dilation(spot) & (low >= light)
            a[spot] = 0
    return Image.fromarray(a)


def tail(frames, word):
    """Passo B do Charizard X: os pés do passo B, com a cauda do lado em que ela já estava."""
    rest, one, two = (np.array(q) for q in frames)
    if word == 'sul':
        out = one
        out[99:, 30:98] = two[99:, 30:98]
    else:
        out = rest
        out[88:103, 73:92] = two[88:103, 73:92]
        out[103:, 73:92] = 0
    return Image.fromarray(out)


def plume(frames):
    """Pidgeot de costas, asas baixas: sai a segunda pluma, que não existe nos outros quadros."""
    one, out = (np.array(q) for q in frames[1:])
    out[:48, 24:46] = 0
    out[:48, 46:82] = one[:48, 46:82]
    r, g, b = (out[..., c].astype(int) for c in range(3))
    strip = np.zeros(r.shape, bool)
    strip[48:78, 28:48] = True
    pink = binary_dilation(strip & (out[..., 3] > 60) & (r - g > 75) & (b - g > -5), np.ones((3, 3))) & strip
    near = distance_transform_edt(pink, sampling=(3, 1), return_distances=False, return_indices=True)
    return Image.fromarray(out[near[0], near[1]])


def fit(image, k=1, dx=0, dy=0):
    n = round(SRC * k)
    out = Image.new('RGBA', (CELL, CELL))
    if n != SRC:
        a = np.asarray(image).astype(float)         # cor já pesada pela transparência, sem halo
        a[..., :3] *= a[..., 3:] / 255
        a = np.stack([np.asarray(Image.fromarray(a[..., c].astype('f4')).resize((n, n), Image.LANCZOS)) for c in range(4)], 2)
        alpha = a[..., 3:].clip(0, 255)
        image = Image.fromarray(np.concatenate([(a[..., :3] * 255 / np.maximum(alpha, 1)).clip(0, 255), alpha], 2).round().astype('u1'))
    out.paste(image, (PAD + (SRC - n) // 2 + dx, PAD + (SRC - n) // 2 + dy))
    return out


def edges(image):
    return image.getchannel('A').point(lambda v: 255 * (v > 100)).getbbox()


def main(pack):
    folders = sorted(q for q in Path(pack).iterdir() if q.is_dir())
    for folder in folders:
        name = folder.name.split('_', 1)[1]
        sheet = Image.new('RGBA', (CELL * 3, CELL * 4))
        bottoms, box, rise = [], [0, 0], 0
        for row, (view, word) in enumerate(VIEWS.items()):
            frames = []
            for step in ('', '_walk1', '_walk2'):
                im = Image.open(folder / '128x128' / 'transparente' / f'{name}_{word}{step}.png').convert('RGBA')
                assert im.size == (SRC, SRC), im.filename
                frames.append(clear(im, *HOLES[name]) if name in HOLES else im)
            if name == 'mega_charizard_x' and word in ('sul', 'norte'):
                frames[2] = tail(frames, word)
            if name == 'mega_pidgeot' and word == 'norte':
                frames[2] = plume(frames)
            x0, y0, x1, y1 = edges(frames[0])
            box = [max(box[0], x1 - x0), max(box[1], y1 - y0)]
            turn = TURN.get((name, word), 1)
            cells = []
            for i, im in enumerate(frames):
                k, dx, dy = FIT.get((name, word, i), (1, 0, 0))
                cells.append(fit(im, k * turn, round(dx * turn), round(dy * turn)))
            bottom = edges(cells[0])[3]
            for i, im in enumerate(cells):
                x0, y0, x1, y1 = edges(im)
                assert min(x0, y0) > 0 and max(x1, y1) < CELL, (name, word, i, edges(im))
                rise = max(rise, bottom - y0)
                sheet.paste(im, (i * CELL, row * CELL))
            bottoms.append(bottom)
        out = ROOT / 'assets' / 'sprites' / name
        out.mkdir(parents=True, exist_ok=True)
        sheet.save(out / 'sheet.png', optimize=True)
        meta = dict(id=name, layout='cardinal', cell_size=[CELL, CELL], display_size=CELL, pixel_step=1, hovering=name in HOVER,
                    winged=False, views=list(VIEWS), columns=['idle', 'step_a', 'step_b'], box=box, rise=rise, bottoms=bottoms)
        (out / 'meta.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        print(name, box, rise, bottoms)
    print(len(folders), 'formas')


if __name__ == '__main__':
    main(sys.argv[1])
