"""Superfície da água do Vale: profundidade, ondas na margem, luz, reflexos e chuva.

O chão assado mostra o fundo. Aqui entra a água por cima, desenhada na grade de
arte (2 px de tela) a partir do campo gerado por tools/world/water_field.py.
O tempo é sempre o da simulação: na pausa a água também para.
"""
from functools import lru_cache
from math import floor, sin

import numpy as np
import pygame as pg
from pygame import Vector2 as V
from vale.paths import MAPS_DIR

GROUND = MAPS_DIR / "vale" / "ground"
LAND = 12          # faixa de areia que a onda pode molhar, em pixels de arte
SIZE = 192         # lado do ladrilho da superfície
FRAMES = 32
RATE = 9           # quadros da superfície por segundo
BEAT = 4.6         # segundos entre duas ondas na praia
LEVELS, PHASES = 8, 32
TICKS = 20         # passos por segundo da espuma

# Cor por distância da margem: raso, meio e fundo.
SEA = [(0, (138, 226, 202), 96), (7, (92, 208, 196), 132), (22, (48, 172, 190), 176),
       (52, (28, 124, 172), 214), (115, (22, 88, 146), 236)]
LAKE = [(0, (120, 196, 206), 90), (8, (66, 150, 178), 140), (30, (38, 100, 146), 196),
        (115, (26, 66, 116), 228)]


@lru_cache(1)
def field():
    im = pg.image.load(GROUND / "water.png")
    return np.ascontiguousarray(pg.surfarray.pixels2d(im).T).copy()


