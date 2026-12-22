"""Poses de ação das skins: montar, voar, surfar e teleporte.

Cabeça, cabelo e tronco são os do desenho original. Os braços e as pernas são
redesenhados em cada pose, com os tecidos medidos no próprio personagem. Toda pose
tem a bacia em PELVIS e, no surf, as solas em SOLE, para encaixar na sela e na prancha.
"""
import numpy as np
from scipy import ndimage as nd

SIZE = 128
PELVIS = 64, 90
SOLE = 121
HAIR, SKIN, EXTRA = 2, 4, 8

# Tecidos: ponto do desenho de frente em que cada um é medido, ou a cor e a parte. Braço e perna são
# listas de (fração do comprimento, tecido), do ombro à mão e do quadril ao tornozelo.
BODY = {
    'ash': dict(cx=64, w=16, hip=87, side=62, tail=88, shoulder=(57, 57), arm=(50, 64, 54, 93),
                mats=dict(sleeve=(43, 60), skin=(43, 73), glove=(42, 83), jeans=(56, 98), cuff=(55, 109), shoe=('d83c34', 7), toe=('eeeef4', 0)),
                sleeve=[(.42, 'sleeve'), (.74, 'skin'), (1, 'glove')], leg=[(.88, 'jeans'), (1, 'cuff')], thick=(5.6, 4.6, 4.2), hand='glove'),
    'misty': dict(cx=58, w=13, hip=90, side=69, tail=90, shoulder=(64, 58), arm=(57, 69, 54, 94),
                  mats=dict(skin=(38, 72), short=(50, 87), shoe=('f0d25e', 7), sock=('d8503c', 7)),
                  sleeve=[(1, 'skin')], leg=[(.3, 'short'), (.94, 'skin'), (1, 'sock')], thick=(4.8, 4.2, 3.8), hand='skin'),
    'kirito': dict(cx=63, w=13, hip=88, side=66, tail=104, shoulder=(60, 58), arm=(53, 67, 60, 93),
                   mats=dict(sleeve=(44, 66), trim=(41, 77), skin=(60, 38), pants=(56, 100), shoe=(53, 117)),
                   sleeve=[(.78, 'sleeve'), (.86, 'trim'), (1, 'sleeve')], leg=[(1, 'pants')], thick=(5.8, 5.2, 4.8), hand='skin'),
    'asuna': dict(cx=64, w=13, hip=91, side=69, tail=104, shoulder=(63, 57), arm=(56, 69, 70, 94),
                  mats=dict(skin=(64, 41), strap=(44, 64), sleeve=(41, 76), cuff=(42, 82), sock=(53, 105), shoe=(53, 117)),
                  sleeve=[(.2, 'skin'), (.34, 'strap'), (.88, 'sleeve'), (1, 'cuff')], leg=[(.34, 'skin'), (.4, 'cuff'), (1, 'sock')],
                  thick=(4.8, 4.6, 5), hand='skin'),
    'tanjiro': dict(cx=64, w=15, hip=87, side=65, tail=98, shoulder=(61, 58), arm=(56, 69, 83, 93),
                    mats=dict(sleeve=('41ae84', 5), dark=(62, 74), skin=(62, 42), pants=(56, 98), wrap=(51, 110), shoe=(50, 116)),
                    sleeve=[(1, 'sleeve')], checks='dark', leg=[(.68, 'pants'), (1, 'wrap')], thick=(6, 6.6, 7.6), hand='skin', baggy=1.6),
    'nezuko': dict(cx=64, w=15, hip=90, side=69, tail=102, shoulder=(63, 58), arm=(58, 72, 82, 93),
                   mats=dict(sleeve=(40, 74), skin=(64, 24), kimono=(60, 84), wrap=(53, 107), shoe=(50, 116)),
                   sleeve=[(1, 'sleeve')], leg=[(.52, 'kimono'), (1, 'wrap')], thick=(5.6, 6.4, 7.6), hand='skin', baggy=1),
    'itadori': dict(cx=63, w=15, hip=88, side=64, tail=88, shoulder=(59, 61), arm=(51, 67, 64, 93),
                    mats=dict(sleeve=(43, 72), cuff=(41, 81), skin=(62, 42), pants=(54, 99), shoe=(53, 114)),
                    sleeve=[(.88, 'sleeve'), (1, 'cuff')], leg=[(1, 'pants')], thick=(6, 5.4, 5), hand='skin', baggy=1.2),
    'maki': dict(cx=65, w=13, hip=89, side=71, tail=94, shoulder=(66, 59), arm=(59, 73, 62, 93),
                 mats=dict(sleeve=(45, 74), cuff=(43, 83), skin=(64, 45), skirt=(58, 92), sock=(54, 105), shoe=(54, 117)),
                 sleeve=[(.9, 'sleeve'), (1, 'cuff')], leg=[(.26, 'skirt'), (.42, 'skin'), (1, 'sock')], thick=(5.4, 4.8, 4.6), hand='skin'),
    'frieren': dict(cx=57, w=15, hip=91, side=79, tail=93, shoulder=(72, 62), arm=(62, 81, 73, 93), cape=71,
                    mats=dict(sleeve=('f0eff6', 5), cuff=(34, 78), skin=(57, 42), tights=(48, 99), shoe=(48, 112)),
                    sleeve=[(.72, 'sleeve'), (1, 'cuff')], leg=[(.62, 'tights'), (1, 'shoe')], thick=(5.4, 5.6, 6.2), hand='skin'),
}


