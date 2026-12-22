"""Janela dos objetivos da jornada (J)."""
import pygame as pg
from vale.gameplay import records
from vale.ui import atlas
from vale.ui.design import (BASE, EDGE, GOLD, INK, JADE, MUTED, PAPER, SLATE, button, card, heading, label, meter,
                            shade, sheet, symbol)

MARK = pg.Rect(232, 556, 306, 44)
CLOSE = pg.Rect(560, 556, 306, 44)


def row(i):
    return pg.Rect(232, 120 + 54 * i, 634, 49)


def show(g):
    g.bag = g.hidden = False
    now = records.current(g)
    g.goals = records.GOALS.index(now) if now else 0
    g.audio('open')


def close(g):
    g.goals = None
    g.audio('dismiss')


def place(g):
    q = records.GOALS[g.goals]
    return None if q.done(g) else q.place(g)


def mark(g):
    from vale.world import vale
    name = place(g)
    if not name or not vale.here(g.pos):
        g.audio('dismiss')
        return
    i = next(i for i, q in enumerate(atlas.PLACES) if q[0] == name)
    g.goals = None
    g.trip = None
    g.atlas = i
    atlas.mark(g)


def key(g, k):
    if k in (pg.K_ESCAPE, pg.K_j):
        close(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        g.goals = (g.goals + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % len(records.GOALS)
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        mark(g)


def click(g, q):
    if CLOSE.collidepoint(q) or not pg.Rect(204, 28, 692, 604).collidepoint(q):
        return close(g)
    if MARK.collidepoint(q):
        return mark(g)
    for i in range(len(records.GOALS)):
        if row(i).collidepoint(q):
            g.goals = i
            g.audio('tick')


def draw(g, s):
    shade(s)
    sheet(s, 204, 28, 692, 604)
    done = sum(q.done(g) for q in records.GOALS)
    heading(s, 232, 52, 'Objetivos', 'compass')
    label(s, 862, 74, f'{done} de {len(records.GOALS)} concluídos', 16, JADE, 'midright')
    now = records.current(g)
    for i, q in enumerate(records.GOALS):
        r = row(i)
        ok, on = q.done(g), i == g.goals
        have, need = q.count(g)
        card(s, *r, SLATE if on or r.collidepoint(g.cursor) else BASE, 12, 255, GOLD if on else None)
        color = JADE if ok else GOLD if q is now else MUTED
        card(s, r.x + 10, r.y + 6, 37, 37, INK, 11)
        symbol(s, 'check' if ok else q.icon, r.x + 28, r.centery, 19, color)
        label(s, r.x + 60, r.y + 16, q.title, 17, MUTED if ok else PAPER, 'midleft', True)
        label(s, r.x + 60, r.y + 35, q.detail, 13, MUTED, 'midleft')
        if ok:
            label(s, r.right - 14, r.y + 16, 'Concluído', 13, JADE, 'midright')
        elif need > 1:
            label(s, r.right - 14, r.y + 15, f'{have}/{need}', 14, color, 'midright', True)
            meter(s, r.right - 142, r.y + 12, 78, 6, have / need, color)
        elif q is now:
            label(s, r.right - 14, r.y + 16, 'Agora', 14, GOLD, 'midright', True)
    name = place(g)
    if name:
        button(s, g, *MARK, 'Enter    Marcar ' + (name if len(name) < 19 else 'destino'), True)
    else:
        text = 'Tudo pronto por aqui!' if now is None else 'Objetivo concluído' if records.GOALS[g.goals].done(g) else 'Sem lugar fixo'
        card(s, *MARK, EDGE, 12)
        label(s, *MARK.center, text, 16, MUTED)
    button(s, g, *CLOSE, 'Esc    Voltar')
