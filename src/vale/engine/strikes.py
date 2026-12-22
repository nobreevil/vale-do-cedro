"""Desenho dos golpes. Cada tipo tem a própria matéria: água espirra, fogo sobe,
pedra cai, vento corta.

Tudo é função da idade do golpe, sem guardar estado, então pausa, câmera lenta e
mundo online funcionam sozinhos. Tempos, alcance e pontos de saída vêm de `Move` e
nunca são mudados aqui. Golpe novo sem entrada em FORMS usa a forma do seu tipo.
"""
from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np
import pygame as pg
from pygame import Vector2 as V

from vale.engine.forest import C
from vale.gameplay.combat import WAVE, fade, halo, unit

LIMIT = 460         # peças desenhadas por quadro, somando todos os golpes
spent = [None, 0]   # (instante do quadro, quantas já foram)

# Brilho, corpo e fundo de cada tipo.
INK = {
    'water': ('e4fbff', '58c4f5', '1c62b8'), 'fire': ('fff0b0', 'ff8a2a', 'b52a12'), 'grass': ('eaffb0', '7bd14a', '2d7a32'),
    'electric': ('ffffe0', 'ffe04a', 'c98a10'), 'ice': ('ffffff', 'a6ecff', '4a9ad0'), 'psychic': ('ffe6fb', 'f277c8', '8a3fc4'),
    'rock': ('e6d3ab', 'a98a62', '5a4634'), 'ground': ('f0d79a', 'c39555', '6e4a2a'), 'flying': ('ffffff', 'cfe6f2', '7fa8c8'),
    'poison': ('f3c6ff', 'b45ad6', '5c2a86'), 'ghost': ('d6c2ff', '7a5ad0', '2c1d56'), 'dragon': ('d8f4ff', '6a86ff', '3a34b0'),
    'normal': ('fffbe8', 'f2d79a', 'a8865a'), 'dark': ('e4d6dc', '6d5560', '231a26'), 'bug': ('f6ffb8', 'b5d440', '5f7c1e'),
    'neutral': ('efffe6', '86ef9c', '2f9a58'), 'fighting': ('fff0dc', 'f08a4a', '9a3a24'), 'steel': ('ffffff', 'b8c6d6', '66788c'),
    'fairy': ('ffffff', 'ffb4dc', 'c8609c'),
}


@lru_cache(None)
def ink(element):
    return tuple(tuple(C(c)[:3]) for c in INK.get(element, INK['normal']))