def shades(rgb):
    c = np.asarray(rgb, float)
    return [np.clip(q, 0, 255) for q in (c * .3 + (6, 4, 12), c * (.68, .68, .76), c, c + (255 - c) * .26)]


def fabrics(name, front, parts):
    """Cor e parte de cada tecido, medidas no desenho de frente."""
    out = {}
    for key, (x, y) in BODY[name]['mats'].items():
        if isinstance(x, str):
            out[key] = shades([int(x[i:i + 2], 16) for i in (0, 2, 4)]), y
            continue
        box = front[y - 1:y + 2, x - 1:x + 2].reshape(-1, 4)
        box = box[box[:, 3] > 200][:, :3]
        lum = box @ (.3, .59, .11)
        zone = parts[y - 1:y + 2, x - 1:x + 2].ravel()
        zone = zone[zone > 0]
        part = int(np.bincount(zone).argmax()) if len(zone) else 0
        out[key] = shades(np.median(box[lum >= np.median(lum)], 0)), SKIN if key == 'skin' else part
    return out


class Sheet:
    """Uma pose: pixels e a parte de cada um."""

    def __init__(self):
        self.rgba, self.part = np.zeros((SIZE, SIZE, 4), np.uint8), np.zeros((SIZE, SIZE), np.uint8)

    def add(self, rgba, part):
        on = rgba[..., 3] > 30
        self.rgba[on], self.part[on] = rgba[on], part[on]

    def limb(self, points, radii, stops, mats, checks=None, dim=1., cap=True):
        """Membro contínuo: uma só silhueta com luz de cima e contorno escuro do próprio tecido."""
        p, r = np.array(points, float), list(radii)
        seg = np.hypot(*(p[1:] - p[:-1]).T)
        total = seg.sum()
        y, x = np.mgrid[:SIZE, :SIZE].astype(float)
        best = np.full((SIZE, SIZE), -9.)
        along, nx, ny, rad = (np.zeros((SIZE, SIZE)) for _ in range(4))
        done = 0
        for i, n in enumerate(seg):
            d = p[i + 1] - p[i]
            t = np.clip(((x - p[i][0]) * d[0] + (y - p[i][1]) * d[1]) / max(n * n, 1e-6), 0, 1)
            ex, ey = x - p[i][0] - t * d[0], y - p[i][1] - t * d[1]
            rr = r[i] + (r[i + 1] - r[i]) * t
            depth = rr - np.hypot(ex, ey)
            q = depth > best
            best[q], along[q] = depth[q], ((done + t * n) / total)[q]
            nx[q], ny[q], rad[q] = ex[q], ey[q], rr[q]
            done += n
        inside = best > 0
        lit = -(nx * .45 + ny * .9) / np.maximum(rad, 1)
        tone = np.where(lit < -.42, 1, np.where(lit > .5, 3, 2))
        tone[best < 1.15] = 0
        lo = 0
        for hi, key in stops:
            ramp, part = mats[key]
            q = inside & (along >= lo) & (along <= hi)
            for k in range(4):
                self.rgba[q & (tone == k), :3] = np.clip(ramp[k] * dim, 0, 255)
            self.part[q] = part
            if lo and hi - lo > .1:         # costura entre dois tecidos
                q &= (along < lo + 1.1 / total) & (tone > 1)
                self.rgba[q, :3] = np.clip(ramp[1] * dim, 0, 255)
            lo = hi
        if checks:
            ramp, _ = mats[checks]
            side = nx * -np.sign(np.gradient(along, axis=0) + 1e-9) + ny
            q = inside & (tone > 0) & ((np.floor(along * total / 5) + (side > 0)) % 2 == 0)
            self.rgba[q, :3] = np.clip(ramp[2] * dim, 0, 255)
            self.part[q] = 0
        self.rgba[inside, 3] = 255

    def shifted(self, dx, dy):
        out = Sheet()
        out.rgba = nd.shift(self.rgba, (dy, dx, 0), order=0)
        out.part = nd.shift(self.part, (dy, dx), order=0)
        return out


