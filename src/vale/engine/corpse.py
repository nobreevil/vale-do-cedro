"""Pokébola lançada no corpo de um derrotado e indicação do próximo corpo ao alcance."""
from math import cos, pi, sin

import pygame as p
from pygame import Vector2 as V

from vale import controls
from vale.engine import strikes
from vale.gameplay import bodies
from vale.gameplay.capture import BALL_COLORS, RADIUS, WORLD_SIZE, world_frame
from vale.gameplay.combat import C, fade, unit

WIN, MISS = (84, 255, 158), (255, 92, 78)
GOLD, PALE = (255, 206, 84), (255, 244, 205)


def draw(s, g, cam):
    if not g.bodies:
        return
    strikes.frame(g.t)
    area = s.get_rect().inflate(120, 160)
    for b in g.bodies:
        if area.collidepoint(b.pos - cam):
            if b.throw:
                ball(s, g, b, b.pos - cam, cam)
            elif b.shiny and not int(g.t * 3 + b.pos.x) % 3:
                strikes.glow(s, b.pos - cam - V(0, 12), 26, (255, 214, 92), .5)
    if g.duel or g.hidden or g.paused or not bodies.on(g) or not g.progress.available_balls():
        return
    near = bodies.nearest(g, bodies.NEAR)
    if near:
        hint(s, near.pos - cam, g.t, g.progress.selected_ball)


def hint(s, q, t, kind):
    """Pokébola pequena e a tecla, em cima do corpo que será o próximo."""
    from vale.game import text
    strikes.ring(s, q, 30 + 2 * sin(t * 4), (255, 222, 122), 1.6)
    top = q - V(0, 46 + 2 * sin(t * 4))
    im = world_frame(kind, 0, 24)
    s.blit(im, im.get_rect(center=top - V(8, 0)))
    text(top.x + 9, top.y, controls.of('catch'), 'ffe08a', 15)


def ball(s, g, b, foot, cam):
    q = b.throw
    age = g.t - q.born
    light, tone = BALL_COLORS[q.ball][0], C(BALL_COLORS[q.ball][1])[:3]
    end = foot - V(0, 34)
    if age < bodies.FLY:
        k = age / bodies.FLY
        src = q.src - cam
        way = lambda u: src.lerp(end, u) - V(0, 110 * u * (1 - u))
        for i in range(7, 0, -1):
            strikes.glow(s, way(max(0, k - i * .03)), 7 - i * .6, tone, .5)
        im = p.transform.rotate(world_frame(q.ball, 1, WORLD_SIZE), round(-540 * k / 15) * 15)
        s.blit(im, im.get_rect(center=way(k)))
        return
    shut = bodies.FLY + bodies.SUCK
    if age < shut:
        k = (age - bodies.FLY) / bodies.SUCK
        strikes.glow(s, end, 44 * (1 - k * .5), light, .9)
        for i in range(10):
            v = V(1, 0).rotate(i * 36 + k * 160) * (46 * (1 - k) + 6)
            strikes.glow(s, end + V(v.x, v.y * .7), 6, tone, .8)
        im = world_frame(q.ball, 2, WORLD_SIZE, q.src.x > b.pos.x)
        s.blit(im, im.get_rect(center=end))
        return
    fall = unit((age - shut) / bodies.LAND) ** 2
    at = end.lerp(foot - V(0, RADIUS), fall)
    beat, side = age - shut - bodies.LAND, 0.
    if 0 <= beat < q.beat * q.rocks:
        n = int(beat / q.beat)
        k = beat - n * q.beat
        side = (-1) ** n * sin(pi * k / bodies.ROCK) ** 2 if k < bodies.ROCK else 0.
        hush(s, q, foot, at, n, k)
    e = age - q.result
    tilt = round(side * 32 / 4) * 4
    if e >= 0 and not q.won:                # abre e solta
        k = unit(e / .4)
        im = world_frame(q.ball, 2, WORLD_SIZE)
        if k < 1:
            strikes.ring(s, foot, 12 + 40 * k, MISS, 3 * (1 - k))
            for i in range(8):
                v = V(1, 0).rotate(i * 45 + 20) * (8 + 38 * k)
                strikes.glow(s, at + v, 7 * (1 - k) + 2, MISS, 1 - k)
            im = im.copy()
            im.set_alpha(round(255 * (1 - k)))
            s.blit(im, im.get_rect(center=at))
        return
    im = p.transform.rotate(world_frame(q.ball, 0, WORLD_SIZE), -tilt)
    if e >= 0:
        if q.tier and g.effects:
            feast(s, foot, e, q.tier)
        k = unit(e / .6)
        strikes.glow(s, at, 34, WIN, .9 * (1 - k * .6))
        strikes.ring(s, foot, 14 + 34 * k, WIN, 3 * (1 - k))
        for i in range(6):
            a = i * pi / 3 + .4
            strikes.glow(s, at + V(cos(a) * 34 * k, sin(a) * 18 * k - 26 * k), 7 * (1 - k) + 2, (255, 226, 120), 1 - k)
        out = fade(e, q.show - .25, q.show)
        if out:
            im = im.copy()
            im.set_alpha(round(255 * (1 - out)))
    s.blit(im, im.get_rect(center=at + V(side * 5, 0)))
    if e >= 0:
        pips(s, q, foot, 3, e, WIN)


