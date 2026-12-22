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
    fall = unit((age - shut) / .12) ** 2
    at = end.lerp(foot - V(0, RADIUS), fall)
    beat, side = age - shut - .12, 0.
    if 0 <= beat < bodies.ROCK * q.rocks:
        n = int(beat / bodies.ROCK)
        side = (-1) ** n * sin(pi * (beat / bodies.ROCK - n)) ** 2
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
        k = unit(e / .6)
        strikes.glow(s, at, 34, WIN, .9 * (1 - k * .6))
        strikes.ring(s, foot, 14 + 34 * k, WIN, 3 * (1 - k))
        for i in range(6):
            a = i * pi / 3 + .4
            strikes.glow(s, at + V(cos(a) * 34 * k, sin(a) * 18 * k - 26 * k), 7 * (1 - k) + 2, (255, 226, 120), 1 - k)
        out = fade(e, bodies.SHOW - .25, bodies.SHOW)
        if out:
            im = im.copy()
            im.set_alpha(round(255 * (1 - out)))
    s.blit(im, im.get_rect(center=at + V(side * 5, 0)))