def edge(rgba, before):
    """Contorno onde o recorte abriu o desenho."""
    on, old = rgba[..., 3] > 60, before[..., 3] > 60
    cut = on & nd.binary_dilation(old & ~on, np.ones((1, 3)))        # só dos lados: embaixo as pernas continuam
    rgba[cut, :3] = (rgba[cut, :3] * .42).astype(np.uint8)


def bust(name, pair, view, tall=1.):
    """Cabeça e tronco sem braços nem pernas, com a bacia no lugar."""
    b = BODY[name]
    a, part = pair[0].copy(), pair[1].copy()
    y, x = np.mgrid[:SIZE, :SIZE]
    if view == 'e':
        x0, x1, y0, y1 = b['arm']
        for r in range(y0, y1):         # o braço antigo dá lugar ao tecido da frente do tronco
            row = [c for c in range(x1 + 2, x1 + 5) if a[r, c, 3] > 200] or [c for c in range(x1 + 1, x1 + 2) if a[r, c, 3] > 200]
            if name in ('nezuko', 'tanjiro'):       # aqui a manga cai para trás: vale o tecido das costas
                row = [c for c in range(x0 - 4, x0) if a[r, c, 3] > 200] or row
            if not row:
                a[r, x0:x1 + 1, 3] = 0
                continue
            ink, zone = np.median(a[r, row, :3], 0), part[r, row[-1]]
            left = x0 if a[r, x0 - 1, 3] > 200 or name in ('ash', 'kirito', 'itadori', 'tanjiro', 'nezuko') else x0 + 1
            a[r, x0:left, 3] = 0
            for c in range(left, x1 + 1):
                a[r, c, :3] = ink * (.8 if c < x0 + (x1 - x0) * .35 else 1)
                a[r, c, 3], part[r, c] = 255, zone
        if name in ('misty', 'frieren', 'maki'):        # contorno das costas, que era o do braço
            solid = a[..., 3] > 60
            rim = solid & ~np.roll(solid, 1, 1) & (x <= x0 + 3) & (y >= y0) & (y < y1)
            a[rim, :3] = (a[rim, :3] * .42).astype(np.uint8)
        cx, keep = b['side'], (y <= b['hip']) | (x < b['side'] - 3) & (y <= b['tail'])
    else:
        cx = b['cx'] if view == 's' else 128 - b['cx']
        hair = (part == HAIR) | (part == EXTRA) & (name == 'nezuko')
        keep = (y < 53) | (abs(x - cx) <= b['w']) | hair | (y <= b.get('cape', 0))
        if name == 'ash' and view == 'n':
            keep |= abs(x - cx) <= 18
        keep &= y <= b['hip']
    before = a.copy()
    a[~keep] = 0
    part[~keep] = 0
    edge(a, before)
    marks, n = nd.label(a[..., 3] > 30, np.ones((3, 3)))
    if n > 1:
        size = np.bincount(marks.ravel())[1:]
        for i in np.nonzero(size < 60)[0]:
            a[marks == i + 1] = 0
            part[marks == i + 1] = 0
    out = Sheet()
    out.rgba, out.part = a, part
    dx = PELVIS[0] - cx
    out = out.shifted(dx, PELVIS[1] - b['hip'])
    if tall != 1:       # tronco inclinado para a câmera: só ele encurta
        neck, base = 50, PELVIS[1]
        rows = np.arange(SIZE)
        drop = round((base - neck) * (1 - tall))
        src = np.where(rows < neck + drop, rows - drop, neck + (rows - neck - drop) / tall)
        src = np.clip(np.where(rows > base, rows, src), 0, 127).round().astype(int)
        gone = rows < drop
        out.rgba, out.part = out.rgba[src], out.part[src]
        out.rgba[gone], out.part[gone] = 0, 0
    return out


