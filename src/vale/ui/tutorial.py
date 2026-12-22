"""Cartão do Professor Carvalho e seta para o próximo ponto."""
from functools import lru_cache
from math import sin
import pygame as pg
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.gameplay import tutorial
from vale.ui.design import GOLD, INK, JADE, MUTED, PAPER, SOFT, box, caption, chip, label

RECT = pg.Rect(14, 322, 396, 112)
SKIP = pg.Rect(262, 404, 144, 26)


@lru_cache(1)
def portrait():
    from vale.world.pallet import pallet_room
    face = pallet_room('lab').subsurface((512, 136, 76, 76))
    return shrink(face, (76, 76))


def visible(g):
    return not (g.hidden or g.bag or g.paused or g.attempt or g.board or g.trial or g.shop or g.swapping
                or g.dex is not None or g.growing is not None or g.duel or g.whiteout_age is not None
                or g.field.menu or g.menu)


def click(g, q):
    if visible(g) and tutorial.active(g) and SKIP.collidepoint(q):
        return tutorial.skip(g)
    return False


def draw(g, s):
    if not visible(g):
        return
    text = tutorial.lines(g)
    if not text:
        return
    title, *body = text
    lesson = tutorial.active(g)
    if lesson:
        arrow(g, s)
    box(s, *RECT, 225)
    s.fill('#' + (GOLD if lesson else JADE), (RECT.x, RECT.y, 3, RECT.h))
    s.blit(portrait(), (RECT.x + 16, RECT.y + 18))
    label(s, 120, RECT.y + 20, title, 18, GOLD, 'midleft', True)
    for i, line in enumerate(body):
        label(s, 120, RECT.y + 44 + 20 * i, line, 15, PAPER, 'midleft')
    if lesson:
        n = g.progress.lesson
        for i in range(len(tutorial.LESSONS)):
            s.fill('#' + (GOLD if i <= n else '4a4e56'), (120 + 15 * i, RECT.y + 94, 12, 4))
        caption(s, SKIP.right - 6, SKIP.centery, 'Backspace    Pular', 13, PAPER if SKIP.collidepoint(g.cursor) else MUTED, 'midright')


def arrow(g, s):
    goal = tutorial.goal(g)
    if goal is None:
        return
    if goal is g.foe and g.target_locked and goal.distance_to(g.pos) < 330:
        return
    way = goal - g.pos
    q = g.spot(goal)
    bob = 5 * sin(g.t * 5) if g.effects else 0
    if pg.Rect(60, 120, 980, 420).collidepoint(q):
        height = g.zoom * (g.wild.rig.tag + 34 if goal is g.foe else 74)
        tip, d = q - V(0, height + bob), V(0, 1)
        if goal is g.foe and g.active:
            return
    elif way.length() > 1:
        turn = tutorial.waypoint(g) - g.pos
        pointer(g, s, turn if turn.length() > 6 else way, f'{round(way.length() / 64)} passos')
        return
    else:
        return
    head(s, tip, d)


def pointer(g, s, way, text):
    """Seta ao redor de Kaio na direção do caminho."""
    bob = 5 * sin(g.t * 5) if g.effects else 0
    d = way.normalize()
    tip = g.spot(g.pos - V(0, 26)) + d * (108 + bob)
    chip(s, *map(round, tip + V(0, 30)), text, GOLD)
    head(s, tip, d)


def head(s, tip, d):
    side = d.rotate(90)
    for grow, color in ((4, INK), (0, GOLD)):
        pg.draw.polygon(s, '#' + color, [tip + d * (15 + grow), tip - d * (9 + grow) + side * (13 + grow),
                                   tip - d * 3, tip - d * (9 + grow) - side * (13 + grow)])
