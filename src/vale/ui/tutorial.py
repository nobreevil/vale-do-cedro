"""Cartão do Professor Carvalho e seta para o próximo ponto."""
from functools import lru_cache
from math import sin
import pygame as pg
from pygame import Vector2 as V
from vale.gameplay import tutorial
from vale.ui.design import EDGE, GOLD, INK, JADE, MUTED, PAPER, SLATE, card, chip, label

RECT = pg.Rect(16, 404, 386, 112)
SKIP = pg.Rect(292, 484, 100, 24)


@lru_cache(1)
def portrait():
    from vale.world.pallet import pallet_room
    face = pallet_room('lab').subsurface((512, 136, 76, 76))
    return pg.transform.smoothscale(face, (76, 76))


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
    card(s, *RECT, INK, 16, 246, GOLD if lesson else EDGE)
    s.blit(portrait(), (RECT.x + 12, RECT.y + 14))
    pg.draw.rect(s, '#' + (GOLD if lesson else JADE), (RECT.x + 11, RECT.y + 13, 78, 78), 2, border_radius=6)
    label(s, 118, RECT.y + 22, title, 18, GOLD, 'midleft', True)
    for i, line in enumerate(body):
        label(s, 118, RECT.y + 46 + 20 * i, line, 15, PAPER, 'midleft')
    if lesson:
        n = g.progress.lesson
        for i in range(len(tutorial.LESSONS)):
            pg.draw.circle(s, '#' + (JADE if i <= n else SLATE), (122 + 14 * i, RECT.y + 93), 4)
        card(s, *SKIP, SLATE, 8, 255, JADE if SKIP.collidepoint(g.cursor) else None)
        label(s, *SKIP.center, 'Backspace  Pular', 11, MUTED)


def arrow(g, s):
    goal = tutorial.goal(g)
    if goal is None:
        return
    if goal is g.foe and g.target_locked and goal.distance_to(g.pos) < 330:
        return
    way = goal - g.pos
    q = goal - g.cam
    bob = 5 * sin(g.t * 5) if g.effects else 0
    if pg.Rect(60, 120, 980, 420).collidepoint(q):
        height = g.wild.rig.tag + 34 if goal is g.foe else 74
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
    tip = g.pos - g.cam - V(0, 26) + d * (92 + bob)
    chip(s, *map(round, tip + V(0, 30)), text, GOLD)
    head(s, tip, d)


def head(s, tip, d):
    side = d.rotate(90)
    for grow, color in ((4, INK), (0, GOLD)):
        pg.draw.polygon(s, '#' + color, [tip + d * (15 + grow), tip - d * (9 + grow) + side * (13 + grow),
                                   tip - d * 3, tip - d * (9 + grow) - side * (13 + grow)])
