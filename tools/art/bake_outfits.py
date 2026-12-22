"""Importa os pacotes de skins (quadros de 128 px) para assets/outfits.

    python tools/art/bake_outfits.py PASTA_DAS_SKINS PASTA_DAS_ACOES [--conferir SAIDA.png]

PASTA_DAS_SKINS reúne as duas partes: 01_luffy a 22_ash. As regras das 13 primeiras estão em `outfit_heroes.py`.

Limpa restos de fundo, corrige quadros incoerentes, monta os que o pacote não traz (meia
passada e piscada) e separa cada parte que pode mudar de cor. Montar, voar, surfar e
teleporte vêm prontos do segundo pacote (`outfit_actions.py`). `sheet.png` guarda o
desenho e `parts.png` o número da parte.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import outfit_heroes as heroes
from outfit_actions import actions, load as load_action, modules

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/outfits'
SIZE = 128
CAP, HAIR, EYE, SKIN, TOP, BOTTOM, SHOE, EXTRA = range(1, 9)
A, B, C, D = '01_parado_4_direcoes', '03_andando_frente_costas', '04_andando_lados', '02_acoes_e_portrait'
SOURCES = {
    's': (A, 'sul_parado'), 'sa': (B, 'sul_passo1'), 'sb': (B, 'sul_passo2'),
    'n': (A, 'norte_parado'), 'na': (B, 'norte_passo1'), 'nb': (B, 'norte_passo2'),
    'e': (A, 'leste_parado'), 'ea': (C, 'leste_passo1'), 'eb': (C, 'leste_passo2'),
    'w': (A, 'oeste_parado'), 'wa': (C, 'oeste_passo1'), 'wb': (C, 'oeste_passo2'),
    'seat': (D, 'montaria_surf'), 'throw': (D, 'lancar_pokebola'),
}
FOLDERS = {'kirito': '14_kirito', 'asuna': '15_asuna', 'nezuko': '16_nezuko', 'tanjiro': '17_tanjiro', 'maki': '18_maki',
           'itadori': '19_itadori', 'frieren': '20_frieren', 'misty': '21_misty', 'ash': '22_ash', **heroes.FOLDERS}


def load(pack, name, key):
    file = SOURCES[key][1]          # o número das pastas muda de uma personagem para outra
    path = next((pack / FOLDERS[name]).glob(f'*/128x128/transparente/{file}.png'))
    return np.array(Image.open(path).convert('RGBA'))


def hsv(a):
    c = a[..., :3].astype(float) / 255
    hi, lo = c.max(2), c.min(2)
    d = np.where(hi > lo, hi - lo, 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(hi == r, (g - b) / d % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    h = np.where(hi > lo, h, 0)
    return h, np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0), hi


def flesh(a):
    h, s, v = hsv(a)
    return (h > 8) & (h < 38) & (s > .14) & (s < .62) & (v > .62) & (a[..., 3] > 90)


# ----- limpeza -------------------------------------------------------------------
# Brancos que são mesmo da roupa ficam: só sai o que está cercado por contorno, sem pele em volta.
KEEP = {'asuna', 'frieren', 'ash', 'tanjiro', *heroes.FOLDERS}
HOLES = {
    **heroes.HOLES,
    # restos que a regra geral não alcança: (quadro, x0, y0, x1, y1)
    'frieren': [('s', 78, 25, 87, 46), ('sa', 78, 25, 87, 46), ('sb', 78, 25, 87, 46), ('throw', 44, 78, 54, 90)],
    'itadori': [('seat', 34, 62, 43, 78)],
    'asuna': [('throw', 74, 47, 84, 68)],
    'kirito': [('seat', 73, 64, 84, 76)],
}


def clean(name, key, a):
    h, s, v = hsv(a)
    solid = a[..., 3] > 60
    pale = solid & (a[..., :3].min(2) > 196) & (s < .12)
    gone = np.zeros(solid.shape, bool)
    if name not in KEEP:
        labels, n = nd.label(pale)
        skin = flesh(a)
        for i in range(1, n + 1):
            q = labels == i
            ring = nd.binary_dilation(q, iterations=2) & ~q & solid
            y, x = np.nonzero(q)
            if y.mean() < 42 and key[0] != 'n' and name != 'nezuko' and y.mean() > 24 and not (name == 'maki' and (x.mean() < 58 or x.mean() > 90)):
                continue            # branco dos olhos e óculos
            if name == 'nezuko' and y.mean() > 58 and (key[0] in 'ew' or abs(x.mean() - 64) < 19):
                continue            # faixa quadriculada do quimono
            if (a[..., :3].min(2)[q].max() > 232 and len(y) > 2 and skin[ring].mean() < .16 and y.mean() < 100
                    and v[ring].mean() < .62 and y.mean() > 30):
                gone |= q
    for k, x0, y0, x1, y1 in HOLES.get(name, ()):
        if k == key:
            box = np.zeros(solid.shape, bool)
            box[y0:y1, x0:x1] = True
            gone |= box & pale & (a[..., :3].min(2) > 215)
    if gone.any():      # a borda clara do recorte sai junto
        rim = nd.binary_dilation(gone, iterations=1) & ~gone & solid & (v > .5) & (s < .22)
        a = a.copy()
        a[..., 3][gone | rim] = 0
    if key == 'throw' and name in ('asuna', 'ash'):     # a bola na mão apareceria em toda ordem de golpe
        y, x = np.mgrid[:SIZE, :SIZE]
        cx, cy = {'asuna': (100, 45), 'ash': (97, 47)}[name]
        ball = np.hypot(x - cx, y - cy) < 11
        hand = flesh(a) | (near(h, 85, 165) & (s > .25))
        a = a.copy()
        a[..., 3][ball & ~hand & (x > cx - 7)] = 0
    if key == 'throw' and name not in heroes.FOLDERS:  # a Pokébola solta é desenhada pelo jogo
        labels, n = nd.label(a[..., 3] > 40, np.ones((3, 3)))
        big = np.argmax(nd.sum(np.ones_like(labels), labels, range(1, n + 1))) + 1
        a = a.copy()
        a[labels != big] = 0
        if name == 'maki':
            a[:, :30] = 0
    return a


def frames(pack, name, moves=None):
    """Quadros limpos e coerentes entre si."""
    if name in heroes.FOLDERS:
        f = {k: clean(name, k, heroes.fit(name, k, load(pack, name, k))) for k in SOURCES if k != 'seat'}
        ride = heroes.action(name, 'ride', load_action(moves, FOLDERS[name], name, 'ride', 'n'), 'n')
        return heroes.settle(name, f, ride)
    f = {k: clean(name, k, load(pack, name, k)) for k in SOURCES}
    if name == 'ash':
        # A mochila existia de costas e numa passada só; passa a existir em todos os perfis.
        h, s, v = hsv(f['eb'])
        y, x = np.mgrid[:SIZE, :SIZE]
        bag = (x < 62) & (y > 50) & (y < 92) & (f['eb'][..., 3] > 40) & ~flesh(f['eb'])
        bag &= nd.binary_dilation((near(h, 85, 165) & (s > .2)) | (near(h, 30, 50) & (s > .5)), iterations=2)
        for k in ('e', 'ea'):
            q = f[k]
            spare = bag & (q[..., 3] < 200)
            q[spare] = f['eb'][spare]
        # As duas luvas aparecem em toda passada de costas.
        for k in ('na', 'nb'):
            f[k][:87] = f['n'][:87]
    if name == 'frieren':
        # A ponta do cajado some atrás do corpo em todos os perfis, como no repouso.
        f['eb'], f['wa'] = f['ea'], f['wb']
    if name in ('ash', 'misty', 'itadori', 'maki'):
        for k in 'e', 'ea', 'eb':       # o pacote repetia a mesma passada para o oeste
            f['w' + k[1:]] = f[k][:, ::-1].copy()
    elif name != 'tanjiro':
        f['eb'], f['wb'] = f['ea'], f['wa']
    return f


# ----- partes ----------------------------------------------------------------------
def boxes(name, key):
    """Caixas dos olhos em cada quadro."""
    e = EYES[name]
    if key in ('eb', 'wb') and name in heroes.FOLDERS:
        key = key[0] + 'a'
    if key in e and len(key) == 2:
        return e[key]
    if key in ('s', 'sa', 'sb'):
        return e['s']
    if key in ('e', 'ea', 'eb'):
        return e['e']
    if key in ('w', 'wa', 'wb') and 'w' in e:
        return e['w']
    if key in ('w', 'wa', 'wb'):
        return [(128 - x1, y0, 128 - x0, y1) for x0, y0, x1, y1 in e['e']]
    return e.get(key, ())


EYES = {
    **heroes.EYES,
    'kirito': dict(s=[(52, 30, 59, 36), (65, 30, 72, 36)], e=[(70, 29, 76, 36)], w=[(50, 29, 56, 36)], seat=[(65, 31, 71, 38), (78, 31, 83, 37)], throw=[(57, 30, 62, 37), (67, 30, 73, 37)]),
    'asuna': dict(s=[(52, 30, 59, 35), (67, 30, 74, 35)], e=[(76, 29, 82, 36)], w=[(46, 29, 52, 36)], seat=[(64, 30, 70, 37), (75, 30, 81, 37)], throw=[(62, 30, 69, 36), (74, 30, 80, 37)]),
    'nezuko': dict(s=[(53, 30, 60, 38), (68, 30, 75, 38)], e=[(75, 30, 82, 38)], w=[(46, 30, 53, 38)], seat=[(60, 30, 67, 38), (74, 30, 81, 38)], throw=[(59, 30, 66, 38), (72, 30, 79, 38)]),
    'tanjiro': dict(s=[(53, 33, 60, 39), (67, 33, 74, 39)], e=[(70, 31, 76, 38)], w=[(48, 32, 54, 38)], seat=[(64, 32, 71, 39), (78, 32, 84, 38)], throw=[(55, 33, 62, 39), (68, 33, 74, 39)]),
    'maki': dict(s=[(55, 34, 62, 39), (67, 34, 74, 39)], e=[(78, 33, 83, 39)], seat=[(60, 34, 67, 39), (73, 34, 80, 39)], throw=[(59, 34, 67, 39), (73, 34, 80, 39)]),
    'itadori': dict(s=[(54, 32, 60, 38), (67, 32, 74, 38)], e=[(70, 31, 76, 38)], seat=[(58, 32, 62, 38), (70, 32, 75, 38)], throw=[(60, 32, 67, 38), (74, 32, 81, 38)]),
    'frieren': dict(s=[(46, 30, 54, 36), (60, 30, 68, 36)], e=[(85, 29, 91, 37)], seat=[(49, 29, 57, 36), (62, 29, 70, 36)], throw=[(60, 37, 69, 44), (74, 37, 81, 44)]),
    'misty': dict(s=[(46, 31, 54, 40), (60, 31, 68, 40)], e=[(75, 31, 82, 40)], seat=[(48, 31, 56, 40), (62, 31, 70, 40)], throw=[(44, 31, 52, 40), (58, 31, 66, 40)]),
    'ash': dict(s=[(53, 30, 59, 38), (66, 30, 73, 38)], e=[(69, 30, 75, 37)], seat=[(55, 31, 59, 38), (67, 31, 72, 38)], throw=[(60, 31, 66, 38), (73, 31, 78, 38)]),
}


def near(h, a, b):
    return (h >= a) & (h <= b) if a <= b else (h >= a) | (h <= b)


# Espadas e cajados não mudam de cor com a roupa: (quadros, x0, y0, x1, y1, raio).
THINGS = {
    **heroes.THINGS,
    'kirito': [('s sa sb', 37, 34, 49, 46, 4), ('s sa sb', 83, 88, 94, 100, 4), ('n na nb', 90, 33, 38, 99, 4.6),
               ('e ea eb', 41, 35, 52, 57, 5), ('w wa wb', 87, 35, 76, 57, 5), ('seat', 36, 33, 46, 52, 4.5), ('seat', 45, 69, 20, 94, 4),
               ('throw', 29, 33, 42, 54, 4.5), ('throw', 41, 68, 14, 90, 4)],
    'asuna': [('s sa sb', 72, 68, 92, 111, 3), ('n na nb', 53, 74, 36, 112, 3), ('e ea eb', 89, 64, 35, 104, 3),
              ('w wa wb', 51, 67, 94, 107, 3), ('seat', 102, 68, 24, 90, 3), ('throw', 95, 68, 18, 93, 3)],
    'frieren': [('s sa sb', 24, 103, 45, 82, 4), ('s sa sb', 74, 52, 90, 34, 3.4), ('s sa sb', 92, 32, 104, 24, 11), ('n na nb', 28, 22, 104, 105, 3), ('n na nb', 28, 22, 40, 34, 9),
                ('e ea eb', 32, 18, 62, 64, 4), ('w wa wb', 96, 18, 66, 64, 4), ('seat', 24, 118, 100, 62, 3), ('seat', 92, 66, 122, 46, 11),
                ('throw', 14, 56, 66, 112, 3), ('throw', 6, 46, 18, 60, 10)],
    'tanjiro': [('s sa sb', 80, 82, 92, 106, 3), ('n na nb', 52, 80, 38, 108, 3), ('seat throw', 14, 100, 44, 78, 3), ('e ea eb', 38, 104, 52, 90, 3)],
}


def things(name, key):
    y, x = np.mgrid[:SIZE, :SIZE]
    out = np.zeros((SIZE, SIZE), bool)
    for keys, x0, y0, x1, y1, r in THINGS.get(name, ()):
        if key in keys.split():
            dx, dy = x1 - x0, y1 - y0
            k = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            out |= np.hypot(x - x0 - k * dx, y - y0 - k * dy) <= r
    return out


def segment(name, key, a):
    h, s, v = hsv(a)
    y, x = np.mgrid[:SIZE, :SIZE]
    solid = (a[..., 3] > 40) & ~(things(name, key) & ~flesh(a) & ~(near(h, 14, 34) & (s > .45) & (y < 82) if name == 'asuna' else np.zeros(a.shape[:2], bool)))
    out = np.zeros((SIZE, SIZE), np.uint8)
    side = key[0] in 'ew'
    if key[0] == 'w':                       # as regras de lado olham para a direita
        x = SIZE - 1 - x
    act = key in ('seat', 'throw')
    skin = flesh(a)
    dark = v < .42
    grey = s < .3

    def put(part, where, over=False):
        out[solid & where & (True if over else out == 0)] = part

    front = key[0] == 's' and key != 'seat'
    if name in heroes.FOLDERS:
        heroes.parts(name, key, h, s, v, x, y, skin, put)
    elif name == 'kirito':
        put(SKIN, skin)
        put(HAIR, (y < 46) & (v < .55) & grey & ((y < 41) | ((key[0] == 'n') & (abs(x - 64) < 14))))
        put(SHOE, (y > 110) & (v < .5))
        if front:
            put(BOTTOM, (y > 84) & (abs(x - 64) < 13) & (v < .3))
        put(BOTTOM, side & (len(key) > 1) & (y > 88) & (x > 66) & (v < .27))
        put(BOTTOM, act & (y > (84 if key == 'seat' else 80)) & (x > (62 if key == 'seat' else 50)) & (x < (100 if key == 'seat' else 76)) & (v < .27))
        put(TOP, (y > 40) & (v < .3))
        put(EXTRA, (y > 40) & (v >= .3) & (v < .75) & grey)
    elif name == 'asuna':
        top = near(h, 0, 45) & (s > .2)
        put(HAIR, top & (y < 26))
        put(HAIR, near(h, 0, 45) & (s > .3) & (key[0] == 'n') & (y < 80))
        put(HAIR, near(h, 5, 40) & (s > .5) & (y < 46) & ~((v > .93) & (s < .5)))
        put(HAIR, near(h, 16, 40) & (s > .45) & (y < 82))
        put(SKIN, (skin | (near(h, 8, 34) & (s > .15) & (v > .6))) & ((y < 46) | (y > 76) | (h < 24) | (s < .34)))
        put(HAIR, near(h, 8, 45) & (s > .3) & (y < 76))
        put(BOTTOM, near(h, 345, 12) & (s > .5) & (y > (76 if not act else 74)) & (y < 96))
        put(EXTRA, near(h, 345, 9) & (s > .4) & (y > 42) & ~((y < 66) & (v < .5)))
        put(SHOE, (y > (108 if not act else 104)) & (s < .25) & (v > .35))
        put(TOP, (y > 44) & (s < .22) & (v > .42))
    elif name == 'nezuko':
        put(EXTRA, near(h, 8, 30) & (s > .62) & (y > 40) & (y < 84) & (v > .4))
        put(HAIR, ((y < 74) & (v < .36) & ((s < .26) | (y < 42))) | ((y < 40) & (v < .56) & (s < .3)) | ((key[0] == 'n') & (y < 56) & (v < .5)))
        put(SKIN, skin & ~((y > 80) & (y < 108) & near(h, 335, 14)) & near(h, 9, 38))
        put(SHOE, (y > 113))
        put(BOTTOM, (near(h, 325, 12) & (s > .1) & (s < .62) & (v > .55) & (y > 44)))
        put(TOP, (y > 44) & (y < {'seat': 90, 'throw': 98}.get(key, 107 if key[0] == 'n' else 104)) & (v < .46) & near(h, 330, 30))
    elif name == 'tanjiro':
        put(HAIR, (y < 50) & near(h, 325, 12) & (s > .3) & (v < .62))
        put(SKIN, skin)
        put(TOP, near(h, 135, 185) & (s > .25))
        put(SHOE, (y > (111 if not act else 106)) & (v < .55))
        cloth = (v < .4) & ~(near(h, 60, 300) & (s > .16)) & (y > 46)
        if front:
            put(BOTTOM, cloth & (y > 78) & ((abs(x - 64) < 14) | (y > 98)))
        elif side:
            put(BOTTOM, cloth & ((y > 98) | ((y > 78) & (x > 70))))
        elif act:
            put(BOTTOM, cloth & (y > 74) & (x > (62 if key == 'seat' else 44)))
        else:
            put(BOTTOM, cloth & (y > 100))
        put(EXTRA, cloth & ((front & (abs(x - 64) < 12)) | (side & (x > 66)) | (act & (x > 74) & (x < 88))) & (y < 80))
    elif name == 'maki':
        put(HAIR, near(h, 140, 200) & (s > .2) & (y < 62))
        put(HAIR, near(h, 140, 235) & (s > .2) & (y < 58) & (abs(x - 64) > (20 if not side else 8)) & ((x < 56) | front | act) & ~(act & (y > 50)))
        put(SKIN, skin)
        put(SHOE, (y > 106) & near(h, 0, 35) & (v < .55) & (s > .2))
        skirt = {'seat': 78, 'throw': 78}.get(key, 80)
        blue = near(h, 215, 260) & (s > .2) & (v < .6)
        if not act and not side:
            put(TOP, blue & (y < 88) & (y > 60) & (abs(x - 64) > 15))
        put(BOTTOM, blue & (y > skirt) & (y < 98))
        put(EXTRA, (y > 92) & (y < 110) & (v < .34) & (s < .3))
        put(TOP, blue & (y <= skirt) & (y > 40))
    elif name == 'itadori':
        put(HAIR, (y < 34) & near(h, 335, 22) & (s > .15) & (s < .62) & (v > .4) & ~((y > 25) & near(h, 14, 40) & (v > .85)))
        put(SKIN, skin & (y > 24))
        put(SHOE, (y > (106 if not act else 100)) & near(h, 345, 14) & (s > .4))
        put(EXTRA, near(h, 345, 14) & (s > .5) & (y > 36))
        waist = {'seat': 82, 'throw': 82}.get(key, 84)
        blue = near(h, 215, 265) & (s > .15) & (v < .62)
        put(BOTTOM, blue & (y > waist))
        put(TOP, blue & (y > 40))
    elif name == 'frieren':
        put(SKIN, skin & (s > .16) & ~((y > 45) & (s > .42)))
        put(EXTRA, near(h, 28, 52) & (s > .42) & (y > 38) & ~((key == 's') & (x > 80)))
        hair = near(h, 225, 285) & (s > .03) & (s < .3) & (v > .42)
        put(HAIR, hair & (y < (46 if key[0] == 'n' else 66)))
        put(HAIR, (y < 40) & (s < .12) & (v > .7) & ~((y > 26) & (abs(x - 57) < 14) & front))
        put(SHOE, (y > 96) & near(h, 8, 40) & (s > .25) & (v < .62))
        put(BOTTOM, (y > 86) & (v < .4) & (s < .35))
        put(TOP, (y > 42) & (s < .2) & (v > .5))
    elif name == 'misty':
        put(HAIR, near(h, 0, 48) & (s > .2) & (y < 25))
        put(HAIR, (key[0] == 'n') & near(h, 0, 45) & (s > .3) & (y < 42) & (abs(x - 64) < 17))
        put(HAIR, near(h, 10, 33) & (s > .62) & (y < 48))
        put(TOP, near(h, 34, 58) & (s > .3) & (y > 46) & (y < 84))
        put(SHOE, (y > (108 if not act else 100)) & (near(h, 345, 16) & (s > .55) | near(h, 40, 60) & (s > .3)))
        put(EXTRA, near(h, 345, 16) & (s > .55) & (y > 44) & (y < 84) & (v < .88))
        put(SKIN, skin | (near(h, 8, 36) & (s > .2) & (s < .62) & (v > .5)))
        put(BOTTOM, near(h, 180, 225) & (s > .12) & (y > 72) & (y < 104))
    elif name == 'ash':
        put(CAP, near(h, 345, 14) & (s > .5) & (y < (28 if not act else 27)))
        put(SKIN, skin & (y > 22))
        put(HAIR, (y > 18) & (y < 50) & (v < .36))
        put(SHOE, (y > (108 if not act else 100)) & near(h, 345, 14) & (s > .45))
        put(EXTRA, near(h, 85, 165) & (s > .25) & (y > 40))
        waist = {'seat': 74, 'throw': 78}.get(key, 80)
        blue = near(h, 195, 230) & (s > .22)
        deep = blue & (s > .56)
        put(TOP, deep & (y > 42) & (y < 86))
        put(BOTTOM, blue & (y > waist) & (y < 118))

    # Olho: só o que não é branco, pele ou cílio dentro da caixa.
    for x0, y0, x1, y1 in boxes(name, key):
        q = np.zeros(solid.shape, bool)
        q[y0:y1, x0:x1] = True
        white = (s < .14) & (v > .74)
        out[q & solid & (out != SKIN) & ~skin] = 0
        iris = q & solid & ~skin & ~white & (v > .16)
        if name in heroes.IRIS:
            low, high, rich = heroes.IRIS[name]
            iris &= near(h, low, high) & (s > rich)
        elif name == 'nezuko':
            iris &= near(h, 270, 345)
        elif name in ('frieren', 'misty'):
            iris &= near(h, 115, 205) & (s > .13)
        elif name == 'asuna':
            iris &= near(h, 0, 40) & (s > .4) & (v < .85) & (v > .3)
        elif name == 'maki':
            iris &= ~(near(h, 335, 12) & (s > .42)) & (v < .62)
        else:
            brown = q & solid & near(h, 0, 32) & (s > .48) & (v < .78) & (name in ('ash', 'itadori', 'tanjiro'))
            iris = (iris & (v < .72)) | brown
            iris[:y0 + 1] = False       # a primeira linha é cílio
        out[iris] = EYE

    # Pontos soltos entram na parte vizinha e a borda escura acompanha o tecido.
    for part in range(1, 9):
        if part == EYE:
            continue
        labels, n = nd.label(out == part)
        if n:
            count = nd.sum(np.ones_like(labels), labels, range(1, n + 1))
            for i in np.nonzero(count < 3)[0]:
                out[labels == i + 1] = 0
    return out


# ----- quadros que o pacote não traz ---------------------------------------------------
def half_step(pair):
    """Meia passada de perfil: as duas pernas a caminho do centro, sem mudar o tamanho dos pés."""
    a, part = pair
    low = a[104:, :, 3] > 60
    cx = int(round(np.nonzero(low)[1].mean()))
    out, mark = a.copy(), part.copy()
    top = 90
    out[top:], mark[top:] = 0, 0
    for y in range(top, SIZE):
        d = int(round(7 * min(1, (y - top) / 20)))
        for x0, x1, move in ((0, cx, d), (cx, SIZE, -d)):
            row, m = a[y, x0:x1], part[y, x0:x1]
            on = row[:, 3] > 30
            xs = np.arange(x0, x1)[on] + move
            out[y, xs], mark[y, xs] = row[on], m[on]
    return out, mark


def shut(name, key, pair):
    """Olhos fechados, para piscar."""
    a, part = pair[0].copy(), pair[1].copy()
    skin = flesh(a)
    face = np.median(a[24:44][skin[24:44]][:, :3], 0).astype(np.uint8)
    for x0, y0, x1, y1 in boxes(name, key):
        h, s, v = hsv(a)
        for y in range(y0, y1):
            for x in range(x0 - 1, x1):
                if a[y, x, 3] < 200 or name == 'maki' and near(h[y, x], 330, 14) and s[y, x] > .4:
                    continue
                if part[y, x] == HAIR:
                    continue
                a[y, x, :3], part[y, x] = face, SKIN
        y = y1 - 2
        a[y, x0:x1 - 1, :3] = (62, 36, 40)
        part[y, x0:x1 - 1] = 0
    return a, part


COLUMNS = ('idle', 'a', 'a_mid', 'b', 'b_mid', 'throw', 'ride', 'surf', 'warp', 'blink')
LEFT = {'nezuko', 'maki', 'itadori', *heroes.LEFT}      # quem joga a Pokébola para a esquerda no pacote


def build(pack, moves, name):
    f = frames(pack, name, moves)
    g = {k: (a, segment(name, k, a)) for k, a in f.items()}
    flip = lambda q: (q[0][:, ::-1].copy(), q[1][:, ::-1].copy())
    east = flip(g['throw']) if name in LEFT else g['throw']
    resize = lambda act, a, side: heroes.action(name, act, a, side)
    acts = actions(moves, FOLDERS[name], name, {d: [g[d], g[d + 'a'], g[d + 'b']] for d in 'snwe'}, resize)
    rows = {}
    for d in 'snwe':
        idle, a, b = g[d], g[d + 'a'], g[d + 'b']
        side = d in 'we'
        knee = name == 'tanjiro' and side
        act = [acts[k, d] for k in ('ride', 'surf', 'warp')]
        rows[d] = [idle, a, half_step(a) if side else idle, b, (b if knee else half_step(b)) if side else idle,
                   {'e': east, 'w': flip(east), 's': g['throw'], 'n': a}[d], *act, shut(name, d, idle) if d != 'n' else idle]
    return [rows[d] for d in 'snwe']


def bake(pack, moves):
    modules(moves, ROOT / 'assets/field_moves')
    for name in FOLDERS:
        grid = build(pack, moves, name)
        sheet = np.vstack([np.hstack([q[0] for q in row]) for row in grid])
        parts = np.vstack([np.hstack([q[1] for q in row]) for row in grid])
        sheet[sheet[..., 3] < 12] = 0
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        Image.fromarray(sheet).save(out / 'sheet.png', optimize=True)
        Image.fromarray(parts).save(out / 'parts.png', optimize=True)


COLORS = np.array([(70, 70, 70), (255, 0, 0), (120, 60, 0), (0, 255, 255), (255, 205, 160), (60, 90, 255), (0, 190, 60), (255, 240, 0), (255, 0, 220)], np.uint8)


def check(pack, path):
    sets = {name: frames(pack, name) for name in FOLDERS}
    keys = list(SOURCES)
    for block in range(3):
        names = list(FOLDERS)[block * 3:block * 3 + 3]
        im = Image.new('RGB', (len(keys) * 142, 6 * 190), (150, 150, 160))
        for r, name in enumerate(names):
            for c, key in enumerate(keys):
                a = sets[name][key]
                part = segment(name, key, a)
                left = 34 if c < 12 else 8
                for k, q in enumerate((a, np.dstack([COLORS[part], a[..., 3]]))):
                    q = Image.fromarray(q).crop((left - 8, 0, left + 68 if c < 12 else 126, 128))
                    q = q.resize((142, round(q.height * 142 / q.width)), 0) if c < 12 else q.resize((142, 154), 0)
                    q = q.resize((q.width * 190 // q.height, 190), 0) if q.height > 190 else q
                    im.paste(q, (c * 142, (r * 2 + k) * 190), q)
        im.save(f'{path}{block}.png')
    im = Image.new('RGB', (5 * 372, 9 * 200), (150, 150, 160))
    for r, name in enumerate(FOLDERS):
        for c, key in enumerate(('s', 'e', 'w', 'seat', 'throw')):
            a = sets[name][key]
            part = segment(name, key, a)
            b = a.copy()
            b[..., :3][part == EYE] = (255, 0, 0)
            x0 = {'s': 40, 'e': 56, 'w': 40, 'seat': 52, 'throw': 48}[key]
            for k, q in enumerate((a, b)):
                q = Image.fromarray(q).crop((x0, 22, x0 + 46, 47)).resize((184, 100), 0)
                im.paste(q, (c * 372 + k * 186, r * 200), q)
            q = Image.fromarray(np.dstack([COLORS[part], a[..., 3]])).crop((x0, 22, x0 + 46, 47)).resize((184, 100), 0)
            im.paste(q, (c * 372, r * 200 + 100), q)
    im.save(f'{path}olhos.png')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', type=Path)
    ap.add_argument('moves', type=Path)
    ap.add_argument('--conferir')
    args = ap.parse_args()
    if args.conferir:
        check(args.pack, args.conferir)
        sys.exit()
    bake(args.pack, args.moves)