@lru_cache(1)
def tiles():
    im = pg.image.load(GROUND / "waves.png")
    a = pg.surfarray.pixels2d(im).T
    cols = a.shape[1] // SIZE
    return np.stack([a[f // cols * SIZE:][:SIZE, f % cols * SIZE:][:, :SIZE] for f in range(FRAMES)]).copy()


def depth(pos):
    """Distância até a margem em pixels de arte. Negativa na areia, None em terra."""
    from vale.world.vale import ORIGIN
    x, y = floor((pos.x - ORIGIN.x) / 2) + 1024, floor((pos.y - ORIGIN.y) / 2) + 2560
    f = field()
    if not (0 <= x < f.shape[1] and 0 <= y < f.shape[0]) or not f[y, x]:
        return None
    return int(f[y, x] & 127) - LAND


@lru_cache(4)
def base(lake):
    """Tabela fixa [nível, fase, sombra, distância] em float RGBA."""
    stops = LAKE if lake else SEA
    d = np.arange(128) - LAND
    at = [q[0] for q in stops]
    # Degraus curtos lembram pixel art, sem listras grandes.
    k = np.where(d < 30, d // 2 * 2, d // 4 * 4)
    rgb = np.stack([np.interp(k, at, [q[1][c] for q in stops]) for c in range(3)], -1)
    alpha = np.interp(k, at, [q[2] for q in stops])
    out = np.zeros((LEVELS, PHASES, 2, 128, 4), np.float32)
    shallow = np.clip(1 - d / 46, 0, 1)
    for n in range(LEVELS):
        # No raso a rede de luz clareia bastante. No fundo sobram só as cristas.
        near = (0, 0, 4, 10, 22, 42, 66, 92)[n]
        deep = (-9, -6, -2, 0, 5, 13, 28, 50)[n]
        lift = near * shallow + deep * (1 - shallow)
        out[n, ..., :3] = rgb + lift[:, None] * np.array((.62, .92, .9))
        out[n, ..., 3] = np.clip(alpha + np.maximum(0, lift) * .9, 0, 250)
    out[:, :, 1, :, :3] *= (.5, .58, .68)
    out[:, :, 1, :, 3] = np.maximum(out[:, :, 1, :, 3], 190)
    out[..., :LAND + 1, :] = 0
    return out


@lru_cache(4)
def table(tick, lake, swell):
    """Cores do instante. swell vai de 0 (rio calmo) a 8 (mar)."""
    t, swell = tick / TICKS, swell / 8
    out = base(lake).copy()
    d = (np.arange(128) - LAND)[None, :].astype(np.float32)
    s = ((t / BEAT + np.arange(PHASES) / PHASES) % 1)[:, None]
    if lake:
        edge = (d > 0) & (d <= 1 + (np.sin(6.283 * s) > .2))
        paint(out, edge, (176, 226, 232), 170)
    else:
        reach = 2 + 7 * swell                     # avanço sobre a areia
        far = 9 + 21 * swell                      # onde a onda aparece
        crest = -reach + (far + reach) * (1 - s) ** 1.25
        # Cada trecho da margem tem força própria, para a linha não virar contorno.
        force = (.55 + .45 * np.sin(np.arange(PHASES) * 6.283 / PHASES + t * .31))[:, None]
        thick = (.6 + 2.2 * s * (.4 + .6 * swell)) * (.45 + .55 * force)
        # O recuo da onda anterior arrasta uma linha fina de espuma.
        back = -reach + (reach + 3) * np.clip(s * 1.7, 0, 1) ** 1.5
        film = (d <= 0) & (d > np.maximum(-reach, np.where(s > .82, crest, back)))
        wet = (d <= 0) & (d > -reach - 2)
        front = (d > crest - thick * .5) & (d <= crest + thick * .5) & (s > .16)
        trail = (d > crest) & (d < crest + 6 * s + 1) & (s > .5)
        foam = (abs(d - back) < .8 + .5 * (s < .3)) & (s < .8)
        paint(out, wet, (112, 82, 50), 78)
        paint(out, film, (150, 222, 204), 120)
        paint(out, trail, (190, 240, 226), 120, blend=.45)
        paint(out, front & (s < .45), (170, 236, 224), 190, blend=.6)
        paint(out, front & (s >= .45), (240, 255, 247), 150 + 90 * swell, blend=.55 + .45 * swell)
        paint(out, foam & (force > .4), (222, 248, 236), 130 + 60 * swell, blend=.6 + .3 * swell)
    rgba = np.clip(out, 0, 255).astype(np.uint8)
    rgba[..., 0, :] = 0
    # BGRA é o formato da tela: colar nele custa bem menos.
    return np.ascontiguousarray(rgba[..., [2, 1, 0, 3]]).view(np.uint32).reshape(-1)


def paint(out, mask, color, alpha, blend=1.):
    i, j = np.nonzero(mask)
    old = out[:, i, :, j]
    new = np.array((*color, alpha), np.float32)
    mixed = old + (new - old) * blend
    mixed[..., 3] = np.maximum(mixed[..., 3], old[..., 3] * (blend < 1))
    out[:, i, :, j] = mixed


def view(cam, size):
    """Recorte do campo sob a câmera e o canto dele na tela."""
    from vale.world.vale import ORIGIN
    ox, oy = map(round, cam - ORIGIN)
    x, y = ox // 2 + 1024, oy // 2 + 2560
    w, h = size[0] // 2 + 2, size[1] // 2 + 2
    f = field()
    x0, y0 = max(0, x), max(0, y)
    a = f[y0:max(y0, min(f.shape[0], y + h)), x0:max(x0, min(f.shape[1], x + w))]
    return a, x0, y0, ((x0 - x) * 2 - ox % 2, (y0 - y) * 2 - oy % 2)


def draw(s, g, cam, lake=False):
    """Pinta a superfície sobre o chão. Devolve False quando não há água em cena."""
    a, x, y, (left, top) = view(cam, s.get_size())
    g.water_view = None
    rows = np.flatnonzero(a.any(1)) if a.size else ()
    if not len(rows):
        return False
    lo, hi = rows[0], rows[-1] + 1
    cols = np.flatnonzero(a[lo:hi].any(0))
    u, v = cols[0], cols[-1] + 1
    a = a[lo:hi, u:v]
    x, y, left, top = x + u, y + lo, left + int(u) * 2, top + int(lo) * 2
    h, w = a.shape
    t = g.t if g.effects else 0
    # O rio desce para o mar. O lago da gruta não tem corrente.
    flow = 0 if lake else t * 7
    xs, ys = np.arange(x, x + w), np.arange(y, y + h)
    tile = tiles()
    f1, f2 = int(t * RATE) % FRAMES, int(t * RATE * .6 + 11) % FRAMES
    net = tile[f1].take((ys - int(flow)) % SIZE, 0).take(xs % SIZE, 1)
    # A segunda camada, maior e mais lenta, quebra a repetição do ladrilho.
    wide = tile[f2].take((ys // 3 - int(flow * .2)) % SIZE, 0).take((xs // 3 + int(t * 1.3)) % SIZE, 1)
    level = (net.astype(np.uint16) * 3 + wide * 2).astype(np.uint16) // 160
    # Fases por posição: as ondas não quebram na praia inteira ao mesmo tempo.
    px = (16 * (6.4 * np.sin(xs * .021) + xs * .07)).astype(np.int32) + xs * 5 % 6
    py = (16 * (6 * np.sin(ys * .027) + ys * .06)).astype(np.int32) + ys * 7 % 6
    phase = ((px[None, :] + py[:, None]) >> 4) % PHASES
    index = a.astype(np.uint16) | (phase.astype(np.uint16) << 8) | (np.minimum(level, LEVELS - 1) << 13)
    swell = 0 if lake else round(min(8, max(0, (y + h / 2 - 2560) / 32 - 20)))
    out = table(int(t * TICKS), lake, swell).take(index)
    im = pg.image.frombuffer(out, (w, h), "BGRA")
    s.blit(pg.transform.scale(im, (w * 2, h * 2)), (left, top))
    g.water_view = a, left, top
    if g.weather.rain > .08 and not lake:
        rings(s, g, a, left, top, x, y)
    return True


def rings(s, g, a, left, top, x, y):
    """Pingos de chuva: anéis curtos em pontos fixos do mundo."""
    step = 26
    h, w = a.shape
    for j in range(y // step, (y + h) // step + 1):
        for i in range(x // step, (x + w) // step + 1):
            seed = (i * 7349 + j * 9151) % 997 / 997
            beat = g.t * 1.25 + seed * 9
            k, n = beat % 1, int(beat)
            if (seed * 61 + n * .37) % 1 > g.weather.rain * .9:
                continue
            u = i * step + int((seed * 733 + n * 11) % step) - x
            v = j * step + int((seed * 389 + n * 17) % step) - y
            if not (0 <= u < w and 0 <= v < h) or (a[v, u] & 127) < LAND + 4:
                continue
            q = left + u * 2, top + v * 2
            if k < .16:
                pg.draw.rect(s, "#e8fbff", (q[0], q[1] - 4, 2, 4))
            r = 3 + 13 * k
            color = pg.Color("#c8f2f4").lerp("#4f9fbe", k)
            pg.draw.ellipse(s, color, (q[0] - r, q[1] - r * .45, 2 * r, r * .9), 2 if k < .4 else 1)


@lru_cache(8)
def streak(level):
    """Rastro vertical de um lampião aceso na água."""
    a = pg.Surface((15, 60), pg.SRCALPHA)
    for y in range(60):
        k = (1 - y / 60) ** 1.4 * level / 7
        for x in range(15):
            b = max(0, 1 - abs(x - 7) / (4 + 3 * sin(y * .9) ** 2))
            a.set_at((x, y), (255, 214, 130, round(210 * k * b)))
    return a


def reflect(s, g, images, props, lights=(), night=0):
    """Espelha na água o que está na margem, na ponte ou sobre ela."""
    if not g.effects or not getattr(g, "water_view", None):
        return 0
    a, left, top = g.water_view
    h, w = a.shape
    count = 0
    layer = None
    items = [(im, V(pos), sort + 5) for im, pos, sort in props if im.get_width() > 34]
    items += [(im, V(q.x - im.get_width() / 2, q.y - (o[0] if o else m.rig.anchor)), q.y)
              for q, im, m, *o in images]
    for im, pos, foot in sorted(items, key=lambda q: q[2]):
        tall = foot - pos.y
        iw = im.get_width()
        x, y = int(pos.x - left) // 2, int(foot - top) // 2
        span = int(tall * .36)
        if span < 6 or x >= w or x + iw // 2 <= 0 or y >= h or y + span <= 0:
            continue
        # Só vale a pena espelhar quando há água logo abaixo da base.
        if not (a[max(0, y):y + span:4, max(0, x):x + iw // 2:4] > LAND + 1).any():
            continue
        if layer is None:
            layer = pg.Surface((w, h), pg.SRCALPHA)
        cut = im.subsurface((0, 0, iw, max(1, min(im.get_height(), int(tall)))))
        layer.blit(pg.transform.flip(pg.transform.scale(cut, (iw // 2, span)), False, True), (x, y))
        count += 1
    if layer is None and not (night > .25 and lights):
        return 0
    if layer is None:
        layer = pg.Surface((w, h), pg.SRCALPHA)
    layer.fill((112, 164, 182, 118), special_flags=pg.BLEND_RGBA_MULT)
    if night > .25:
        for q in lights:
            im = streak(round(7 * min(1, night)))
            layer.blit(im, ((q[0] - left) // 2 - 7, (q[1] - top) // 2))
    # Cada linha treme um pouco. O tremor cresce longe da base e segue o relógio.
    moved = pg.Surface((w, h), pg.SRCALPHA)
    for y in range(0, h, 2):
        d = round(1.5 * sin(y * .33 + g.t * 2.6) + .8 * sin(y * .11 - g.t * 1.7))
        moved.blit(layer, (d, y), (0, y, w, 2))
    alpha = pg.surfarray.pixels_alpha(moved)
    veil = np.clip(((a & 127).astype(np.int16) - LAND - 1) * 22, 0, 255).astype(np.uint16)
    alpha[...] = (alpha * veil.T) >> 8
    del alpha
    s.blit(pg.transform.scale(moved, (w * 2, h * 2)), (left, top))
    return count
