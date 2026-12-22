"""Viridian moderna: recorta o pacote do usuário para `assets/maps/vale/viridian`.

Uso: python tools/art/bake_viridian.py PASTA_DO_PACOTE
Cada peça sai com o número usado em `vale.sprite`, no dobro da largura de jogo
(WIDTH). O fundo magenta some sem deixar borda rosa, e o brilho dos letreiros
continua macio. Os desenhos são do usuário: não edite os PNG à mão.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/maps/vale/viridian'
# arquivo: [(número, largura em unidades do jogo)], na ordem de leitura da folha
SHEETS = {
    'posto': [(230, 336)], 'oficina': [(231, 344)], 'dojo': [(232, 330)], 'mel': [(233, 290)], 'hotel': [(234, 272)], 'estufa': [(235, 334)],
    'rua': [(236, 46), (237, 84), (238, 88), (239, 52), (240, 56), (241, 62), (242, 56), (243, 88), (244, 82), (245, 90), (246, 92), (247, 30)],
    'arvores': [(250, 124), (251, 124), (252, 58), (253, 124), (254, 104), (255, 72), (256, 74), (257, 74)],
    'praca': [(258, 330)],
}
GRID = {'rua': (4, 3), 'arvores': (4, 2)}
KEY = np.array((255., 0, 255.))


def cutout(rgb):
    """Transparência pela quantidade de magenta, só no que encosta no fundo."""
    a = rgb.astype(float)
    pink = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    # Vãos pequenos ficaram com o magenta na sombra: contam como fundo também.
    shade = (pink > 74) & (a[..., 1] < .4 * np.minimum(a[..., 0], a[..., 2])) & (abs(a[..., 0] - a[..., 2]) < 70)
    back = (pink > 190) | shade
    near = nd.binary_propagation(back, mask=pink > 26) | nd.binary_dilation(back, iterations=2)
    alpha = np.where(near, 1 - np.clip((pink - 8) / 222, 0, 1), 1.)
    alpha[(alpha < .05) | shade & near] = 0
    solid = np.maximum(alpha, .05)[..., None]
    clean = np.clip((a - (1 - alpha[..., None]) * KEY) / solid, 0, 255)
    # O que sobrou de rosa na borda vira a cor do próprio traço.
    spill = np.maximum(0, np.minimum(clean[..., 0], clean[..., 2]) - clean[..., 1] - 6) * near
    clean[..., 0] -= spill
    clean[..., 2] -= spill
    return clean, alpha


def clear_glass(rgb, below):
    """O vidro da estufa e do terraço refletiu o fundo da folha: volta ao azul claro do restante."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    tint = (np.minimum(r, b) > g + 5) & (b > 135) & (rgb.min(2) > 74) & (abs(r - b) < 60)
    tint[below:] = False
    rgb[tint] = np.stack([g * .93, np.minimum(255, g * 1.06), np.minimum(255, g * 1.1)], -1)[tint]


def save(rgb, alpha, index, width):
    ys, xs = np.nonzero(alpha > .2)
    box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgb, alpha = rgb[box], alpha[box]
    flat = np.dstack([rgb * alpha[..., None], alpha * 255]).round().astype(np.uint8)
    w = width * 2
    size = (w, round(w * alpha.shape[0] / alpha.shape[1]))
    out = np.asarray(Image.fromarray(flat, 'RGBA').resize(size, Image.Resampling.BOX if flat.shape[1] > 3 * w else Image.Resampling.LANCZOS), float)
    a = out[..., 3:] / 255
    color = np.where(a > 0, out[..., :3] / np.maximum(a, .01), 0).clip(0, 255)
    im = Image.fromarray(color.round().astype(np.uint8)).filter(ImageFilter.UnsharpMask(.8, 55, 1))
    im.putalpha(Image.fromarray((np.clip((a[..., 0] - .06) / .86, 0, 1) * 255).round().astype(np.uint8)))
    im.save(OUT / f'{index}.png', optimize=True)
    print(index, im.size)


def main(folder):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, items in SHEETS.items():
        rgb = np.asarray(Image.open(folder / f'{name}.png').convert('RGB'))
        clean, alpha = cutout(rgb)
        if name in ('estufa', 'hotel'):
            clear_glass(clean, 1190 if name == 'estufa' else 700)
        if name not in GRID:
            save(clean, alpha, *items[0])
            continue
        cols, rows = GRID[name]
        # Cada peça é o conjunto de manchas com centro na sua casa da folha.
        marks, n = nd.label(nd.binary_dilation(alpha > .2, iterations=6))
        middle = nd.center_of_mass(marks > 0, marks, range(1, n + 1))
        h, w = alpha.shape
        tops = np.linspace(0, h, rows + 1)
        for k, (index, width) in enumerate(items):
            mine = [i + 1 for i, (y, x) in enumerate(middle) if int(x * cols / w) == k % cols and np.searchsorted(tops, y) - 1 == k // cols]
            save(clean, alpha * np.isin(marks, mine), index, width)
    # Calçada: 12 lajotas por lado, no passo do chão pintado (32 pontos por casa).
    tile = Image.open(folder / 'calcada.png').convert('RGB').resize((384, 384), Image.Resampling.LANCZOS)
    tile.save(OUT / 'calcada.png', optimize=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