def rnd(i, n=0):
    v = sin(i * 12.9898 + n * 78.233) * 43758.5453
    return v - int(v // 1)


def mix(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def dim(c, k):
    return tuple(round(v * k) for v in c)


def pay():
    spent[1] += 1
    return spent[1] <= LIMIT


def frame(t):
    if spent[0] != t:
        spent[0], spent[1] = t, 0


# ----- matérias ----------------------------------------------------------------
def glow(s, q, r, c, k=1.):
    """Luz macia, somada à cena."""
    if r < 2 or k < .06 or not pay():
        return
    r = max(2, round(r / 2) * 2) if r < 40 else round(r / 6) * 6
    lit = halo(r, tuple(round(v * round(unit(k) * 8) / 8 / 6) * 6 for v in c))
    s.blit(lit, (q[0] - r, q[1] - r), special_flags=pg.BLEND_RGB_ADD)


@lru_cache(700)
def _cloud(r, c, a, seed):
    y, x = np.mgrid[-r:r, -r:r] / r
    ang = np.arctan2(y, x)
    edge = .82 + .1 * np.sin(ang * 3 + seed * 2.1) + .08 * np.sin(ang * 5 - seed)
    d = np.hypot(x, y) / edge
    fog = np.clip(1.15 - d, 0, 1) ** 1.3
    top = np.clip(.55 - .5 * y - .25 * x, 0, 1)[..., None]
    out = pg.Surface((2 * r, 2 * r), pg.SRCALPHA)
    rgb = np.array(c) * (.72 + .5 * top)
    pg.surfarray.pixels3d(out)[:] = np.clip(rgb, 0, 255).transpose(1, 0, 2).astype(np.uint8)
    pg.surfarray.pixels_alpha(out)[:] = np.clip(fog * a, 0, 255).T.astype(np.uint8)
    return out


def cloud(s, q, r, c, a, seed=0):
    """Fumaça, poeira, gás e névoa: massa com volume, não um círculo."""
    a = round(unit(a) * 7) * 34
    if r < 2 or a < 30 or not pay():
        return
    r = max(3, round(r / 3) * 3)
    s.blit(_cloud(r, tuple(v // 8 * 8 for v in c), a, seed % 5), (q[0] - r, q[1] - r))


def drop(s, q, r, light, body, way=None):
    """Gota com brilho. Em movimento, estica na direção em que voa."""
    if r < .8 or not pay():
        return
    if way and way.length() > 1 and r > 1.4:
        d = way.normalize()
        n = d.rotate(90) * r * .8
        pg.draw.polygon(s, body, [q + d * r * 1.2, q + n, q - d * r * 2.6, q - n])
    pg.draw.circle(s, body, q, r)
    if r > 1.6:
        pg.draw.circle(s, light, q - V(r * .3, r * .35), max(.7, r * .42))


def blade(s, a, b, bend, width, *layers):
    """Corte afinado nas pontas. `layers`: (cor, fração da largura)."""
    if width < 1 or not pay():
        return
    d = b - a
    if d.length() < 2:
        return
    n = d.normalize().rotate(90)
    for c, w in layers:
        up, down = [], []
        for i in range(13):
            k = i / 12
            mid = a + d * k + n * bend * sin(pi * k)
            half = n * width * w * sin(pi * min(1, k * .92 + .04)) ** .8 / 2
            up.append(mid + half)
            down.append(mid - half * .35)
        pg.draw.polygon(s, c, up + down[::-1])


def ribbon(s, pts, widths, c):
    """Faixa contínua de largura variável, sem juntas."""
    if len(pts) < 2 or not pay():
        return
    left, right = [], []
    for i, q in enumerate(pts):
        d = pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]
        n = d.rotate(90).normalize() if d.length() > .01 else V(0, 1)
        left.append(q + n * widths[i])
        right.append(q - n * widths[i])
    pg.draw.polygon(s, c, left + right[::-1])


def spark(s, a, b, seed, t, width, light, body, fork=True):
    """Raio elétrico, redesenhado umas vinte vezes por segundo."""
    d = b - a
    if d.length() < 4:
        return
    n, beat = d.normalize().rotate(90), int(t * 22)
    count = max(3, min(11, round(d.length() / 20)))
    pts = [a + d * i / count + n * (0 if i in (0, count) else (rnd(seed + i, beat) - .5) * min(34, d.length() * .3)) for i in range(count + 1)]
    for q in pts[1::3]:
        glow(s, q, 24, dim(body, .5))
    thin = [width * (.55 + .45 * (1 - i / count)) for i in range(count + 1)]
    ribbon(s, pts, thin, body)
    ribbon(s, pts, [w * .42 for w in thin], light)
    if fork:
        for i in range(2, count - 1, 3):
            tip = pts[i] + (d.normalize() * 20 + n * (rnd(seed, beat + i) - .5) * 60)
            ribbon(s, [pts[i], pts[i].lerp(tip, .5) + n * 4, tip], [width * .5, width * .3, .4], body)


def shard(s, foot, h, lean, w, light, body, deep):
    """Cristal ou lasca de pé, com uma face clara e outra escura."""
    if h < 3 or not pay():
        return
    tip = foot + V(lean, -h)
    pg.draw.polygon(s, deep, [foot + V(w, 0), tip, foot + V(lean * .3, -h * .3), foot + V(0, 2)])
    pg.draw.polygon(s, body, [foot - V(w, 0), tip, foot + V(lean * .3, -h * .3), foot + V(0, 2)])
    pg.draw.line(s, light, foot + V(lean * .3, -h * .3), tip, 1)


def boulder(s, q, r, turn, element='rock'):
    if r < 2 or not pay():
        return
    light, body, deep = ink(element)
    rim = [q + V(r * (.78 + .3 * rnd(i, round(r))), 0).rotate(turn + i * 60) for i in range(6)]
    pg.draw.polygon(s, dim(deep, .7), [v + V(1.5, 1.5) for v in rim])
    pg.draw.polygon(s, body, rim)
    top = [q + (v - q) * .62 - V(r * .16, r * .2) for v in rim]
    pg.draw.polygon(s, mix(body, light, .55), top)


def leaf(s, q, r, turn, light, body, deep):
    if r < 2 or not pay():
        return
    d = V(r, 0).rotate(turn)
    n = d.rotate(90) * .42
    pg.draw.polygon(s, deep, [q - d, q + n - d * .1, q + d, q - n - d * .1])
    pg.draw.polygon(s, body, [q - d, q + n * .8 - d * .1, q + d])
    pg.draw.line(s, light, q - d * .7, q + d * .7, 1)


@lru_cache(320)
def _torus(r, squash, c, w, a):
    n, h = r + w * 2, max(3, round((r + w * 2) * squash))
    y, x = np.mgrid[-h:h, -n:n]
    d = np.hypot(x, y / squash) - r
    k = np.where(d > 0, np.exp(-(d / (w * .55)) ** 2), np.exp(-(-d / (w * 1.5)) ** 2 * 1.1))    # borda viva por fora, esmaece para dentro
    out = pg.Surface((2 * n, 2 * h), pg.SRCALPHA)
    out.fill((*c, 0))
    pg.surfarray.pixels_alpha(out)[:] = np.clip(k * a, 0, 255).T.astype(np.uint8)
    return out


def ring(s, q, r, c, width, squash=.45, gap=0.):
    """Onda macia no chão ou no ar. `width` é a força: some junto com ela."""
    if r < 4 or width < .35 or not pay():
        return
    r = round(r / 2) * 2 if r < 30 else round(r / 5) * 5
    im = _torus(r, round(squash, 2), tuple(v // 12 * 12 for v in c), max(3, min(9, round(2 + width))), max(1, min(5, round(width * 1.6))) * 46)
    s.blit(im, (q[0] - im.get_width() / 2, q[1] - im.get_height() / 2))


def sweep(s, q, rx, ry, a0, a1, width, *layers):
    """Arco afinado nas pontas em volta de um centro: vento, giro, chicote de água."""
    if width < 1 or not pay():
        return
    pts = [V(q[0] + rx * cos(a), q[1] + ry * sin(a)) for a in (a0 + (a1 - a0) * i / 14 for i in range(15))]
    for c, w in layers:
        ribbon(s, pts, [.2 + width * w * .5 * sin(pi * i / 14) * (.45 + .55 * i / 14) for i in range(15)], c)


def bubble(s, q, r, c=None):
    if r < 1.5 or not pay():
        return
    light, body, deep = c or ink('water')
    glow(s, q, r * 1.5, dim(body, .3))
    pg.draw.circle(s, body, q, r, max(1, round(r * .2)))
    pg.draw.circle(s, light, q - V(r * .35, r * .4), max(1, r * .22))


def flame(s, q, r, k, c=None):
    """Uma língua de fogo: nasce clara, fica laranja e termina vermelha."""
    light, body, deep = c or ink('fire')
    a = round(unit(1.5 - 1.5 * k) * 6) * 40
    if r < 3 or a < 30 or not pay():
        return
    r = max(4, round(r / 3) * 3)
    im = _tongue(r, light, body, deep, round(unit(k) * 5), a)
    s.blit(im, (q[0] - r, q[1] - r * 1.35))
    if r > 8 and spent[1] % 3 == 0:
        glow(s, q, r * 1.5, deep, .5 * (1 - k))


@lru_cache(500)
def _tongue(r, light, body, deep, step, a):
    y, x = np.mgrid[-1.35:1.:complex(0, round(2.35 * r)), -1:1:complex(0, 2 * r)]
    pinch = np.where(y < 0, 1 + -y * .85, 1)            # afina para cima
    d = np.hypot(x * pinch, np.where(y < 0, y / 1.35, y))
    heat = np.clip(1.1 - d - step * .11, 0, 1)[..., None]
    tone = np.where(heat > .5, np.array(body) + (np.array(light) - body) * (heat - .5) * 2, np.array(deep) + (np.array(body) - deep) * heat * 2)
    out = pg.Surface((x.shape[1], x.shape[0]), pg.SRCALPHA)
    pg.surfarray.pixels3d(out)[:] = np.clip(tone, 0, 255).transpose(1, 0, 2).astype(np.uint8)
    pg.surfarray.pixels_alpha(out)[:] = (np.clip((1 - d) * 2.2, 0, 1) * a).T.astype(np.uint8)
    return out


# ----- impacto de cada matéria ----------------------------------------------------
class Cast:
    """O golpe num instante: de onde sai, onde bate e quanto tempo passou."""
    __slots__ = ('s', 'move', 'ports', 'body', 'end', 'foot', 'age', 'fx', 'big', 'count')

    def __init__(self, s, move, ports, body, end, foot, age, fx):
        self.s, self.move, self.ports, self.body, self.end, self.foot, self.age, self.fx = s, move, ports, body, end, foot, age, fx
        self.big = max(.8, min(1.5, .7 + max(0, move.power) / 52))
        self.count = max(8, min(20, round(7 + move.power * .36)))

    dt = property(lambda c: c.age - c.move.impact)
    go = property(lambda c: unit((c.age - c.move.release) / max(.05, c.move.impact - c.move.release)))
    src = property(lambda c: sum(c.ports, V()) / len(c.ports))


LAST = .62      # duração da matéria depois do impacto


def flash(c, tone, size=62):
    if 0 <= c.dt < .2:
        k = 1 - c.dt / .2
        glow(c.s, c.end, size * c.big * (.7 + .5 * (1 - k)), tone, .75 * k)


def toss(i, n, speed, dt, up=1., fall=210):
    """Partícula arremessada: posição e velocidade num arco."""
    a = i / n * tau + rnd(i) * .7
    v = V(cos(a) * speed * (.45 + .75 * rnd(i, 1)), -speed * up * (.35 + .8 * rnd(i, 2)))
    return V(v.x * dt, v.y * dt + fall * dt * dt), V(v.x, v.y + 2 * fall * dt)


def splash(c, el='water'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    light, body, deep = ink(el)
    flash(c, dim(body, .6))
    if dt < .5:
        ring(s, c.foot, (18 + 62 * fade(dt, 0, .5)) * c.big, mix(light, body, k), 3.4 * (1 - k))
    for i in range(4):
        cloud(s, c.end + V((i - 1.5) * 16 * c.big, 8 - 26 * k), (13 + 20 * k) * c.big, light, .5 * (1 - k) ** 1.4, i)
    for i in range(round(c.count * 1.2)):
        off, way = toss(i, c.count * 1.2, 150 * c.big, dt)
        drop(s, c.end + V(0, 6) + off, (4.6 + 2.4 * rnd(i, 3)) * (1 - k), light, body, way * .1)


def blaze(c, el='fire'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    tones = ink(el)
    flash(c, tones[1], 80)
    for i in range(5):
        cloud(s, c.end + V((rnd(i) - .5) * 58, -18 - 64 * k * (.6 + rnd(i, 1))) * c.big, (12 + 20 * k) * c.big, (58, 46, 48), .55 * fade(k, .15, .4) * (1 - k), i)
    for i in range(c.count):
        life = unit((dt - .15 * rnd(i, 4)) / (.34 + .2 * rnd(i, 5)))
        if 0 < life < 1:
            side = (rnd(i) - .5) * 74 * c.big
            q = c.end + V(side * (.5 + .5 * life), 24 * c.big - (18 + 72 * rnd(i, 2)) * life * c.big)
            flame(s, q, (25 - 14 * life) * c.big * (.7 + .5 * rnd(i, 3)), life, tones)
    for i in range(c.count // 2):
        off, _ = toss(i + 40, c.count / 2, 120 * c.big, dt, 1.2, 60)
        drop(s, c.end + off, 2.2 * (1 - k), tones[0], tones[1])


def foliage(c, el='grass'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    light, body, deep = ink(el)
    flash(c, dim(body, .6))
    for i in range(c.count):
        a = i / c.count * tau + dt * 5
        r = (16 + 58 * fade(dt, 0, LAST) * (.5 + .6 * rnd(i))) * c.big
        q = c.end + V(cos(a) * r, sin(a) * r * .6 - 14 * k + 26 * k * k)
        leaf(s, q, (8 + 3 * rnd(i, 2)) * (1 - k * k), a * 57 + dt * 400 * (rnd(i, 3) - .5), light, body, deep)


def shocked(c, el='electric'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    light, body, deep = ink(el)
    flash(c, body, 84)
    if dt < .46:
        for i in range(3 + round(2 * c.big)):
            if rnd(i, int(dt * 20)) < .3 + k * .5:
                continue
            a = V(1, 0).rotate(i * 71 + int(dt * 20) * 47)
            out = a.elementwise() * V(48, 38) * c.big
            spark(s, c.end + out * .25, c.end + out, i * 9, dt, 3.4 * (1 - k), light, body, False)
    for i in range(c.count):
        off, _ = toss(i, c.count, 170 * c.big, dt, .8, 260)
        drop(s, c.end + off, 2.3 * (1 - k), light, body)


def frost(c, el='ice'):
    s, dt, k = c.s, c.dt, unit(c.dt / (LAST + .1))
    tones = ink(el)
    flash(c, dim(tones[1], .7), 70)
    grow = fade(dt, 0, .12) * (1 - fade(dt, .42, LAST + .1))
    for i in sorted(range(9), key=lambda i: sin(i * tau / 9)):
        a = i * tau / 9
        spot = c.foot + V(cos(a) * 34, sin(a) * 14) * c.big
        shard(s, spot, (26 + 22 * rnd(i)) * grow * c.big, cos(a) * 15, 5 * c.big, *tones)
    for i in range(4):
        cloud(s, c.end + V((i - 1.5) * 24, 14 - 16 * k) * c.big, (16 + 18 * k) * c.big, tones[0], .42 * (1 - k), i)
    for i in range(c.count):
        off, _ = toss(i, c.count, 95 * c.big, dt, .9, 60)
        drop(s, c.end + off, 2.4 * (1 - k), tones[0], tones[1])


def mind(c, el='psychic'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    light, body, deep = ink(el)
    flash(c, dim(body, .7), 76)
    for j in range(3):
        u = unit((dt - j * .07) / .42)
        if 0 < u < 1:
            ring(s, c.end, (12 + 54 * fade(u, 0, 1)) * c.big, mix(light, body if j % 2 else deep, u), 4.5 * (1 - u), .92, j)
    for i in range(c.count):
        a = i * 2.4 + dt * 6
        r = (52 * (1 - k) + 10) * c.big
        glow(s, c.end + V(cos(a) * r, sin(a) * r * .8), 9 * (1 - k) + 3, mix(light, body, rnd(i)), 1 - k)


def rubble(c, el='rock'):
    s, dt, k = c.s, c.dt, unit(c.dt / (LAST + .08))
    light, body, deep = ink(el)
    if dt < .4:
        ring(s, c.foot, (16 + 58 * fade(dt, 0, .4)) * c.big, light, 3 * (1 - dt / .4))
    for i in range(7):
        a = i * tau / 7
        spread = (18 + 44 * fade(dt, 0, .5)) * c.big
        cloud(s, c.foot + V(cos(a) * spread, sin(a) * spread * .4 - 8 - 14 * k), (12 + 15 * k) * c.big, mix(body, light, .5), .7 * (1 - k) ** 1.2, i)
    for i in range(c.count):
        off, _ = toss(i, c.count, 150 * c.big, dt, 1.25, 330)
        q = c.foot - V(0, 12) + off
        if q.y < c.foot.y + 14:
            boulder(s, q, (3.4 + 4.6 * rnd(i, 3)) * (1 - k * .55), i * 40 + dt * 500, el)


def gale(c, el='flying'):
    s, dt, k = c.s, c.dt, unit(c.dt / LAST)
    light, body, deep = ink(el)
    for i in range(4):
        a = i * tau / 4 + dt * 9
        r = (22 + 11 * (i % 3) + 26 * fade(dt, 0, .5)) * c.big
        sweep(s, c.end + V(0, (i - 1.5) * 9), r, r * .5, a, a + 1.7, 9 * (1 - k), (body, 1), (light, .5))
    for i in range(3):
        cloud(s, c.foot + V((i - 1) * 32, -4) * c.big, (12 + 14 * k) * c.big, light, .4 * (1 - k), i)


def venom(c, el='poison'):
    s, dt, k = c.s, c.dt, unit(c.dt / (LAST + .1))
    tones = ink(el)
    for i in range(6):
        a = i * tau / 6 + .4
        cloud(s, c.end + V(cos(a) * (14 + 26 * k), sin(a) * 14 - 12 * k) * c.big, (16 + 16 * k) * c.big, tones[1], .62 * (1 - k), i)
    for i in range(c.count):
        life = unit((dt - .2 * rnd(i, 2)) / .42)
        if 0 < life < 1:
            q = c.end + V((rnd(i) - .5) * 72, 24 - 60 * life) * c.big
            bubble(s, q + V(4 * sin(life * 9 + i), 0), (3 + 5 * rnd(i, 1)) * (1 - life * .5), tones)


def haunt(c, el='ghost'):
    s, dt, k = c.s, c.dt, unit(c.dt / (LAST + .08))
    light, body, deep = ink(el)
    for i in range(8):
        a = i * tau / 8 + dt * 2
        r = (10 + 40 * k) * c.big
        cloud(s, c.end + V(cos(a) * r, sin(a) * r * .75 - 10 * k), (19 + 6 * k) * c.big, deep, .85 * (1 - k), i)
    glow(s, c.end, 48 * c.big, body, .8 * (1 - k))
    for i in range(c.count // 2):
        a = i * 2.4 - dt * 5
        r = (20 + 34 * k) * c.big
        glow(s, c.end + V(cos(a) * r, sin(a) * r * .8 - 20 * k), 8, light, 1 - k)


def shock(c, el='normal'):
    """Pancada: clarão curto, ar comprimido dos dois lados e poeira nos pés."""
    s, dt = c.s, c.dt
    light, body, deep = ink(el)
    flash(c, dim(body, .85), 60)
    k = unit(dt / .3)
    if k < 1:
        ring(s, c.end, (12 + 34 * fade(k, 0, 1)) * c.big, mix(light, body, k), 3.6 * (1 - k), .8)
        way = c.end - c.body
        tilt = way.angle_to(V(1, 0)) * -pi / 180 if way.length() > 1 else 0
        r = (17 + 22 * fade(k, 0, .8)) * c.big
        for turn in (0, pi):
            sweep(s, c.end, r, r, tilt + turn - .75, tilt + turn + .75, 10 * (1 - k) * c.big, (body, 1), (light, .55))
        for i in range(7):
            off, _ = toss(i, 7, 165 * c.big, dt, .8, 240)
            drop(s, c.end + off, 3 * (1 - k), light, body)
    dust(c)


def dust(c, el='ground'):
    k = unit(c.dt / .5)
    if 0 <= c.dt < .5:
        for i in range(5):
            side = (i - 2) / 2
            cloud(c.s, c.foot + V(side * (22 + 26 * k) * c.big, -4 - 9 * k), (8 + 10 * k) * c.big, (206, 184, 146), .55 * (1 - k), i)


def heal(c, el='neutral'):
    s, light, body = c.s, *ink(el)[:2]
    for i in range(14):
        life = (c.age * 1.25 + rnd(i)) % 1
        k = sin(pi * life) * (1 - fade(c.age, c.move.duration - .35, c.move.duration))
        q = c.body + V((rnd(i, 1) - .5) * 66 + 5 * sin(life * 7 + i), 34 - 78 * life)
        glow(s, q, 12, body, .8 * k)
        r = 3.4 * k
        if i % 2 and r > 1:
            pg.draw.line(s, light, q - V(r, 0), q + V(r, 0), 2)
            pg.draw.line(s, light, q - V(0, r), q + V(0, r), 2)


BURST = {
    'water': splash, 'fire': blaze, 'grass': foliage, 'electric': shocked, 'ice': frost, 'psychic': mind, 'rock': rubble, 'ground': rubble,
    'flying': gale, 'poison': venom, 'ghost': haunt, 'dragon': blaze, 'normal': shock, 'dark': haunt, 'bug': shock, 'fighting': shock,
    'steel': shock, 'fairy': mind, 'neutral': shock,
}


def burst(c):
    if 0 <= c.dt < LAST + .1:
        el = c.move.element
        BURST.get(el, shock)(c, el)


# ----- preparo e voo ----------------------------------------------------------------
def gather(c):
    """Energia que se junta na boca, nos canhões ou nas mãos antes de sair."""
    k = c.age / max(.05, c.move.release)
    if not 0 <= k < 1:
        return
    light, body, _ = ink(c.move.element)
    for port in c.ports[:2]:
        glow(c.s, port, (10 + 20 * k) * c.big, body, .3 + .6 * k)
        for i in range(7):
            u = (rnd(i) + k * 1.8) % 1
            q = port + V((1 - u) * 36 * c.big, 0).rotate(i * 51 + k * 80)
            drop(c.s, q, 2.4 * u, light, body)
        glow(c.s, port, 7 * k * c.big, light, k)


def held(c):
    """(cauda, ponta) de um jato contínuo, de 0 a 1 no caminho."""
    span = max(.05, c.move.impact - c.move.release)
    return unit((c.age - c.move.release - c.move.sustain) / span), unit((c.age - c.move.release) / span)


def path(port, end, tail, tip, bend, wave, age, n=22):
    d = end - port
    side = d.normalize().rotate(90) if d.length() > 1 else V(0, 1)
    out = []
    for i in range(n + 1):
        k = tail + (tip - tail) * i / n
        out.append(port + d * k + side * wave * sin(15 * k - 32 * age) * sin(pi * k) + V(0, -bend * sin(pi * k)))
    return out


def beam(c, wide, el=None, bend=0., wave=2., rings=False):
    """Jato ou raio: um corpo contínuo com luz própria."""
    tail, tip = held(c)
    if tail < tip:
        light, body, deep = ink(el or c.move.element)
        for n, port in enumerate(c.ports[:2]):
            pts = path(port, c.end, tail, tip, bend * (1 if not n else .5), wave, c.age)
            grow = [.66 + .34 * i / 22 + .07 * sin(i * .62 - c.age * 36) for i in range(23)]
            for q in pts[::4]:
                glow(c.s, q, wide * 3.2, dim(deep, .8))
            for tone, w in ((deep, 1.12), (body, .84), (light, .42)):
                ribbon(c.s, pts, [wide * w * g for g in grow], tone)
            for tone, w in ((deep, 1.12), (body, .84), (light, .42)):
                pg.draw.circle(c.s, tone, pts[-1], wide * w * grow[-1])
            glow(c.s, pts[-1], wide * 2.6, body, .9)
            if rings:
                for j in range(4):
                    k = (j / 4 + c.age * 2.4) % 1
                    q = pts[min(22, int(k * 22))]
                    ring(c.s, q, wide * 1.7, light, 2, 1)
    return tail, tip


def orb(c, r, el=None, arc=18, paint=None):
    """Projétil com rastro. `paint(c, posição, raio, k)` troca o corpo dele."""
    k = c.go
    if not c.move.release <= c.age < c.move.impact:
        return
    light, body, deep = ink(el or c.move.element)
    def at(u):
        return c.src.lerp(c.end, u) - V(0, arc * sin(pi * u))
    for j in range(7, 0, -1):
        glow(c.s, at(max(0, k - j * .05)), r * (1.5 - j * .15), body, .8 - j * .09)
    if paint:
        paint(c, at(k), r, k)
    else:
        glow(c.s, at(k), r * 2.1, body)
        pg.draw.circle(c.s, body, at(k), r * .8)
        pg.draw.circle(c.s, light, at(k), r * .5)


# ----- formas próprias ------------------------------------------------------------------
def hose(wide, bend=14):
    def form(c):
        gather(c)
        _, tip = beam(c, wide, bend=bend)
        light, body, _ = ink('water')
        if tip >= .98 and c.dt < c.move.sustain:        # borrifo enquanto o jato bate
            for i in range(10):
                u = (c.age * 3.2 + rnd(i)) % 1
                way = V(1, 0).rotate(i * 36)
                drop(c.s, c.end + way * (8 + 40 * u) + V(0, 30 * u * u), 4 * (1 - u), light, body, way * 4)
        burst(c)
    return form


def bubbles(count):
    def form(c):
        gather(c)
        span = c.move.impact - c.move.release
        for i in range(count):
            k = (c.age - c.move.release - i * c.move.sustain / count) / (span * 1.15)
            if 0 < k < 1:
                q = c.src.lerp(c.end, k) + V(0, 17 * sin(i * 2.4 + k * 5) * sin(pi * k) - 10 * sin(pi * k))
                bubble(c.s, q, (5 + 6 * rnd(i)) * min(1, .4 + k * 2))
            elif 1 <= k < 1.35:     # estoura
                a = (k - 1) / .35
                ring(c.s, c.end + V((rnd(i) - .5) * 56, (rnd(i, 1) - .5) * 44), 6 + 9 * a, ink('water')[0], 2 * (1 - a), 1)
        burst(c)
    return form


def pulsing(c):
    """Esfera com anéis que se abrem no caminho."""
    gather(c)
    light, body, _ = ink(c.move.element)
    def core(c, q, r, k):
        glow(c.s, q, r * 2, body)
        pg.draw.circle(c.s, body, q, r)
        pg.draw.circle(c.s, light, q - V(r * .2, r * .25), r * .5)
        for j in range(3):
            u = (c.age * 3 + j / 3) % 1
            ring(c.s, q, r * (1 + 1.3 * u), light, 2.6 * (1 - u), 1)
    orb(c, 12, paint=core)
    burst(c)


def breath(c):
    """Lança-chamas: sopros que nascem finos na boca e abrem no alvo."""
    gather(c)
    tones = ink(c.move.element)
    span = c.move.impact - c.move.release
    for i in range(34):
        k = (c.age - c.move.release - i * .014) / (span * 1.1)
        if 0 < k < 1:
            q = c.src.lerp(c.end, k) + V((rnd(i) - .5) * 30 * k, (rnd(i, 1) - .5) * 34 * k - 7 * k)
            flame(c.s, q, 9 + 19 * k, k * .75, tones)
    burst(c)


def embers(c):
    gather(c)
    span = c.move.impact - c.move.release
    for i in range(4):
        k = (c.age - c.move.release - i * .03) / span
        if 0 < k < 1:
            q = c.src.lerp(c.end + V((i - 1.5) * 14, 0), k) - V(0, (16 + 9 * i) * sin(pi * k))
            for j in range(4, -1, -1):
                u = max(0, k - j * .045)
                flame(c.s, c.src.lerp(c.end + V((i - 1.5) * 14, 0), u) - V(0, (16 + 9 * i) * sin(pi * u)), 13 - j * 2, j * .2)
            drop(c.s, q, 3, *ink('fire')[:2])
    burst(c)


def blast(c):
    """Fire Blast: a estrela de cinco braços de fogo."""
    gather(c)
    orb(c, 15)
    if 0 <= c.dt < LAST:
        k = unit(c.dt / LAST)
        for a in (-90, -20, 200, 50, 130):
            for j in range(1, 6):
                q = c.end + V(17 * j * fade(c.dt, 0, .16) * c.big * .8, 0).rotate(a)
                flame(c.s, q, (25 - 2.4 * j) * (1 - k * .6), k)
    burst(c)


def vortex(el, height, turns=1.):
    """Redemoinho de pé sobre o alvo."""
    def form(c):
        gather(c)
        if c.move.release <= c.age < c.move.impact:
            orb(c, 9, el, 8)
        dt = c.age - c.move.impact + .06
        if 0 <= dt < .68:
            k = sin(pi * dt / .68) ** .6
            light, body, deep = ink(el)
            for j in range(9):
                lift = j / 8
                r = (14 + 34 * lift) * k * c.big
                q = c.foot + V(6 * sin(dt * 14 + j), -height * lift * c.big)
                a = dt * 900 * turns + j * 47
                if el == 'fire':
                    for n in range(3):
                        v = V(1, 0).rotate(a + n * 120)
                        flame(c.s, q + V(v.x * r, v.y * r * .4), 17 * k, .25 + .5 * lift)
                else:
                    for n in range(2):
                        a0 = a / 57.3 + n * pi
                        sweep(c.s, q, r, r * .34, a0, a0 + 1.9, (4 + 6 * lift) * k, (body, 1), (light, .5))
        burst(c)
    return form


def thunder(c):
    """Raio que desce do céu no ponto do aviso."""
    gather(c)
    light, body, _ = ink('electric')
    dt = c.dt + .05
    if c.age >= c.move.release and dt < 0:
        glow(c.s, c.end - V(0, 150), 60 * c.go, body, .5)
    if 0 <= dt < .3 and int(dt * 24) % 4 != 3:
        k = 1 - dt / .3
        spark(c.s, c.foot + V(26, -330), c.foot - V(0, 8), 3, dt, 9 * k + 2, light, body)
        spark(c.s, c.foot + V(-14, -330), c.foot - V(0, 8), 17, dt, 5 * k + 1, light, body, False)
    burst(c)


def bolts(count, width):
    def form(c):
        gather(c)
        light, body, _ = ink('electric')
        if c.move.release <= c.age < c.move.impact + .16:
            tip = c.src.lerp(c.end, fade(c.go, 0, 1))
            for i in range(count):
                spark(c.s, c.src, tip, i * 13, c.age, width * (1 if not i else .6), light, body, not i)
        burst(c)
    return form


def numb(c):
    """Onda elétrica lenta, que envolve em vez de ferir."""
    gather(c)
    orb(c, 10, 'electric')
    light, body, _ = ink('electric')
    if 0 <= c.dt < .6:
        k = c.dt / .6
        for j in range(3):
            ring(c.s, c.end + V(0, -26 + 26 * j), 32 + 8 * sin(c.dt * 20 + j), mix(light, body, k), 3 * (1 - k), .4)
        for i in range(3):
            a = V(36, 0).rotate(i * 120 + int(c.dt * 18) * 50)
            spark(c.s, c.end + V(a.x, a.y * .7), c.end + V(-a.y, a.x * .7), i, c.dt, 2.4 * (1 - k), light, body, False)


def ray(wide, el=None, rings=False, wave=0.):
    def form(c):
        gather(c)
        beam(c, wide, el, wave=wave, rings=rings)
        burst(c)
    return form


def snow(c):
    gather(c)
    tones = ink('ice')
    if c.age > c.move.release:
        k = sin(pi * unit((c.age - c.move.release) / (c.move.duration - c.move.release)))
        for i in range(6):
            cloud(c.s, c.end + V(130 * ((rnd(i) + c.age * 1.4) % 1 - .5), (rnd(i, 1) - .5) * 80), 34, tones[0], .34 * k, i)
        for i in range(34):
            u = (rnd(i) + c.age * (1.6 + rnd(i, 3))) % 1
            q = c.end + V(180 * (u - .5) * -1, (rnd(i, 1) - .5) * 130 + 40 * u)
            drop(c.s, q, (1.6 + 2 * rnd(i, 2)) * k, tones[0], tones[1], V(-9, 3))
    burst(c)


def leaves(c):
    """Folhas cortantes em leque."""
    gather(c)
    tones = ink('grass')
    span = c.move.impact - c.move.release
    for i in range(10):
        k = (c.age - c.move.release - (i % 5) * .012) / span
        if 0 < k < 1:
            fan = (i - 4.5) * 9 * sin(pi * k)
            d = (c.end - c.src)
            side = d.normalize().rotate(90) if d.length() > 1 else V(0, 1)
            q = c.src.lerp(c.end, k) + side * fan
            blade(c.s, q - d.normalize() * 20 if d.length() > 1 else q, q, 3, 5, (tones[1], 1))
            leaf(c.s, q, 10, V(1, 0).angle_to(d) + 520 * k + i * 30, *tones)
    burst(c)


def whip(c):
    """Dois cipós que saem do corpo, estalam e recolhem."""
    light, body, deep = ink('grass')
    reach = fade(c.age, c.move.release * .5, c.move.impact) * (1 - fade(c.age, c.move.impact + .1, c.move.duration))
    if reach > .04:
        d = c.end - c.src
        side = d.normalize().rotate(90) if d.length() > 1 else V(0, 1)
        for sign in (-1, 1):
            pts = [c.src + d * reach * i / 16 + side * sign * 32 * reach * sin(pi * i / 16 * (1.3 - .3 * reach)) * (1.2 - .7 * reach) for i in range(17)]
            for tone, w in ((deep, 4.6), (body, 3.2), (light, 1.)):
                ribbon(c.s, pts, [w * (1.15 - .75 * i / 16) for i in range(17)], tone)
    burst(c)


def drain(c):
    """A energia sai do alvo e volta para quem atacou."""
    gather(c)
    light, body, _ = ink('grass')
    orb(c, 8, 'grass')
    burst(c)
    for i in range(12):
        k = unit((c.dt - .06 - i * .022) / .36)
        if 0 < k < 1:
            q = c.end.lerp(c.body, k) + V(0, (rnd(i) - .5) * 60 * sin(pi * k))
            glow(c.s, q, 11, body)
            drop(c.s, q, 2.6, light, body)


def powder(c):
    """Esporos que caem devagar sobre o alvo."""
    light, body, _ = ink(c.move.element)
    k = unit((c.age - c.move.release) / (c.move.duration - c.move.release))
    if 0 < k < 1:
        for i in range(4):
            cloud(c.s, c.end + V((i - 1.5) * 26, -26 + 40 * k), 22, mix(light, body, .5), .45 * sin(pi * k), i)
        for i in range(26):
            u = (k * 1.3 + rnd(i) * .5)
            if u < 1:
                q = c.end + V((rnd(i, 1) - .5) * 96 + 7 * sin(u * 9 + i), -62 + 100 * u)
                glow(c.s, q, 8, body, .8 * sin(pi * u))
                drop(c.s, q, 1.7, light, body)


def aura(c):
    """Domínio da mente, do som ou do veneno em volta do alvo."""
    gather(c)
    light, body, deep = ink(c.move.element)
    k = unit((c.age - c.move.release) / (c.move.duration - c.move.release))
    if 0 < k < 1:
        for j in range(4):
            u = (k * 2.2 + j / 4) % 1
            ring(c.s, c.end, 58 * (1 - u) + 6, mix(body, light, u), 3.4 * sin(pi * u), .86, j)
        glow(c.s, c.end, 60, deep, .9 * sin(pi * k))
        for i in range(8):
            a = i * tau / 8 + c.age * 4
            glow(c.s, c.end + V(cos(a) * 46, sin(a) * 34), 8, light, sin(pi * k))


def notes(c):
    light, body, deep = ink('fairy')
    for i in range(7):
        k = (c.age - .1 - i * .09) / .62
        if 0 < k < 1:
            q = c.src.lerp(c.end, k) + V(0, -26 * sin(pi * k) + 9 * sin(k * 9 + i))
            glow(c.s, q, 15, body, .7)
            if pay():
                tone = (light, body)[i % 2]
                pg.draw.ellipse(c.s, tone, (q.x - 5, q.y - 3, 9, 7))
                pg.draw.line(c.s, tone, q + V(3, 0), q + V(3, -15), 2)
                pg.draw.line(c.s, tone, q + V(3, -15), q + V(9, -11), 2)
    if 0 <= c.dt < .5:
        ring(c.s, c.end, 18 + 40 * c.dt / .5, light, 3 * (1 - c.dt / .5), .8)


def shadow(c):
    gather(c)
    light, body, deep = ink('ghost')
    def core(c, q, r, k):
        for j in range(5):
            cloud(c.s, q + V(r * .7, 0).rotate(j * 72 + c.age * 500), r * 1.05, deep, .9, j)
        glow(c.s, q, r * 1.4, body, .9)
        pg.draw.circle(c.s, light, q - V(r * .2, r * .2), r * .24)
    orb(c, 15, 'ghost', 10, core)
    burst(c)


def thrown(c):
    def core(c, q, r, k):
        boulder(c.s, q, r, k * 420)
    orb(c, 14, 'rock', 44, core) if c.go < 1 else None
    burst(c)


def slide(c):
    """Pedras que despencam em sequência."""
    for i in range(7):
        at = c.move.impact - .1 + i * .045
        k = unit((c.age - at + .26) / .26)
        spot = c.foot + V((rnd(i) - .5) * 104, (rnd(i, 1) - .5) * 34)
        if 0 < k < 1:
            boulder(c.s, spot - V(20 * (1 - k), 190 * (1 - k * k)), 12 + 7 * rnd(i, 2), k * 300 + i * 50)
        elif c.age >= at and c.age < at + .3:
            u = (c.age - at) / .3
            cloud(c.s, spot - V(0, 8), 13 + 16 * u, (200, 180, 146), .7 * (1 - u), i)
    burst(c)


def quake(c):
    """O chão racha a partir do centro e levanta terra."""
    light, body, deep = ink('ground')
    dt = c.dt + .08
    if 0 <= dt < .8:
        grow, gone = fade(dt, 0, .22), 1 - fade(dt, .45, .8)
        for i in range(7):
            a = V(1, 0).rotate(i * 51.4 + 12)
            pts = [c.foot + V(a.x * r + (rnd(i, r) - .5) * 13, (a.y * r + (rnd(i, r + 1) - .5) * 11) * .5) for r in range(0, 105, 17)]
            pts = pts[:max(2, round(len(pts) * grow))]
            widths = [4.6 * gone * (1 - n / 7) for n in range(len(pts))]
            ribbon(c.s, [q - V(0, 1.6) for q in pts], widths, light)
            ribbon(c.s, pts, widths, dim(deep, .55))
        for i in range(12):
            a = V(1, 0).rotate(i * 30)
            r = 30 + 70 * grow
            k = unit(dt / .7)
            cloud(c.s, c.foot + V(a.x * r, a.y * r * .5 - 16 * k), 13 + 13 * k, mix(body, light, .4), .7 * (1 - k), i)
    burst(c)


def spray(c):
    """Areia ou lama jogada com o pé."""
    light, body, deep = ink('ground')
    span = c.move.impact - c.move.release
    for i in range(20):
        k = (c.age - c.move.release - i * .008) / (span * 1.2)
        if 0 < k < 1:
            q = c.src.lerp(c.end, k) + V((rnd(i) - .5) * 46 * k, (rnd(i, 1) - .5) * 52 * k - 20 * sin(pi * k))
            if i % 3:
                drop(c.s, q, 1.6 + 2.4 * rnd(i, 2), light, body)
            else:
                cloud(c.s, q, 8 + 15 * k, light, .6 * (1 - k * .5), i)
    if 0 <= c.dt < .4:
        dust(c)
    if c.move.power:
        burst(c)


def bone(c):
    """Vai e volta girando."""
    k = (c.age - c.move.release) / (c.move.impact - c.move.release)
    k = k if k < 1 else 1 - (c.age - c.move.impact) / .42
    if c.age >= c.move.release and k > 0:
        d = c.end - c.src
        side = d.normalize().rotate(90) if d.length() > 1 else V(0, 1)
        q = c.src + d * k + side * 30 * sin(pi * k) * (1 if c.dt < 0 else -1)
        a = V(13, 0).rotate(c.age * 1300)
        for tone, w, r in (('#6b5a45', 7, 5.5), ('#fbf1da', 4, 4)):
            pg.draw.line(c.s, tone, q - a, q + a, w)
            for end in (q - a, q + a):
                for turn in (-1, 1):
                    pg.draw.circle(c.s, tone, end + a.rotate(90 * turn) * .27, r)
    burst(c)


def boom(c):
    """Explosão: clarão, bola de fogo e fumaça que sobe."""
    dt = c.age - c.move.impact
    k = unit(c.age / c.move.impact)
    if dt < 0:
        glow(c.s, c.body, 34 + 40 * k, (255, 236, 190), k)
        return
    if dt < .7:
        u = dt / .7
        for i in range(16):
            a = V(1, 0).rotate(i * 137.5)
            r = 74 * (i / 16) ** .5 * fade(dt, 0, .3)
            cloud(c.s, c.end + V(a.x * r, a.y * r * .7 - 46 * u), 24 + 20 * u, (86, 74, 72), .85 * fade(dt, .08, .25) * (1 - fade(u, .5, 1)), i)
        for i in range(20):
            a = V(1, 0).rotate(i * 137.5)
            r = 78 * (i / 20) ** .5 * fade(dt, 0, .24)
            flame(c.s, c.end + V(a.x * r, a.y * r * .7 - 20 * u), 30 * (1 - u * .4), min(.99, u * 1.5 + .2 * rnd(i)))
        ring(c.s, c.foot, 20 + 116 * fade(dt, 0, .4), (255, 236, 200), 5 * (1 - unit(dt / .4)), .5)
    if dt < .2:
        glow(c.s, c.end, 110, (255, 220, 160), .8 * (1 - dt / .2))


def silk(c):
    light, body, _ = ink('steel')
    k = unit((c.age - c.move.release) / (c.move.impact - c.move.release))
    fall = fade(c.age, c.move.duration - .3, c.move.duration)
    if k > 0 and fall < 1:
        for i in range(4):
            tip = c.src.lerp(c.end + V((i - 1.5) * 13, (i - 1.5) * 9), k)
            pts = path(c.src, tip, 0, 1, (i - 1.5) * 12 - 30 * fall, 3, c.age, 12)
            ribbon(c.s, pts, [1.5 * (1 - fall)] * 13, light if i % 2 else body)
        if k >= 1:
            for j in range(3):
                ring(c.s, c.end + V(0, 14 * (j - 1)), 24, light, 2.4 * (1 - fall), .36)


def darts(c):
    light, body, deep = ink(c.move.element)
    span = c.move.impact - c.move.release
    d = c.end - c.src
    way = d.normalize() if d.length() > 1 else V(1, 0)
    for i in range(6):
        k = (c.age - c.move.release - i * .02) / span
        if 0 < k < 1:
            q = c.src.lerp(c.end, k) + way.rotate(90) * (rnd(i) - .5) * 42 * (1 - .5 * k)
            glow(c.s, q, 9, body, .6)
            blade(c.s, q - way * 20, q + way * 7, 0, 5, (body, 1), (light, .5))
    burst(c)


# ----- contato ----------------------------------------------------------------------
def trail(c):
    """Rastro de quem avança: ar deslocado e poeira que fica para trás."""
    if c.move.release * .8 < c.age < c.move.impact:
        v = c.end - c.body
        if v.length() < 1:
            return
        v = v.normalize()
        k = c.go
        light, body, _ = ink(c.move.element)
        for i in range(4):
            cloud(c.s, c.foot.lerp(c.body, 1) + V(0, 26) - v * (14 + 15 * i) * (.4 + k), 7 + 3 * i, (212, 194, 158), .5 * (1 - i / 5), i)
        for j in (-1, 1):
            a = c.body + v.rotate(90) * j * 19 - v * 6
            blade(c.s, a - v * (26 + 40 * k), a, -7 * j, 5 * sin(pi * unit(k + .1)), (mix(light, body, .5), 1))


def slam(c):
    trail(c)
    burst(c)


def claws(count, passes=1):
    def form(c):
        trail(c)
        light, body, deep = ink(c.move.element)
        for n in range(passes):
            dt = c.dt + .04 - n * .11
            if 0 <= dt < .28:
                k = dt / .28
                flip = 1 if n % 2 == 0 else -1
                draw = fade(k, 0, .45)
                for i in range(count):
                    off = (i - (count - 1) / 2) * 17
                    a = c.end + V((off - 26) * flip, -34 + abs(off) * .2) * c.big
                    b = c.end + V((off + 20) * flip, 34) * c.big
                    blade(c.s, a, a.lerp(b, max(.1, draw)), 9 * flip, 12 * (1 - k) + 1, (deep, 1.15), (body, .8), (light, .4))
        if c.dt >= 0:
            flash(c, dim(body, .7), 44)
            dust(c)
        if c.move.element not in ('normal', 'dark'):
            burst(c)
    return form


def jaws(c):
    """Duas fileiras de dentes que se fecham."""
    trail(c)
    light, body, deep = ink('dark' if c.move.element == 'normal' else c.move.element)
    dt = c.dt
    if -.16 < dt < .24:
        shut = fade(dt, -.16, .02)
        gone = 1 - fade(dt, .1, .24)
        for side in (-1, 1):
            base = c.end + V(0, side * (8 + 40 * (1 - shut)))
            for j in range(-2, 3):
                root = base + V(13 * j, side * (16 - abs(j) * 4))
                h = (24 - abs(j) * 4) * gone
                if h > 2 and pay():
                    tip = root - V(j * 1.5, side * h)
                    pg.draw.polygon(c.s, deep, [root + V(-8, 0), root + V(8, 0), tip - V(0, side * 3)])
                    pg.draw.polygon(c.s, '#fff6e2', [root + V(-5.5, 0), root + V(5.5, 0), tip])
    if c.move.element in ('dark', 'normal'):
        if 0 <= dt < .4:
            flash(c, (150, 120, 130), 46)
            for i in range(6):
                off, way = toss(i, 6, 120, dt)
                drop(c.s, c.end + off, 3 * (1 - dt / .4), light, body, way * .1)
            dust(c)
    else:
        burst(c)


def wing(c):
    trail(c)
    light, body, deep = ink('flying')
    dt = c.dt + .05
    if 0 <= dt < .32:
        k = dt / .32
        for sign in (-1, 1):
            a, b = c.end + V(-48 * sign, -34), c.end + V(34 * sign, 40)
            blade(c.s, a, a.lerp(b, max(.1, fade(k, 0, .5))), 22 * sign, 17 * (1 - k), (deep, 1.05), (body, .8), (light, .42))
    burst(c)


def spin(el=None):
    """Giro do corpo inteiro, com o rastro em volta dele."""
    def form(c):
        light, body, deep = ink(el or c.move.element)
        if c.age < c.move.impact + .2:
            k = sin(pi * unit(c.age / (c.move.impact + .2)))
            for j in range(4):
                a = c.age * 17 + j * 1.7
                r, q = 34 + 5 * j, c.body + V(0, (j - 1.5) * 10)
                sweep(c.s, q, r, r * .4, a, a + 2.1, 10 * k, (body, 1), (light, .5))
                if el == 'water':
                    drop(c.s, q + V(cos(a + 2.2) * r, sin(a + 2.2) * r * .4), 4 * k, light, body)
        burst(c)
    return form


def stomp(c):
    """Peso que cai: onda no chão e terra levantada."""
    if 0 <= c.dt < .46:
        k = c.dt / .46
        light, body, _ = ink('ground')
        for j in range(2):
            ring(c.s, c.foot, (22 + 78 * fade(k, j * .14, 1)) * c.big, mix(light, body, k), 5 * (1 - k) - j, .45)
        for i in range(9):
            a = V(1, 0).rotate(i * 40)
            r = 24 + 52 * fade(k, 0, 1)
            cloud(c.s, c.foot + V(a.x * r, a.y * r * .42 - 8 * k) * 1, 9 + 11 * k, (206, 184, 146), .65 * (1 - k), i)
    trail(c)
    burst(c)


def ramming(c):
    """Chifre ou cabeça: cone de ar à frente do corpo."""
    light, body, deep = ink(c.move.element)
    if c.age < c.move.release:
        glow(c.s, c.src, 34 * c.age / c.move.release, body, .8)
    elif c.dt < .06:
        v = c.end - c.body
        if v.length() > 1:
            v = v.normalize()
            n = v.rotate(90)
            tip = c.src + v * 26
            for sign in (-1, 1):
                blade(c.s, tip, tip - v * 54 + n * sign * 34, 9 * -sign, 9, (body, 1), (light, .5))
    slam(c)


def burrow(c):
    if c.age < c.move.impact:
        for i in range(6):
            u = (c.age * 3 + rnd(i)) % 1
            cloud(c.s, c.body.lerp(c.foot, c.go) + V((rnd(i, 1) - .5) * 44, 26 - 16 * u), 8 + 9 * u, ink('ground')[1], .7 * (1 - u), i)
    burst(c)


# ----- em si mesmo ---------------------------------------------------------------------
def shield(c):
    """Cúpula de luz que se fecha em volta do corpo."""
    light, body, deep = ink('steel' if c.move.element == 'normal' else c.move.element)
    k = sin(pi * unit(c.age / c.move.duration)) ** .6
    r = 30 + 18 * fade(c.age, 0, .25)
    stain(c.s, c.body, r, r * 1.08, body, 150 * k)
    glow(c.s, c.body, 46, deep, .4 * k)
    for i in range(3):
        a = c.age * 3 + i * tau / 3
        sweep(c.s, c.body, r * .94, r, a, a + .9, 6 * k, (light, 1))


def shimmer(c):
    light, body, deep = ink(c.move.element if c.move.element != 'normal' else 'fairy')
    k = sin(pi * unit(c.age / c.move.duration))
    glow(c.s, c.body, 56, body, .6 * k)
    for i in range(18):
        a = i * tau / 6 + c.age * 7
        lift = (rnd(i) + c.age * 1.1) % 1
        glow(c.s, c.body + V(cos(a) * 34, 36 - 84 * lift + sin(a) * 8), 9, mix(light, body, rnd(i, 1)), k * sin(pi * lift))


def flop(c):
    light, body, _ = ink('water')
    for i in range(12):
        dt = (c.age * 1.3 + (i % 2) * .5) % 1
        off, way = toss(i, 12, 110, dt * .6)
        drop(c.s, c.body + V(0, 24) + off, 3.4 * (1 - dt), light, body, way * .1)


def tail(c):
    spin('water')(c)


FORMS = {
    'Hydro Pump': hose(12, 26), 'Water Gun': hose(7.5), 'Hydro Cannon': hose(17, 6), 'Bolhas': bubbles(16), 'Bubble': bubbles(16),
    'Raio de Bolhas': bubbles(22), 'Water Pulse': pulsing, 'Pulso d’Água': pulsing, 'Aqua Tail': tail,
    'Cura': heal, 'Soft-Boiled': heal, 'Harden': shield, 'Barrier': shield, 'Teleport': shimmer, 'Transform': shimmer, 'Splash': flop,
    'Onda psíquica': ray(7, rings=True, wave=6), 'Confusion': pulsing, 'Psybeam': ray(8, rings=True), 'Psychic': aura, 'Hypnosis': aura,
    'Psychokinesis Aura': aura, 'Zen Headbutt': ramming,
    'Rapid Spin': spin('flying'), 'Skull Bash': ramming, 'Stomp': stomp, 'Body Slam': stomp, 'Scratch': claws(3), 'Slash': claws(1),
    'Fury Swipes': claws(3, 3), 'Headbutt': ramming, 'Hyper Beam': ray(15, 'fighting', True), 'Sing': notes, 'Self-Destruct': boom, 'Explosion': boom,
    'Pay Day': slam, 'Bite': jaws, 'Fire Fang': jaws, 'Lick': slam, 'Megahorn': ramming, 'String Shot': silk, 'Pin Missile': darts,
    'Poison Sting': darts, 'Rock Throw': thrown, 'Rock Slide': slide, 'Bulldoze': quake, 'Earthquake': quake, 'Sand Attack': spray, 'Mud-Slap': spray,
    'Dig': burrow, 'Bonemerang': bone, 'Vine Whip': whip, 'Razor Leaf': leaves, 'Sleep Powder': powder, 'Poison Powder': powder,
    'Absorb': drain, 'Solar Beam': ray(15), 'Sludge Bomb': None, 'Toxic Aura': aura, 'Acid': None, 'Ember': embers, 'Flamethrower': breath,
    'Fire Spin': vortex('fire', 86), 'Fire Blast': blast, 'Wing Attack': wing, 'Gust': vortex('flying', 78), 'Hurricane': vortex('flying', 118, 1.4),
    'Ice Beam': ray(8), 'Blizzard': snow, 'Thunder Shock': bolts(1, 4), 'Thunderbolt': bolts(3, 6), 'Thunder': thunder, 'Thunder Wave': numb,
    'Shadow Ball': shadow, 'Night Shade': aura, 'Dragon Pulse': ray(11, rings=True, wave=5), 'Dragon Rage': breath, 'Onda de Choque': bolts(3, 6),
}


def lump(c):
    """Bola de lodo ou de ácido."""
    gather(c)
    light, body, deep = ink(c.move.element)
    def core(c, q, r, k):
        for j in range(4):
            a = c.age * 9 + j * 1.6
            pg.draw.circle(c.s, deep if j < 2 else body, q + V(cos(a), sin(a)) * r * .3, r * .72)
        pg.draw.circle(c.s, light, q - V(r * .3, r * .35), r * .22)
    orb(c, 13, None, 34, core)
    burst(c)


FORMS['Sludge Bomb'] = FORMS['Acid'] = lump


def plain(c):
    gather(c)
    orb(c, 11)
    burst(c)


def form_of(move):
    from vale.gameplay.skills import CONTACT
    return FORMS.get(move.name) or (slam if move in CONTACT else heal if move.power < 0 else aura if not move.power else plain)


def draw(s, t, move, ports, body, end, foot, age, fx=True):
    """Um golpe na idade `age`. `body` é o meio de quem ataca; `end`, o do alvo; `foot`, o chão dele."""
    frame(t)
    if move == WAVE or not 0 <= age < max(move.duration, move.impact + LAST + .1):
        return
    form_of(move)(Cast(s, move, [V(q) for q in ports] or [V(body)], V(body), V(end), V(foot), age, fx))


def spread(s, t, move, foot, age, size, fx=True):
    """Golpe em área: a matéria do tipo rebenta em volta do alvo e enche o chão atingido."""
    if not move.power or not move.impact <= age < move.impact + LAST + .5:
        return
    frame(t)
    el = move.element
    for n, (reach, lag) in ((5, (.5, .05)), (8, (.86, .13))):
        for i in range(n):
            turn = 2 * pi * (i + .5 * (n == 8)) / n + rnd(i, n) * .5
            at = foot + V(cos(turn) * size * reach, sin(turn) * size * reach * .62)
            c = Cast(s, move, [at], at, at - V(0, 8), at, age - lag - .05 * rnd(i, n + 3), fx)
            c.big, c.count = c.big * .55, 5
            if c.dt >= 0:
                burst(c)
    k = unit((age - move.impact) / .34)
    if k < 1:
        ring(s, foot, size * (.25 + .75 * k), ink(el)[0], 5 * (1 - k) + 1, .62)


def arrive(s, t, q, tag, age):
    """Folhas que se levantam quando um selvagem volta ao mapa."""
    k = unit(age / .8)
    if k >= 1:
        return
    frame(t)
    for i in range(7):
        a = i * 2 * pi / 7 + rnd(i) + k * 1.6
        r = 12 + 26 * k
        leaf(s, q + V(cos(a) * r, sin(a) * r * .5 - tag * .5 * sin(pi * k) - 4 * i % 9), 7 * (1 - k) + 1.5, t * 240 + i * 50, *ink('grass')[:3])


def bolt(s, t, shot, cam, k):
    """Ataque básico: um disparo pequeno e rápido, na cor do tipo."""
    frame(t)
    a, z = shot.src - cam, shot.dst - cam
    tone = tuple(C(shot.color)[:3])
    light = mix(tone, (255, 255, 255), .7)
    way = z - a
    q = a.lerp(z, k) - V(0, 9 * sin(pi * k))
    glow(s, q, 19, tone, .8)
    if way.length() > 1:
        v = way.normalize()
        blade(s, q - v * (12 + 26 * k), q + v * 5, 0, 8, (tone, 1), (light, .5))
    if k > .84:         # toque leve no fim, menor que o de um golpe
        u = (k - .84) / .16
        for i in range(4):
            v = V(1, 0).rotate(45 + i * 90)
            blade(s, z + v * (4 + 9 * u), z + v * (12 + 12 * u), 0, 4 * (1 - u) + 1, (light, 1))


def tap(s, t, q, color, k):
    """Toque do ataque básico em quem foi acertado."""
    frame(t)
    if not 0 <= k < 1:
        return
    tone = tuple(C(color)[:3])
    glow(s, q, 24, tone, .7 * (1 - k))
    for i in range(5):
        v = V(1, 0).rotate(i * 72 + 20)
        blade(s, q + v * (5 + 15 * k), q + v * (15 + 17 * k), 0, 5 * (1 - k) + .6, (mix(tone, (255, 255, 255), .45), 1))


# ----- chão --------------------------------------------------------------------------
@lru_cache(160)
def _stain(w, h, c, a):
    y, x = np.mgrid[-h:h, -w:w]
    d = np.hypot(x / w, y / h)
    out = pg.Surface((2 * w, 2 * h), pg.SRCALPHA)
    out.fill((*c, 0))
    k = np.where(d < 1, .5 + .5 * np.clip(d, 0, 1) ** 3, 0) * np.clip((1 - d) * 9, 0, 1)
    pg.surfarray.pixels_alpha(out)[:] = (k * a).T.astype(np.uint8)
    return out


def stain(s, q, rx, ry, c, a):
    """Mancha suave no chão, na cor do tipo, com a borda um pouco mais viva."""
    a = round(a / 12) * 12
    if rx < 4 or ry < 3 or a < 12:
        return
    rx, ry = round(rx / 2) * 2, max(2, round(ry / 2) * 2)
    s.blit(_stain(rx, ry, tuple(c), a), (q[0] - rx, q[1] - ry))


def mark(s, tg, cam, now):
    """Aviso de golpe inimigo: enche de dentro para fora e chega à borda no impacto."""
    k = unit((now - tg.start) / max(.05, tg.impact - tg.start))
    q = tg.center - cam
    rx, ry = max(8, tg.radius), max(5, tg.radius * .52)
    c = tuple(C(tg.color)[:3])
    hot = mix(c, (255, 74, 48), .45)
    stain(s, q, rx, ry, hot, 96)
    stain(s, q, rx * k, ry * k, hot, 120 + 60 * k)
    beat = .5 + .5 * sin(now * (9 + 12 * k))
    pg.draw.ellipse(s, mix(hot, (255, 236, 214), .35 + .5 * k * beat), (q.x - rx, q.y - ry, 2 * rx, 2 * ry), 2)


def strip(s, q0, q1, side, c, k, a=1., foe=False):
    """Faixa no chão de um jato ou de uma investida, preenchida até `k`."""
    pts = [q0 - side, q1 - side, q1 + side, q0 + side]
    left, top = min(q.x for q in pts) - 2, min(q.y for q in pts) - 2
    size = round((max(q.x for q in pts) - left + 4) / 2), round((max(q.y for q in pts) - top + 4) / 2)
    low = pg.Surface(size, pg.SRCALPHA)
    low.fill((*c, 0))
    def fill(end, n, alpha):
        pg.draw.polygon(low, (*c, round(alpha * a)), [(q - V(left, top)) / 2 for q in (q0 - side * n, end - side * n, end + side * n, q0 + side * n)])
    fill(q1, 1, 84 if foe else 52)
    fill(q1, .8, 58 if foe else 34)
    if k:
        fill(q0.lerp(q1, unit(k)), .8 if not foe else 1, 150 if foe else 78)
    s.blit(pg.transform.smoothscale(low, (size[0] * 2, size[1] * 2)), (left, top))


# ----- Surf ------------------------------------------------------------------------------
def sea(s, t, q, age, rx, ry):
    """A água que cobre o chão até a borda do golpe."""
    frame(t)
    move = WAVE
    if not 0 <= age < move.duration:
        return
    light, body, deep = ink('water')
    k = fade(age, 0, .24) * (1 - fade(age, move.impact + .3, move.duration))
    stain(s, q, rx, ry, body, 74 * k)
    u = age - move.impact + .12
    if u > 0:
        reach = fade(u, 0, .42)
        stain(s, q, rx * reach, ry * reach, deep, 190 * k)
        for i in range(4):
            r = reach - i * .2 + .04 * sin(age * 7 + i)
            if r > .1:
                ring(s, q, rx * r, light if i < 2 else body, 4.4 * k - i * .7, ry / rx, i)


def surge(s, t, ports, q, age, rx, ry):
    """Dois jatos sobem, caem no centro e abrem uma onda para todos os lados."""
    frame(t)
    move = WAVE
    if not 0 <= age < move.duration:
        return
    light, body, deep = ink('water')
    for n, port in enumerate(ports[:2]):
        if age < move.release:
            glow(s, port, 16 + 22 * age / move.release, body, .9)
        tail, tip = unit((age - move.release - .2) / .5), unit((age - move.release) / .5)
        if tail < tip:
            pts = path(port, q, tail, tip, 118, 3, age)
            grow = [7 + 6 * i / 22 + .8 * sin(i * .7 - age * 36) for i in range(23)]
            for tone, w in ((deep, 1.15), (body, .85), (light, .4)):
                ribbon(s, pts, [w * g for g in grow], tone)
            glow(s, pts[-1], 34, body)
    u = age - move.impact + .05
    if not 0 < u < .95:
        return
    front, gone = fade(u, 0, .46), 1 - fade(u, .4, .95)
    for i in sorted(range(34), key=lambda i: sin(i * tau / 34)):    # crista: sobe no meio do caminho e quebra na borda
        a = i * tau / 34 + .05 * sin(age * 9 + i)
        spot = q + V(cos(a) * rx, sin(a) * ry) * (.12 + .84 * front)
        h = (16 + 30 * sin(pi * unit(front * .9 + .1))) * gone * (.8 + .35 * rnd(i))
        cloud(s, spot - V(0, h * .35), h * .8, body, .8 * gone, i)
        cloud(s, spot - V(0, h * .85), h * .5, light, .95 * gone, i + 1)
    for i in range(46):
        k = unit((u - .02 * (i % 6)) / (.5 + .3 * rnd(i)))
        if 0 < k < 1:
            a = i * 2.4
            pos = q + V(cos(a) * rx, sin(a) * ry) * (.2 + .8 * k * rnd(i, 1) ** .4) - V(0, (60 + 80 * rnd(i, 2)) * 4 * k * (1 - k) * .6)
            drop(s, pos, 5 * (1 - k), light, body, V(cos(a) * 9, 14 * (k - .5)))


def hit(s, t, move, end, foot, since):
    """Só o impacto, em quem foi pego pela área do golpe."""
    frame(t)
    if 0 <= since < LAST and move.power > 0:
        burst(Cast(s, move, [end], end, end, foot, move.impact + since, True))