def turned(sheet, angle, pivot):
    """Gira em volta da bacia sem borrar: amplia, gira e volta por maioria."""
    if not angle:
        return sheet
    t = np.deg2rad(angle)
    y, x = np.mgrid[:SIZE, :SIZE].astype(float)
    dx, dy = x - pivot[0], y - pivot[1]
    sx, sy = pivot[0] + dx * np.cos(t) + dy * np.sin(t), pivot[1] - dx * np.sin(t) + dy * np.cos(t)
    big = np.kron(sheet.rgba, np.ones((1, 1, 1), np.uint8))
    out = Sheet()
    a = big.astype(float)
    a[..., :3] *= a[..., 3:] / 255
    q = np.dstack([nd.map_coordinates(a[..., c], (sy, sx), order=1) for c in range(4)])
    alpha = q[..., 3:]
    q[..., :3] = q[..., :3] * 255 / np.maximum(alpha, 1)
    q[..., 3] = np.where(q[..., 3] > 110, 255, 0)
    out.rgba = np.clip(q, 0, 255).astype(np.uint8)
    out.part = nd.map_coordinates(sheet.part, (sy, sx), order=0)
    out.part[out.rgba[..., 3] == 0] = 0
    return out


def around(q, angle, pivot):
    t = np.deg2rad(angle)
    dx, dy = q[0] - pivot[0], q[1] - pivot[1]
    return pivot[0] + dx * np.cos(t) - dy * np.sin(t), pivot[1] + dx * np.sin(t) + dy * np.cos(t)


class Doll:
    def __init__(self, name, sets):
        self.name, self.b, self.sets = name, BODY[name], sets
        self.mats = fabrics(name, *sets['s'])

    def arm(self, s, shoulder, elbow, hand, dim=1.):
        r = self.b['thick']
        way = np.array(hand, float) - elbow
        way /= max(1, np.hypot(*way))
        out = hand + way * (r[2] + .6)
        s.limb([out, out + way * 2.2], (4.1, 3.7), [(1, self.b['hand'])], self.mats, dim=dim)
        s.limb([shoulder, elbow, hand], r, self.b['sleeve'], self.mats, self.b.get('checks'), dim)

    def leg(self, s, hip, knee, ankle, foot, dim=1.):
        """`foot` é a ponta do pé em relação ao tornozelo."""
        k = self.b.get('baggy', 0)
        toe = np.array(ankle) + np.array(foot) * 1.25
        heel = np.array(ankle) - np.array(foot) * .28
        s.limb([heel, toe], (5, 4.6), [(1, 'shoe')] if 'toe' not in self.mats else [(.8, 'shoe'), (1, 'toe')], self.mats, dim=dim)
        s.limb([hip, knee, ankle], (7 + k, 6 + k, 4.8), self.b['leg'], self.mats, dim=dim)


    def at(self, dx, dy):
        return np.array((PELVIS[0] + dx, PELVIS[1] + dy), float)

    # ----- de lado, virado para a direita
    def side(self, lean, hands, legs, elbows, lift=0, feet=((8, 1), (8, 1))):
        """hands, elbows e legs vêm na ordem longe, perto."""
        b = self.b
        s = Sheet()
        pivot = self.at(0, -lift)
        up = turned(bust(self.name, self.sets['e'], 'e').shifted(0, -lift), lean, pivot)
        sx, sy = b['shoulder']
        near = np.array(around((sx + PELVIS[0] - b['side'], sy + PELVIS[1] - b['hip'] - lift), lean, pivot))
        far = near + np.array(around((11, 1), lean, (0, 0)))
        if hands[0] is not None:
            self.arm(s, far, self.at(*elbows[0]), self.at(*hands[0]), .86)
        if legs[0] is not None:
            self.leg(s, pivot + (3, 0), self.at(*legs[0][0]), self.at(*legs[0][1]), feet[0], .8)
        s.add(up.rgba, up.part)
        self.leg(s, pivot + (0, 1), self.at(*legs[1][0]), self.at(*legs[1][1]), feet[1])
        if self.name in ('asuna', 'maki', 'frieren', 'nezuko', 'misty'):    # a barra da roupa cobre o alto da coxa
            q = up.rgba.copy()
            y, x = np.mgrid[:SIZE, :SIZE]
            q[~((y > PELVIS[1] - lift - 14) & (x < pivot[0] + 6))] = 0
            s.add(q, up.part)
        self.arm(s, near, self.at(*elbows[1]), self.at(*hands[1]))
        return s

    # ----- de frente ou de costas
    def face(self, view, arms, legs, tall=1., lift=0, over=True, feet=((-3, 6), (3, 6)), legs_over=False):
        """arms = ((cotovelo, mão), (cotovelo, mão)); legs = ((joelho, tornozelo), ...); esquerda, direita da tela."""
        b = self.b
        s = Sheet()
        up = bust(self.name, self.sets[view], view, tall).shifted(0, -lift)
        y0 = PELVIS[1] - (b['hip'] - 60) * tall - lift

        def draw_arms():
            for i, (elbow, hand) in enumerate(arms):
                k = 2 * i - 1
                self.arm(s, np.array((PELVIS[0] + k * (b['w'] - 1), y0)), self.at(*elbow), self.at(*hand))

        def draw_legs():
            for i, (knee, ankle) in enumerate(legs):
                self.leg(s, self.at((2 * i - 1) * 6, -lift - 1), self.at(*knee), self.at(*ankle), feet[i])

        if not over:
            draw_arms()
        if not legs_over:
            draw_legs()
        s.add(up.rgba, up.part)
        if legs_over:
            draw_legs()
        if over:
            draw_arms()
            # Cabeça e cabelo ficam na frente dos ombros.
            q = up.rgba.copy()
            y, x = np.mgrid[:SIZE, :SIZE]
            hair = (up.part == HAIR) | (up.part == EXTRA) & (self.name == 'nezuko')
            q[~((y < y0 - 8) | hair & (y < y0 + 16) | (y < y0 + 11) & (b.get('cape', 0) > 0))] = 0
            s.add(q, up.part)
        return s


