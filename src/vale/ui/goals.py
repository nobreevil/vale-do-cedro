"""Janela dos objetivos da jornada (J)."""
import pygame as pg
from vale.gameplay import records, stories
from vale.ui import atlas
from vale.ui.design import (GOLD, JADE, MUTED, PAPER, SOFT, button, fit, heading, hot, label, meter, paragraph, rule, shade, sheet,
                            symbol, tab)

MARK = pg.Rect(232, 574, 306, 44)
CLOSE = pg.Rect(560, 574, 306, 44)
SHEET = pg.Rect(204, 28, 692, 606)
TABS = (pg.Rect(372, 38, 110, 32), pg.Rect(486, 38, 110, 32))
NAMES = ('Jornada', 'Histórias')


def row(i):
    return pg.Rect(205, 80 + 20 * i, 690, 20)


def show(g):
    g.bag = g.hidden = False
    now = next((q for q in records.GOALS if records.owed(g, q)), None) or records.current(g)
    g.goals = records.GOALS.index(now) if now else 0
    g.goal_note = ''
    g.goal_tab, g.tale_row = 0, 0
    g.audio('open')


def close(g):
    g.goals = None
    g.audio('dismiss')


def turn(g, i):
    """Troca entre os objetivos da jornada e as histórias dos moradores."""
    g.goal_tab = i % 2
    if g.goal_tab and stories.current(g):
        g.tale_row = stories.STORIES.index(stories.current(g)[0][0])
    g.audio('tick')


def chapter(i):
    return pg.Rect(205, 92 + 44 * i, 690, 44)


