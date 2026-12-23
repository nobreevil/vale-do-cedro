"""Monta assets/sprites/<id>/actions.png com as poses de luta desenhadas pelo usuário.

Uso: python tools/art/bake_ataques.py PASTA_DO_PACOTE
O pacote traz <id>_frente, <id>_costas e <id>_lado (para a direita), cada um com quatro poses:
preparar, golpe de corpo, soltar o poder e levar pancada. Os desenhos são os do pacote. O programa só:
- tira o fundo liso, inclusive o preso entre as partes do corpo;
- põe cada imagem no tamanho do desenho parado (SCALE), com os pés na mesma base;
- espelha o perfil para a esquerda e as poses de costas em que a cauda trocava de lado (FLIP).
Precisa de Pillow, NumPy e SciPy.
"""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label

ROOT = Path(__file__).resolve().parents[2]
ACTS = ('ready', 'hit', 'cast', 'hurt')
VIEWS = ('south', 'north', 'west', 'east')
FILES = dict(south='frente', north='costas', east='lado', west='lado')
CELL, SHARP = (112, 84), 3      # unidades do quadro e pontos por unidade
FLOOR = 78                      # linha dos pés
BACK = dict(bulbasaur=(0, 0, 255))
# Unidades da folha parada por ponto do pacote, vezes mil, em cada direção.
SCALE = dict(
    pikachu=dict(frente=71, costas=76, lado=72),
    charmander=dict(frente=74, costas=78, lado=77),
    squirtle=dict(frente=71, costas=78, lado=74),
    bulbasaur=dict(frente=80, costas=78, lado=82),
)
FLIP = {('charmander', 'north', a) for a in ('ready', 'hit', 'cast')} | {('pikachu', 'north', 'hit')}
# Por onde sai o poder na pose de soltar, em unidades a partir do meio e dos pés.
MOUTH = dict(
    pikachu=dict(south=(0, -36), north=(0, -40), east=(10, -38)),
    charmander=dict(south=(-7, -40), north=(-4, -48), east=(16, -42)),
    squirtle=dict(south=(-4, -36), north=(0, -46), east=(14, -38)),
    bulbasaur=dict(south=(-6, -20), north=(6, -34), east=(18, -20)),
)
# O corpo veio mais pálido que o do desenho parado: cada cor volta à média dele.
TONE = ('bulbasaur',)


def cutout(im, back):
    """Tira o fundo e a mistura dele na borda do desenho."""
    rgb = np.asarray(im.convert('RGB')).astype(float)
    if back == (0, 0, 255):
        excess = rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1])
    else:
        excess = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    bg = excess > 150
    edge = binary_dilation(bg, iterations=4) & ~bg
    mix = np.where(edge, np.clip((excess - 14) / 241, 0, 1), 0)
    alpha = np.where(bg, 0, 1 - mix)
    clean = (rgb - mix[..., None] * np.array(back)) / np.maximum(.05, 1 - mix)[..., None]
    out = np.dstack([np.clip(clean, 0, 255), alpha * 255]).round().astype(np.uint8)
    # Só a figura: pontos soltos do fundo saem.
    parts, n = label(out[..., 3] > 60)
    size = np.bincount(parts.ravel())
    out[(size[parts] < 400) & (parts > 0)] = 0
    out[parts == 0] = 0
    return Image.fromarray(out)


def shades(a):
    """Peso de cada ponto como folha e como pele, fora contorno, olhos e garras."""
    r, g, b = (a[..., i].astype(float) for i in range(3))
    body = (a[..., 3] > 200) & (g > r * 1.15) & (g > 60)
    leaf = np.clip((g / np.maximum(b, 1) - 1.15) / .3, 0, 1)
    return leaf * body, (1 - leaf) * body


def toned(im, name, view):
    """Iguala a cor média das folhas e da pele às do desenho parado, sem mudar o traço."""
    sheet = Image.open(ROOT / f'assets/detail/sprites/{name}/sheet.png').convert('RGBA')
    row = VIEWS.index(view) * 128
    rest, a = np.asarray(sheet.crop((0, row, 128, row + 128))), np.asarray(im)
    out = a.astype(float)
    for mine, theirs in zip(shades(a), shades(rest)):
        gain = (rest[..., :3] * theirs[..., None]).sum((0, 1)) / theirs.sum() / ((a[..., :3] * mine[..., None]).sum((0, 1)) / mine.sum())
        out[..., :3] *= 1 + (gain - 1) * mine[..., None]
    return Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8))


def poses(folder, name, view):
    im = Image.open(folder / f'{name}_{FILES[view]}.png')
    w, h = im.width // 2, im.height // 2
    for i, act in enumerate(ACTS):
        x, y = i % 2 * w, i // 2 * h
        cut = cutout(im.crop((x, y, x + w, y + h)), BACK.get(name, (255, 0, 255)))
        yield act, toned(cut, name, view) if name in TONE else cut


def bake(folder, name):
    cw, ch = CELL[0] * SHARP, CELL[1] * SHARP
    sheet = Image.new('RGBA', (cw * 4, ch * 4))
    for row, view in enumerate(VIEWS):
        for col, (act, im) in enumerate(poses(folder, name, view)):
            if (view == 'west') != ((name, view, act) in FLIP):
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            k = SCALE[name][FILES[view]] / 1000 * SHARP
            im = im.crop(im.getchannel('A').point(lambda a: 255 * (a > 60)).getbbox())
            im = im.convert('RGBa').resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).convert('RGBA')
            # O meio do quadro fica no meio do corpo, sem contar a cauda.
            x = cw // 2 - middle(im)
            y = FLOOR * SHARP - im.height
            if x < 3 or y < 3 or x + im.width > cw - 3:
                raise SystemExit(f'{name} {view} {act} não cabe: {x} {y} {im.size}')
            sheet.alpha_composite(im, (col * cw + x, row * ch + y))
    out = ROOT / 'assets/sprites' / name
    sheet.save(out / 'actions.png', optimize=True)
    (out / 'actions.json').write_text(json.dumps(dict(cell=CELL, sharp=SHARP, floor=FLOOR, acts=ACTS, views=VIEWS,
                                                      mouth=mouths(name))) + '\n')


def mouths(name):
    m = dict(MOUTH[name])
    m['west'] = (-m['east'][0], m['east'][1])
    return m


def middle(im):
    """Centro do tronco: a coluna que parte ao meio a massa do corpo."""
    mass = (np.asarray(im)[..., 3] > 120).sum(axis=0).cumsum()
    return int(np.searchsorted(mass, mass[-1] / 2))


if __name__ == '__main__':
    for name in ('pikachu', 'charmander', 'squirtle', 'bulbasaur'):
        bake(Path(sys.argv[1]), name)
