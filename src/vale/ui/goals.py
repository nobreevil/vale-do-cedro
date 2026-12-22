"""Janela dos objetivos da jornada (J)."""
import pygame as pg
from vale.gameplay import records
from vale.ui import atlas
from vale.ui.design import (GOLD, JADE, MUTED, PAPER, SOFT, button, fit, heading, hot, label, meter, rule, shade, sheet,
                            symbol)

MARK = pg.Rect(232, 574, 306, 44)
CLOSE = pg.Rect(560, 574, 306, 44)
SHEET = pg.Rect(204, 28, 692, 606)


def row(i):
    return pg.Rect(205, 82 + 38 * i, 690, 37)


def show(g):
    g.bag = g.hidden = False
    now = next((q for q in records.GOALS if records.owed(g, q)), None) or records.current(g)
    g.goals = records.GOALS.index(now) if now else 0
    g.goal_note = ''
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


def act(g):
    """O botão principal: recebe o prêmio, se houver, ou marca o destino."""
    q = records.GOALS[g.goals]
    if records.claim(g, q):
        g.audio('won')
        g.goal_note = 'Recebido: ' + records.prize(q)
        g.goals_owed = {k.key for k in records.GOALS if records.owed(g, k)}
        return
    mark(g)


def key(g, k):
    if k in (pg.K_ESCAPE, pg.K_j):
        close(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        g.goals = (g.goals + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % len(records.GOALS)
        g.goal_note = ''
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        act(g)


def click(g, q):
    if CLOSE.collidepoint(q) or not SHEET.collidepoint(q):
        return close(g)
    if MARK.collidepoint(q):
        return act(g)
    for i in range(len(records.GOALS)):
        if row(i).collidepoint(q):
            g.goals = i
            g.goal_note = ''
            g.audio('tick')


def draw(g, s):
    shade(s)
    sheet(s, *SHEET)
    done = sum(q.done(g) for q in records.GOALS)
    heading(s, 222, 34, 'Objetivos', 'goals')
    label(s, 876, 54, f'{done} de {len(records.GOALS)} concluídos', 15, SOFT, 'midright')
    rule(s, 205, 81, 690)
    now = records.current(g)
    for i, q in enumerate(records.GOALS):
        r = row(i)
        ok, on = q.done(g), i == g.goals
        owed = ok and records.owed(g, q)
        have, need = q.count(g)
        hot(s, r, on, r.collidepoint(g.cursor))
        symbol(s, 'check' if ok else q.icon, r.x + 32, r.centery, 21, JADE if ok else GOLD if q is now else MUTED)
        label(s, r.x + 60, r.y + 12, q.title, 17, MUTED if ok else PAPER, 'midleft', True)
        label(s, r.x + 60, r.y + 28, q.detail, fit(q.detail, 500, 14, False), MUTED if ok else SOFT, 'midleft')
        if owed:
            label(s, r.right - 18, r.centery, 'Prêmio', 16, GOLD, 'midright', True)
        elif ok:
            label(s, r.right - 18, r.centery, 'Concluído', 14, JADE, 'midright')
        elif need > 1:
            label(s, r.right - 18, r.y + 12, f'{have}/{need}', 15, PAPER, 'midright', True)
            meter(s, r.right - 98, r.y + 25, 80, 7, have / need, GOLD)
        elif q is now:
            label(s, r.right - 18, r.centery, 'Agora', 15, GOLD, 'midright', True)
        rule(s, r.x + 16, r.bottom, r.w - 32)
    now_q = records.GOALS[g.goals]
    text = g.goal_note or ('Prêmio: ' if now_q.key not in g.progress.claimed else 'Prêmio recebido: ') + records.prize(now_q)
    label(s, 550, 556, text, fit(text, 640, 16, False), GOLD if g.goal_note or now_q.key not in g.progress.claimed else MUTED)
    name = place(g)
    if records.owed(g, now_q):
        button(s, g, *MARK, 'Enter    Receber prêmio', True)
    elif name:
        button(s, g, *MARK, 'Enter    Marcar ' + (name if len(name) < 19 else 'destino'), True)
    else:
        text = 'Tudo pronto por aqui!' if now is None else 'Objetivo concluído' if records.GOALS[g.goals].done(g) else 'Sem lugar fixo'
        label(s, *MARK.center, text, 16, MUTED)
    button(s, g, *CLOSE, 'Esc    Voltar')
