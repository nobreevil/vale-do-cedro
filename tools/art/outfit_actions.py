"""Quadros de ação do pacote `pack_animacoes_surf_fly_ride_teleport_pxg`.

Cada skin traz montar/voar, surfar (já em cima da prancha) e teleporte nas quatro
direções. O desenho entra como veio: só sai o branco do fundo que sobrou no
recorte. A parte de cada pixel vem do quadro parado da mesma vista.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

import outfit_heroes as heroes

FOLDERS = {'ride': 'ride_fly', 'surf': 'surf', 'warp': 'teleport'}
SIDES = {'s': 'sul', 'n': 'norte', 'w': 'oeste', 'e': 'leste'}
# Restos de fundo: branco puro cercado de escuro (limite do contorno em volta), mais as caixas
# medidas à mão em quem veste branco ou tem pele em volta: (quadro, x0, y0, x1, y1).
RING = {'kirito': 106, 'tanjiro': 92, 'itadori': 92, 'maki': 113, 'nezuko': 60}
SPOTS = {
    'nezuko': [('warp s', 40, 109, 49, 117), ('warp s', 77, 109, 86, 116), ('warp s', 60, 103, 66, 104)],
    'tanjiro': [('warp s', 47, 45, 48, 51), ('warp n', 77, 45, 80, 52), ('warp e', 76, 41, 82, 50), ('warp e', 79, 33, 80, 37)],
    'itadori': [('warp n', 75, 43, 83, 52)],
    'misty': [('surf s', 61, 83, 69, 89), ('surf e', 61, 84, 72, 92), ('surf w', 57, 87, 68, 92), ('warp s', 44, 45, 56, 54),
              ('warp n', 71, 46, 83, 54), ('warp e', 69, 44, 80, 55), ('warp w', 46, 45, 58, 53)],
    'ash': [('surf e', 59, 82, 69, 88), ('surf w', 58, 82, 68, 88), ('warp s', 43, 46, 54, 51), ('warp s', 78, 108, 84, 115),
            ('warp n', 75, 46, 84, 51), ('warp e', 73, 41, 83, 52), ('warp e', 79, 34, 81, 38), ('warp w', 44, 41, 53, 52), ('warp w', 46, 35, 47, 38)],
    'asuna': [('surf e', 64, 90, 71, 94), ('surf w', 56, 90, 63, 93), ('warp e', 77, 40, 84, 49), ('warp e', 80, 32, 81, 35),
              ('warp w', 43, 40, 50, 49), ('warp w', 46, 32, 47, 36)],
    'frieren': [('surf e', 62, 88, 72, 91), ('surf w', 55, 88, 65, 91), ('surf s', 78, 37, 80, 39), ('ride s', 79, 32, 84, 44),
                ('warp e', 81, 41, 86, 47), ('warp w', 42, 41, 47, 47), ('warp s', 38, 108, 49, 118)],
}


def load(pack, folder, name, act, side):
    kind = FOLDERS[act]
    path = pack / folder / f'{kind}_4_direcoes/128x128/transparente/{name}_{kind}_{SIDES[side]}.png'
    return np.array(Image.open(path).convert('RGBA'))


def clean(name, key, a):
    rgb, solid = a[..., :3].astype(int), a[..., 3] > 60
    lo, hi = rgb.min(2), rgb.max(2)
    gone = np.zeros(solid.shape, bool)
    white = solid & (lo > 232) & (hi - lo < 14)
    pale = solid & (lo > 188) & (hi - lo < 26)
    if name in RING:
        labels, n = nd.label(white)
        for i in range(1, n + 1):
            q = labels == i
            near = nd.binary_dilation(q, iterations=2)
            ring = near & ~nd.binary_dilation(q)
            if q.sum() > 2 and solid[near].all() and rgb[q].mean() > 246 and rgb[ring].mean() < RING[name]:
                gone |= nd.binary_dilation(q, iterations=2, mask=pale)
    if name in heroes.FOLDERS and key[:4] != 'ride':
        # Branco puro e fechado: entre as pernas no surf, entre o braço e o rosto no teleporte.
        labels, n = nd.label(solid & (lo > 240) & (hi - lo < 10))
        for i in range(1, n + 1):
            q = labels == i
            y, x = np.nonzero(q)
            y, x = (y.min() + y.max() + 1) / 2, (x.min() + x.max() + 1) / 2
            here = 80 < y < 97 and 48 < x < 77 if key[:4] == 'surf' else 40 < y < 57 and abs(x - 64) > 8
            here |= (name, key) in (('rukia', 'warp s'), ('rukia', 'warp n')) and y > 95 and abs(x - 64) > 15
            here |= name == 'nami' and key == 'warp s' and 80 < y < 90 and x > 74
            if here and q.sum() > 8 and rgb[q].mean() > 246 and solid[nd.binary_dilation(q, iterations=2)].all():
                gone |= nd.binary_dilation(q, iterations=2, mask=pale)
    for k, x0, y0, x1, y1 in SPOTS.get(name, ()):
        if k == key:
            box = np.zeros(solid.shape, bool)
            box[y0 - 1:y1 + 2, x0 - 1:x1 + 2] = True
            gone |= pale & box
    if gone.any():
        a = a.copy()
        a[gone] = 0
    return a


def tones(rgb):
    c = rgb.astype(float) / 255
    hi, lo = c.max(-1), c.min(-1)
    d = np.where(hi > lo, hi - lo, 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(hi == r, (g - b) / d % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(hi > lo, h, 0), np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0), hi


def points(a, dx=0, dy=0, legs=1.):
    """Cor e lugar no corpo. `legs` estica o que está abaixo do pescoço de quem está agachado."""
    y, x = np.nonzero(a[..., 3] > 40)
    low = (y - dy).astype(float)
    low = np.where(low > 40, 40 + (low - 40) * legs, low)
    return np.column_stack([a[y, x, :3].astype(float), (x - dx) * 1.1, low * 1.5]), y, x


def head(a):
    """Topo e centro da cabeça, que é a mesma em toda pose."""
    y, x = np.nonzero(a[..., 3] > 90)
    top = y.min()
    return np.median(x[y < top + 26]), top


def marks(name, a, act, still):
    """Número da parte de cada pixel, pelo pixel mais parecido nos quadros parado e andando."""
    known = [(points(base, *head(base)), parts) for base, parts in still]
    sample = np.vstack([q[0] for q, _ in known])
    tag = np.concatenate([parts[q[1], q[2]] for q, parts in known])
    query, y, x = points(a, *head(a), 1.24 if act == 'surf' else 1.)
    far, near = cKDTree(sample).query(query, k=5)
    votes = np.zeros((len(query), 9))
    for k in range(5):
        np.add.at(votes, (np.arange(len(query)), tag[near[:, k]]), 1 / (far[:, k] + 4))
    out = np.zeros(a.shape[:2], np.uint8)
    out[y, x] = votes.argmax(1)
    h, s, v = tones(a[..., :3])
    if act != 'ride':           # água e energia nunca mudam com a roupa
        sea = (h > 168) & (h < (194 if name == 'misty' else 202)) & (s > .16) & (v > .4)
        rows = np.arange(a.shape[0])[:, None]
        if act == 'warp' and name in ('bulma', 'nami'):     # a trança e o bastão têm a cor da energia
            sea &= (nd.binary_dilation(a[..., 3] < 60, iterations=9) & (abs(np.arange(a.shape[1]) - 64) > 24)) | (rows > 104)
        out[sea & ((rows > (62 if act == 'surf' else 40)))] = 0
        if act == 'surf':       # brancos da prancha: colados na água, abaixo dos joelhos
            foam = (s < .16) & (v > .72) & (rows > 84) & (nd.uniform_filter(sea.astype(float), 9) > .22)
            out[foam] = 0
            if name == 'frieren':   # a prancha dela é quase branca, como o vestido
                out[(rows > 84) & (v > .6)] = 0
        labels, n = nd.label(a[..., 3] > 40)            # respingos e faíscas soltas
        body = np.argmax(nd.sum(np.ones_like(labels), labels, range(1, n + 1))) + 1
        out[labels != body] = 0
        if act == 'surf':
            out[(out == 7) & (rows > dict(tanjiro=113, itadori=116, misty=111).get(name, 108))] = 0
        if act == 'surf' and name in heroes.FOLDERS:    # cabelo e enfeite não chegam à prancha
            out[(out == 2) & (rows > 92)] = 0
            if name != 'elizabeth':                     # a meia dela é do grupo dos enfeites
                out[(out == 8) & (rows > 92)] = 0
            if name == 'hinata':
                out[(out == 8) & (rows > 80)] = 0
        if act == 'surf' and name == 'nami':        # contorno da prancha, da cor da calça
            cloth = out == 6
            out[cloth & ~nd.binary_dilation(nd.binary_opening(cloth, np.ones((4, 4))), iterations=2)] = 0
    eyes = np.zeros(out.shape, bool)        # olho só no lugar dos olhos
    (cx, cy), (bx, by) = head(a), head(still[0][0])
    y, x = np.nonzero(still[0][1] == 3)
    eyes[np.clip(y + int(cy - by), 0, 127), np.clip(x + int(cx - bx), 0, 127)] = True
    out[(out == 3) & ~nd.binary_dilation(eyes, iterations=5)] = 0
    for part in range(1, 9):    # ponto solto não é parte
        labels, n = nd.label(out == part, np.ones((3, 3)))
        if n and part != 3:
            size = nd.sum(np.ones_like(labels), labels, range(1, n + 1))
            out[np.isin(labels, np.nonzero(size < 4)[0] + 1)] = 0
    if act != 'ride':           # 9: espuma e energia, que não levam contorno
        pale = (s < .34) & (v > .7) & (rows > (78 if act == 'surf' else 30)) & (a[..., 3] > 0) & (out == 0)
        if act == 'warp':
            pale |= sea & (out == 0)
        wild = pale & nd.binary_dilation(a[..., 3] < 60, iterations=2)
        # Nas pranchas brancas a espuma não pode comer as listras: só avança poucos pixels.
        near_edge = act == 'surf' and name in heroes.FOLDERS
        out[nd.binary_dilation(wild, iterations=3, mask=pale) if near_edge else nd.binary_propagation(wild, mask=pale)] = 9
        out[(labels_of(a) != 1) & (a[..., 3] > 0) & (rows > 30)] = 9
        rest = np.where((out == 9)[..., None], 0, a)        # respingo que a espuma separou do corpo
        labels, n = nd.label(rest[..., 3] > 40)
        size = nd.sum(np.ones_like(labels), labels, range(1, n + 1))
        small = np.nonzero(size < (200 if act == 'surf' else 40))[0] + 1
        out[np.isin(labels, small) & (rows > 78)] = 9
    return out


def labels_of(a):
    """1 no corpo (a maior mancha ligada), outro número no que está solto."""
    labels, n = nd.label(a[..., 3] > 40)
    body = np.argmax(nd.sum(np.ones_like(labels), labels, range(1, n + 1))) + 1
    return np.where(labels == body, 1, 0)


def actions(pack, folder, name, still, resize=lambda act, a, side: a):
    """{(ação, vista): (desenho, partes)}. `still` traz os quadros a pé de cada vista."""
    out = {}
    for act in FOLDERS:
        for side in 'snwe':
            a = resize(act, clean(name, f'{act} {side}', load(pack, folder, name, act, side)), side)
            out[act, side] = a, marks(name, a, act, still[side])
    return out


def modules(pack, out):
    """Prancha sem treinador (sul, norte, oeste, leste) e os quatro quadros do teleporte."""
    out.mkdir(parents=True, exist_ok=True)
    for path, folder, names in (
            ('prancha.png', '00_prancha_surf_modular', [f'surfboard_pxg_{SIDES[k]}' for k in 'snwe']),
            ('teleporte.png', '00_efeito_teleporte_modular', [f'teleport_fx_{k}' for k in ('f1_inicio', 'f2_feixe', 'f3_pico', 'f4_saida')])):
        sheet = np.hstack([np.array(Image.open(pack / folder / '128x128/transparente' / f'{q}.png').convert('RGBA')) for q in names])
        Image.fromarray(sheet).save(out / path, optimize=True)
