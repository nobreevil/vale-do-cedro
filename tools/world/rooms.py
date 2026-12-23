"""Interiores do Vale na mesma linguagem pintada das cidades.

Cada sala é composta em 550 x 330 e salva em dobro. Peças prontas vêm de
assets/maps/vale. O caminho livre vai de x 132 a 422, abaixo de y 184.
Rode: python tools/world/rooms.py [nome ...]
"""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import json
import sys

import numpy as np
import pygame as pg

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from vale.game import ensure_display
from vale.paths import MAPS_DIR
from vale.world.contact import PAD, footing

W, H, BASE = 550, 330, 122          # BASE: linha entre parede e piso
C, V = pg.Color, pg.Vector2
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
    elif what == "camisa":
        pg.draw.polygon(s, c, [(x - 6, y - 12), (x + 6, y - 12), (x + 15, y - 6), (x + 11, y + 1), (x + 8, y - 1), (x + 8, y + 13), (x - 8, y + 13), (x - 8, y - 1), (x - 11, y + 1), (x - 15, y - 6)])
        pg.draw.circle(s, "#1c1c3a", (x, y - 13), 5)
    elif what == "helice":
        for i in range(3):
            t = -pi / 2 + .3 + i * 2 * pi / 3
            u, v = cos(t), sin(t)
            pg.draw.polygon(s, c, [(x, y - 3), (x + 6 * u - 3 * v, y - 3 + 6 * v + 3 * u), (x + 15 * u, y - 3 + 15 * v), (x + 5 * u + 1 * v, y - 3 + 5 * v - u)])
        pg.draw.line(s, c, (x, y), (x, y + 16), 2)
    elif what == "carga":
        for i, h in enumerate((9, 14, 11, 19, 23)):
            pg.draw.rect(s, c if i < 4 else "#ffe08a", (x - 18 + i * 8, y + 13 - h, 5, h))
        pg.draw.line(s, c, (x - 20, y + 15), (x + 20, y + 15))
    elif what == "pao":
        pg.draw.ellipse(s, c, (x - 17, y - 8, 34, 17))
        for i in (-8, 0, 8):
            pg.draw.line(s, "#5a2f10", (x + i + 2, y - 6), (x + i - 2, y + 2), 2)
    elif what == "peixe":
        pg.draw.ellipse(s, c, (x - 14, y - 7, 24, 14))
        pg.draw.polygon(s, c, [(x + 7, y), (x + 17, y - 8), (x + 17, y + 8)])
        pg.draw.circle(s, "#0c2c3a", (x - 8, y - 2), 2)
    elif what == "ancora":
        pg.draw.circle(s, c, (x, y - 11), 4, 2)
        pg.draw.line(s, c, (x, y - 7), (x, y + 13), 3)
        pg.draw.line(s, c, (x - 7, y - 4), (x + 7, y - 4), 3)
        pg.draw.arc(s, c, (x - 12, y - 8, 25, 22), pi, 2 * pi, 3)
    elif what == "bussola":
        pg.draw.circle(s, c, (x, y), 15, 2)
        pg.draw.polygon(s, c, [(x, y - 12), (x + 4, y), (x, y + 12), (x - 4, y)])
        pg.draw.polygon(s, "#d8763a", [(x, y - 12), (x + 4, y), (x - 4, y)])
    elif what == "frasco":
        pg.draw.rect(s, c, (x - 3, y - 14, 7, 9))
        pg.draw.circle(s, c, (x, y + 4), 11, 2)
        pg.draw.circle(s, c, (x, y + 6), 7)
    elif what == "fossil":
        q = [(x + (2 + .95 * i) * cos(i * .62), y + (2 + .95 * i) * sin(i * .62)) for i in range(15)]
        pg.draw.lines(s, c, False, q, 3)
    elif what == "martelo":
        pg.draw.line(s, c, (x - 10, y + 13), (x + 5, y - 5), 4)
        pg.draw.polygon(s, c, [(x - 6, y - 8), (x + 1, y - 15), (x + 15, y - 2), (x + 8, y + 5)])
    elif what == "gota":
        pg.draw.polygon(s, c, [(x, y - 15), (x + 8, y - 1), (x - 8, y - 1)])
        pg.draw.circle(s, c, (x, y + 3), 9)
        pg.draw.arc(s, "#ffffff", (x - 6, y - 3, 12, 12), pi, 1.5 * pi, 2)
    elif what == "onda":
        for j in range(3):
            pg.draw.lines(s, c, False, [(x - 18 + i * 2, y - 8 + j * 9 + 3.4 * sin(i * .72 + j)) for i in range(19)], 3)
    elif what == "bici":
        for d in (-10, 10):
            pg.draw.circle(s, c, (x + d, y + 5), 7, 2)
        pg.draw.lines(s, c, False, [(x - 10, y + 5), (x - 4, y - 6), (x + 6, y - 6), (x + 10, y + 5)], 2)
        pg.draw.lines(s, c, False, [(x - 5, y - 10), (x, y + 5), (x + 6, y - 6), (x + 5, y - 11), (x + 10, y - 11)], 2)
        pg.draw.line(s, c, (x - 10, y + 5), (x, y + 5), 2)
        pg.draw.line(s, c, (x - 8, y - 10), (x - 2, y - 10), 2)
    elif what == "flor":
        for i in range(6):
            a = i * pi / 3
            pg.draw.circle(s, c, (x + 7 * cos(a), y - 3 + 7 * sin(a)), 4)
        pg.draw.circle(s, "#ffe27a", (x, y - 3), 4)
        pg.draw.line(s, "#7ee08c", (x, y + 7), (x, y + 17), 2)
    elif what == "predio":
        pg.draw.rect(s, c, (x - 9, y - 14, 18, 29))
        for i in range(8):
            pg.draw.rect(s, "#12304f", (x - 6 + i % 2 * 7, y - 11 + i // 2 * 6, 4, 4))
    elif what == "coracao":
        for d in (-5, 5):
            pg.draw.circle(s, c, (x + d, y - 4), 6)
        pg.draw.polygon(s, c, [(x - 11, y - 2), (x + 11, y - 2), (x, y + 12)])
        emblem(s, x, y - 1, 4)
    elif what == "montanha":
        pg.draw.polygon(s, c, [(x - 19, y + 11), (x - 5, y - 11), (x + 2, y), (x + 7, y - 6), (x + 19, y + 11)])
        pg.draw.polygon(s, "#fff6e2", [(x - 9, y - 4), (x - 5, y - 11), (x, y - 3), (x - 4, y)])
    elif what == "navio":
        pg.draw.polygon(s, c, [(x - 18, y + 1), (x + 18, y + 1), (x + 12, y + 11), (x - 13, y + 11)])
        pg.draw.rect(s, c, (x - 9, y - 6, 18, 6))
        pg.draw.rect(s, "#d8433c", (x - 1, y - 14, 6, 7))
    elif what == "giro":
        for i in range(3):
            pg.draw.ellipse(s, c, (x - 15 + i * 3, y - 13 + i * 9, 30 - i * 6, 8), 2)
        pg.draw.line(s, "#ffffff", (x, y - 12), (x, y + 13))
    else:
        pg.draw.rect(s, c, (x - 15, y - 9, 3, 20))
        pg.draw.rect(s, c, (x - 15, y + 2, 30, 4))
        pg.draw.rect(s, c, (x + 12, y - 1, 3, 12))
        pg.draw.rect(s, c, (x - 10, y - 4, 8, 5), border_radius=2)


GLASS = dict(folha=("#143a26", "#7ee08c"), favo=("#4a2f0c", "#ffcf4d"), escudo=("#12294f", "#7fd0ff"), cama=("#0e3b42", "#ffe2b0"),
             camisa=("#25234e", "#8fe9f2"), helice=("#103a34", "#8ef0c0"), carga=("#0f3440", "#6fd6e8"), pao=("#4a2610", "#ffc46a"), peixe=("#0c3a50", "#86e2f6"),
             ancora=("#12304f", "#9fd0f2"), bussola=("#123c30", "#ffd27a"), frasco=("#123e2c", "#86ecb4"), fossil=("#0f3444", "#7ee6ee"), martelo=("#3e2414", "#ffc07a"),
             gota=("#0e3658", "#7fd6ff"), onda=("#0d3a56", "#74e0f4"), bici=("#0f403e", "#86f0de"), flor=("#4a2038", "#ff9cc4"), predio=("#12304f", "#a8dcff"),
             coracao=("#4c1f2c", "#ff8fa0"), montanha=("#40281a", "#e7a566"), navio=("#123a58", "#c6ecff"), giro=("#16294a", "#8ef0ff"))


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


def dummy(s, x, y, i=0):
    """Manequim com uma roupa do ateliê."""
    c = ("#4d79c4", "#d0584e", "#e0a63a", "#5aa06a")[i % 4]
    grounded(s, pg.Rect(x - 10, y - 4, 20, 4))
    pg.draw.ellipse(s, INK, (x - 11, y - 7, 22, 8))
    pg.draw.ellipse(s, "#b8bfca", (x - 10, y - 6, 20, 6))
    pg.draw.line(s, "#7d8794", (x, y - 5), (x, y - 26), 3)
    body = [(x - 7, y - 58), (x + 7, y - 58), (x + 14, y - 52), (x + 12, y - 40), (x + 8, y - 42), (x + 10, y - 22), (x - 10, y - 22), (x - 8, y - 42), (x - 12, y - 40), (x - 14, y - 52)]
    pg.draw.polygon(s, c, body)
    pg.draw.polygon(s, shade(c, -.28), [(x + 2, y - 57), (x + 7, y - 58), (x + 10, y - 22), (x + 3, y - 22)])
    pg.draw.line(s, shade(c, .45), (x - 6, y - 54), (x - 7, y - 26), 2)
    pg.draw.polygon(s, INK, body, 1)
    pg.draw.rect(s, "#e9dfd0", (x - 3, y - 63, 6, 6))
    pg.draw.circle(s, INK, (x, y - 69), 8)
    pg.draw.circle(s, "#f1e8da", (x, y - 69), 7)
    if i % 2 == 0:
        pg.draw.arc(s, c, (x - 8, y - 78, 16, 14), 0, pi, 5)


def rail(s, x, y):
    """Arara com roupas penduradas."""
    r = pg.Rect(x - 42, y - 58, 84, 58)
    grounded(s, pg.Rect(r.x, y - 4, 84, 4))
    for q in (r.x + 2, r.right - 5):
        pg.draw.rect(s, INK, (q - 1, r.y, 5, 56))
        pg.draw.rect(s, "#c3cad4", (q, r.y, 3, 55))
        pg.draw.rect(s, "#5b6470", (q - 5, y - 4, 13, 4), border_radius=2)
    for i, c in enumerate(("#d0584e", "#f0e6d0", "#4d79c4", "#e0a63a", "#5aa06a", "#8a63b0", "#dd7f9a")):
        u = r.x + 8 + i * 10
        q = [(u, r.y + 8), (u + 9, r.y + 8), (u + 11, r.y + 42 - i % 3 * 5), (u - 1, r.y + 42 - i % 3 * 5)]
        pg.draw.polygon(s, c, q)
        pg.draw.line(s, shade(c, .4), (u + 2, r.y + 10), (u + 2, r.y + 34))
        pg.draw.polygon(s, INK, q, 1)
    pg.draw.rect(s, INK, (r.x, r.y - 1, 84, 6))
    pg.draw.rect(s, "#dfe4ea", (r.x + 1, r.y, 82, 3))


def battery(s, x, y):
    """Gabinete de baterias da usina."""
    r = pg.Rect(x - 20, y - 76, 40, 76)
    grounded(s, pg.Rect(r.x, y - 4, 40, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=4)
    pg.draw.rect(s, "#dfe6e6", r, border_radius=4)
    pg.draw.rect(s, "#b3bfc0", (r.right - 7, r.y + 3, 6, 70))
    pg.draw.rect(s, "#3d9460", (r.x, r.y + 7, 40, 4))
    for j in range(3):
        q = pg.Rect(r.x + 5, r.y + 16 + j * 19, 26, 14)
        pg.draw.rect(s, "#22313a", q, border_radius=2)
        for i in range(4 - (j == 1)):
            pg.draw.rect(s, "#6fe08e", (q.x + 3 + i * 5, q.y + 4, 3, 7))
        pg.draw.circle(s, "#ffd05a" if j == 1 else "#6fd6e8", (q.right - 3, q.y + 4), 1)


def showcase(s, x, y):
    """Vitrine de pães e bolos."""
    r = pg.Rect(x - 44, y - 56, 88, 56)
    grounded(s, pg.Rect(r.x, y - 4, 88, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=4)
    pg.draw.rect(s, "#e07c2c", r, border_radius=4)
    pg.draw.rect(s, "#fff4e0", (r.x, r.bottom - 14, 88, 5))
    glass = pg.Rect(r.x + 4, r.y + 4, 80, 35)
    pg.draw.rect(s, "#fff2d6", glass)
    for j in (18, 35):
        goods(s, pg.Rect(glass.x + 3, glass.y + j - 16, 74, 15), "paes", Random(x + j))
        pg.draw.rect(s, "#c9b08c", (glass.x, glass.y + j - 1, 80, 2))
    pg.draw.line(s, "#ffffff", (glass.x + 5, glass.y + 20), (glass.x + 20, glass.y + 3), 2)
    pg.draw.rect(s, "#f7f2ea", (r.x, r.y, 88, 4))


def tank(s, x, y):
    """Aquário de iscas vivas."""
    r = pg.Rect(x - 44, y - 70, 88, 70)
    grounded(s, pg.Rect(r.x, y - 4, 88, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, "#dce6ec", r, border_radius=3)
    pg.draw.rect(s, "#2f86b4", (r.x, r.bottom - 22, 88, 5))
    w = pg.Rect(r.x + 3, r.y + 5, 82, 40)
    for j in range(w.h):
        pg.draw.line(s, C("#8ce0ee").lerp("#1f7fae", j / w.h), (w.x, w.y + j), (w.right - 1, w.y + j))
    pg.draw.rect(s, "#e2cd9a", (w.x, w.bottom - 5, w.w, 5))
    for u, h in ((10, 17), (15, 12), (66, 20), (72, 13)):
        pg.draw.line(s, "#2f8a56", (w.x + u, w.bottom - 4), (w.x + u + 2, w.bottom - h), 3)
    pg.draw.line(s, "#e8fbff", (w.x + 4, w.y + 18), (w.x + 18, w.y + 3), 2)


def rods(s, x, y):
    """Suporte com varas de pesca."""
    r = pg.Rect(x - 42, y - 30, 84, 30)
    grounded(s, pg.Rect(r.x, y - 4, 84, 4))
    for i, c in enumerate(("#c8453e", "#2f86b4", "#e0a63a", "#3f8a4e", "#6a5aa8", "#c8453e")):
        u = r.x + 9 + i * 13
        pg.draw.line(s, INK, (u, y - 8), (u + 5, y - 88 + i % 2 * 8), 4)
        pg.draw.line(s, c, (u, y - 8), (u + 5, y - 88 + i % 2 * 8), 2)
        pg.draw.circle(s, INK, (u + 2, y - 36), 5)
        pg.draw.circle(s, "#d5dce2", (u + 2, y - 36), 4)
        pg.draw.circle(s, "#5b6470", (u + 2, y - 36), 1)
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, "#dce6ec", r, border_radius=3)
    pg.draw.rect(s, "#2f86b4", (r.x, r.y + 9, 84, 6))
    pg.draw.line(s, "#ffffff", (r.x + 3, r.y + 2), (r.right - 4, r.y + 2))


def slab(s, x, y, i=0):
    """Blocos de pedra cortada sobre estrado."""
    w, h = ((44, 30), (40, 40), (86, 34))[i]
    r = pg.Rect(x - w // 2, y - h - 6, w, h)
    grounded(s, pg.Rect(r.x - 3, y - 4, w + 6, 4))
    pg.draw.rect(s, INK, (r.x - 4, y - 7, w + 8, 7))
    pg.draw.rect(s, "#b98a55", (r.x - 3, y - 6, w + 6, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2))
    pg.draw.rect(s, "#aeb0ae", r)
    pg.draw.rect(s, "#d6d7d2", (r.x, r.y, w, 9))
    pg.draw.line(s, "#f2f2ec", r.topleft, (r.right - 1, r.y))
    rng = Random(i + 3)
    for _ in range(w // 3):
        u, v = r.x + rng.randrange(3, w - 4), r.y + rng.randrange(12, h - 2)
        pg.draw.line(s, "#8f9290", (u, v), (u + rng.randrange(1, 4), v))
    if i == 2:
        for u in (r.x + 28, r.x + 57):
            pg.draw.line(s, "#7f8280", (u, r.y), (u, r.bottom - 1), 2)


def dinosaur(s, x, flip=False):
    """Janela para a sala do esqueleto, recortada da fachada do museu."""
    im = pg.image.load(MAPS_DIR / "vale/cidades/273.png").convert_alpha()
    k = im.get_width() / 576
    im = im.subsurface([round(v * k) for v in (195, 192, 185, 92)])
    im = pg.transform.smoothscale(im, (144, 72))
    if flip:
        im = pg.transform.flip(im, True, False)
    r = im.get_rect(midtop=(x, 26))
    pg.draw.rect(s, INK, r.inflate(10, 10), border_radius=3)
    pg.draw.rect(s, "#cfd8dd", r.inflate(8, 8), border_radius=3)
    pg.draw.rect(s, "#5f8197", r.inflate(2, 2))
    s.blit(im, r)


def facade(i, box, size):
    """Trecho de uma fachada do usuário, em frações do desenho."""
    im = pg.image.load(MAPS_DIR / "vale/cidades" / f"{i}.png").convert_alpha()
    w, h = im.get_size()
    return pg.transform.smoothscale(im.subsurface((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h))), size)


def framed(s, im, x, y, rim="#cfd8dd"):
    r = im.get_rect(midtop=(x, y))
    pg.draw.rect(s, INK, r.inflate(10, 10), border_radius=4)
    pg.draw.rect(s, rim, r.inflate(8, 8), border_radius=4)
    pg.draw.rect(s, "#4d6878", r.inflate(2, 2))
    s.blit(im, r)


def ocean(s, x, flip=False, w=150, h=80):
    """O tanque de corais da fachada, visto por dentro."""
    im = facade(305, (.235, .43, .53, .23), (w, h))
    framed(s, pg.transform.flip(im, flip, False), x, 22, "#8fc9cc")


def departures(s, x):
    framed(s, facade(325, (.71, .67, .165, .085), (104, 54)), x, 22, "#39424d")


def picture(s, x, who):
    """Quadro com o retrato de um Pokémon."""
    from vale.ui.interface import portrait
    im = pg.Surface((50, 50))
    im.fill("#f4e6cf")
    im.blit(portrait(who, 50), (0, 0))
    framed(s, im, x, 26, "#d9a94e")


def porthole(s, x, y=52, r=25):
    pg.draw.circle(s, INK, (x, y), r + 7)
    pg.draw.circle(s, "#c99a45", (x, y), r + 5)
    pg.draw.circle(s, "#f0cf82", (x, y), r + 5, 2)
    view = pg.Surface((r * 2, r * 2), pg.SRCALPHA)
    pg.draw.circle(view, "#a8e2f2", (r, r), r)
    pg.draw.circle(view, "#2b86b8", (r, r), r, draw_bottom_left=True, draw_bottom_right=True)
    for j in (8, 15):
        pg.draw.line(view, "#8fd6ea", (r - 13 + j, r + j), (r + 4 + j // 2, r + j), 2)
    pg.draw.ellipse(view, "#ffffff", (r - 14, r - 13, 18, 6))
    s.blit(view, (x - r, y - r))
    for i in range(8):
        a = i * pi / 4 + .4
        pg.draw.circle(s, "#7c5420", (x + (r + 5) * cos(a), y + (r + 5) * sin(a)), 2)


def helm(s, x, y=52, r=22):
    """Timão de madeira com oito manoplas."""
    for w, c in ((9, INK), (6, "#a8683a"), (2, "#e0ac70")):
        for i in range(8):
            a = i * pi / 4 + pi / 8
            pg.draw.line(s, c, (x, y), (x + (r + 13) * cos(a), y + (r + 13) * sin(a)), w)
    pg.draw.circle(s, INK, (x, y), r + 5, 11)
    pg.draw.circle(s, "#8f552e", (x, y), r + 3, 7)
    pg.draw.circle(s, "#c98a50", (x, y), r + 2, 2)
    pg.draw.circle(s, INK, (x, y), 9)
    pg.draw.circle(s, "#e8bd5a", (x, y), 7)


def pump(s, x, y, i=0):
    """Bomba da estação: cilindro, manômetro e cano."""
    grounded(s, pg.Rect(x - 24, y - 5, 48, 5))
    pg.draw.rect(s, INK, (x - 25, y - 10, 50, 10), border_radius=2)
    pg.draw.rect(s, "#6b7784", (x - 24, y - 9, 48, 8), border_radius=2)
    r = pg.Rect(x - 20, y - 78, 40, 70)
    pg.draw.rect(s, INK, r.inflate(4, 4), border_radius=16)
    for j in range(40):
        pg.draw.line(s, C(("#3f8fc0", "#c7d2da")[i % 2]).lerp("#ffffff" if j < 13 else "#17354c", (.42 * (1 - abs(j - 8) / 13) if 0 < j < 13 else max(0, (j - 22) / 34))),
                     (r.x + j, r.y + 11 - min(11, (j if j < 20 else 39 - j))), (r.x + j, r.bottom - 1))
    for v in (18, 52):
        pg.draw.rect(s, shade("#3f8fc0", -.45), (r.x - 1, r.y + v, 42, 4))
    pg.draw.circle(s, INK, (x, y - 42), 10)
    pg.draw.circle(s, "#f5f7f8", (x, y - 42), 8)
    pg.draw.line(s, "#d8433c", (x, y - 42), (x + (5, -4)[i % 2], y - 47), 2)
    pg.draw.rect(s, INK, (x + 19, y - 30, 13, 9))
    pg.draw.rect(s, "#9fb2bf", (x + 19, y - 28, 12, 5))
    pg.draw.circle(s, INK, (x + 31, y - 26), 7)
    pg.draw.circle(s, "#d8433c", (x + 31, y - 26), 5, 2)


def console(s, x, y):
    """Bancada com monitores e teclado."""
    r = pg.Rect(x - 48, y - 34, 96, 34)
    grounded(s, pg.Rect(r.x, y - 4, 96, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, "#dfe6ea", r, border_radius=3)
    pg.draw.rect(s, "#aab8c1", (r.x, r.y + 14, 96, 20), border_bottom_left_radius=3, border_bottom_right_radius=3)
    for i, c in enumerate(("#6fd6e8", "#8ff0b4")):
        q = pg.Rect(x - 42 + i * 44, y - 68, 40, 30)
        pg.draw.rect(s, "#39424d", (q.centerx - 4, q.bottom, 8, 7))
        pg.draw.rect(s, INK, q.inflate(4, 4), border_radius=4)
        pg.draw.rect(s, "#10303e", q, border_radius=2)
        pg.draw.line(s, "#ffffff", (q.x + 3, q.y + 9), (q.x + 9, q.y + 3))
    for i in range(10):
        pg.draw.rect(s, "#5b6876", (x - 34 + i * 7, y - 28, 5, 3))
        pg.draw.rect(s, "#5b6876", (x - 34 + i * 7, y - 23, 5, 3))
    for i, c in enumerate(("#74e08a", "#ffd05a", "#e6505a")):
        pg.draw.circle(s, c, (x + 28 + i * 6, y - 10), 2)


def capsule(s, x, y, flip=False):
    """A cápsula de teleporte que aparece do lado de fora da casa do Bill."""
    im = facade(307, (.795, .565, .185, .425), (74, 122))
    stand(s, pg.transform.flip(im, flip, False), x, y)


def bike(s, x, y, i=0):
    """Bicicleta em pedestal, de perfil."""
    c = ("#d8433c", "#2f7fd0", "#efb13a", "#2fa08c")[i % 4]
    grounded(s, pg.Rect(x - 44, y - 6, 88, 6))
    pg.draw.rect(s, INK, (x - 45, y - 10, 90, 10), border_radius=3)
    pg.draw.rect(s, "#e6ecef", (x - 44, y - 9, 88, 6), border_radius=3)
    pg.draw.rect(s, "#1f8c84", (x - 44, y - 4, 88, 3))
    a, b, y = V(x - 24, y - 24), V(x + 24, y - 24), y - 24
    for w in (a, b):
        pg.draw.circle(s, "#2a2d33", w, 15, 3)
        pg.draw.circle(s, "#c9d2d9", w, 11, 1)
        for k in range(4):
            u = V(11, 0).rotate(k * 45 + 10)
            pg.draw.line(s, "#aeb8c0", w - u, w + u)
        pg.draw.circle(s, "#5b6470", w, 3)
    seat, head, crank = V(x - 11, y - 21), V(x + 16, y - 23), V(x - 3, y + 2)
    for p0, p1 in ((a, seat), (seat, head), (a, crank), (crank, seat), (crank, head), (head, b)):
        pg.draw.line(s, INK, p0, p1, 6)
    for p0, p1 in ((a, seat), (seat, head), (a, crank), (crank, seat), (crank, head), (head, b)):
        pg.draw.line(s, c, p0, p1, 3)
    pg.draw.line(s, INK, seat, seat - V(3, 8), 3)
    pg.draw.ellipse(s, "#2a2d33", (seat.x - 12, seat.y - 13, 18, 7))
    pg.draw.lines(s, INK, False, [head, head + V(-2, -10), head + V(8, -13)], 3)
    pg.draw.circle(s, "#8d97a3", crank, 5, 2)


def fishstand(s, x, y):
    """Banca de gelo com peixes."""
    r = pg.Rect(x - 46, y - 34, 92, 34)
    grounded(s, pg.Rect(r.x, y - 4, 92, 4))
    pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, "#e07c2c", r, border_radius=3)
    for i in range(0, 92, 16):
        pg.draw.rect(s, "#fff4dc", (r.x + i, y - 14, 8, 13))
    ice = pg.Rect(r.x + 2, r.y - 6, 88, 27)
    pg.draw.rect(s, INK, ice.inflate(2, 2), border_radius=3)
    pg.draw.rect(s, "#dff4fb", ice, border_radius=3)
    rng = Random(x)
    for _ in range(70):
        u, v = rng.randrange(ice.x + 2, ice.right - 5), rng.randrange(ice.y + 2, ice.bottom - 4)
        pg.draw.rect(s, rng.choice(("#ffffff", "#bfe3ee", "#cdeef6")), (u, v, 4, 3))
    for i, c in enumerate(("#6f93b4", "#e2745c", "#7fa7a0", "#6f93b4", "#e2745c", "#d8a84a")):
        q = V(ice.x + 15 + i % 3 * 29, ice.y + 8 + i // 3 * 11)
        pg.draw.polygon(s, INK, [q + V(6, 0), q + V(14, -5), q + V(14, 5)])
        pg.draw.ellipse(s, INK, (q.x - 11, q.y - 5, 20, 10))
        pg.draw.polygon(s, shade(c, -.2), [q + V(6, 0), q + V(13, -4), q + V(13, 4)])
        pg.draw.ellipse(s, c, (q.x - 10, q.y - 4, 18, 8))
        pg.draw.line(s, shade(c, .6), q + V(-6, -2), q + V(4, -2))
        pg.draw.circle(s, "#1c1c24", q + V(-7, -1), 1)


def bouquets(s, x, y, i=0):
    """Degraus com baldes de flores."""
    grounded(s, pg.Rect(x - 44, y - 4, 88, 4))
    rng = Random(x + i)
    for j, (w, up) in enumerate(((76, 34), (88, 0))):
        r = pg.Rect(x - w // 2, y - up - 18, w, 18)
        pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=2)
        pg.draw.rect(s, "#c98f55", r, border_radius=2)
        pg.draw.rect(s, "#e6b478", (r.x, r.y, w, 5))
        for k in range(4):
            u = r.x + 11 + k * (w - 22) // 3
            c = ("#f08fb4", "#ffd34d", "#f4f2ff", "#e2574c", "#a98be8", "#ff9a4a")[(k + j * 2 + i) % 6]
            for _ in range(13):
                pg.draw.circle(s, rng.choice(("#2f7a43", "#4d9c4a")), (u + rng.randrange(-8, 9), r.y - 9 - rng.randrange(0, 9)), 3)
            for _ in range(9):
                q = u + rng.randrange(-8, 9), r.y - 9 - rng.randrange(0, 13)
                pg.draw.circle(s, shade(c, -.35), q, 3)
                pg.draw.circle(s, c, q, 2)
            pg.draw.polygon(s, INK, [(u - 8, r.y - 9), (u + 8, r.y - 9), (u + 6, r.y + 5), (u - 6, r.y + 5)])
            pg.draw.polygon(s, "#7fa9b8" if k % 2 else "#d6dfe4", [(u - 7, r.y - 8), (u + 7, r.y - 8), (u + 5, r.y + 4), (u - 5, r.y + 4)])


def luggage(s, x, y, i=0):
    """Malas empilhadas."""
    grounded(s, pg.Rect(x - 24, y - 4, 48, 4))
    for w, h, up, c in ((48, 24, 0, "#8a5a38"), (40, 18, 24, ("#2f6fa8", "#b0463c")[i % 2]), (28, 14, 42, "#d8a84a")):
        r = pg.Rect(x - w // 2, y - up - h, w, h)
        pg.draw.rect(s, INK, r.inflate(2, 2), border_radius=3)
        pg.draw.rect(s, c, r, border_radius=3)
        pg.draw.line(s, shade(c, .4), (r.x + 2, r.y + 1), (r.right - 3, r.y + 1))
        for u in (r.x + 7, r.right - 10):
            pg.draw.rect(s, shade(c, -.4), (u, r.y, 3, h))
        pg.draw.rect(s, "#e9d9a8", (r.centerx - 3, r.y + h // 2 - 2, 6, 4))


def trophies(s, x, y):
    """Vitrine de troféus do clube."""
    r = pg.Rect(x - 38, y - 82, 76, 82)
    grounded(s, pg.Rect(r.x, y - 4, 76, 4))
    pg.draw.rect(s, INK, r.inflate(4, 2), border_radius=3)
    pg.draw.rect(s, "#a8623f", r, border_radius=3)
    for j in range(2):
        q = pg.Rect(r.x + 5, r.y + 6 + j * 32, 66, 28)
        pg.draw.rect(s, "#f7ead2", q)
        for i in range(3):
            u, c = q.x + 12 + i * 21, ("#e8b83c", "#c7d0d8", "#cf8a4e")[(i + j) % 3]
            pg.draw.rect(s, "#5a3a28", (u - 6, q.bottom - 5, 12, 5))
            pg.draw.line(s, shade(c, -.3), (u, q.bottom - 6), (u, q.bottom - 11), 3)
            pg.draw.circle(s, shade(c, -.2), (u, q.y + 11), 9, 2)
            pg.draw.circle(s, c, (u, q.y + 12), 7, draw_bottom_left=True, draw_bottom_right=True)
            pg.draw.rect(s, c, (u - 7, q.y + 6, 14, 7))
            pg.draw.line(s, "#ffffff", (u - 4, q.y + 7), (u - 4, q.y + 13))
        pg.draw.line(s, "#ffffff", (q.x + 2, q.y + 14), (q.x + 13, q.y + 2))
    pg.draw.rect(s, "#7b4329", (r.x, y - 11, 76, 10))


def healer(s, x, y):
    """Máquina de recuperar a equipe, sobre o balcão. As seis covas ficam em HEAL_SPOTS de `indoors.py`."""
    r = pg.Rect(x - 34, y - 34, 68, 34)
    pg.draw.rect(s, INK, r.inflate(4, 4), border_radius=6)
    pg.draw.rect(s, "#d5dde2", r, border_radius=5)
    pg.draw.rect(s, "#aebbc4", (r.x, r.bottom - 11, 68, 11), border_bottom_left_radius=5, border_bottom_right_radius=5)
    pg.draw.line(s, "#ffffff", (r.x + 4, r.y + 1), (r.right - 5, r.y + 1), 2)
    pg.draw.rect(s, INK, (r.x + 4, r.y + 4, 60, 20), border_radius=4)
    pg.draw.rect(s, "#1d4656", (r.x + 5, r.y + 5, 58, 18), border_radius=3)
    for i in range(6):
        pg.draw.circle(s, "#0e2630", (r.x + 13 + i % 3 * 21, r.y + 10 + i // 3 * 8), 4)
        pg.draw.circle(s, "#3a8091", (r.x + 13 + i % 3 * 21, r.y + 10 + i // 3 * 8), 4, 1)
    pg.draw.rect(s, "#d8433c", (r.x + 6, r.bottom - 8, 20, 4), border_radius=2)
    for i, c in enumerate(("#74e08a", "#7fe3ff", "#ffd05a")):
        pg.draw.circle(s, c, (r.right - 26 + i * 8, r.bottom - 6), 2)


DRAW = dict(cura=healer, bomba=pump, console=console, capsula=capsule, bicicleta=bike, gelo=fishstand, flores=bouquets, malas=luggage, trofeus=trophies, saco=bag, pesos=weights, colmeia=hive, mesa=tasting, manequim=dummy, arara=rail, bateria=battery, vitrine=showcase, aquario=tank, varas=rods, bloco=slab)
WALL = dict(leme=helm, oceano=ocean, partidas=departures, retrato=picture, vigia=porthole, dino=dinosaur, tela=screen, chaves=keys, janela=window, quadro=board, mapa=chart, farol=lens, rede=net, roda=gear, avisos=notices, lareira=hearth, forno=oven, ervas=herbs)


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


WOOD, HONEY, DARK = (150, 92, 54), (172, 112, 66), (118, 72, 46)
CREAM, SAGE, BLUE, ROSE = (226, 201, 158), (168, 180, 138), (140, 170, 180), (214, 168, 146)
# parede (tipo, cor, lambri), piso (tipo, cor), balcão (madeira, pano), tapete (cor, símbolo),
# atendente, parede: (peça, x...), estantes: (x, pé, largura, linhas, conteúdo), móveis: (índice, x, pé, largura)
ROOMS = {
    # Centro Pokémon de todas as cidades do Vale: branco e vermelho, com a máquina no balcão e o PC ao lado.
    "vr_care": dict(wall=("liso", (244, 240, 236), (206, 82, 84)), floor=("ladrilho", (214, 218, 222)), desk=("#f3f1ee", "#d8433c"), rug=None, mat="#c8453e", modern=True,
                    who=1, hang=[("janela", 36, "mata", 40), ("tela", 93, "coracao"), ("tela", 457, "coracao"), ("janela", 514, "mata", 40)], sign="CENTRO POKÉMON",
                    shelves=[(128, 116, 58, 4, "potes", "#c3ccd3")], draw=[("cura", 340, 128)],
                    city=[(240, 452, 182, 52), (244, 104, 172, 60)], items=[(126, 62, 232, 104), (126, 62, 322, 104), (129, 506, 176, 44), (125, 492, 236, 80), (126, 488, 324, 104)]),
    # Pallet moderna, no padrão de Viridian: mesmas casas, com luz branca, letreiro e os móveis de cada ofício.
    "vale_home": dict(wall=("liso", (240, 232, 216), (176, 128, 92)), floor=("madeira", (196, 150, 104)), desk=None, rug=None, mat="#b0463c", modern=True,
                      who=None, hang=[("janela", 150, "mar", 92), ("janela", 392, "mar", 92), ("mapa", 275, 18, 78, 50)],
                      shelves=[(14, 116, 58, 4, "livros/bolas", "#b98a55"), (478, 116, 58, 4, "potes/paes", "#b98a55")],
                      items=[(122, 62, 232, 104), (123, 60, 322, 96), (116, 446, 152, 54), (125, 492, 214, 84), (126, 488, 318, 106), (129, 98, 152, 38)]),
    "vale_lab": dict(wall=("liso", (222, 234, 236), (44, 128, 140)), floor=("ladrilho", (200, 212, 216)), desk=("#e6ecef", "#1f8795"), rug=None, mat="#1f7a88", modern=True,
                     who=3, hang=[("janela", 36, "mata", 40), ("tela", 93, "folha"), ("tela", 457, "escudo"), ("janela", 514, "mata", 40)], sign="LABORATÓRIO",
                     shelves=[(126, 116, 60, 4, "livros", "#8ea2b2"), (364, 116, 60, 4, "potes/livros", "#8ea2b2")],
                     items=[(121, 62, 228, 104), (120, 62, 322, 104), (118, 486, 224, 108), (107, 492, 322, 92), (129, 20, 160, 36), (129, 530, 160, 36)]),
    "tailor": dict(wall=("liso", (236, 232, 244), (98, 92, 168)), floor=("madeira", (198, 156, 114)), desk=("#ecebf4", "#625cae"), rug=None, mat="#5a549e", modern=True,
                   who="lara", hue=150, hang=[("janela", 34, "mata", 38), ("janela", 516, "mata", 38), ("tela", 93, "camisa"), ("tela", 457, "camisa")], sign="ATELIÊ",
                   shelves=[(126, 116, 62, 4, "tecidos", "#a9adc4"), (362, 116, 62, 4, "tecidos", "#a9adc4")],
                   draw=[("arara", 62, 222), ("manequim", 34, 318, 0), ("manequim", 78, 322, 1), ("arara", 488, 222), ("manequim", 472, 322, 2), ("manequim", 516, 318, 3)], items=[]),
    "mill": dict(wall=("liso", (226, 234, 230), (66, 146, 98)), floor=("ladrilho", (186, 196, 194)), desk=("#e6ece8", "#3d9460"), rug=None, mat="#35845a", modern=True,
                 who="courier", hue=60, hang=[("janela", 36, "mar", 40), ("tela", 100, "helice"), ("tela", 166, "carga"), ("tela", 384, "carga"), ("tela", 450, "helice"), ("janela", 514, "mar", 40)], sign="USINA",
                 shelves=[], draw=[("bateria", 34, 226), ("bateria", 80, 226), ("bateria", 470, 226), ("bateria", 516, 226)], items=[(121, 62, 322, 104), (109, 470, 306, 42), (109, 516, 318, 42)]),
    "baker": dict(wall=("liso", (250, 238, 216), (222, 128, 52)), floor=("ladrilho", (228, 204, 168)), desk=("#f6ead4", "#e07c2c"), rug=None, mat="#cf6f28", modern=True,
                  who="gardener", hue=200, hang=[("janela", 40, "mata", 46), ("tela", 100, "pao"), ("forno", 474)], sign="PADARIA", bread=True,
                  shelves=[(134, 116, 62, 4, "paes", "#c98f55"), (354, 116, 62, 4, "paes/potes", "#c98f55")],
                  draw=[("vitrine", 62, 222), ("vitrine", 488, 236)], items=[(124, 60, 322, 94), (116, 500, 324, 56)]),
    "school": dict(wall=("liso", (232, 238, 244), (196, 66, 58)), floor=("madeira", (202, 158, 112)), desk=("#eef0f2", "#c8453e"), rug=None, mat="#b23a38", modern=True,
                   who="geologist", hue=110, hang=[("janela", 34, "mata", 38), ("quadro", 104, 18, 84, 56), ("quadro", 446, 18, 84, 56), ("janela", 516, "mata", 38)], sign="ESCOLA",
                   shelves=[(150, 116, 58, 4, "livros", "#c0a070"), (342, 116, 58, 4, "livros/bolas", "#c0a070")],
                   items=[(123, 62, 224, 84), (123, 62, 318, 84), (123, 488, 224, 84), (123, 488, 318, 84)]),
    "archive": dict(wall=("liso", (238, 230, 212), (52, 76, 118)), floor=("ladrilho", (214, 204, 184)), desk=("#efe6d2", "#34557e"), rug=None, mat="#2f4d75", modern=True,
                    who="vendor", hue=130, hang=[], sign="ARQUIVO",
                    shelves=[(12, 116, 74, 5, "livros", "#a98a5c"), (90, 116, 74, 5, "livros", "#a98a5c"), (386, 116, 74, 5, "livros", "#a98a5c"), (464, 116, 74, 5, "livros", "#a98a5c")],
                    items=[(119, 44, 222, 74), (123, 62, 320, 88), (109, 474, 220, 42), (109, 518, 230, 42), (126, 488, 322, 100), (129, 104, 214, 36)]),
    "beacon": dict(wall=("liso", (238, 240, 242), (200, 62, 54)), floor=("ladrilho", (192, 200, 208)), desk=("#eef1f4", "#c8453e"), rug=None, mat="#24547c", modern=True,
                   who="climber", hue=210, hang=[("janela", 52, "mar", 74), ("farol", 275), ("janela", 498, "mar", 74)],
                   shelves=[(126, 116, 60, 4, "livros/caixas", "#8ea2b2"), (364, 116, 60, 4, "caixas/livros", "#8ea2b2")],
                   items=[(109, 34, 214, 42), (109, 80, 226, 42), (123, 62, 322, 90), (125, 490, 222, 84), (126, 488, 322, 104)]),
    "net": dict(wall=("liso", (226, 240, 244), (54, 138, 178)), floor=("madeira", (190, 164, 134)), desk=("#eaf1f4", "#2f86b4"), rug=None, mat="#23697a", modern=True,
                who="angler", hue=160, hang=[("janela", 36, "mar", 40), ("tela", 457, "peixe"), ("tela", 93, "peixe"), ("janela", 514, "mar", 40)], sign="PESCA",
                shelves=[(126, 116, 60, 4, "potes/caixas", "#8ea2b2"), (364, 116, 60, 4, "caixas/potes", "#8ea2b2")],
                draw=[("aquario", 62, 224), ("varas", 488, 224)], city=[(286, 62, 322, 78)], items=[(116, 474, 318, 54), (116, 520, 322, 54)]),
    "wharf": dict(wall=("liso", (206, 218, 230), (56, 92, 136)), floor=("ladrilho", (170, 178, 188)), desk=("#dde4ea", "#35608e"), rug=None, mat="#2c4f78", modern=True,
                  who="ivo", hue=0, hang=[("janela", 40, "mar", 46), ("tela", 104, "ancora"), ("tela", 446, "carga"), ("janela", 510, "mar", 46)], sign="ARMAZÉM",
                  shelves=[(150, 116, 58, 4, "caixas", "#8ea2b2"), (342, 116, 58, 4, "caixas", "#8ea2b2")],
                  city=[(286, 44, 222, 76), (286, 88, 244, 70), (286, 62, 322, 84), (286, 506, 222, 76), (286, 462, 244, 70), (286, 488, 322, 84)], items=[]),
    "guild": dict(wall=("liso", (228, 236, 230), (58, 112, 84)), floor=("madeira", (194, 150, 106)), desk=("#ecefe9", "#d8763a"), rug=None, mat="#2f6b4e", modern=True,
                  who="nico", hue=190, hang=[("janela", 34, "mata", 38), ("mapa", 100, 18, 72, 50), ("tela", 450, "bussola"), ("janela", 516, "mata", 38)], sign="EXPEDIÇÕES",
                  shelves=[(142, 116, 58, 4, "bolas/caixas", "#a98a5c"), (350, 116, 58, 4, "caixas/bolas", "#a98a5c")],
                  city=[(297, 66, 230, 112), (243, 62, 320, 84)], items=[(126, 488, 228, 100), (109, 470, 306, 42), (109, 516, 318, 42)]),
    "inn": dict(wall=("liso", (244, 232, 206), (54, 104, 158)), floor=("madeira", (198, 152, 106)), desk=("#f2ead8", "#2f6fa8"), rug=None, mat="#2a6284", modern=True,
                who=10, hang=[("janela", 38, "mar", 42), ("chaves", 104), ("tela", 446, "cama"), ("janela", 512, "mar", 42)], sign="POUSADA",
                shelves=[(150, 116, 58, 4, "livros/potes", "#b98a55"), (342, 116, 58, 4, "paes/potes", "#b98a55")],
                city=[(285, 72, 324, 92)], items=[(126, 62, 230, 106), (129, 22, 176, 40), (125, 490, 218, 84), (126, 488, 318, 104), (129, 530, 176, 40)]),
    "herbs": dict(wall=("liso", (230, 242, 226), (84, 150, 78)), floor=("ladrilho", (212, 220, 206)), desk=("#eef4ea", "#4f9a48"), rug=None, mat="#458a40", modern=True,
                  who="gardener", hue=45, hang=[("janela", 36, "mata", 40), ("tela", 93, "frasco"), ("tela", 457, "folha"), ("janela", 514, "mata", 40)], sign="FARMÁCIA",
                  shelves=[(126, 116, 60, 4, "potes", "#a9b7a4"), (364, 116, 60, 4, "potes/vasos", "#a9b7a4")],
                  city=[(244, 60, 156, 78), (244, 490, 156, 78)], items=[(118, 64, 236, 104), (117, 56, 324, 90), (116, 474, 236, 54), (116, 520, 242, 54), (117, 494, 324, 90)]),
    # Pewter: museu claro com o dinossauro da fachada e a oficina de pedra.
    "pw_museum": dict(wall=("liso", (232, 230, 222), (70, 112, 140)), floor=("ladrilho", (204, 206, 206)), desk=("#ece9e0", "#3a7c9c"), rug=None, mat="#2f6c8a", modern=True,
                      who="geologist", hue=200, hang=[("dino", 100), ("dino", 450, True)], sign="MUSEU", shelves=[],
                      city=[(294, 34, 224, 58), (295, 92, 226, 60), (294, 62, 322, 62), (294, 516, 224, 58), (295, 458, 226, 60), (294, 488, 322, 62)], items=[]),
    "pw_mason": dict(wall=("liso", (226, 222, 214), (208, 106, 48)), floor=("ladrilho", (176, 174, 170)), desk=("#e8e4da", "#d06a30"), rug=None, mat="#b85a2a", modern=True,
                     who=5, hang=[("janela", 36, "mata", 40), ("tela", 93, "martelo"), ("tela", 457, "martelo"), ("janela", 514, "mata", 40)], sign="MINERAÇÃO",
                     shelves=[(126, 116, 60, 4, "caixas", "#9aa3ad"), (364, 116, 60, 4, "caixas", "#9aa3ad")],
                     draw=[("bloco", 40, 226, 0), ("bloco", 92, 240, 1), ("bloco", 498, 322, 2)], city=[(295, 62, 322, 74), (290, 494, 236, 76)], items=[]),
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
    # Cerulean: vidro, azulejo e água. Cada casa mostra o ofício da própria fachada.
    "ce_aqua": dict(wall=("liso", (214, 234, 240), (44, 132, 146)), floor=("ladrilho", (190, 212, 220)), desk=("#e8f2f4", "#2a94a4"), rug=None, mat="#1f7a92", modern=True,
                    who="celia", hue=0, hang=[("oceano", 86), ("oceano", 464, True)], sign="AQUÁRIO", shelves=[],
                    draw=[("aquario", 58, 226), ("aquario", 492, 226), ("aquario", 58, 322), ("console", 488, 322)], city=[(316, 128, 206, 38), (316, 422, 206, 38)], items=[]),
    "ce_bike": dict(wall=("liso", (228, 240, 236), (30, 140, 132)), floor=("ladrilho", (196, 206, 206)), desk=("#e9f0ef", "#1f9488"), rug=None, mat="#1c7f78", modern=True,
                    who="courier", hue=100, hang=[("janela", 36, "mata", 40), ("tela", 93, "bici"), ("tela", 457, "bici"), ("janela", 514, "mata", 40)], sign="BICICLETAS",
                    shelves=[(126, 116, 60, 4, "caixas", "#8ea2b2"), (364, 116, 60, 4, "caixas/bolas", "#8ea2b2")],
                    draw=[("bicicleta", 56, 226, 0), ("bicicleta", 494, 226, 1), ("bicicleta", 56, 320, 2)], city=[(314, 486, 322, 96)], items=[]),
    "ce_water": dict(wall=("liso", (212, 222, 230), (46, 104, 158)), floor=("ladrilho", (170, 184, 194)), desk=("#dfe7ec", "#2f78b8"), rug=None, mat="#28639c", modern=True,
                     who="climber", hue=190, hang=[("janela", 36, "mar", 40), ("tela", 100, "gota"), ("tela", 450, "carga"), ("janela", 514, "mar", 40)], sign="ESTAÇÃO DE ÁGUA",
                     shelves=[], draw=[("bomba", 32, 226, 0), ("bomba", 92, 226, 1), ("bomba", 452, 226, 1), ("bomba", 508, 226, 0), ("console", 62, 322), ("bomba", 452, 322, 0), ("bomba", 508, 322, 1)], items=[]),
    "ce_house": dict(wall=("liso", (238, 236, 226), (62, 108, 176)), floor=("madeira", (202, 158, 114)), desk=("#efe8da", "#3f6fb4"), rug=None, mat="#365f9c", modern=True,
                     who="marta", hue=0, hang=[("janela", 60, "mar", 88), ("retrato", 150, "poliwag"), ("retrato", 400, "psyduck"), ("janela", 490, "mar", 88)],
                     shelves=[], items=[(122, 62, 232, 104), (123, 62, 322, 90), (125, 490, 222, 84), (126, 488, 322, 104), (129, 20, 176, 38), (129, 530, 176, 38)]),
    "ce_flora": dict(wall=("liso", (250, 238, 226), (214, 120, 140)), floor=("ladrilho", (222, 206, 188)), desk=("#f6ece0", "#d8708c"), rug=None, mat="#c25f7c", modern=True,
                     who="dalia", hue=0, hang=[("janela", 36, "mata", 40), ("tela", 93, "flor"), ("tela", 457, "flor"), ("janela", 514, "mata", 40)], sign="FLORICULTURA",
                     shelves=[(126, 116, 60, 4, "vasos", "#c98f55"), (364, 116, 60, 4, "vasos", "#c98f55")],
                     draw=[("flores", 58, 226, 0), ("flores", 492, 226, 2), ("flores", 58, 322, 4)], city=[(244, 490, 322, 84)], items=[]),
    "ce_flats": dict(wall=("liso", (226, 234, 240), (74, 130, 166)), floor=("ladrilho", (206, 206, 200)), desk=("#ecf0f2", "#3f86ac"), rug=None, mat="#35718f", modern=True,
                     who="ivo", hue=90, hang=[("janela", 38, "mata", 42), ("chaves", 104), ("tela", 446, "predio"), ("janela", 512, "mata", 42)], sign="RESIDENCIAL",
                     shelves=[(150, 116, 58, 4, "livros/caixas", "#a9b4bc"), (342, 116, 58, 4, "caixas/livros", "#a9b4bc")],
                     city=[(316, 26, 170, 40), (316, 524, 170, 40), (316, 118, 324, 36), (316, 432, 324, 36)], items=[(126, 62, 236, 104), (125, 490, 226, 84), (123, 62, 322, 76), (126, 488, 322, 96)]),
    "bill": dict(wall=("liso", (220, 232, 236), (34, 118, 112)), floor=("ladrilho", (188, 202, 206)), desk=("#e6eef0", "#1f8478"), rug=None, mat="#1c6f68", modern=True,
                 who="bill", hue=0, hang=[("janela", 36, "mar", 40), ("tela", 100, "giro"), ("mapa", 160, 26, 50, 38), ("tela", 392, "carga", 26, 42, 38), ("tela", 450, "giro"), ("janela", 514, "mar", 40)], sign="TELEPORTE",
                 shelves=[], draw=[("capsula", 52, 232, True), ("capsula", 498, 232), ("console", 62, 322), ("bateria", 462, 322), ("bateria", 512, 322)], items=[]),
    # Vermilion: tijolo claro, laranja e azul do porto.
    "ve_fans": dict(wall=("liso", (250, 232, 226), (190, 84, 92)), floor=("madeira", (200, 152, 112)), desk=("#f5e8dc", "#c8566a"), rug=None, mat="#b0485c", modern=True,
                    who="guide", hue=300, hang=[("retrato", 40, "ponyta"), ("retrato", 104, "clefairy"), ("retrato", 446, "jigglypuff"), ("retrato", 510, "vulpix")], sign="CLUBE DE FÃS",
                    shelves=[], draw=[("trofeus", 48, 206), ("trofeus", 502, 206)], items=[(126, 62, 320, 110), (126, 488, 320, 110), (129, 104, 200, 38), (129, 446, 200, 38)]),
    "ve_hotel": dict(wall=("liso", (232, 236, 242), (36, 84, 138)), floor=("madeira", (184, 138, 98)), desk=("#eef0f4", "#2a5f96"), rug=None, mat="#245080", modern=True,
                     who="lara", hue=200, hang=[("janela", 38, "mar", 42), ("chaves", 104), ("tela", 446, "cama"), ("janela", 512, "mar", 42)], sign="HOTEL",
                     shelves=[(150, 116, 58, 4, "livros/potes", "#9c7a58"), (342, 116, 58, 4, "paes/potes", "#9c7a58")],
                     draw=[("malas", 108, 222, 0), ("malas", 452, 318, 1)], city=[(316, 22, 172, 40), (316, 528, 172, 40)], items=[(126, 46, 236, 88), (124, 62, 322, 96), (125, 494, 224, 84), (126, 504, 322, 84)]),
    "ve_diglett": dict(wall=("liso", (238, 226, 206), (154, 98, 58)), floor=("madeira", (176, 130, 90)), desk=("#ecdfc8", "#a8683c"), rug=None, mat="#8f5834", modern=True,
                       who="geologist", hue=20, hang=[("janela", 36, "mata", 40), ("retrato", 100, "diglett"), ("retrato", 450, "dugtrio"), ("janela", 514, "mata", 40)], sign="DIGLETT",
                       shelves=[(150, 116, 58, 4, "caixas/bolas", "#a07850"), (342, 116, 58, 4, "potes/caixas", "#a07850")],
                       draw=[("bloco", 40, 226, 0), ("bloco", 92, 236, 1), ("console", 488, 322)], city=[(295, 62, 322, 70), (297, 486, 232, 106)], items=[]),
    "ve_ferry": dict(wall=("liso", (228, 236, 242), (40, 108, 164)), floor=("ladrilho", (200, 208, 214)), desk=("#eef2f5", "#2f7cba"), rug=None, mat="#27699e", modern=True,
                     who="ivo", hue=180, hang=[("janela", 34, "mar", 38), ("partidas", 122), ("partidas", 428), ("janela", 516, "mar", 38)], sign="TERMINAL", shelves=[],
                     draw=[("malas", 112, 232, 0), ("malas", 438, 232, 1), ("malas", 26, 236, 1), ("malas", 524, 236, 0)], city=[(238, 64, 322, 96), (238, 486, 322, 96)], items=[]),
    "ve_fish": dict(wall=("liso", (238, 240, 238), (222, 116, 48)), floor=("ladrilho", (184, 202, 210)), desk=("#eef3f4", "#e07c2c"), rug=None, mat="#2f7cb0", modern=True,
                    who="angler", hue=0, hang=[("janela", 36, "mar", 40), ("tela", 93, "peixe"), ("tela", 457, "peixe"), ("janela", 514, "mar", 40)], sign="PEIXARIA",
                    shelves=[(126, 116, 60, 4, "potes/caixas", "#8ea2b2"), (364, 116, 60, 4, "caixas/potes", "#8ea2b2")],
                    draw=[("gelo", 60, 222), ("gelo", 490, 222), ("gelo", 60, 296), ("varas", 490, 318)], items=[]),
    "ve_sailor": dict(wall=("liso", (238, 226, 204), (44, 88, 134)), floor=("madeira", (180, 132, 92)), desk=("#eadfca", "#34608e"), rug=None, mat="#2c5078", modern=True,
                      who="breno", hue=160, hang=[("vigia", 36), ("rede", 128, 20, 88, 48), ("leme", 424), ("vigia", 512)], shelves=[],
                      draw=[("malas", 108, 226, 1)], city=[(335, 486, 322, 60)], items=[(122, 56, 232, 92), (123, 62, 322, 94), (125, 490, 218, 84)]),
    "ve_ship": dict(wall=("liso", (240, 236, 224), (32, 62, 110)), floor=("madeira", (170, 112, 72)), desk=("#f2ecdc", "#1f3f74"), rug=None, mat="#a83a3c", modern=True,
                    who="capitao", hue=0, hang=[("vigia", 36), ("mapa", 114, 24, 68, 46), ("leme", 440), ("vigia", 514)], sign="S.S. ANNE",
                    shelves=[(166, 116, 48, 4, "livros", "#7a4a30"), (336, 116, 48, 4, "livros/bolas", "#7a4a30")],
                    draw=[("malas", 30, 228, 0), ("console", 488, 226), ("malas", 112, 322, 1)], city=[(316, 100, 206, 38), (316, 432, 322, 38)], items=[(126, 56, 320, 90), (125, 494, 322, 84)]),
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
    if q["desk"]:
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
    todo += [(v[2], "d", v) for v in q.get("draw", ())]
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
            im = pg.image.load(MAPS_DIR / "vale" / ("viridian" if i < 260 else "cidades") / f"{i}.png").convert_alpha()
            stand(s, pg.transform.smoothscale(im, (w, round(w * im.get_height() / im.get_width()))), x, y)
        else:
            n, x, y, w = v
            im = sprite(n)
            im = pg.transform.smoothscale(im, (w, round(w * im.get_height() / im.get_width())))
            stand(s, im, x, y)
    spots = [(275, 210, 170, .3)]
    spots += [(x, 150, 74, .26) for name, x, *_ in q["hang"] if name == "janela"]
    spots += [(x, 104, 88, .34) for name, x, *_ in q["hang"] if name in ("lareira", "forno")]
    for x, y in [] if modern else [(158, 30), (392, 30)]:
        lantern(s, x, y)
        spots.append((x, y + 22, 62, .34))
    if modern:
        for x in (105, 445):
            ceiling(s, x)
    FRAME[:] = old
    out = lights(pg.surfarray.array3d(s).swapaxes(0, 1).astype(float), spots, not modern)
    pg.surfarray.blit_array(s, out.astype(np.uint8).swapaxes(0, 1))
    return pg.transform.scale(s, (W * 2, H * 2))


def panes(x, w=50, h=52, y=20):
    """Os quatro vidros de uma janela, sem a moldura."""
    a, b = x - w // 2, y + h // 2 - 1
    return [[a, y, w // 2 - 1, h // 2 - 1], [a + w // 2 + 2, y, w - w // 2 - 2, h // 2 - 1],
            [a, b + 3, w // 2 - 1, y + h - b - 3], [a + w // 2 + 2, b + 3, w - w // 2 - 2, y + h - b - 3]]


def table(key):
    """O que o jogo precisa para dar vida à sala: atendente, vidros, telas, tanques e móveis no chão."""
    q, live, solid = ROOMS[key], [], []
    for name, x, *rest in q["hang"]:
        if name == "janela":
            live.append(["vidro", panes(x, *(rest[1:] or (50,)))])
        elif name == "tela":
            y, w, h = (*rest[1:], *(24, 52, 42)[len(rest) - 1:])
            live.append(["tela", [x - w // 2, y, w, h], GLASS[rest[0]][1]])
        elif name == "vigia":
            live.append(["vigia", [x, 52, 25]])
        elif name == "oceano":
            live.append(["mar", [x - 75, 22, 150, 80]])
        elif name == "partidas":
            live.append(["partidas", [x - 52, 22, 104, 54]])
    for name, x, y, *_ in q.get("draw", ()):
        if name == "aquario":
            live.append(["peixes", [x - 41, y - 65, 82, 35]])
        elif name == "console":
            live.append(["ondas", [x - 42, y - 68, 40, 30], [x + 2, y - 68, 40, 30]])
        wide = dict(malas=52, bomba=62, console=98, aquario=90, bicicleta=100, gelo=100, trofeus=84, bateria=44, saco=34, colmeia=44, manequim=36).get(name, 80)
        if y > 170:
            solid.append([x - wide // 2, y - 16, wide, 16])
    for i, x, y, w, *_ in [*q["items"], *q.get("city", ())]:
        if y > 170:
            solid.append([x - w // 2, y - 18, w, 18])
        im = pg.image.load(MAPS_DIR / "vale" / ("." if i < 200 else "viridian" if i < 260 else "cidades") / f"{i}.png")
        h = w * im.get_height() / im.get_width()
        spot = lambda u, v: [round(x - w / 2 + w * u), round(y - h + h * v)]
        if i == 121:
            live.append(["bolhas", [*spot(.74, .24), round(w * .17), round(h * .52)]])
        elif i == 120:
            live.append(["luzes", spot(.2, .25), spot(.5, .25), spot(.8, .25)])
        elif i == 125:
            live.append(["tv", spot(.52, .3)])
        elif i == 240:
            live.append(["tela", [*spot(.21, .24), round(w * .58), round(h * .5)], "#9ff0ff"])
    return dict(who=q["who"] if q["desk"] else None, hue=q.get("hue", 0), live=live, solid=solid)


def main():
    ensure_display()
    (ROOT / "data/rooms.json").write_text(json.dumps({k: table(k) for k in ROOMS}, ensure_ascii=False, separators=(",", ":")).replace('},"', '},\n"') + "\n", encoding="utf8")
    for key in sys.argv[1:] or ROOMS:
        pg.image.save(build(key), str(MAPS_DIR / "pallet" / f"{key}.png"))
        print(key)


if __name__ == "__main__":
    main()