def guide(g):
    """Leva a seta até a etapa atual da história escolhida."""
    q = stories.STORIES[g.tale_row]
    if stories.done(g, q) or not stories.open_(g):
        return g.audio('dismiss')
    g.goals = None
    stories.guide(g, q)
    g.audio('accept')
    g.msg(f'{q.title}   •   Siga a seta dourada')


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
    elif k == pg.K_TAB or k in (pg.K_LEFT, pg.K_RIGHT, pg.K_a, pg.K_d):
        turn(g, g.goal_tab + 1)
    elif g.goal_tab:
        if k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
            g.tale_row = (g.tale_row + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % len(stories.STORIES)
            g.audio('tick')
        elif k in (pg.K_RETURN, pg.K_KP_ENTER):
            guide(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        g.goals = (g.goals + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % len(records.GOALS)
        g.goal_note = ''
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        act(g)


def click(g, q):
    if CLOSE.collidepoint(q) or not SHEET.collidepoint(q):
        return close(g)
    for i, r in enumerate(TABS):
        if r.collidepoint(q):
            return turn(g, i)
    if g.goal_tab:
        if MARK.collidepoint(q):
            return guide(g)
        for i in range(len(stories.STORIES)):
            if chapter(i).collidepoint(q):
                g.tale_row = i
                g.audio('tick')
        return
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
    heading(s, 222, 34, 'Objetivos', 'goals')
    for i, r in enumerate(TABS):
        tab(s, r, NAMES[i], i == g.goal_tab, r.collidepoint(g.cursor))
    if g.goal_tab:
        return tales(g, s)
    done = sum(q.done(g) for q in records.GOALS)
    label(s, 876, 54, f'{done} de {len(records.GOALS)} concluídos', 15, SOFT, 'midright')
    rule(s, 205, 81, 690)
    now = records.current(g)
    for i, q in enumerate(records.GOALS):
        r = row(i)
        ok, on = q.done(g), i == g.goals
        owed = ok and records.owed(g, q)
        have, need = q.count(g)
        hot(s, r, on, r.collidepoint(g.cursor))
        symbol(s, 'check' if ok else q.icon, r.x + 32, r.centery, 16, JADE if ok else GOLD if q is now else MUTED)
        label(s, r.x + 60, r.centery, q.title, 16, MUTED if ok and not on else PAPER, 'midleft', True)
        if owed:
            label(s, r.right - 18, r.centery, 'Prêmio', 16, GOLD, 'midright', True)
        elif ok:
            label(s, r.right - 18, r.centery, 'Concluído', 14, JADE, 'midright')
        elif need > 1:
            label(s, r.right - 18, r.centery, f'{have}/{need}', 15, PAPER, 'midright', True)
            meter(s, r.right - 150, r.centery - 3, 90, 6, have / need, GOLD)
        elif q is now:
            label(s, r.right - 18, r.centery, 'Agora', 15, GOLD, 'midright', True)
    now_q = records.GOALS[g.goals]
    rule(s, 221, row(len(records.GOALS)).y + 3, 658)
    label(s, 550, 537, now_q.detail, fit(now_q.detail, 650, 15, False), PAPER)
    text = g.goal_note or ('Prêmio: ' if now_q.key not in g.progress.claimed else 'Prêmio recebido: ') + records.prize(now_q)
    label(s, 550, 559, text, fit(text, 640, 16, False), GOLD if g.goal_note or now_q.key not in g.progress.claimed else MUTED)
    name = place(g)
    if records.owed(g, now_q):
        button(s, g, *MARK, 'Enter    Receber prêmio', True)
    elif name:
        button(s, g, *MARK, 'Enter    Marcar ' + (name if len(name) < 19 else 'destino'), True)
    else:
        text = 'Tudo pronto por aqui!' if now is None else 'Objetivo concluído' if records.GOALS[g.goals].done(g) else 'Sem lugar fixo'
        label(s, *MARK.center, text, 16, MUTED)
    button(s, g, *CLOSE, 'Esc    Voltar')


def tales(g, s):
    """Uma linha por história, com a cidade, a etapa e o pedido atual embaixo."""
    ended = sum(stories.done(g, q) for q in stories.STORIES)
    label(s, 876, 54, f'{ended} de {len(stories.STORIES)} concluídas', 15, SOFT, 'midright')
    rule(s, 205, 81, 690)
    for i, q in enumerate(stories.STORIES):
        r, n = chapter(i), stories.stage(g, q)
        on, over = i == g.tale_row, chapter(i).collidepoint(g.cursor)
        hot(s, r, on, over)
        ok, live = n == len(q.steps), 0 < n < len(q.steps)
        symbol(s, 'check' if ok else 'book-open', r.x + 32, r.centery, 20, JADE if ok else GOLD if live else MUTED)
        label(s, r.x + 60, r.centery - 9, q.title, 18, MUTED if ok and not on else PAPER, 'midleft', True)
        label(s, r.x + 60, r.centery + 11, f'{q.city}  •  {q.level}', 14, MUTED, 'midleft')
        if ok:
            label(s, r.right - 18, r.centery, 'Concluída', 14, JADE, 'midright')
        elif live:
            label(s, r.right - 18, r.centery, f'{n}/{len(q.steps)}', 15, PAPER, 'midright', True)
            meter(s, r.right - 150, r.centery - 3, 90, 6, n / len(q.steps), GOLD)
        else:
            label(s, r.right - 18, r.centery, 'Nova', 15, GOLD, 'midright', True)
    q = stories.STORIES[g.tale_row]
    y = chapter(len(stories.STORIES)).y + 14
    rule(s, 221, y - 6, 658)
    label(s, 226, y + 18, q.title, 26, PAPER, 'midleft', True, True)
    n = stories.stage(g, q)
    if n == 0:
        paragraph(s, 226, y + 50, q.hint, 640, 17, SOFT, 24)
    else:
        # O que já foi feito e o pedido de agora, para retomar depois de dias sem jogar.
        rows = [(f'{step.goal}', i) for i, step in enumerate(q.steps[:n])][-4:]
        yy = y + 48
        for text, i in rows:
            symbol(s, 'check', 236, yy, 14, JADE)
            label(s, 252, yy, text, fit(text, 620, 15, False), MUTED, 'midleft')
            yy += 23
        if n < len(q.steps):
            paragraph(s, 226, yy + 6, stories.goal(g, q), 640, 18, GOLD, 24)
        else:
            text = 'Prêmio recebido: ' + stories.reward(stories.prize(g, q))
            label(s, 226, yy + 6, text, fit(text, 640, 17, False), GOLD, 'midleft')
    if n == len(q.steps):
        label(s, *MARK.center, 'História concluída', 16, MUTED)
    elif stories.open_(g):
        button(s, g, *MARK, 'Enter    Seguir a seta', True)
    else:
        label(s, *MARK.center, 'Termine as aulas primeiro' if g.progress.lesson is not None else 'Disponível no Vale', 16, MUTED)
    button(s, g, *CLOSE, 'Esc    Voltar')
