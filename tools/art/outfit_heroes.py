"""Skins do primeiro pacote (`pack_outfits_animes_pxg`, 13 personagens).

Nos sete primeiros o pacote traz cada quadro num tamanho, com a cabeça de quem está
parado até 17% maior que a de quem anda, e algumas peças de roupa mudam entre um quadro
e outro. Aqui todos ficam com a mesma altura, a mesma cabeça e a mesma roupa.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

FOLDERS = {'luffy': '01_luffy', 'zoro': '02_zoro', 'naruto': '03_naruto', 'goku': '04_goku', 'ichigo': '05_ichigo', 'levi': '06_levi',
           'meliodas': '07_meliodas', 'nami': '08_nami', 'hinata': '09_hinata', 'bulma': '10_bulma', 'rukia': '11_rukia',
           'mikasa': '12_mikasa', 'elizabeth': '13_elizabeth'}
SIZE, GROUND = 128, 123
FULL, STRIDE = 118, 116         # altura parado e de perfil com as pernas abertas
# Para cada vista: linha do queixo (na altura final) parado e andando, e quanto o quadro
# andando precisa crescer para a cabeça ficar igual à do parado. A primeira conta é a
# cabeça escolhida, entre as duas.
HEADS = {
    'luffy': (.98, dict(s=(59, 56, 1.35, 1.31), n=(57, 54, 1.49, 1.35), e=(57, 56, 1.03, 1.05), w=(57, 56, 1.09, 1.05))),
    'zoro': (.97, dict(s=(51, 45, 1.37, 1.35), n=(47, 42, 1.49, 1.17), e=(47, 52, 1.07, 1.27), w=(47, 52, .93, 1.15))),
    'naruto': (.93, dict(s=(57, 51, 1.31, 1.17), n=(58, 48, 1.49, 1.49), e=(57, 55, 1.13, 1.03), w=(57, 55, 1.09, 1.13))),
    'goku': (.93, dict(s=(56, 51, 1.21, 1.15), n=(55, 47, 1.31, 1.23), e=(56, 49, 1.31, 1.17), w=(56, 49, 1.09, 1.17))),
    'ichigo': (.94, dict(s=(47, 44, 1.41, 1.27), n=(45, 43, 1.25, 1.21), e=(47, 42, 1.43, 1.43), w=(47, 42, 1.45, 1.33))),
    'levi': (1., dict(s=(45, 47, .93, .93), n=(43, 42, .95, .93), e=(41, 40, 1.35, 1.37), w=(41, 40, 1.19, 1.35))),
    'meliodas': (.94, dict(s=(60, 56, 1.27, 1.21), n=(61, 57, 1.27, 1.21), e=(59, 55, 1.43, 1.39), w=(59, 55, 1.47, 1.47))),
}
# Quanto as ações do outro pacote crescem ou diminuem para a cabeça ser a mesma do mapa.
ACTIONS = {'luffy': 1.13, 'naruto': 1.08, 'ichigo': .93, 'levi': .95, 'meliodas': 1.12}
PIVOT = {'ride': 87, 'surf': 108}


def resized(a, k):
    """Redimensiona sem franja escura e com o contorno firme."""
    m = a.astype(float)
    m[..., :3] *= m[..., 3:] / 255
    n, w = max(1, round(a.shape[0] * k)), max(1, round(a.shape[1] * k))
    q = np.array(Image.fromarray(np.rint(m).astype(np.uint8)).resize((w, n), Image.BICUBIC if k > 1 else Image.LANCZOS)).astype(float)
    q[..., :3] = np.where(q[..., 3:] > 0, q[..., :3] * 255 / np.maximum(q[..., 3:], 1), 0)
    q[..., 3] = (q[..., 3] - 60) * 255 / 130
    q = np.rint(q.clip(0, 255)).astype(np.uint8)
    q[q[..., 3] == 0] = 0
    return q


def bounds(a):
    y, x = np.nonzero(a[..., 3] > 90)
    return x.min(), y.min(), x.max() + 1, y.max() + 1


def middle(a):
    """Centro da cabeça na horizontal."""
    y, x = np.nonzero(a[..., 3] > 90)
    return int(np.median(x[y < y.min() + 30]))


def fit(name, key, a):
    """Quadro na altura comum, com a cabeça do tamanho da personagem."""
    if name not in HEADS:
        return a
    goal, views = HEADS[name]
    a = a.copy()
    a[a[..., 3] < 60] = 0
    x0, y0, x1, y1 = bounds(a)
    tall = y1 - y0
    if key == 'throw':
        return stand(resized(a, THROW[name]), a)
    view, step = key[0], key[1:]
    chin0, chin1, ka, kb = views[view]
    high = FULL if view in 'sn' or not step else STRIDE
    chin = chin1 - (GROUND - high) if step else chin0 - 5
    cut = y0 + round(chin * tall / high)            # linha do queixo no quadro original
    k_head = goal * {'': FULL / tall, 'a': ka, 'b': kb}[step]
    top = (cut - y0) * k_head
    k_body = (high - top) / (y1 - cut)
    cx = middle(a)
    head, body = a[:cut + 1], a[cut - 1:]           # uma linha de sobra dos dois lados fecha o pescoço
    head, body = resized(head, k_head), resized(body, k_body)
    out = np.zeros((SIZE, SIZE, 4), np.uint8)
    line = GROUND - round((y1 - cut) * k_body)
    for q, k, y in ((body, k_body, line - round(k_body)), (head, k_head, line - round(cut * k_head))):
        big = np.zeros((SIZE * 3, SIZE * 3, 4), np.uint8)
        yy, xx = SIZE + y, SIZE + 64 - round(cx * k)
        big[yy:yy + q.shape[0], xx:xx + q.shape[1]] = q
        big = big[SIZE:2 * SIZE, SIZE:2 * SIZE]
        over = big[..., 3] > (0 if q is body else 120)
        out[over] = big[over]
    return out


THROW = {'luffy': 1.2, 'zoro': 1.3, 'naruto': 1.0, 'goku': 1.18, 'ichigo': 1.3, 'levi': 1.2, 'meliodas': 1.05}


def stand(q, a):
    x0, y0, x1, y1 = bounds(q)
    out = np.zeros((SIZE, SIZE, 4), np.uint8)
    big = np.pad(q, ((SIZE, SIZE), (SIZE, SIZE), (0, 0)))
    cx = (x0 + x1) // 2
    out[:] = big[SIZE + y1 - GROUND:SIZE + y1 - GROUND + SIZE, SIZE + cx - 64:SIZE + cx + 64]
    return out


def action(name, act, a, side='s'):
    """Ação do segundo pacote no tamanho da personagem, em volta do ponto de apoio."""
    k = ACTIONS.get(name, 1)
    if name == 'naruto':        # a bandana é azul e a calça laranja, como no mapa
        a = a.copy()
        h, s, v = tones(a)
        y, x = np.mgrid[:SIZE, :SIZE]
        dx = x - 64
        if act == 'warp':       # a mão erguida fica do lado oposto ao das pontas
            tails = {'s': dx > 14, 'w': dx > 14, 'e': dx < -14, 'n': abs(dx) < 12}[side]
        else:
            tails = abs(dx) < 24 if side == 'n' else abs(dx) > 14
        band = (y < 37) | (y < 50) & tails
        dye(a, band & (y > 20) & (a[..., 3] > 60) & (v < .46) & (s < .36), (44, 82, 150), .4)
        if act == 'warp':
            orange_legs(a, 82, 110)
    if name == 'zoro':          # a faixa é verde a pé
        a = a.copy()
        h, s, v = tones(a)
        y, x = np.mgrid[:SIZE, :SIZE]
        sash = ((h < 14) | (h > 335)) & (s > .45) & (v > .25) & (abs(x - 64) < 17) & (y > 68) & (y < 100) & (a[..., 3] > 60)
        dye(a, nd.binary_opening(sash, np.ones((2, 3))), (84, 134, 66), .4)
    if k == 1 or act == 'warp':          # no teleporte ele está de pé, já na altura certa
        return a
    x0, y0, x1, y1 = bounds(a)
    y = PIVOT[act]
    k = min(k, (y - 2) / max(1, y - y0), 61 / max(1, 64 - x0), 61 / max(1, x1 - 64), (125 - y) / max(1, y1 - y) if y1 > y else 9)
    q = resized(a, k)
    big = np.pad(q, ((SIZE, SIZE), (SIZE, SIZE), (0, 0)))
    yy, xx = SIZE + round(y * k) - y, SIZE + round(64 * k) - 64
    return big[yy:yy + SIZE, xx:xx + SIZE].copy()


# ----- roupa igual em todos os quadros --------------------------------------------------
def tones(a):
    c = a[..., :3].astype(float) / 255
    hi, lo = c.max(2), c.min(2)
    d = np.where(hi > lo, hi - lo, 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(hi == r, (g - b) / d % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(hi > lo, h, 0), np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0), hi


def zone(*boxes):
    out = np.zeros((SIZE, SIZE), bool)
    for x0, y0, x1, y1 in boxes:
        out[y0:y1, x0:x1] = True
    return out


def dye(a, where, color, floor=.35):
    """Pinta mantendo a luz do desenho."""
    if where.any():
        light = a[..., :3].astype(float) @ (.3, .59, .11)
        k = light[where] / max(1, np.percentile(light[where], 75))
        a[where, :3] = (np.array(color) * np.clip(k, floor, 1.15)[:, None]).clip(0, 255).astype(np.uint8)


def orange_legs(a, y0, y1):
    """A calça do Naruto é laranja em toda passada, mas veio preta parado e no teleporte."""
    h, s, v = tones(a)
    y = np.arange(SIZE)[:, None]
    cloth = (a[..., 3] > 60) & (y >= y0) & (y < y1) & (v < .5) & (v > .09) & (s < .5)
    dye(a, cloth, (236, 122, 40), .45)


def merge(top, low, cut, low_cut, narrow=1., reach=64):
    """Tronco de um quadro sobre as pernas de outro, esticadas só o que falta."""
    out = top.copy()
    low = low.copy()
    low[:, abs(np.arange(SIZE) - 64) > reach] = 0
    wide = round(SIZE * narrow)
    small = np.array(Image.fromarray(low[low_cut:GROUND + 1]).resize((wide, GROUND + 1 - cut), 0))
    legs = np.zeros((GROUND + 1 - cut, SIZE, 4), np.uint8)
    left = (SIZE - wide) // 2
    legs[:, left:left + wide] = small
    out[cut:] = 0
    out[cut:GROUND + 1] = legs
    return out


def swapped(a, cut):
    """Mesma pose com a outra perna à frente."""
    out = a.copy()
    y, x = np.nonzero(a[cut:cut + 4, :, 3] > 90)
    low = a[cut:, ::-1]
    out[cut:] = np.roll(low, int(round(2 * x.mean())) - SIZE + 1, 1)
    return out


BALLS = {'luffy': (107, 51, 10), 'zoro': (18, 35, 9), 'naruto': (23, 43, 11), 'ichigo': (11, 43, 9), 'levi': (32, 33, 10), 'hinata': (29, 56, 9)}


HANDS = {'luffy': (99, 54), 'zoro': (26, 38), 'naruto': (33, 46), 'ichigo': (20, 46), 'levi': (39, 39), 'hinata': (36, 58)}


def settle(name, f, ride):
    """Corrige os quadros a pé. `ride` é o desenho de montar de costas."""
    y, x = np.mgrid[:SIZE, :SIZE]
    if name in BALLS:
        cx, cy, r = BALLS[name]
        q = f['throw']
        h, s, v = tones(q)
        skin = (h > 12) & (h < 38) & (s > .14) & (s < .62) & (v > .55)
        tint = np.median(q[skin & (y > 26) & (y < 46) & (v > .75)][:, :3], 0)
        q[np.hypot(x - cx, y - cy) < r + 1] = 0
        q[skin & (np.hypot(x - cx, y - cy) < r + 5) & (y < cy)] = 0      # dedos que sobravam
        hx, hy = HANDS[name]                    # a mão que segurava a bola fica fechada
        d = np.hypot(x - hx, (y - hy) * 1.1)
        q[d < 5.6] = (74, 42, 34, 255)
        q[d < 4.6] = (*(tint * .86).astype(int), 255)
        q[(d < 4.6) & (y < hy + 1)] = (*tint.astype(int), 255)
    if name == 'luffy':
        for k, boxes in (('ea', [(30, 56, 47, 78), (81, 62, 98, 78)]), ('wa', [(30, 62, 47, 78), (85, 56, 100, 78)])):
            h, s, v = tones(f[k])
            red = zone(*boxes) & ((h < 14) | (h > 340)) & (s > .55) & (v > .3)
            dye(f[k], red, (240, 178, 126), .5)
    if name == 'naruto':
        f['ea'] = f['eb']
        for k in 'snew':
            orange_legs(f[k], 82, 108)
        for k in 'sn':
            h, s, v = tones(f[k])
            dye(f[k], (abs(x - 64) > 17) & (y > 58) & (y < 90) & (h > 14) & (h < 34) & (s > .7), (62, 62, 70), .3)
        disc = np.hypot(x - 65, y - 65) < 6
        f['n'][disc] = f['na'][disc]
    if name == 'levi':
        f['sb'] = swapped(f['sa'], 90)
        f['na'] = swapped(f['nb'], 90)
        h, s, v = tones(ride)
        crest = zone((54, 60, 75, 88)) & (ride[..., 3] > 90) & ~((h > 80) & (h < 175) & (s > .2))
        rows, cols = np.nonzero(crest)
        if len(rows):
            f['n'][rows - 6, cols] = ride[rows, cols]
    if name == 'ichigo':
        f['s'] = merge(f['sa'], f['s'], 100, 100, .86, 27)
        f['n'] = merge(f['na'], f['n'], 100, 100, .86, 22)
    if name == 'meliodas':
        f['s'] = merge(f['sa'], f['s'], 97, 101)
        f['n'] = merge(f['na'], f['n'], 97, 101)
        for k in ('ea', 'wa'):
            h, s, v = tones(f[k])
            arm = (y > 60) & (y < 79) & (h > 12) & (h < 38) & (s > .2) & (s < .66) & (v > .5) & (abs(x - 64) > 6)
            dye(f[k], arm, (232, 232, 236), .6)
    f['eb'], f['wb'] = f['ea'], f['wa']
    return {k: tidy(name, q) for k, q in f.items()}


# ----- partes que mudam de cor -------------------------------------------------------------
EYES = {
    'luffy': dict(s=[(51, 41, 60, 49), (68, 41, 77, 49)], e=[(64, 40, 72, 47), (77, 39, 83, 46)], w=[(57, 40, 65, 47), (46, 39, 52, 46)],
                  throw=[(63, 33, 72, 41), (75, 33, 82, 41)]),
    'zoro': dict(s=[(55, 33, 62, 38)], e=[(74, 29, 80, 34)], w=[(50, 29, 56, 34)], throw=[(58, 28, 65, 32)]),
    'naruto': dict(s=[(53, 39, 60, 46), (68, 39, 75, 46)], e=[(71, 37, 78, 44)], w=[(52, 37, 59, 44)], throw=[(58, 37, 65, 44), (71, 37, 78, 44)]),
    'goku': dict(s=[(60, 40, 67, 47), (72, 40, 79, 47)], e=[(58, 40, 65, 46), (66, 40, 71, 46)], w=[(63, 40, 70, 46), (57, 40, 62, 46)],
                 throw=[(55, 35, 62, 42), (63, 35, 69, 42)]),
    'ichigo': dict(s=[(59, 32, 66, 37), (71, 32, 78, 37)], e=[(71, 31, 77, 36)], w=[(53, 31, 59, 36)], throw=[(55, 27, 61, 31), (65, 27, 71, 31)]),
    'levi': dict(s=[(55, 30, 62, 34), (69, 30, 76, 34)], e=[(72, 26, 78, 31)], w=[(51, 26, 57, 31)], throw=[(62, 25, 68, 30), (72, 25, 78, 30)]),
    'meliodas': dict(s=[(55, 42, 63, 50), (68, 42, 76, 50)], e=[(72, 38, 78, 46)], w=[(52, 38, 58, 46)], throw=[(61, 33, 68, 41), (72, 33, 79, 41)]),
    'nami': dict(s=[(50, 39, 58, 47), (67, 39, 75, 47)], e=[(74, 35, 81, 44)], w=[(47, 35, 54, 44)], throw=[(55, 39, 63, 47), (70, 39, 78, 47)]),
    'hinata': dict(s=[(52, 31, 60, 38), (67, 31, 76, 38)], e=[(73, 29, 80, 36)], w=[(48, 29, 55, 36)], throw=[(52, 31, 61, 38), (65, 31, 74, 38)]),
    'bulma': dict(s=[(53, 30, 61, 38), (67, 30, 74, 38)], e=[(74, 28, 80, 37)], w=[(48, 28, 54, 37)], throw=[(61, 30, 69, 38), (73, 30, 81, 38)]),
    'rukia': dict(s=[(51, 34, 59, 41), (67, 34, 75, 41)], e=[(72, 29, 79, 36)], w=[(45, 29, 52, 36)], throw=[(57, 34, 65, 41), (72, 34, 81, 41)]),
    'mikasa': dict(s=[(53, 34, 61, 40), (68, 34, 76, 40)], e=[(74, 31, 81, 38)], w=[(47, 31, 54, 38)], throw=[(61, 34, 69, 40), (74, 34, 82, 40)]),
    'elizabeth': dict(s=[(66, 28, 74, 36)], e=[(74, 27, 81, 35)], w=[(47, 27, 54, 35)], throw=[(76, 28, 83, 36)]),
}
# Andando, o rosto muda um pouco de lugar.
for _name, _more in {
    'luffy': dict(sa=[(51, 39, 60, 48), (68, 39, 77, 48)], sb=[(51, 39, 60, 48), (68, 39, 77, 48)], ea=[(67, 39, 75, 47)], wa=[(54, 38, 63, 46)]),
    'zoro': dict(sa=[(54, 35, 62, 39)], sb=[(54, 35, 62, 39)], ea=[(70, 34, 78, 39)], wa=[(51, 34, 59, 39)]),
    'naruto': dict(ea=[(67, 39, 74, 45), (77, 39, 82, 45)], wa=[(56, 39, 63, 45), (48, 39, 53, 45)]),
    'goku': dict(sa=[(60, 43, 67, 48), (69, 43, 76, 48)], sb=[(60, 43, 67, 48), (68, 43, 76, 48)], ea=[(65, 40, 72, 46)], wa=[(60, 40, 67, 46)]),
    'ichigo': dict(ea=[(67, 31, 75, 36)], wa=[(53, 31, 60, 36)]),
    'levi': dict(sa=[(53, 29, 59, 33), (64, 29, 71, 33)], sb=[(53, 29, 59, 33), (64, 29, 71, 33)], ea=[(52, 30, 58, 34), (62, 30, 69, 34)],
                 wa=[(61, 30, 69, 34), (71, 30, 76, 34)]),
    'meliodas': dict(sb=[(54, 40, 62, 48), (68, 40, 75, 48)], ea=[(67, 40, 75, 48), (77, 40, 81, 48)], wa=[(54, 40, 62, 48), (49, 40, 53, 48)]),
    'hinata': dict(ea=[(69, 29, 77, 37)], wa=[(51, 29, 59, 37)]),
    'bulma': dict(ea=[(67, 28, 75, 37)], wa=[(53, 28, 61, 37)]),
    'rukia': dict(ea=[(69, 29, 77, 37)], wa=[(50, 29, 57, 37)]),
    'mikasa': dict(ea=[(72, 31, 79, 38)], wa=[(48, 31, 55, 38)]),
    'elizabeth': dict(ea=[(71, 27, 78, 35)], wa=[(51, 27, 58, 35)]),
}.items():
    EYES[_name].update(_more)
# Restos de fundo branco entre o braço e a cintura e nas pontas do cabelo.
FACES = ('s', 'sa', 'sb', 'n', 'na', 'nb')
HOLES = {
    'nami': [(k, *q) for k in FACES for q in ((43, 76, 50, 90), (78, 76, 84, 90))],
    'bulma': [(k, *q) for k in FACES for q in ((44, 70, 52, 86), (77, 70, 82, 86))],
    'elizabeth': [(k, *q) for k in FACES[:3] for q in ((44, 74, 50, 88), (79, 74, 82, 86))] +
                 [(k, *q) for k in FACES[3:] for q in ((47, 74, 51, 86), (78, 74, 84, 88))],
    'rukia': [(k, *q) for k in FACES[:3] for q in ((46, 48, 53, 54), (76, 48, 82, 54))],
    'mikasa': [(k, 78, 46, 83, 52) for k in FACES[:3]] + [('ea', 40, 38, 48, 46), ('eb', 40, 38, 48, 46), ('wa', 80, 38, 88, 46), ('wb', 80, 38, 88, 46)],
}
# Cor da íris: matiz inicial e final, saturação mínima. Quem não está aqui tem olho escuro.
IRIS = {'naruto': (190, 230, .35), 'meliodas': (100, 175, .3), 'hinata': (235, 320, .06), 'bulma': (190, 230, .35), 'rukia': (235, 290, .2),
        'elizabeth': (180, 220, .25), 'nami': (0, 32, .5)}
# Espadas, bastões e equipamento ficam com a cor de sempre: (quadros, x0, y0, x1, y1, raio).
THINGS = {
    'zoro': [('s sa sb', 32, 58, 46, 74, 8), ('s', 88, 86, 96, 104, 5), ('n na nb', 92, 56, 72, 108, 4), ('e ea', 22, 100, 50, 82, 8), ('e', 66, 72, 84, 60, 6),
             ('ea', 60, 76, 76, 70, 4), ('w wa', 106, 98, 78, 82, 8), ('w', 44, 62, 62, 74, 6), ('wa', 68, 76, 52, 70, 4), ('throw', 92, 66, 124, 86, 10)],
    'ichigo': [('s sa sb', 34, 28, 50, 46, 6), ('s sa sb', 88, 84, 102, 100, 6), ('n na nb', 94, 26, 40, 98, 7), ('e', 38, 28, 50, 58, 7),
               ('ea', 38, 26, 52, 48, 6), ('ea', 32, 96, 42, 72, 5), ('w', 82, 38, 104, 100, 7), ('wa', 90, 26, 76, 48, 6), ('wa', 96, 96, 86, 72, 5),
               ('throw', 34, 18, 56, 36, 6), ('throw', 94, 64, 120, 94, 8)],
    'rukia': [('s sa sb', 69, 70, 94, 104, 4), ('n na nb', 32, 107, 45, 80, 4), ('e ea', 34, 99, 92, 60, 4), ('w wa', 94, 99, 36, 60, 4),
              ('throw', 76, 72, 104, 96, 4)],
    'mikasa': [('s sa sb', 42, 84, 42, 100, 5), ('s sa sb', 86, 84, 86, 100, 5), ('n na nb', 40, 86, 40, 100, 5), ('n na nb', 88, 86, 88, 100, 5),
               ('e ea', 36, 94, 60, 86, 7), ('w wa', 92, 94, 68, 86, 7), ('throw', 50, 84, 50, 100, 5), ('throw', 94, 84, 94, 98, 5)],
}


def parts(name, key, h, s, v, x, y, skin, put):
    """As regras de cor e altura de cada personagem. `x` já vem espelhado para quem olha à esquerda."""
    CAP, HAIR, _, SKIN, TOP, BOTTOM, SHOE, EXTRA = range(1, 9)
    back, side, act = (np.bool_(q) for q in (key[0] == 'n', key[0] in 'ew', key == 'throw'))
    off = abs(x - 64)
    near = lambda a, b: (h >= a) & (h <= b) if a <= b else (h >= a) | (h <= b)
    skin = skin | near(8, 36) & (s > .2) & (s < .68) & (v > .5)
    dark, red = (v < .42) & (s < .45), near(345, 13) & (s > .5) & (v > .28)
    if name == 'luffy':
        band = (y < 40) & red
        put(EXTRA, band)
        brim = (y < (50 if back else 34 if not act else 28)) | (y < 47) & (off > (21 if not side else 19)) & ~act
        put(CAP, near(18, 52) & (s > .3) & brim)
        put(HAIR, (v < .34) & (y < 62))
        put(EXTRA, near(36, 54) & (s > .58) & (y > 72) & (y < 104))
        put(SKIN, skin & (y < 111) & ((y > 34) if not act else True))
        put(TOP, red & (y > 50) & (y < 92))
        put(BOTTOM, near(195, 235) & (s > .25) & (y > 74))
        put(SHOE, (y > 109) & near(15, 48) & (s > .4))
        put(SKIN, skin & (y >= 111))
    elif name == 'zoro':
        put(HAIR, near(70, 160) & (y < (46 if not act else 32)) & ((s < .62) | (v > .4)))
        put(SKIN, skin)
        put(EXTRA, near(75, 128) & (s > .28) & (v > .24) & (y > 66) & (y < 100))
        put(TOP, near(128, 185) & (s > .22) & (y > 38) & (y < 108))
        put(SHOE, (y > (108 if not act else 106)) & (v < .45))
        put(BOTTOM, (y > 78) & (v < .3) & (s < .4))
    elif name == 'naruto':
        put(EXTRA, near(200, 240) & (s > .4) & (y < (66 if back else 56)) & ~((y > 36) & (off < 15) & (v > .5) & (key != 'n')))
        put(HAIR, near(28, 58) & (s > .42) & (y < (58 if back else 38 if not side else 56)) & (y < 60))
        put(SKIN, skin & ~((s > .6) & (y > 58)))
        put(SHOE, (y > 100) & near(195, 245) & (s > .3))
        waist = 86
        coat = near(12, 36) & (s > .6)
        put(TOP, coat & (y > 52) & (y < waist))
        put(BOTTOM, coat & (y >= waist) & (y < 112))
    elif name == 'goku':
        put(HAIR, (v < .3) & (y < (56 if not act else 46)))
        put(EXTRA, near(205, 245) & (s > .4) & (y > 44) & (y < 106))
        put(SHOE, (y > 104) & (v < .45))
        put(SKIN, skin & ~((s > .6) & (h > 14) & (h < 26) & (v > .8) & (y > 52)))
        cloth = near(8, 30) & (s > .62) & (y > 44)
        waist = 80
        put(TOP, cloth & (y < waist))
        put(BOTTOM, cloth & (y >= waist) & (y < 114))
        put(SKIN, skin)
    elif name in ('ichigo', 'rukia'):
        if name == 'ichigo':
            put(HAIR, near(10, 42) & (s > .62) & (y < (46 if not act else 40)))
            put(EXTRA, near(335, 12) & (s > .5) & (y > 36) & (y < 92))
        else:
            put(HAIR, (v < .46) & (s < .4) & (y < (49 if back else 50)) & ((y < 44) | (off > 9) & (off < 24)))
            put(EXTRA, (s < .16) & (v > .55) & (y > 66) & (y < 88) & (off < 24))
        put(SKIN, skin)
        put(SHOE, (y > (111 if not act else 108)) & (s < .3) & (v > .4))
        waist = {'throw': 78}.get(key, 78)
        put(TOP, dark & (y > 40) & (y < waist))
        put(BOTTOM, dark & (y >= waist) & (y < 117) & ((off < 28) | act))
        put(TOP, dark & (y >= waist) & (y < 88))
    elif name in ('levi', 'mikasa'):
        put(EXTRA, near(335, 12) & (s > .45) & (y > 44) & (y < 86) if name == 'mikasa' else near(75, 170) & (s > .18) & (y > 36) & (y < 104))
        put(HAIR, (v < .4) & (s < .45) & (y < (52 if name == 'mikasa' else 42 if back else 40)))
        put(SKIN, skin & ((s < .5) | (y < 46)) & (v > .72))
        put(SHOE, near(350, 40) & (y > (98 if not act else 92)) & (v < .5))
        put(BOTTOM, (s < .28) & (v > .5) & (y > 82) & (y < 108))
        put(TOP, near(14, 40) & (s > .42) & (v > .36) & (y > 44) & (y < 84))
    elif name == 'meliodas':
        put(HAIR, near(32, 58) & (s > .3) & (y < (60 if back else 62)) & ~((off > 17) & (y > 40) & (v < .5)) & ~((y > 44) & (off > 22)))
        put(SKIN, skin & ~((s < .4) & (y > 86) & (y < 108) & near(30, 60)))
        put(SHOE, (y > 104) & (v < .56) & ~near(25, 60))
        put(TOP, near(190, 260) & (s > .15) & (v < .42) & (y > 48) & (y < 100))
        put(BOTTOM, near(26, 62) & (s > .1) & (s < .52) & (y > 84) & (y < 112))
        put(EXTRA, (s < .16) & (v > .55) & (y > 50) & (y < 92))
    elif name == 'nami':
        put(HAIR, near(5, 36) & (s > .62) & (y < (82 if back else 78)) & ~((y > 66) & (v < .5) & ~back) & ~((off < 14) & (y > 58) & ~back & ~side))
        put(EXTRA, near(8, 45) & (s > .45) & (v < .62) & (y > 82) & (y < 95))
        put(SKIN, skin)
        put(BOTTOM, near(195, 235) & (s > .3) & (v < .66) & (y > 84) & (y < 119))
        put(SHOE, near(8, 40) & (s > .4) & (y > 112))
        top = near(165, 215) & (y > 56) & (y < 78) & ((off < 17) | side & (x > 60)) & ~back
        put(TOP, top & ((s > .1) | (v > .7)))
    elif name == 'hinata':
        put(HAIR, near(218, 262) & (s > .26) & (v < .56) & (y < (72 if back or side else 70)))
        put(SKIN, skin & (s > .15) & ((y < 52) | (off > 14) | (y > 104) | act))
        put(TOP, near(245, 300) & (s > .1) & (v > .3) & (y > 46) & (y < 92))
        put(EXTRA, (s < .2) & (v > .5) & near(20, 75) & (y > 42) & (y < 86))
        put(SHOE, (y > 106) & (v < .34))
        put(BOTTOM, near(205, 245) & (s > .28) & (y > 82) & (y < 114))
    elif name == 'bulma':
        put(HAIR, near(160, 195) & (s > .22) & (y < 74))
        put(EXTRA, near(345, 10) & (s > .62) & (y > 44) & (y < 92) & (v < .9))
        put(SHOE, near(345, 12) & (s > .5) & (y > 104))
        put(SKIN, skin & near(12, 38))
        pink = near(325, 12) & (s > .18) & (v > .5)
        put(TOP, pink & (y > 44) & (y < 79))
        put(BOTTOM, pink & (y >= 79) & (y < 104))
    elif name == 'elizabeth':
        put(SKIN, skin & (s > .16) & near(8, 34))
        put(HAIR, (s < .16) & (v > .36) & ((y < 46) | (y < 84) & ((off > 13) | back | side & (x < 62))) & ~((y > 73) & (off > 15) & ~side) & ~((y > 73) & side))
        put(TOP, near(320, 12) & (s > .2) & (v > .45) & (y > 44) & (y < 84))
        put(BOTTOM, near(215, 255) & (s > .22) & (y > 74) & (y < 100))
        put(SHOE, near(5, 40) & (s > .3) & (v < .66) & (y > 114))
        put(EXTRA, (v < .36) & ((y > 48) & (y < 74) & (off < 12) | (y > 94) & (y < 117)))


def tidy(name, a):
    """Fios de cabelo e lascas soltas do recorte."""
    labels, n = nd.label(a[..., 3] > 60, np.ones((3, 3)))
    size = nd.sum(np.ones_like(labels), labels, range(1, n + 1))
    a = a.copy()
    a[labels != np.argmax(size) + 1] = 0
    return a


LEFT = {'zoro', 'naruto', 'ichigo', 'levi', 'nami', 'hinata', 'bulma', 'rukia', 'mikasa', 'elizabeth'}     # lança para a esquerda