def mirror(pair):
    return tuple((-x, y) for x, y in pair)


def twin(q):
    return mirror(q), q


def poses(name, sets):
    """{pose: {vista: (pixels, partes)}}. `sets` traz s, n e e, com as partes."""
    d = Doll(name, sets)
    w = d.b['w']
    out = {}

    def put(key, view, s):
        out.setdefault(key, {})[view] = s.rgba, s.part

    for beat, key in enumerate(('ride', 'ride_b')):
        up = 2 * beat
        put(key, 'e', d.side(4 + 3 * beat, ((29, -13), (26, -11)), (None, ((17, 7), (12, 24))), ((14, -14 - up), (5, -14 - up)), up))
        legs = twin(((19, 5), (21, 21)))
        put(key, 's', d.face('s', twin(((w + 4, -16 - up), (5, -10))), legs, 1, up))
        put(key, 'n', d.face('n', twin(((w + 5, -17 - up), (w - 3, -9 - up))), legs, 1, up, over=False))
    for beat, key in enumerate(('fly', 'fly_b')):
        lean = 24 + 5 * beat
        put(key, 'e', d.side(lean, ((35, -5), (31, -2)), (None, ((14, 7), (-8, 14 - beat))), ((29, -12), (21, -9)), 0, ((-8, -2), (-8, -3 - beat))))
        put(key, 's', d.face('s', twin(((w + 9, -12 - beat), (w - 2, 0))), twin(((18, 2), (21, 9))), .74 - .05 * beat, 0))
        put(key, 'n', d.face('n', twin(((w + 8, -17 - beat), (w + 6, -8))), twin(((18, 3), (13, 15 + beat))), .86 - .04 * beat, 0, over=False, feet=((2, 6), (-2, 6))))
    for beat, key in enumerate(('surf', 'surf_b')):
        k = 4 * beat
        put(key, 'e', d.side(9 - 7 * beat, ((37, -31 + k), (-27, -33 - k)), (((20, 9), (22, 24)), ((-13, 13), (-17, 25))),
                             ((23, -26), (-11, -24)), -3 * beat, ((8, 1), (8, 1))))
        for view, over in (('s', True), ('n', False)):
            tilt = 7 if beat else -3
            put(key, view, d.face(view, (((-w - 11, -26), (-w - 23, -31 + tilt)), ((w + 11, -26), (w + 23, -31 - tilt))),
                                  (((-13, 10), (-11, 23)), ((13, 12), (11, 26))), 1, -2 * beat, over=over, feet=((-6, 2), (6, 2))))
    for view in 'sn':
        put('warp', view, d.face(view, twin(((w + 7, -18), (w + 13, -6))), (((-7, 13), (-5, 23)), ((8, 9), (6, 19))), 1, 0, over=view == 's', feet=((-1, 7), (1, 7))))
    return out
