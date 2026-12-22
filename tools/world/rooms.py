"""Interiores do Vale na mesma linguagem pintada das cidades.

Cada sala é composta em 550 x 330 e salva em dobro. Peças prontas vêm de
assets/maps/vale. O caminho livre vai de x 132 a 422, abaixo de y 184.
Rode: python tools/world/rooms.py [nome ...]
"""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import numpy as np
import pygame as pg

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.game import ensure_display
from vale.paths import MAPS_DIR
from vale.world.contact import PAD, footing

W, H, BASE = 550, 330, 122          # BASE: linha entre parede e piso
C = pg.Color
INK = "#2a1712"


def noise(shape, step, rng):
    """Ruído suave por interpolação de uma grade pequena."""
    h, w = shape
    g = rng.random((h // step + 3, w // step + 3))
    y, x = np.mgrid[:h, :w] / step
    i, j = y.astype(int), x.astype(int)
    u, v = y - i, x - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return ((g[i, j] * (1 - v) + g[i, j + 1] * v) * (1 - u) + (g[i + 1, j] * (1 - v) + g[i + 1, j + 1] * v) * u) * 2 - 1


def tones(rgb, k):
    return np.array(rgb, float) + k[..., None] * np.array((1, .82, .62))


def shade(c, k):
    return C(c).lerp("white" if k > 0 else INK, abs(k))


# ----- piso e parede ----------------------------------------------------------
def floor(kind, rgb, rng):
    h = H - BASE
    y, x = np.mgrid[:h, :W]
    fine, broad = noise((h, W), 3, rng), noise((h, W), 46, rng)
    if kind == "madeira":
        row = y // 13
        shift = rng.integers(0, 90, h // 13 + 2)[row]
        plank = (x + shift) // 92
        tone = rng.random((h // 13 + 2, W // 92 + 4))[row, plank] * 26 - 13
        grain = np.sin((y + 2.4 * noise((h, W), 31, rng)) * 1.9 + tone) * 4 + noise((h, W), 9, rng) * 5
        edge = y % 13
        k = tone + grain + 5 * fine + 9 * broad
        k += np.where(edge == 0, -44, np.where(edge == 1, 15, np.where(edge == 12, -12, 0)))
        k += np.where((x + shift) % 92 == 0, -40, 0)
        nail = ((x + shift) % 92 == 4) & ((edge == 4) | (edge == 9))
        k = np.where(nail, -46, k)
    elif kind == "ladrilho":
        a, b = x % 26, y % 22
        tone = rng.random((h // 22 + 1, W // 26 + 1))[y // 22, x // 26] * 12 - 6
        alt = ((x // 26 + y // 22) % 2) * 13
        k = tone - alt + 3 * fine + 5 * broad
        k += np.where((a == 0) | (b == 0), -34, np.where((a == 1) | (b == 1), 13, 0))
        k += np.where(((x + 2 * y) % 26 < 4) & (b > 3) & (b < 13), 6, 0)
    elif kind == "tatame":
        # Esteiras de 88 × 44 com faixa verde na emenda, em fiadas alternadas.
        row = y // 44
        u, v = (x + row % 2 * 44) % 88, y % 44
        k = 4 * fine + 6 * broad + np.where(y % 3 == 0, -7, 2) + (((x + row % 2 * 44) // 88 + row) % 2) * 8
        out = tones(rgb, k)
        band = (v < 3) | (v > 41)
        out[band] = tones((78, 112, 76), 4 * fine)[band]
        out[(u < 1)] = tones((120, 116, 82), 4 * fine)[(u < 1)]
        return out
    else:                                                       # pedra
        row = y // 17
        shift = rng.integers(0, 34, h // 17 + 2)[row]
        a, b = (x + shift) % 34, y % 17
        tone = rng.random((h // 17 + 2, W // 34 + 3))[row, (x + shift) // 34] * 30 - 15
        k = tone + 9 * fine + 8 * broad
        k += np.where((a < 1) | (b < 1), -48, np.where((a == 1) | (b == 1), 16, np.where((a == 33) | (b == 16), -14, 0)))
    return tones(rgb, k)


def wall(kind, rgb, trim, rng):
    y, x = np.mgrid[:BASE, :W]
    fine, broad = noise((BASE, W), 3, rng), noise((BASE, W), 38, rng)
    k = 4 * fine + 9 * broad - (y < 30) * (30 - y) * .7
    if kind == "tijolo":
        row = y // 9
        a, b = (x + row % 2 * 10) % 20, y % 9
        k += rng.random((15, 30))[row, (x + row % 2 * 10) // 20] * 26 - 13
        k += np.where((a == 0) | (b == 0), -34, np.where(b == 1, 12, 0))
    elif kind == "tabua":
        a = x % 17
        k += rng.random(W // 17 + 1)[x // 17] * 22 - 11 + 5 * np.sin(x * 1.3 + noise((BASE, W), 23, rng) * 4)
        k += np.where(a == 0, -40, np.where(a == 1, 13, 0))
    out = tones(rgb, k)
    # Lambri baixo, com molduras.
    low = y >= 82
    a = (x - 5) % 36
    t = 5 * fine + 6 * broad + np.where((a < 2) | (y == 82), -36, np.where((a == 2) | (y == 83), 18, 0))
    t += np.where((a > 7) & (a < 30) & (y > 91) & (y < 112), -9, 0)
    t += np.where(((a == 7) | (a == 30)) & (y > 90) & (y < 113) | ((y == 91) | (y == 112)) & (a > 6) & (a < 31), -24, 0)
    out[low] = tones(trim, t)[low]
    foot = y >= BASE - 6
    out[foot] = tones(np.array(trim) * .72, 5 * fine + np.where(y == BASE - 6, 34, 0))[foot]
    return out


def beam(s, rect, c):
    r = pg.Rect(rect)
    pg.draw.rect(s, INK, r.inflate(2, 2))
    pg.draw.rect(s, c, r)
    if r.w > r.h:
        pg.draw.line(s, shade(c, .3), r.topleft, (r.right - 1, r.y))
        pg.draw.line(s, shade(c, -.35), (r.x, r.bottom - 1), (r.right - 1, r.bottom - 1))
        for x in range(r.x + 9, r.right - 14, 31):
            pg.draw.line(s, shade(c, -.2), (x, r.y + 3), (x + 13, r.y + 3))
    else:
        pg.draw.line(s, shade(c, .3), r.topleft, (r.x, r.bottom - 1))
        pg.draw.line(s, shade(c, -.35), (r.right - 1, r.y), (r.right - 1, r.bottom - 1))


# ----- peças desenhadas --------------------------------------------------------
FRAME = ["#8a5530", "#b77b46", "#6d3f26", "#a56a3b", "#e0a663"]       # moldura das janelas da sala atual
WHITE = ["#c3ced6", "#f4f8fa", "#dbe4ea", "#d2dce3", "#ffffff"]


def window(s, x, view="mata", w=50, h=52, y=20):
    r = pg.Rect(x - w // 2, y, w, h)
    pg.draw.rect(s, INK, r.inflate(10, 10))
    pg.draw.rect(s, FRAME[0], r.inflate(8, 8))
    pg.draw.rect(s, FRAME[1], r.inflate(8, 8), 1)
    pane = pg.Surface(r.size)
    sea = view == "mar"
    for j in range(h):
        pane.fill(C("#8fd3ee").lerp("#e6f7ee", j / h), (0, j, w, 1))
    rng = Random(x)
    for i in range(3):
        cx, cy = rng.randrange(w), rng.randrange(6, 20)
        for d in (-6, 0, 6):
            pg.draw.ellipse(pane, "#f7fdfb", (cx + d - 5, cy - abs(d) // 3, 11, 6))
    if sea:
        for j in range(30, h):
            pane.fill(C("#3da3bf").lerp("#1c6695", (j - 30) / 22), (0, j, w, 1))
        for i in range(12):
            a, b = rng.randrange(w), rng.randrange(32, h)
            pg.draw.line(pane, "#a9e8e4", (a, b), (a + 5, b))
        pg.draw.polygon(pane, "#f5eee0", [(w * .62, 20), (w * .62, 32), (w * .8, 32)])
        pg.draw.line(pane, "#6c412b", (w * .55, 34), (w * .82, 34), 2)
    else:
        for i in range(26):
            a, b, q = rng.randrange(-4, w + 4), rng.randrange(27, h + 6), rng.randrange(6, 11)
            pg.draw.circle(pane, ("#2e6b39", "#438c3f", "#69ab49")[i * 3 // 26], (a, b + 6 - i // 5), q)
        for i in range(30):
            pane.set_at((rng.randrange(w), rng.randrange(30, h)), "#a5d160")
    s.blit(pane, r)
    for i in range(2):                  # brilho do vidro
        pg.draw.line(s, "#e9fbff", (r.x + 6 + i * 5, r.y + 20), (r.x + 20 + i * 5, r.y + 4))
    pg.draw.rect(s, FRAME[2], (r.centerx - 1, r.y, 3, h))
    pg.draw.rect(s, FRAME[2], (r.x, r.y + h // 2 - 1, w, 3))
    pg.draw.rect(s, FRAME[3], (r.x - 7, r.bottom + 3, w + 14, 5))
    pg.draw.rect(s, FRAME[4], (r.x - 7, r.bottom + 3, w + 14, 1))


def goods(s, r, kind, rng):
    """Conteúdo de uma prateleira. r é o vão entre duas tábuas."""
    wide, step = {"tecidos": (17, 19), "paes": (15, 18), "potes": (11, 13), "mel": (9, 11), "vasos": (14, 17), "bolas": (13, 15)}.get(kind, (0, 0))
    x = r.x + 2
    if step:                                                     # nunca um item cortado na lateral
        n = (r.w - wide) // step + 1
        x = r.x + (r.w - (n - 1) * step - wide) // 2
    while x < r.right - 5:
        if step and x + wide > r.right:
            break
        if kind == "livros":
            w, h = rng.randrange(4, 7), rng.randrange(r.h - 7, r.h - 2)
            if x + w > r.right:
                break
            c = rng.choice(["#a33a35", "#2f6c80", "#3d7a4c", "#c48a34", "#6a4a86", "#d9c8a0"])
            pg.draw.rect(s, c, (x, r.bottom - h, w, h))
            pg.draw.line(s, shade(c, .35), (x, r.bottom - h), (x, r.bottom - 1))
            pg.draw.line(s, shade(c, -.4), (x + w - 1, r.bottom - h), (x + w - 1, r.bottom - 1))
            pg.draw.line(s, "#e8c574", (x + 1, r.bottom - h + 3), (x + w - 2, r.bottom - h + 3))
            x += w
        elif kind == "tecidos":
            c = rng.choice(["#c74b50", "#e2a33f", "#3f8fa8", "#5b9a57", "#8a5a9e", "#e8dcc0", "#dd7f9a"])
            for j in range(2):
                q = pg.Rect(x, r.bottom - 8 - 7 * j, 17, 7)
                pg.draw.rect(s, INK, q.inflate(0, 1), border_radius=3)
                pg.draw.rect(s, shade(c, .12 - .3 * j), q.inflate(-1, -1), border_radius=3)
                pg.draw.circle(s, shade(c, .5), (q.right - 4, q.centery), 2)
            x += 19
        elif kind == "paes":
            c = rng.choice(["#d9923f", "#c97c30", "#e6ad58"])
            q = pg.Rect(x, r.bottom - 9, 15, 9)
            pg.draw.ellipse(s, INK, q.inflate(2, 2))
            pg.draw.ellipse(s, c, q)
            pg.draw.ellipse(s, shade(c, .38), (x + 2, q.y + 1, 9, 3))
            for i in range(3):
                pg.draw.line(s, "#8c4a1c", (x + 4 + i * 3, q.y + 2), (x + 3 + i * 3, q.y + 6))
            x += 18
        elif kind == "potes":
            c = rng.choice(["#d8566a", "#edb443", "#6aa84f", "#5f9ecc", "#a678c4"])
            pg.draw.rect(s, INK, (x, r.bottom - 14, 11, 14), border_radius=3)
            pg.draw.rect(s, "#d8eef0", (x + 1, r.bottom - 12, 9, 11), border_radius=2)
            pg.draw.rect(s, c, (x + 1, r.bottom - 9, 9, 8), border_radius=2)
            pg.draw.line(s, "#ffffff", (x + 2, r.bottom - 11), (x + 2, r.bottom - 4))
            pg.draw.rect(s, "#9a6a3a", (x + 2, r.bottom - 15, 7, 3))
            x += 13
        elif kind == "mel":
            jar(s, x + 4, r.bottom - 2, rng.randrange(3))
            x += 11
        elif kind == "vasos":
            for _ in range(9):
                pg.draw.circle(s, rng.choice(["#3f8a4e", "#63ab54", "#2f6b3d"]), (x + rng.randrange(1, 13), r.bottom - rng.randrange(8, 15)), 2)
            if rng.random() < .7:
                pg.draw.circle(s, rng.choice(["#f2a3c0", "#ffd95e", "#c59cf0", "#ffffff"]), (x + rng.randrange(3, 11), r.bottom - rng.randrange(9, 14)), 2)
            pg.draw.polygon(s, INK, [(x + 1, r.bottom - 9), (x + 13, r.bottom - 9), (x + 11, r.bottom), (x + 3, r.bottom)])
            pg.draw.polygon(s, "#c8683c", [(x + 2, r.bottom - 8), (x + 12, r.bottom - 8), (x + 10, r.bottom - 1), (x + 4, r.bottom - 1)])
            x += 17
        elif kind == "bolas":
            c = rng.choice(["#dc3b3f", "#dc3b3f", "#3a78cf", "#2f2f38"])
            q = (x + 6, r.bottom - 7)
            pg.draw.circle(s, INK, q, 7)
            pg.draw.circle(s, "#f3f4f2", q, 6)
            pg.draw.circle(s, c, q, 6, draw_top_left=True, draw_top_right=True)
            pg.draw.line(s, INK, (q[0] - 6, q[1]), (q[0] + 5, q[1]))
            pg.draw.circle(s, "#ffffff", q, 2)
            pg.draw.line(s, shade(c, .6), (q[0] - 3, q[1] - 4), (q[0] - 2, q[1] - 5))
            x += 15
        else:                                                    # caixas e latas
            c = rng.choice(["#b5834e", "#8f633c", "#4d8395", "#a9503e"])
            w, h = rng.randrange(12, 20), rng.randrange(9, r.h - 3)
            if x + w > r.right:
                break
            pg.draw.rect(s, INK, (x, r.bottom - h, w, h))
            pg.draw.rect(s, c, (x + 1, r.bottom - h + 1, w - 2, h - 1))
            pg.draw.line(s, shade(c, .4), (x + 1, r.bottom - h + 1), (x + w - 2, r.bottom - h + 1))
            pg.draw.rect(s, shade(c, -.25), (x + w // 2 - 1, r.bottom - h + 1, 3, h - 1))
            x += w + 2


def grounded(s, r):
    """Sombra rente a um móvel reto, encostada na base inteira."""
    r = pg.Rect(r)
    for d, a in ((5, 34), (3, 48), (1, 78)):
        m = pg.Surface((r.w + d, r.h + d), pg.SRCALPHA)
        m.fill((18, 14, 12, a))
        s.blit(m, r)


def shelf(s, x, y, w, rows, kind, wood="#80502f", seed=0, tall=20):
    """Estante. y é o pé do móvel."""
    rng = Random(seed or x * 7 + y)
    h = rows * tall + 5
    r = pg.Rect(x, y - h, w, h)
    grounded(s, pg.Rect(x - 2, y - 4, w + 4, 4))
    pg.draw.rect(s, INK, r.inflate(4, 2))
    pg.draw.rect(s, shade(wood, -.55), r)
    kinds = kind.split("/")
    for n in range(rows):
        q = pg.Rect(x + 3, r.y + 3 + n * tall, w - 6, tall - 3)
        pg.draw.rect(s, shade(wood, -.7), q)
        s.set_clip(q)
        goods(s, q, kinds[n % len(kinds)], rng)
        s.set_clip(None)
        pg.draw.rect(s, wood, (x, q.bottom, w, 3))
        pg.draw.line(s, shade(wood, .35), (x, q.bottom), (x + w - 1, q.bottom))
    for q in (r.x, r.right - 3):
        pg.draw.rect(s, wood, (q, r.y, 3, h))
        pg.draw.line(s, shade(wood, .3), (q, r.y), (q, r.bottom - 1))
    pg.draw.rect(s, shade(wood, .1), (r.x - 2, r.y - 2, w + 4, 4))
    pg.draw.line(s, shade(wood, .45), (r.x - 2, r.y - 2), (r.right + 1, r.y - 2))


def counter(s, wood, cloth, x=166, w=218, y=119, foot=168, modern=False):
    r = pg.Rect(x, y, w, foot - y)
    grounded(s, pg.Rect(x - 3, foot - 6, w + 6, 8))
    pg.draw.rect(s, INK, r.inflate(6, 4), border_radius=3)
    pg.draw.rect(s, shade(wood, -.12), (x, y + 17, w, r.h - 17))
    if modern:
        pg.draw.rect(s, cloth, (x, y + 28, w, 11))
        pg.draw.rect(s, shade(cloth, .3), (x, y + 28, w, 1))
        pg.draw.rect(s, "#56636f", (x, foot - 4, w, 4))
    else:
        for i in range(6):
            q = pg.Rect(x + 5 + i * (w - 6) // 6, y + 22, (w - 6) // 6 - 5, r.h - 28)
            pg.draw.rect(s, shade(wood, -.32), q)
            pg.draw.line(s, shade(wood, -.6), q.topleft, q.topright)
            pg.draw.line(s, shade(wood, -.6), q.topleft, q.bottomleft)
            pg.draw.line(s, shade(wood, .22), q.bottomleft, q.bottomright)
    top = pg.Rect(x - 4, y, w + 8, 16)
    pg.draw.rect(s, INK, top.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, shade(wood, .16), top, border_radius=2)
    for j in range(3, 14, 4):
        for i in range(top.x + j * 3, top.right - 24, 47):
            pg.draw.line(s, shade(wood, .02), (i, y + j), (i + 23, y + j))
    pg.draw.line(s, shade(wood, .55), (top.x + 2, y), (top.right - 3, y))
    pg.draw.rect(s, shade(wood, -.3), (top.x, y + 14, top.w, 3))
    if not modern:
        q = pg.Rect(x + w // 2 - 22, y + 3, 44, 34)
        pts = [q.topleft, q.topright, (q.right, q.bottom), (q.centerx, q.bottom + 7), (q.x, q.bottom)]
        pg.draw.polygon(s, INK, [(a + (1 if a > q.centerx else -1), b + 1) for a, b in pts])
        pg.draw.polygon(s, cloth, pts)
        pg.draw.lines(s, "#e9bd68", False, [(q.x + 2, q.y), (q.x + 2, q.bottom - 1), (q.centerx, q.bottom + 4), (q.right - 3, q.bottom - 1), (q.right - 3, q.y)])
    emblem(s, x + w // 2, y + 33 if modern else y + 26, 8)


def emblem(s, x, y, r):
    pg.draw.circle(s, INK, (x, y), r + 1)
    pg.draw.circle(s, "#f5efe2", (x, y), r)
    pg.draw.circle(s, "#d8383c", (x, y), r, draw_top_left=True, draw_top_right=True)
    pg.draw.line(s, INK, (x - r, y), (x + r - 1, y), max(1, r // 4))
    pg.draw.circle(s, INK, (x, y), max(2, r // 3 + 1))
    pg.draw.circle(s, "white", (x, y), max(1, r // 3 - 1))


def rug(s, c, gold="#e2b666", mark=None):
    r = pg.Rect(142, 190, 266, 116)
    for y in range(r.y + 3, r.bottom - 2, 4):
        for a, b in ((r.x - 7, r.x), (r.right, r.right + 7)):
            pg.draw.line(s, INK, (a, y + 1), (b, y + 1))
            pg.draw.line(s, "#e6d3a4", (a, y), (b, y))
    pg.draw.rect(s, INK, r.inflate(2, 2))
    pg.draw.rect(s, c, r)
    tex = Random(3)
    for _ in range(3600):
        q = tex.randrange(r.x, r.right), tex.randrange(r.y, r.bottom)
        s.set_at(q, shade(c, tex.choice((-.16, .09))))
    pg.draw.rect(s, gold, r.inflate(-10, -10), 2)
    pg.draw.rect(s, shade(c, -.3), r.inflate(-18, -18), 4)
    pg.draw.rect(s, gold, r.inflate(-28, -28), 1)
    for x in range(r.x + 18, r.right - 12, 12):
        for y in (r.y + 10, r.bottom - 11):
            pg.draw.polygon(s, gold, [(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)])
    for y in range(r.y + 20, r.bottom - 12, 12):
        for x in (r.x + 10, r.right - 11):
            pg.draw.polygon(s, gold, [(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)])
    leaf = lambda q, a, n, c: pg.draw.polygon(s, c, [(q[0] + n * cos(a + d) * f, q[1] + n * .8 * sin(a + d) * f)
                                                     for d, f in ((0, 1), (.7, .55), (pi, .15), (-.7, .55))])
    for sx in (-1, 1):                   # dois ramos ligados pelo caule
        path = [(r.centerx + sx * 62 * cos(a), r.centery + 33 * sin(a)) for a in np.linspace(1.35, -1.0, 24)]
        pg.draw.lines(s, gold, False, path)
        for i in range(2, 24, 3):
            a = np.arctan2(path[i][1] - path[i - 1][1], path[i][0] - path[i - 1][0])
            for side in (-1, 1):
                leaf(path[i], a + side * .85, 10, shade(gold, -.12 * (side > 0)))
        leaf(path[-1], np.arctan2(path[-1][1] - path[-2][1], path[-1][0] - path[-2][0]), 10, gold)
    x, y = r.center
    if mark == "agulha":
        for dy in (-17, 12):             # carretel com linha e agulha
            pg.draw.rect(s, gold, (x - 15, y + dy, 24, 5))
        for j in range(-11, 12, 3):
            pg.draw.line(s, shade(gold, .25 if j % 2 else -.1), (x - 11, y + j + 1), (x + 4, y + j - 1), 2)
        pg.draw.line(s, gold, (x + 17, y - 17), (x + 17, y + 16), 2)
        pg.draw.ellipse(s, gold, (x + 14, y - 19, 7, 10), 2)
        pg.draw.lines(s, gold, False, [(x + 4, y + 8), (x + 10, y + 13), (x + 13, y + 4), (x + 17, y - 14)])
    elif mark == "trigo":
        for i in range(6):
            for d in (-1, 1):
                pg.draw.ellipse(s, gold, (x - 4 + d * 6, y - 20 + i * 6, 8, 6))
        pg.draw.line(s, gold, (x, y - 18), (x, y + 22), 2)
    elif mark == "peixe":
        pg.draw.ellipse(s, gold, (x - 24, y - 10, 38, 21))
        pg.draw.polygon(s, gold, [(x + 10, y), (x + 26, y - 11), (x + 26, y + 11)])
        pg.draw.circle(s, c, (x - 14, y - 2), 2)
    elif mark == "ancora":
        pg.draw.line(s, gold, (x, y - 18), (x, y + 18), 4)
        pg.draw.line(s, gold, (x - 10, y - 9), (x + 10, y - 9), 3)
        pg.draw.circle(s, gold, (x, y - 21), 5, 2)
        pg.draw.arc(s, gold, (x - 19, y - 12, 38, 32), pi, 2 * pi, 4)
    elif mark == "livro":
        for d in (-1, 1):
            pg.draw.polygon(s, gold, [(x, y - 10), (x + d * 25, y - 15), (x + d * 25, y + 11), (x, y + 16)], 2)
            for j in range(3):
                pg.draw.line(s, gold, (x + d * 5, y - 4 + j * 6), (x + d * 20, y - 7 + j * 6))
    elif mark == "sol":
        for i in range(12):
            a = i * pi / 6
            pg.draw.line(s, gold, (x + 13 * cos(a), y + 11 * sin(a)), (x + 23 * cos(a), y + 19 * sin(a)), 2)
        pg.draw.circle(s, gold, (x, y), 9)
    elif mark == "folha":
        pts = [(0, -24), (6, -15), (12, -4), (12, 5), (7, 13), (0, 17), (-7, 13), (-12, 5), (-12, -4), (-6, -15)]
        pg.draw.polygon(s, gold, [(x + a, y + b) for a, b in pts])
        pg.draw.line(s, gold, (x, y + 16), (x + 3, y + 25), 3)
        pg.draw.line(s, c, (x, y - 17), (x, y + 15))
        for j in (-9, -1, 7):
            for d in (-1, 1):
                pg.draw.line(s, c, (x, y + j + 4), (x + d * 7, y + j - 1))
    else:
        emblem(s, x, y, 17)


def lantern(s, x, y=30):
    """Lampião pintado, preso à viga por uma corrente."""
    q = [(9, 0), (17, 7), (17, 20), (15, 25), (24, 29), (23, 36), (21, 38), (21, 55), (23, 59), (18, 64), (-1, 64), (-6, 59),
         (-4, 55), (-4, 38), (-7, 31), (2, 24), (0, 19), (0, 8)]
    im, _ = cut("library/shops.png", (192, 536, 34, 66), [(a + 8, b) for a, b in q], 1)
    im = shrink(im, .56)
    for j in range(7, y + 2, 3):
        pg.draw.rect(s, INK, (x - 1, j, 3, 3))
        s.set_at((x, j + 1), C("#c08a4a"))
    s.blit(im, im.get_rect(midtop=(x, y)))


def cut(path, box, shape, k):
    """Recorta uma peça de uma cena pintada. `shape` está em pixels do recorte."""
    im = pg.image.load(MAPS_DIR / path).convert_alpha().subsurface(box).copy()
    m = pg.Surface(im.get_size(), pg.SRCALPHA)
    pg.draw.polygon(m, "white", shape)
    im.blit(m, (0, 0), special_flags=pg.BLEND_RGBA_MIN)
    return im, k


def shrink(im, k):
    im = pg.transform.smoothscale_by(im, k)
    a = pg.surfarray.pixels_alpha(im)
    a[:] = np.where(a > 120, 255, 0)
    del a
    return im


# Fogo de cada sala, em pixels da tela, para a animação em pallet.FIRES.
def oven(s, x, foot=BASE + 26, k=.64):
    """Forno de pedra da antiga ferraria, com a base completada pela própria alvenaria."""
    q = [(77, 11), (145, 11), (145, 65), (174, 85), (187, 119), (198, 130), (202, 150), (203, 190), (206, 194), (206, 222),
         (48, 222), (48, 200), (44, 190), (39, 170), (36, 148), (37, 122), (50, 92), (72, 68), (77, 65)]
    im, k = cut("library/shops.png", (0, 500, 300, 300), q, k)
    brick = pg.image.load(MAPS_DIR / "library/shops.png").convert().subsurface((172, 721, 33, 40))
    im.fill((0, 0, 0, 0), (0, 222, 48, 60))
    for i in range(5):
        im.blit(pg.transform.flip(brick, i % 2 == 0, False), (47 + 33 * i, 221), (0, 0, min(33, 209 - 47 - 33 * i), 40))
    pg.draw.rect(im, INK, (47, 259, 163, 2))
    im = shrink(im.subsurface((26, 11, 185, 250)), k)
    stand(s, im, x, foot)
    return im.get_rect(midbottom=(x, foot))


def hearth(s, x, flip=False, foot=BASE + 4):
    """Lareira pintada da casa de Kaio."""
    q = [(50, 0), (303, 0), (303, 14), (319, 26), (321, 70), (317, 134), (305, 134), (305, 184), (315, 188), (315, 241),
         (43, 241), (43, 186), (53, 182), (53, 88), (44, 86), (44, 58), (50, 53)]
    r = 1619 / 1100
    im, _ = cut("cottage.png", (round(340 * r), 0, round(322 * r), round(242 * r)), [(a * r, b * r) for a, b in q], 1)
    im = shrink(im, .5 / r)
    if flip:
        im = pg.transform.flip(im, True, False)
    stand(s, im, x, foot)


def board(s, x, y=16, w=112, h=58):
    r = pg.Rect(x - w // 2, y, w, h)
    pg.draw.rect(s, INK, r.inflate(10, 10))
    pg.draw.rect(s, "#a06a3a", r.inflate(8, 8))
    pg.draw.rect(s, "#24514a", r)
    for j in range(5):
        pg.draw.line(s, "#b8d8c8", (r.x + 8, r.y + 10 + 9 * j), (r.x + 8 + (38, 30, 41, 26, 34)[j], r.y + 10 + 9 * j))
    emblem(s, r.right - 28, r.centery - 3, 15)
    pg.draw.rect(s, "#d9b987", (r.x, r.bottom + 2, w, 3))


def chart(s, x, y=14, w=120, h=62):
    """Mapa da região, a partir da arte real do jogo."""
    im = pg.image.load(ROOT / "assets/ui/regiao.png")
    view = pg.transform.smoothscale(im.subsurface((0, 330, im.get_width(), 225)), (w, h))
    view.fill((240, 214, 166), special_flags=pg.BLEND_RGB_MULT)
    pg.draw.rect(s, INK, (x - w // 2 - 6, y - 5, w + 12, h + 10))
    pg.draw.rect(s, "#c9a26a", (x - w // 2 - 5, y - 4, w + 10, h + 8))
    s.blit(view, (x - w // 2, y))


def lens(s, x, y=66):
    """Lanterna do farol, no lugar da janela central."""
    pg.draw.circle(s, INK, (x, y - 14), 41)
    pg.draw.circle(s, "#8b6b45", (x, y - 14), 39)
    pg.draw.circle(s, "#1f6c93", (x, y - 14), 34)
    pg.draw.circle(s, "#9adceb", (x, y - 14), 34, draw_top_left=True, draw_top_right=True)
    for i in range(12):
        a = i * pi / 6
        pg.draw.line(s, "#fff3b0", (x, y - 14), (x + 33 * cos(a), y - 14 + 33 * sin(a)))
    for r, c in ((19, "#8b6b45"), (17, "#f4c451"), (12, "#ffe995"), (6, "#ffffff")):
        pg.draw.circle(s, c, (x, y - 14), r)


def net(s, x, y=18, w=108, h=50):
    pts = lambda t: (x - w / 2 + w * t, y + 13 * sin(pi * t))
    for i in range(13):
        a, b = pts(i / 12), pts(min(1, i / 12 + .22))
        c = pts(max(0, i / 12 - .22))
        pg.draw.line(s, "#d8c293", a, (b[0], b[1] + h))
        pg.draw.line(s, "#b79c69", a, (c[0], c[1] + h))
    for i in range(7):
        a = pts(i / 6)
        pg.draw.circle(s, INK, a, 5)
        pg.draw.circle(s, ("#d94a3a", "#f3ead7")[i % 2], a, 4)


def gear(s, x, y=46, r=36):
    for i in range(12):
        a = i * pi / 6
        q = pg.Rect(0, 0, 13, 13)
        q.center = x + r * cos(a), y + r * sin(a)
        pg.draw.rect(s, INK, q)
        pg.draw.rect(s, "#9c6a3c", q.inflate(-3, -3))
    pg.draw.circle(s, INK, (x, y), r)
    pg.draw.circle(s, "#a8733f", (x, y), r - 2)
    pg.draw.circle(s, "#7a4c2a", (x, y), r - 8, 3)
    for i in range(6):
        a = i * pi / 3
        pg.draw.line(s, "#e0ad6c", (x, y), (x + (r - 10) * cos(a), y + (r - 10) * sin(a)), 4)
    pg.draw.circle(s, INK, (x, y), 9)
    pg.draw.circle(s, "#c9ccd0", (x, y), 7)


def neon(s, x, text, y=24):
    f = pg.font.Font(str(ROOT / "assets/ui/fontes/BarlowCondensed-Bold.ttf"), 30) if (ROOT / "assets/ui/fontes/BarlowCondensed-Bold.ttf").exists() else pg.font.Font(None, 36)
    im = f.render(text, True, "#ffd86b")
    r = im.get_rect(center=(x, y + 16)).inflate(26, 10)
    pg.draw.rect(s, INK, r.inflate(6, 6), border_radius=7)
    pg.draw.rect(s, "#1d5fae", r.inflate(3, 3), border_radius=6)
    pg.draw.rect(s, "#123c78", r, border_radius=5)
    pg.draw.rect(s, "#7fe3ff", r.inflate(-4, -4), 1, border_radius=4)
    s.blit(im, im.get_rect(center=r.center))


def notices(s, x, y=18, w=116, h=54):
    r = pg.Rect(x - w // 2, y, w, h)
    pg.draw.rect(s, INK, r.inflate(8, 8))
    pg.draw.rect(s, "#8a5530", r.inflate(6, 6))
    pg.draw.rect(s, "#c49a62", r)
    rng = Random(5)
    for i in range(5):
        for j in range(2):
            q = pg.Rect(r.x + 5 + i * 22, r.y + 5 + j * 25 + rng.randrange(3), 17, 20)
            pg.draw.rect(s, "#6b4426", q.move(1, 2))
            pg.draw.rect(s, rng.choice(["#f7ecd0", "#efdcb1", "#fbf6e6"]), q)
            pg.draw.rect(s, rng.choice(["#d8566a", "#5f9ecc", "#6aa84f", "#e2a33f"]), (q.x + 4, q.y + 4, 9, 7))
            pg.draw.line(s, "#8d7650", (q.x + 3, q.y + 14), (q.right - 4, q.y + 14))
            pg.draw.circle(s, "#cf3d3d", (q.centerx, q.y + 1), 1)


def herbs(s, x, y=8, w=150):
    pg.draw.line(s, "#6b4426", (x - w // 2, y), (x + w // 2, y), 3)
    rng = Random(9)
    for i in range(9):
        a = x - w // 2 + 9 + i * 17
        c = ("#7ba043", "#9b78c9", "#d8c24c")[i % 3]
        pg.draw.line(s, "#d8c293", (a, y), (a, y + 9), 2)
        for k in range(26):
            u, v = rng.uniform(-1, 1), rng.random()
            pg.draw.circle(s, shade(c, rng.uniform(-.35, .25)), (a + u * 7 * (.4 + v), y + 9 + v * 25), 2)


def mark(s, what, x, y, c):
    """Símbolo de cada casa, do letreiro da fachada."""
    if what == "folha":
        pg.draw.polygon(s, c, [(x, y - 14), (x + 9, y - 4), (x + 7, y + 7), (x, y + 12), (x - 7, y + 7), (x - 9, y - 4)])
        pg.draw.line(s, "#16301f", (x, y - 9), (x, y + 15))
        for i in (-3, 3):
            pg.draw.line(s, "#16301f", (x, y + i + 2), (x + 5, y + i - 3))
            pg.draw.line(s, "#16301f", (x, y + i + 2), (x - 5, y + i - 3))
    elif what == "favo":
        for u, v in ((-8, -5), (8, -5), (0, 8)):
            pg.draw.polygon(s, c, [(x + u + 7 * cos(pi / 6 + i * pi / 3), y + v + 7 * sin(pi / 6 + i * pi / 3)) for i in range(6)])
    elif what == "escudo":
        pg.draw.polygon(s, c, [(x, y - 14), (x + 12, y - 9), (x + 10, y + 5), (x, y + 14), (x - 10, y + 5), (x - 12, y - 9)], 2)
        emblem(s, x, y - 2, 6)
    else:
        pg.draw.rect(s, c, (x - 15, y - 9, 3, 20))
        pg.draw.rect(s, c, (x - 15, y + 2, 30, 4))
        pg.draw.rect(s, c, (x + 12, y - 1, 3, 12))
        pg.draw.rect(s, c, (x - 10, y - 4, 8, 5), border_radius=2)


GLASS = dict(folha=("#143a26", "#7ee08c"), favo=("#4a2f0c", "#ffcf4d"), escudo=("#12294f", "#7fd0ff"), cama=("#0e3b42", "#ffe2b0"))


def screen(s, x, what, y=24, w=52, h=42):
    """Tela presa à parede, com o símbolo da casa."""
    r = pg.Rect(x - w // 2, y, w, h)
    dark, bright = GLASS[what]
    pg.draw.rect(s, (18, 14, 12), r.move(2, 4).inflate(4, 4), border_radius=4)
    pg.draw.rect(s, "#28303a", r.inflate(6, 6), border_radius=4)
    pg.draw.rect(s, dark, r)
    for j in range(r.y, r.bottom, 3):
        pg.draw.line(s, C(dark).lerp("white", .07), (r.x, j), (r.right - 1, j))
    mark(s, what, r.centerx, r.centery, bright)
    pg.draw.line(s, C(dark).lerp("white", .35), (r.x + 3, r.y + 12), (r.x + 12, r.y + 2))
    pg.draw.circle(s, "#74e08a", (r.right - 3, r.bottom + 1), 1)


def keys(s, x, y=24, w=62, h=46):
    """Quadro de cartões dos quartos."""
    r = pg.Rect(x - w // 2, y, w, h)
    pg.draw.rect(s, INK, r.inflate(4, 4), border_radius=3)
    pg.draw.rect(s, "#f2ede1", r)
    for i in range(12):
        q = pg.Rect(r.x + 5 + i % 4 * 14, r.y + 5 + i // 4 * 14, 10, 9)
        pg.draw.rect(s, "#b9b4a8", q)
        if i not in (2, 7, 9):
            pg.draw.rect(s, ("#1f7d88", "#e0a33a")[i % 5 == 0], q.inflate(-2, -2))


def bag(s, x, y):
    """Saco de treino em pedestal."""
    grounded(s, pg.Rect(x - 13, y - 6, 26, 6))
    pg.draw.rect(s, INK, (x - 14, y - 9, 28, 9), border_radius=3)
    pg.draw.rect(s, "#5b6470", (x - 13, y - 8, 26, 7), border_radius=3)
    pg.draw.rect(s, "#8d97a3", (x - 3, y - 18, 6, 11))
    r = pg.Rect(x - 11, y - 62, 22, 46)
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=8)
    pg.draw.rect(s, "#b43f38", r, border_radius=8)
    pg.draw.rect(s, "#d8675a", (r.x + 3, r.y + 5, 4, 34), border_radius=2)
    pg.draw.rect(s, "#7f2826", (r.right - 6, r.y + 6, 5, 34), border_radius=2)
    for j in (12, 31):
        pg.draw.rect(s, "#f0e7d4", (r.x, r.y + j, 22, 3))


def weights(s, x, y):
    """Suporte com halteres e bolas de treino."""
    r = pg.Rect(x - 40, y - 40, 80, 40)
    grounded(s, pg.Rect(r.x, y - 4, 80, 4))
    for q in (r.x, r.right - 5):
        pg.draw.rect(s, INK, (q - 1, r.y - 1, 7, 42))
        pg.draw.rect(s, "#6d7783", (q, r.y, 5, 40))
    for j, tone in ((14, "#3f8a4e"), (34, "#39424d")):
        pg.draw.rect(s, INK, (r.x, r.y + j, 80, 5))
        pg.draw.rect(s, "#aab4bf", (r.x + 1, r.y + j + 1, 78, 2))
        for i in range(3):
            u, v = r.x + 11 + i * 21, r.y + j - 8
            pg.draw.rect(s, "#c9d0d7", (u + 4, v + 2, 9, 3))
            for a in (u, u + 11):
                pg.draw.rect(s, INK, (a - 1, v - 2, 7, 11), border_radius=2)
                pg.draw.rect(s, tone, (a, v - 1, 5, 9), border_radius=2)


def hive(s, x, y):
    """Colmeia de caixas coloridas, como as da fachada."""
    grounded(s, pg.Rect(x - 20, y - 4, 40, 4))
    for i, c in enumerate(("#e79a3c", "#7fc4b4", "#ecd06a")):
        r = pg.Rect(x - 19, y - 18 * (i + 1), 38, 18)
        pg.draw.rect(s, INK, r.inflate(2, 2))
        pg.draw.rect(s, c, r)
        pg.draw.line(s, shade(c, .4), r.topleft, (r.right - 1, r.y))
        pg.draw.rect(s, shade(c, -.25), (r.x, r.bottom - 4, 38, 4))
        pg.draw.rect(s, "#40301f", (x - 6, r.y + 7, 12, 4), border_radius=2)
    pg.draw.rect(s, INK, (x - 23, y - 60, 46, 7))
    pg.draw.rect(s, "#e9edf0", (x - 22, y - 59, 44, 5))


def tasting(s, x, y):
    """Mesa de degustação com potes e frutas."""
    grounded(s, pg.Rect(x - 42, y - 5, 84, 5))
    pg.draw.rect(s, INK, (x - 43, y - 27, 86, 27), border_radius=3)
    pg.draw.rect(s, "#e2a22c", (x - 42, y - 26, 84, 25), border_radius=3)
    for i in range(0, 84, 14):
        pg.draw.rect(s, "#fff4dc", (x - 42 + i, y - 14, 7, 13))
    pg.draw.rect(s, "#fff8ea", (x - 42, y - 27, 84, 12), border_radius=3)
    for i in range(4):
        jar(s, x - 32 + i * 11, y - 21, i)
    for i, c in enumerate(("#d8433c", "#efb13a", "#7eae3f", "#d8433c", "#efb13a")):
        pg.draw.circle(s, INK, (x + 16 + i % 3 * 8, y - 22 + i // 3 * 5), 5)
        pg.draw.circle(s, c, (x + 16 + i % 3 * 8, y - 22 + i // 3 * 5), 4)


def jar(s, x, y, i=0):
    pg.draw.rect(s, INK, (x - 4, y - 10, 9, 12), border_radius=2)
    pg.draw.rect(s, ("#f0a62a", "#d98418", "#f7c552")[i % 3], (x - 3, y - 8, 7, 9), border_radius=2)
    pg.draw.rect(s, "#fff0c0", (x - 2, y - 6, 2, 5))
    pg.draw.rect(s, "#f5efe0", (x - 3, y - 10, 7, 3))


DRAW = dict(saco=bag, pesos=weights, colmeia=hive, mesa=tasting)
WALL = dict(tela=screen, chaves=keys, janela=window, quadro=board, mapa=chart, farol=lens, rede=net, roda=gear, avisos=notices, lareira=hearth, forno=oven, ervas=herbs)


# Peças desenhadas em diagonal: para que lado a frente aponta na arte original.
RIGHT = {116, 117, 125, 126, 91}
LEFT = {107, 108, 122, 123}


def stand(s, im, x, y):
    r = im.get_rect(midbottom=(x, y))
    s.blit(footing(im), (r.x - PAD, r.y - PAD))
    s.blit(im, r)


def piece(s, i, x, y, w, flip=False):
    if i in RIGHT | LEFT:
        flip = (x > W / 2) == (i in RIGHT)
    im = pg.image.load(MAPS_DIR / "vale" / f"{i}.png").convert_alpha()
    im = pg.transform.smoothscale(im, (w, round(w * im.get_height() / im.get_width())))
    if flip:
        im = pg.transform.flip(im, True, False)
    stand(s, im, x, y)


def dye(im, hue):
    """Outra roupa para a mesma anatomia. Pele, cabelo e couro ficam como estão."""
    im = im.copy()
    for y in range(im.get_height()):
        for x in range(im.get_width()):
            c = im.get_at((x, y))
            h, l, v, a = c.hsva
            if hue and a and l > 22 and 52 < h < 325:
                c.hsva = (h + hue) % 360, l, v, a
                im.set_at((x, y), c)
    return im


def keeper(s, who, hue=0, foot=145):
    if isinstance(who, int):
        im = pg.image.load(MAPS_DIR / "vale" / f"{who}.png").convert_alpha()
        im = im.subsurface(im.get_bounding_rect())
        im = pg.transform.smoothscale(im, (round(im.get_width() * 76 / im.get_height()), 76))
        s.blit(im, im.get_rect(midbottom=(W // 2, foot)))
        return
    a = Motion(RIGS[who], seed=4)
    a.look(pg.Vector2(0, 1))
    for _ in range(60):
        a.look(pg.Vector2(0, 1))
        a.react(1 / 30)
    im = dye(a.pose(0)[0], hue)
    s.blit(im, (W // 2 - im.get_width() // 2, foot - a.rig.anchor))


WOOD, HONEY, DARK = (150, 92, 54), (172, 112, 66), (118, 72, 46)
CREAM, SAGE, BLUE, ROSE = (226, 201, 158), (168, 180, 138), (140, 170, 180), (214, 168, 146)
# parede (tipo, cor, lambri), piso (tipo, cor), balcão (madeira, pano), tapete (cor, símbolo),
# atendente, parede: (peça, x...), estantes: (x, pé, largura, linhas, conteúdo), móveis: (índice, x, pé, largura)
ROOMS = {
    "tailor": dict(wall=("liso", ROSE, (142, 84, 62)), floor=("madeira", HONEY), desk=("#9a6238", "#8a3f63"), rug=("#7c3b5c", "agulha"),
                   who="lara", hue=150, hang=[("janela", 122), ("janela", 428)],
                   shelves=[(14, 116, 72, 5, "tecidos"), (176, 116, 62, 4, "tecidos"), (312, 116, 62, 4, "tecidos"), (464, 116, 72, 5, "tecidos/caixas")],
                   items=[(126, 60, 230, 104), (124, 62, 318, 98), (129, 512, 176, 30), (124, 490, 252, 98), (129, 516, 320, 44)]),
    "mill": dict(wall=("tabua", (160, 112, 70), (112, 70, 44)), floor=("madeira", WOOD), desk=("#8b5a34", "#b07a2c"), rug=("#8a6128", "trigo"),
                 who="courier", hue=60, hang=[("janela", 62), ("roda", 215), ("roda", 335), ("janela", 488)],
                 lib=[("hay", 62, 232, 92), ("barrels", 484, 226, 92), ("hay", 484, 316, 96), ("barrels", 62, 318, 88)], shelves=[], items=[]),
    "baker": dict(wall=("tijolo", (190, 128, 92), (132, 80, 52)), floor=("ladrilho", (204, 168, 124)), desk=("#a86c3c", "#c8553d"), rug=("#a34a35", "trigo"),
                  who="gardener", hue=200, hang=[("janela", 146), ("forno", 458)], bread=True,
                  shelves=[(14, 116, 90, 5, "paes/potes"), (176, 116, 62, 4, "paes"), (312, 116, 62, 4, "paes/potes")], lib=[("barrels", 496, 236, 78)],
                  items=[(124, 60, 316, 94), (129, 30, 172, 38), (116, 496, 322, 56)]),
    "school": dict(wall=("liso", SAGE, (124, 82, 54)), floor=("madeira", HONEY), desk=("#93603a", "#2e6e64"), rug=("#2f6a62", None),
                   who="geologist", hue=110, hang=[("janela", 62), ("quadro", 275), ("janela", 488)],
                   shelves=[(122, 116, 68, 4, "livros"), (360, 116, 68, 4, "livros/bolas")],
                   items=[(123, 62, 224, 84), (123, 62, 318, 84), (123, 488, 224, 84), (123, 488, 318, 84)]),
    "archive": dict(wall=("tabua", (134, 92, 62), (98, 62, 42)), floor=("madeira", DARK), desk=("#7b4d2e", "#34557e"), rug=("#2f4d75", "livro"),
                    who="vendor", hue=130, hang=[("mapa", 275), ("janela", 146, "mata", 38), ("janela", 404, "mata", 38)],
                    shelves=[(12, 116, 104, 5, "livros"), (434, 116, 104, 5, "livros"), (176, 116, 40, 4, "livros"), (334, 116, 40, 4, "livros")],
                    items=[(123, 62, 224, 88), (124, 62, 320, 96), (129, 520, 176, 42), (126, 490, 236, 100), (118, 488, 318, 98)]),
    "beacon": dict(wall=("tijolo", (178, 176, 168), (92, 98, 108)), floor=("pedra", (138, 134, 130)), desk=("#7a5636", "#255d86"), rug=("#24547c", "sol"),
                   who="climber", hue=210, hang=[("janela", 70, "mar"), ("farol", 275), ("janela", 480, "mar")],
                   shelves=[(138, 116, 60, 4, "caixas/livros"), (352, 116, 60, 4, "livros/caixas")],
                   items=[(145, 62, 226, 84), (123, 62, 320, 90), (145, 488, 222, 76), (125, 490, 318, 80)]),
    "net": dict(wall=("tabua", (128, 150, 150), (84, 100, 104)), floor=("madeira", (142, 104, 72)), desk=("#7f5a3c", "#2b7a86"), rug=("#23697a", "peixe"),
                who="angler", hue=160, hang=[("janela", 44, "mar", 44), ("rede", 210), ("rede", 340), ("janela", 506, "mar", 44)],
                shelves=[(84, 116, 58, 4, "potes/caixas"), (408, 116, 58, 4, "caixas")], items=[(145, 492, 226, 88), (145, 62, 320, 84), (124, 60, 226, 88), (116, 494, 322, 56)]),
    "wharf": dict(wall=("tabua", (144, 100, 66), (96, 64, 46)), floor=("madeira", (128, 88, 58)), desk=("#76502f", "#35506e"), rug=("#2c4664", "ancora"),
                  who="ivo", hue=0, hang=[("janela", 74, "mar", 74), ("rede", 275), ("janela", 476, "mar", 74)],
                  shelves=[(142, 116, 62, 4, "caixas"), (346, 116, 62, 4, "caixas/potes")], lib=[("barrels", 60, 226, 86), ("cart", 488, 232, 104)],
                  items=[(145, 62, 320, 94), (145, 490, 320, 94)]),
    "guild": dict(wall=("tijolo", (170, 146, 122), (112, 74, 50)), floor=("madeira", WOOD), desk=("#8a5732", "#a23b33"), rug=("#8c332e", None),
                  who="nico", hue=190, hang=[("janela", 62), ("avisos", 275), ("mapa", 468, 16, 96, 56)],
                  shelves=[(122, 116, 68, 4, "bolas/caixas"), (344, 116, 60, 4, "bolas/potes")],
                  items=[(126, 62, 228, 100), (124, 62, 318, 94), (126, 488, 228, 100), (145, 488, 320, 84)]),
    "inn": dict(wall=("liso", CREAM, (138, 88, 56)), floor=("madeira", HONEY), desk=("#9b6338", "#2d6a8c"), rug=("#2a6284", None),
                who=10, hang=[("janela", 40, "mar", 44), ("lareira", 462)],
                shelves=[(84, 116, 62, 4, "potes/paes"), (176, 116, 60, 4, "livros"), (312, 116, 62, 4, "potes")],
                items=[(126, 60, 230, 106), (124, 62, 318, 98), (129, 524, 176, 38), (126, 490, 236, 100), (125, 494, 322, 80)]),
    "herbs": dict(wall=("liso", SAGE, (106, 90, 58)), floor=("ladrilho", (186, 162, 122)), desk=("#8d6237", "#5b7d35"), rug=("#4d6d31", "folha"),
                  who="gardener", hue=45, hang=[("janela", 60), ("ervas", 275), ("janela", 490)],
                  shelves=[(118, 116, 66, 4, "potes"), (366, 116, 66, 4, "potes")],
                  items=[(129, 24, 172, 44), (91, 78, 190, 74), (76, 42, 246, 72), (91, 70, 318, 88), (129, 522, 172, 44), (91, 470, 190, 74), (76, 508, 246, 72), (91, 480, 318, 88)]),
    "vr_shop": dict(wall=("liso", (214, 228, 236), (72, 112, 168)), floor=("ladrilho", (208, 216, 220)), desk=("#dfe6ea", "#2f6fc0"), rug=None, modern=True,
                    who=0, hang=[("janela", 34, "mata", 38), ("janela", 516, "mata", 38)], sign="POKÉ MART",
                    shelves=[(150, 116, 58, 4, "bolas/potes", "#8ea2b2"), (342, 116, 58, 4, "potes/bolas", "#8ea2b2")],
                    items=[(116, 116, 148, 52), (116, 434, 148, 52), (117, 50, 232, 88), (117, 56, 320, 92), (117, 500, 232, 88), (117, 494, 320, 92)]),
    # Viridian moderna: luz branca, janelas claras, letreiro e balcão da cor do prédio.
    "vr_forge": dict(wall=("liso", (222, 224, 228), (176, 66, 60)), floor=("ladrilho", (178, 182, 190)), desk=("#dfe3e8", "#c8453e"), rug=None, mat="#b23a38", modern=True,
                     who="tadeu", hang=[("janela", 36, "mata", 40), ("janela", 514, "mata", 40)], sign="OFICINA",
                     shelves=[(150, 116, 58, 4, "bolas", "#9aa3ad"), (342, 116, 58, 4, "bolas/caixas", "#9aa3ad"), (86, 116, 54, 4, "caixas/bolas", "#9aa3ad"), (410, 116, 54, 4, "bolas", "#9aa3ad")],
                     items=[(108, 58, 226, 88), (120, 62, 320, 104), (107, 492, 226, 88), (121, 488, 322, 100)]),
    "vr_guard": dict(wall=("liso", (220, 228, 238), (52, 86, 138)), floor=("ladrilho", (196, 205, 216)), desk=("#e4e9ef", "#2f62a8"), rug=None, mat="#28518f", modern=True,
                     who="ivo", hue=40, hang=[("janela", 36, "mata", 40), ("mapa", 100, 24, 60, 42), ("tela", 457, "escudo"), ("janela", 514, "mata", 40)], sign="PATRULHA",
                     shelves=[(150, 116, 58, 4, "livros/caixas", "#8ea2b2"), (342, 116, 58, 4, "bolas/potes", "#8ea2b2")],
                     items=[(126, 60, 230, 102), (129, 24, 176, 38), (123, 62, 320, 88), (109, 470, 196, 40), (109, 516, 206, 40), (123, 488, 320, 88)]),
    "vr_dojo": dict(wall=("liso", (236, 234, 222), (72, 124, 80)), floor=("tatame", (192, 190, 146)), desk=("#d9b988", "#3f8a4e"), rug=None, mat=None, modern=True,
                    who="guide", hue=0, hang=[("janela", 36, "mata", 40), ("tela", 93, "folha"), ("tela", 457, "folha"), ("janela", 514, "mata", 40)], sign="DOJO DA FOLHA",
                    shelves=[(126, 116, 60, 4, "tecidos/caixas", "#b98a55"), (364, 116, 60, 4, "potes/tecidos", "#b98a55")],
                    draw=[("saco", 40, 236), ("saco", 92, 262), ("saco", 458, 262), ("saco", 510, 236), ("pesos", 62, 320), ("pesos", 488, 320)], items=[(129, 20, 176, 38), (129, 530, 176, 38)]),
    "vr_bees": dict(wall=("liso", (248, 238, 214), (214, 154, 58)), floor=("ladrilho", (228, 210, 174)), desk=("#f3e8d2", "#e2a22c"), rug=None, mat="#d8952a", modern=True,
                    who="gardener", hue=300, hang=[("janela", 36, "mata", 40), ("tela", 457, "favo"), ("tela", 93, "favo"), ("janela", 514, "mata", 40)], sign="CASA DO MEL",
                    shelves=[(126, 116, 60, 4, "mel", "#c98f45"), (364, 116, 60, 4, "mel", "#c98f45")],
                    draw=[("colmeia", 34, 320), ("colmeia", 84, 324), ("mesa", 488, 322)], items=[(116, 44, 214, 60), (117, 494, 230, 92), (129, 98, 226, 40)]),
    "vr_garden": dict(wall=("liso", (228, 238, 226), (92, 148, 92)), floor=("ladrilho", (208, 218, 204)), desk=("#eef2ea", "#4c9a55"), rug=None, mat="#3f8a4e", modern=True,
                      who="dalia", hue=70, hang=[("janela", 56, "mata", 84), ("janela", 494, "mata", 84)], sign="VIVEIRO",
                      shelves=[(126, 116, 60, 4, "vasos", "#a9b7a4"), (364, 116, 60, 4, "vasos/potes", "#a9b7a4")],
                      city=[(244, 60, 148, 82), (244, 490, 148, 82), (257, 24, 322, 44), (257, 526, 322, 44)], items=[(129, 20, 212, 44), (129, 530, 212, 44), (120, 84, 326, 84), (118, 464, 326, 88)]),
    "vr_inn": dict(wall=("liso", (236, 230, 216), (38, 112, 122)), floor=("madeira", (196, 150, 104)), desk=("#f0ebe0", "#1f7d88"), rug=None, mat="#1c6a74", modern=True,
                   who="lara", hue=0, hang=[("janela", 38, "mata", 42), ("janela", 512, "mata", 42), ("chaves", 104), ("tela", 446, "cama")], sign="HOTEL",
                   shelves=[(150, 116, 58, 4, "livros/potes", "#b98a55"), (342, 116, 58, 4, "paes/potes", "#b98a55")],
                   items=[(126, 62, 230, 106), (129, 22, 176, 42), (124, 62, 320, 96), (125, 490, 218, 84), (126, 488, 318, 106), (129, 530, 176, 42)]),
}


def ceiling(s, x):
    """Luminária embutida, no lugar dos lampiões."""
    pg.draw.rect(s, "#aeb9c2", (x - 33, 0, 66, 7), border_radius=2)
    pg.draw.rect(s, "#ffffff", (x - 30, 1, 60, 4), border_radius=2)


def lights(a, spots, strength):
    y, x = np.mgrid[:H, :W]
    k = np.full((H, W), .74 if strength else .93)
    for u, v, r, amp in spots:
        k += amp * np.exp(-(((x - u) / r) ** 2 + ((y - v) / (r * .8)) ** 2))
    edge = ((x - W / 2) / (W * .62)) ** 2 + ((y - H * .52) / (H * .68)) ** 2
    k -= np.clip(edge - .55, 0, 1) * (.42 if strength else .16)
    warm = np.array((1.03, .97, .88) if strength else (1, 1, 1))
    return np.clip(a * np.clip(k, .3, 1.16)[..., None] * warm, 0, 255)


def build(key):
    q = ROOMS[key]
    modern = q.get("modern", False)
    old, FRAME[:] = FRAME[:], WHITE if modern else FRAME
    rng = np.random.default_rng(sum(map(ord, key)))
    a = np.concatenate([wall(*q["wall"], rng), floor(*q["floor"], rng)])
    s = pg.Surface((W, H))
    pg.surfarray.blit_array(s, np.clip(a, 0, 255).astype(np.uint8).swapaxes(0, 1))
    trim = "#%02x%02x%02x" % tuple(int(v * .8) for v in q["wall"][2])
    if not modern:
        for x in (0, W - 9):
            beam(s, (x, 0, 9, BASE), trim)
        beam(s, (0, 0, W, 8), trim)
    for name, x, *rest in sorted(q["hang"], key=lambda v: v[0] in ("lareira", "forno")):
        if name == "mapa" and rest:
            chart(s, x, *rest)
        elif name == "janela" and rest:
            window(s, x, rest[0], *(rest[1:] or (50,)))
        elif rest:
            WALL[name](s, x, *rest)
        else:
            WALL[name](s, x)
    if q.get("sign"):
        neon(s, W // 2, q["sign"], 12)
    for x, y, w, rows, kind, *wood in q["shelves"]:
        if y < 130:
            shelf(s, x, y + 12, w, rows, kind, *wood)
    keeper(s, q["who"], q.get("hue", 0))
    counter(s, q["desk"][0], q["desk"][1], modern=modern)
    if q.get("bread"):
        for x in (178, 212, 316, 350):
            goods(s, pg.Rect(x, 114, 24, 14), "paes", Random(x))
    if q["rug"]:
        rug(s, C(q["rug"][0]), mark=q["rug"][1])
    elif q.get("mat", "#2f6fc0"):
        c = q.get("mat", "#2f6fc0")
        r = pg.Rect(202, 262, 146, 58)
        pg.draw.rect(s, shade(c, -.4), r.inflate(4, 4), border_radius=6)
        pg.draw.rect(s, c, r, border_radius=5)
        pg.draw.rect(s, shade(c, .5), r.inflate(-8, -8), 1, border_radius=4)
        emblem(s, r.centerx, r.centery, 17)
    from vale.world.library import sprite
    todo = [(y, "p", (i, x, y, w, *f)) for i, x, y, w, *f in q["items"]]
    todo += [(y, "c", (i, x, y, w)) for i, x, y, w in q.get("city", ())]
    todo += [(y, "d", (n, x, y)) for n, x, y in q.get("draw", ())]
    todo += [(y, "l", (n, x, y, w)) for n, x, y, w in q.get("lib", ())]
    todo += [(y, "s", (x, y, w, rows, kind, *wood)) for x, y, w, rows, kind, *wood in q["shelves"] if y >= 130]
    for _, kind, v in sorted(todo, key=lambda t: t[0]):
        if kind == "p":
            piece(s, *v)
        elif kind == "s":
            shelf(s, *v)
        elif kind == "d":
            DRAW[v[0]](s, *v[1:])
        elif kind == "c":
            i, x, y, w = v
            im = pg.image.load(MAPS_DIR / "vale/viridian" / f"{i}.png").convert_alpha()
            stand(s, pg.transform.smoothscale(im, (w, round(w * im.get_height() / im.get_width()))), x, y)
        else:
            n, x, y, w = v
            im = sprite(n)
            im = pg.transform.smoothscale(im, (w, round(w * im.get_height() / im.get_width())))
            stand(s, im, x, y)
    spots = [(275, 210, 170, .3)]
    spots += [(x, 150, 74, .26) for name, x, *_ in q["hang"] if name == "janela"]
    spots += [(x, 104, 88, .34) for name, x, *_ in q["hang"] if name in ("lareira", "forno")]
    lamps = [] if modern else [(158, 30), (392, 30)]
    if key in ("archive", "tailor", "school", "guild", "herbs", "beacon", "mill", "net"):
        lamps = [(105, 30), (445, 30)]
    if key == "guild":
        lamps = [(105, 30), (411, 30)]
    if key == "wharf":
        lamps = [(126, 30), (424, 30)]
    if key == "archive":
        lamps = [(196, 30), (354, 30)]
    if key == "tailor":
        lamps = [(275, 30)]
    if key in ("inn", "baker"):
        lamps = [(275, 30)]
    for x, y in lamps:
        lantern(s, x, y)
        spots.append((x, y + 22, 62, .34))
    if modern:
        for x in (105, 445):
            ceiling(s, x)
    FRAME[:] = old
    out = lights(pg.surfarray.array3d(s).swapaxes(0, 1).astype(float), spots, not modern)
    pg.surfarray.blit_array(s, out.astype(np.uint8).swapaxes(0, 1))
    return pg.transform.scale(s, (W * 2, H * 2))


def main():
    ensure_display()
    for key in sys.argv[1:] or ROOMS:
        pg.image.save(build(key), str(MAPS_DIR / "pallet" / f"{key}.png"))
        print(key)


if __name__ == "__main__":
    main()