def hush(s, q, foot, at, n, k):
    """Entre um balanço e outro: a luz do botão pulsa e, nos raros, um anel se fecha em volta."""
    pips(s, q, foot, n + (k > bodies.ROCK * .5), 0, GOLD)
    wait = unit((k - bodies.ROCK) / max(.01, q.beat - bodies.ROCK))
    if 0 < wait < 1:
        strikes.glow(s, at, 9 + 9 * q.tier + 5 * n * sin(pi * wait), (255, 96, 84), .45 + .4 * sin(pi * wait))
        if q.tier:
            strikes.ring(s, foot, 16 + (34 + 10 * q.tier) * (1 - wait), GOLD, 2.4 * sin(pi * wait))


def pips(s, q, foot, lit, e, tone):
    """Três luzes sobre a Pokébola: uma por balanço. Na captura ficam verdes e somem."""
    fades = 1 - unit((e - .45) / .3)
    if fades <= .05:
        return
    for i in range(3):
        x, y = foot.x + (i - 1) * 11, foot.y - 40
        p.draw.circle(s, (24, 26, 30), (x, y), 4 * fades)
        if i < lit:
            strikes.glow(s, V(x, y), 8 * fades, tone, .7)
            p.draw.circle(s, tone, (x, y), 2.8 * fades)
        else:
            p.draw.circle(s, (104, 110, 120), (x, y), 2.2 * fades)


def feast(s, foot, e, tier):
    """Raro e Shiny: coluna de luz, ondas e brilhos que sobem e caem em volta."""
    from vale.engine import rise_fx
    from vale.ui.trophy import gleam
    level = round(8 * unit(e / .1) * (1 - fade(e, .5 + .3 * tier, 1. + .5 * tier)))
    if level:
        im = rise_fx.beam(44 + 26 * tier, 130 + 50 * tier, level)
        s.blit(im, im.get_rect(midbottom=(round(foot.x), round(foot.y + 6))))
    for i in range(1 + tier):
        k = unit((e - .16 * i) / .7)
        if 0 < k < 1:
            strikes.ring(s, foot, 14 + (46 + 24 * tier) * k, GOLD, 4 * (1 - k))
    span = .9 + .5 * tier
    for i in range(12 * tier + 4):
        k = unit((e - .03 * (i % 5)) / (span * (.7 + .3 * (i * .618 % 1))))
        if not 0 < k < 1:
            continue
        a = i * 2.4
        far = (34 + 62 * (i * .37 % 1)) * (.7 + .3 * tier)
        gleam(s, foot.x + cos(a) * far * (1 - (1 - k) ** 2), foot.y - 14 - (60 + 26 * tier) * sin(pi * k * .8) * (.5 + .5 * (i * .73 % 1)) + 20 * sin(a) * k,
              (5 + 4 * tier * (i * .53 % 1)) * sin(pi * k) + 1)
