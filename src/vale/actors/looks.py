"""Aparência do treinador: skin, tamanho e cor de cada parte.

Uma aparência é uma tupla de dez números (`protocol.clean_look`): skin, tamanho e
as oito cores na ordem de PARTS, em que 0 é a cor original. As skins vêm de
`tools/art/bake_outfits.py`: `sheet.png` tem os quadros e `parts.png` diz a que
parte pertence cada pixel. Kaio usa os desenhos de sempre e as partes dele são
reconhecidas pela cor e pela altura.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from math import sin, tau

import numpy as np
import pygame as pg

from vale.engine.behavior import Expression
from vale.net.protocol import PLAIN, clean_look
from vale.paths import ASSETS_DIR

ROOT = ASSETS_DIR / 'outfits'
CELL, GROUND, HEIGHT = 128, 123, 118
PELVIS, SOLE = 90, 121       # apoio das poses de ação: sela e prancha
FACTOR = .578               # mesma altura de Kaio no mapa
SIZES = (.92, .96, 1, 1.03, 1.06)       # só a altura: a largura acompanha menos, para ninguém virar gigante
SIZE_NAMES = ('Muito baixo', 'Baixo', 'Normal', 'Alto', 'Muito alto')
ROWS = 'snwe'
VIEWS = dict(south='s', north='n', west='w', east='e')
COLUMNS = ('idle', 'a', 'a_mid', 'b', 'b_mid', 'throw', 'ride', 'ride_b', 'fly', 'fly_b', 'surf', 'surf_b', 'warp', 'blink')
CAP, HAIR, EYE, SKIN, TOP, BOTTOM, SHOE, EXTRA = range(1, 9)
PARTS = ('Boné', 'Cabelo', 'Olhos', 'Pele', 'Roupa de cima', 'Roupa de baixo', 'Sapatos', 'Detalhe')


@dataclass(frozen=True)
class Skin:
    id: str
    name: str
    origin: str
    extra: str = ''         # o que a última cor pinta nesta skin
    cap: bool = False
    top: str = ''
    bottom: str = ''


SKINS = (
    Skin('trainer', 'Kaio', 'Vale do Cedro', 'Cachecol', True, 'Jaqueta', 'Calça'),
    Skin('ash', 'Ash', 'Pokémon', 'Mochila e luvas', True, 'Colete', 'Calça'),
    Skin('misty', 'Misty', 'Pokémon', 'Suspensório', False, 'Blusa', 'Short'),
    Skin('kirito', 'Kirito', 'Sword Art Online', 'Detalhes do casaco', False, 'Casaco', 'Calça'),
    Skin('asuna', 'Asuna', 'Sword Art Online', 'Detalhes do uniforme', False, 'Uniforme', 'Saia'),
    Skin('tanjiro', 'Tanjiro', 'Demon Slayer', 'Uniforme', False, 'Haori', 'Calça'),
    Skin('nezuko', 'Nezuko', 'Demon Slayer', 'Pontas do cabelo', False, 'Haori', 'Quimono'),
    Skin('itadori', 'Itadori', 'Jujutsu Kaisen', 'Capuz', False, 'Uniforme', 'Calça'),
    Skin('maki', 'Maki', 'Jujutsu Kaisen', 'Meias', False, 'Uniforme', 'Saia'),
    Skin('frieren', 'Frieren', 'Frieren', 'Bordados', False, 'Vestido', 'Meia-calça'),
)
CLOTH = (('Vermelho', 'c8322d'), ('Laranja', 'e8792b'), ('Amarelo', 'f0c23c'), ('Oliva', '7c8a3c'), ('Verde', '3f9c4a'),
         ('Turquesa', '2fb3a6'), ('Azul', '2f6fd0'), ('Marinho', '2f4078'), ('Roxo', '7a4fc0'), ('Rosa', 'e87aa8'), ('Vinho', '85283f'),
         ('Marrom', '7a4f33'), ('Areia', 'd8b98a'), ('Branco', 'f2f2ee'), ('Cinza', '8b919b'), ('Preto', '34363f'))
PALETTES = {
    HAIR: (('Preto', '30303c'), ('Castanho escuro', '4a2f25'), ('Castanho', '7a4a2c'), ('Ruivo', 'b8502a'), ('Loiro', 'e6b85c'),
           ('Platina', 'ece3cf'), ('Prata', 'bfc3d2'), ('Vermelho', 'c2343a'), ('Laranja', 'ee8030'), ('Rosa', 'ee8fb0'),
           ('Roxo', '7b55c4'), ('Azul', '3f74d6'), ('Turquesa', '35b0a8'), ('Verde', '3f9655')),
    EYE: (('Castanho', '8a5230'), ('Mel', 'c08434'), ('Verde', '3fa863'), ('Azul', '3f88ea'), ('Ciano', '3cc0d8'),
          ('Violeta', '9560dc'), ('Rosa', 'e468ae'), ('Vermelho', 'd23c3c'), ('Dourado', 'eebf38'), ('Cinza', '8a94a2')),
    SKIN: (('Porcelana', 'fde0cb'), ('Clara', 'f6c9a4'), ('Dourada', 'e8b088'), ('Morena clara', 'd2946a'), ('Morena', 'b37850'),
           ('Canela', '8f5a3c'), ('Escura', '6c4230'), ('Ébano', '523428')),
}


def palette(part):
    return PALETTES.get(part, CLOTH)


def options(look):
    """Partes que esta skin deixa pintar, com o nome de cada uma."""
    skin = SKINS[look[0]]
    names = {CAP: 'Boné' if skin.cap else '', TOP: skin.top, BOTTOM: skin.bottom, EXTRA: skin.extra}
    return [(part, names.get(part, PARTS[part - 1])) for part in range(1, 9) if names.get(part, 'x')]


def fixed(look):
    """Aparência válida, qualquer que seja a entrada."""
    return clean_look(look) or PLAIN


# ----- cor ------------------------------------------------------------------------
def light(rgb):
    return (rgb[..., 0] * .3 + rgb[..., 1] * .59 + rgb[..., 2] * .11) / 255


def paint(rgb, parts, look, refs):
    """Troca a cor das partes escolhidas e mantém a luz, a sombra e o contorno do desenho."""
    shine = None
    for part in range(1, 9):
        pick = look[part + 1]
        where = parts == part
        if not pick or part not in refs or not where.any():
            continue
        if shine is None:
            shine = light(rgb.astype(np.float32))
        code = palette(part)[pick - 1][1]
        ink = np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
        k = shine[where] / refs[part]
        k = np.clip(k, .5, 1.5) if part == EYE else np.clip(k, 0, 1.7)
        k = k[:, None]
        # Sombra um pouco mais fria e brilho que clareia em vez de estourar.
        low = ink * np.minimum(k, 1) ** np.array([1.06, 1, .92], np.float32)
        rgb[where] = np.clip(low + (255 - low) * np.maximum(k - 1, 0) * .55, 0, 255).astype(np.uint8)


def reference(rgb, parts):
    shine = light(rgb.astype(np.float32))
    return {part: max(.06, float(np.percentile(shine[parts == part], 72))) for part in range(1, 9) if (parts == part).any()}


def tones(rgb):
    c = rgb.astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    hi, lo = c.max(-1), c.min(-1)
    d = np.where(hi > lo, hi - lo, 1)
    h = np.where(hi == r, (g - b) / d % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(hi > lo, h, 0), np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0), hi


# ----- Kaio -------------------------------------------------------------------------
WAIST = {'pose': .685, 'Ride': .6, 'Fly': .6, 'Surf': .665, 'Teleport': .685}


def kaio_parts(rgb, alpha, kind):
    """Matrizes [x, y] do pygame. Cada parte pela cor e pela altura no corpo."""
    out = np.zeros(alpha.shape, np.uint8)
    solid = alpha > 120
    if not solid.any():
        return out
    ys = np.nonzero(solid.sum(0) > 2)[0]
    top, tall = ys[0], max(1, ys[-1] - ys[0])
    xs = np.arange(alpha.shape[0])[:, None]
    y = (np.arange(alpha.shape[1])[None, :] - top) / tall
    y = np.broadcast_to(y, alpha.shape)
    h, s, v = tones(rgb)
    blue = (h > 190) & (h < 240) & (s > .28)
    warm = (h < 42) | (h > 352)
    skin = warm & (h > 8) & (h < 42) & (s > .14) & (s < .72) & (v > .66)
    red = ((h < 14) | (h > 345)) & (s > .62) & (v > .3)
    head = solid & (y < .3)
    cx = xs[head.any(1)].mean() if head.any() else alpha.shape[0] / 2
    waist = WAIST[kind]

    def put(part, where):
        out[solid & where & (out == 0)] = part

    off = abs(xs - cx) / tall           # distância do eixo do rosto
    bronze = (h > 5) & (h < 32) & (s > .35) & (v < .62)
    face = skin & (y > .2)
    if kind == 'pose':          # brilhos da mochila têm cor de pele
        face &= ~((off < .13) & (y > .44) & (y < .7))
    put(SKIN, face & (y < .78))
    put(SKIN, (h > 13) & (h < 34) & (s > .6) & (v > .55) & (y > .46) & (y < .7) & (off > .15) & beside(out == SKIN, 1))
    scarf = red & ((h < 16) | (h > 345)) & (v > .34)
    put(EXTRA, scarf & ((y > .33) & (y < .42) | (y > .4) & (y < .49) & ((h < 9) | (h > 345) | (off > .17) & (v > .7))
                        | (y > .18) & (y < .4) & (off > .12) & (v > .52) & (h < 9)))
    gaze = ahead(out == SKIN, 5) & (y > .2)         # olhos: escuros, com pele dos dois lados
    emblem = (v > .62) | red | (s > .4) & warm
    put(CAP, (y < .275) & ~gaze & (blue | ~emblem & (v > .13)))
    eyes = ((y > .275) | gaze) & (y < .4) & (v < .62) & ((h > 170) & (h < 250) | (v < .28)) & (off < .16)
    put(EYE, eyes & beside(out == SKIN, 3) & (h > 170) & (h < 250))
    # Sombra do queixo e da boca: castanha, mas cercada de pele.
    inner = bronze & (y > .28) & (y < .43) & ahead(out == SKIN, 6)
    put(SKIN, inner)
    put(HAIR, bronze & (y > .16) & (y < (.33 if kind == 'Fly' else .43)) & (off < .24))
    put(SHOE, red & (y > .8))
    # Luvas: tecido escuro colado na pele das mãos.
    glove = blue & (v < .46) & (y > .46) & (y < .76) & (beside(out == SKIN, 3) | (off > .3))
    if kind != 'pose':
        out[solid & glove & (out == 0)] = 255
    put(TOP, blue & (y >= .4) & (y < waist))
    put(BOTTOM, blue & (y >= waist) & (y < .97))
    out[out == 255] = 0
    return out


def beside(mask, n):
    """Pixels a até `n` de distância da máscara, na linha ou na coluna."""
    out = np.zeros_like(mask)
    for i in range(1, n + 1):
        out[:, :-i] |= mask[:, i:]
        out[:, i:] |= mask[:, :-i]
        out[i:] |= mask[:-i]
        out[:-i] |= mask[i:]
    return out


def ahead(mask, n):
    """Pixels com a máscara dos dois lados, a até `n` de distância."""
    left, right = np.zeros_like(mask), np.zeros_like(mask)
    for i in range(1, n + 1):
        left[i:] |= mask[:-i]
        right[:-i] |= mask[i:]
    return left & right


_REFS = {}
_DONE = {}


def dress(im, look, kind='pose'):
    """Cópia de um desenho de Kaio com as cores escolhidas."""
    look = fixed(look)
    if not any(look[2:]):
        return im
    key = id(im), look[2:], kind
    if key in _DONE:
        return _DONE[key][1]
    if not _REFS:
        from vale.actors.actors import RIGS
        base = RIGS['trainer'].draw(0, 0, False, 'front')[0]
        rgb = pg.surfarray.array3d(base)
        _REFS.update(reference(rgb, kaio_parts(rgb, pg.surfarray.array_alpha(base), 'pose')))
    out = im.convert_alpha() if pg.display.get_surface() else im.copy()
    rgb = pg.surfarray.pixels3d(out)
    paint(rgb, kaio_parts(rgb, pg.surfarray.array_alpha(im), kind), look, _REFS)
    del rgb
    if len(_DONE) > 600:
        _DONE.clear()
    _DONE[key] = im, out        # guarda o original para o id continuar valendo
    return out


# ----- folhas das skins ----------------------------------------------------------------
@lru_cache(None)
def raw(skin):
    folder = ROOT / SKINS[skin].id
    sheet = pg.image.load(folder / 'sheet.png')
    rgba = pg.Surface(sheet.get_size(), pg.SRCALPHA, 32)
    rgba.blit(sheet, (0, 0))
    marks = pg.image.load(folder / 'parts.png')
    parts = pg.surfarray.array2d(marks) if marks.get_bitsize() == 8 else pg.surfarray.array3d(marks)[..., 0]
    parts = parts.astype(np.uint8)
    return rgba, parts, reference(pg.surfarray.array3d(rgba), parts)


@lru_cache(40)
def painted(skin, colors):
    sheet, parts, refs = raw(skin)
    if not any(colors):
        return sheet
    out = sheet.copy()
    rgb = pg.surfarray.pixels3d(out)
    paint(rgb, parts, (skin, 2, *colors), refs)
    del rgb
    return out


def cell(look, view, name):
    return painted(look[0], look[2:]).subsurface((COLUMNS.index(name) * CELL, ROWS.index(view) * CELL, CELL, CELL))


def scale_of(look):
    return SIZES[look[1]]


def width_of(look):
    return 1 + (scale_of(look) - 1) * .5


@lru_cache(900)
def frame(look, view, name, zoom=1.):
    """Quadro pronto para o mapa. Devolve (imagem, linha do chão)."""
    from vale.engine.spritesheet import _field_outline
    k = FACTOR * scale_of(look) * zoom
    n, w = round(CELL * k), round(CELL * FACTOR * width_of(look) * zoom)
    im = cell(look, view, name)
    if k > 1.3:             # telas grandes: dobra os pixels antes, para não borrar
        im = pg.transform.scale_by(im, 2)
    im = pg.transform.smoothscale(im, (w, n))
    pad = 4 + round(3 * zoom)
    ground = anchor_of(look, zoom)
    top = ground - round(zoom) - round(GROUND * k)
    out = pg.Surface((w + 2 * pad, ground + round(9 * zoom)), pg.SRCALPHA)
    out.blit(im, (pad, top))
    return _field_outline(out), ground


def anchor_of(look, zoom=1.):
    return round(78 * scale_of(look) * zoom)


STEPS = ('a', 'a_mid', 'idle', 'b_mid', 'b', 'b_mid', 'idle', 'a_mid')
KNEE = ('a', 'a_mid', 'b', 'a_mid')         # Tanjiro ergue o joelho na segunda passada


def rest(face, walking):
    """Estados que mudam o desenho parado: ar no peito, peso do corpo e piscada."""
    if walking:
        return 0, 0, False
    return int(face.breath > .25), max(-1, min(1, round(face.sway))), bool(face.blink)


def figure(look, view, phase=0., walking=False, face=None, throw=False, still=False, zoom=1.):
    from vale.engine.spritesheet import breathing
    view = VIEWS.get(view, view)
    air, lean, blink = rest(face or Expression(), walking)
    if throw:
        return frame(look, view, 'throw', zoom)[0]
    if still:
        return frame(look, view, 'idle', zoom)[0]
    if walking:
        n = int(phase % tau * 8 / tau) % 8
        name = KNEE[n % 4] if SKINS[look[0]].id == 'tanjiro' and view in 'we' else STEPS[n]
        im = frame(look, view, name, zoom)[0]
        # O corpo sobe um pouco quando as pernas passam uma pela outra.
        return breathing(im, round(zoom), 0) if name == 'idle' or name == 'b' and view in 'we' and name == KNEE[n % 4] and SKINS[look[0]].id == 'tanjiro' else im
    im = frame(look, view, 'blink' if blink else 'idle', zoom)[0]
    return breathing(im, air * round(zoom), lean * round(zoom))


def _skin_draw(look):
    from vale.engine.spritesheet import _apply_crisp_offset

    def draw(t, phase, walking, view, mood=None, zoom=1., **action):
        order, hurt = float(action.get('order', 0)), max(float(action.get('hurt', 0)), float(action.get('shock', 0)))
        im = figure(look, view, phase, walking, mood, order > .25 and hurt <= .35, hurt > .35, zoom)
        if hurt > .35:
            side = {'east': 1, 'west': -1}.get(view, 0)
            im = _apply_crisp_offset(im, -round(side * hurt * 4), 0, 1, flash=(hurt - .35) / .65)
        return im, []

    draw.look = look
    return draw


def _kaio_draw(base, look):
    k = scale_of(look)

    @lru_cache(256)
    def sized(im):
        return im if k == 1 else pg.transform.smoothscale(im, (round(im.get_width() * width_of(look)), round(im.get_height() * k)))

    def draw(*args, **kw):
        im, ports = base(*args, **kw)
        return sized(dress(im, look)), ports

    return draw


_RIGS = {}


def rig(look):
    """Rig do treinador com esta aparência."""
    from vale.actors.actors import RIGS
    look = fixed(look)
    base = RIGS['trainer']
    if look == PLAIN:
        return base
    if look not in _RIGS:
        if len(_RIGS) > 200:
            _RIGS.clear()
        k = scale_of(look)
        body = dict(anchor=anchor_of(look), tag=round(base.tag * k), shadow=tuple(round(v * k) for v in base.shadow))
        if look[0]:
            _RIGS[look] = replace(base, draw=_skin_draw(look), cardinal=True, person=True, gait_frames=8, stride=52 * k, **body)
        else:
            _RIGS[look] = replace(base, draw=_kaio_draw(base.draw, look), stride=base.stride * k, **body)
    return _RIGS[look]


def big(hero, look, t, zoom):
    """Pose ampliada para salas e menus, feita do desenho original. Devolve (imagem, linha do chão)."""
    look = fixed(look)
    if look[0]:
        from vale.engine.motion import CARDINAL_VIEWS
        im = figure(look, CARDINAL_VIEWS[hero.facing], hero.phase, hero.walking, hero.behavior.face, zoom=zoom)
        return im, anchor_of(look, zoom)
    return pg.transform.scale_by(hero.pose(t)[0], zoom), round(hero.rig.anchor * zoom)


# ----- montaria e teleporte ----------------------------------------------------------------
def rider(look, mode, row, col):
    """Treinador em ação. Devolve (imagem, linha que encosta na sela, no dorso ou na prancha)."""
    from vale.engine import field_sheets as fs
    look = fixed(look)
    k = scale_of(look)
    if look[0]:
        im, ground = frame(look, ROWS[row], mode.lower() + ('_b' if col == 1 else ''))
        return im, ground - 1 - round((GROUND - (SOLE if mode == 'Surf' else PELVIS)) * FACTOR * k)
    im = fs.scaled(mode, 'player', row * 3 + col, 78 if mode == 'Surf' else 76)
    foot = im.get_bounding_rect().bottom
    at = foot if mode == 'Surf' else foot - 14
    if mode == 'Ride':
        at = round(fs.RIDER_HIPS[row][col] * im.get_height() / 64)
    im = dress(im, look, mode)
    if k != 1:
        im, at = _resized(im, width_of(look), k), round(at * k)
    return im, at


@lru_cache(200)
def _resized(im, w, k):
    return pg.transform.smoothscale(im, (round(im.get_width() * w), round(im.get_height() * k)))


WARP = 14                   # passos entre o corpo inteiro e o último brilho


@lru_cache(90)
def warp(look, step):
    """Teleporte: o corpo flutua e se desfaz em luz, dos pés à cabeça. Tela de 120 x 97, chão em 83."""
    look = fixed(look)
    u = min(1, step / (WARP - 1))
    if look[0]:
        im, ground = frame(look, 's', 'warp')
    else:
        from vale.actors.actors import RIGS
        im, ground = rig(look).draw(0, 0, False, 'front')[0], rig(look).anchor
    out = pg.Surface((120, 97), pg.SRCALPHA)
    for i in range(2):              # anéis que se abrem no chão
        v = u * 1.3 - i * .3
        if 0 < v < 1:
            w = round(24 + 66 * v)
            ring = pg.Surface((w, w // 3 + 2), pg.SRCALPHA)
            pg.draw.ellipse(ring, (150, 236, 255, round(235 * (1 - v))), ring.get_rect(), 2)
            out.blit(ring, ring.get_rect(center=(60, 83)))
    rgba = np.dstack([pg.surfarray.array3d(im), pg.surfarray.array_alpha(im)])
    box = im.get_bounding_rect(60)
    left, top = 60 - im.get_width() // 2, 83 - ground - round(6 * min(1, u * 2.4))
    front = box.bottom + 13 - (box.h + 22) * max(0, (u - .16) / .74)      # linha que sobe apagando o corpo
    glow = min(1, u * 3)
    if 0 < u < .97:
        halo = pg.mask.from_surface(im, 90)
        halo = halo.to_surface(setcolor=(120, 206, 255, 255), unsetcolor=(0, 0, 0, 0))
        if front < box.bottom:
            halo.fill((0, 0, 0, 0), (0, max(0, round(front)), halo.get_width(), halo.get_height()))
        halo = pg.transform.gaussian_blur(_padded(halo, 10), 5)
        halo.set_alpha(round(210 * glow))
        out.blit(halo, (left - 10, top - 10))
    x, y = np.mgrid[:rgba.shape[0], :rgba.shape[1]]
    grain = (x // 2 * 73 + y // 2 * 151 + (x // 2) * (y // 2) * 31) % 97 / 97         # blocos de 2 px
    gap = front - y - grain * 12
    solid = rgba[..., 3] > 60
    stay = solid & (gap > 0)
    near = np.clip(1 - gap / 20, 0, 1)[..., None] * (u > 0)
    lit = rgba[..., :3].astype(np.float32)
    lit = lit * (1 - near * .92) + np.array([206, 246, 255], np.float32) * near * .92
    lit += np.array([10, 26, 44]) * glow
    body = pg.Surface(im.get_size(), pg.SRCALPHA)
    pg.surfarray.pixels3d(body)[:] = np.clip(lit, 0, 255).astype(np.uint8)
    pg.surfarray.pixels_alpha(body)[:] = np.where(stay, rgba[..., 3], 0)
    out.blit(body, (left, top))
    # O que se soltou sobe em blocos de luz, cada vez menores.
    for px, py in zip(*np.nonzero(solid & (gap <= 0) & (x % 5 == 0) & (y % 5 == 0))):
        age = -float(gap[px, py])
        fade = 1 - age / (34 + 26 * grain[px, py])
        if fade > 0:
            size = 3 if fade > .55 else 2
            ink = (214, 248, 255) if grain[px, py] < .5 else (150, 190, 255)
            out.fill((*ink, round(255 * fade)), (left + px + round(3 * sin(age * .3 + px)), top + py - round(age * (.7 + .6 * grain[px, py])), size, size))
    return out


def _padded(im, n):
    out = pg.Surface((im.get_width() + 2 * n, im.get_height() + 2 * n), pg.SRCALPHA)
    out.blit(im, (n, n))
    return out


def head(look, size, view='s'):
    """Rosto para listas e cartões."""
    look = fixed(look)
    if look[0]:
        im = cell(look, view, 'idle').subsurface((34, 2, 60, 52))
    else:
        from vale.actors.actors import RIGS
        im = dress(RIGS['trainer'].draw(0, 0, False, 'front')[0], look)
        box = im.get_bounding_rect(80)
        im = im.subsurface((box.centerx - 17, box.top - 1, 34, 30))
    k = size / im.get_width()
    return pg.transform.smoothscale(im, (size, round(im.get_height() * k)))
