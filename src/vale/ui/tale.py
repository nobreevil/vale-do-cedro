"""Conversa das histórias, sinais sobre quem tem algo a dizer e os desenhos do rastro."""
from functools import lru_cache
from math import cos, pi, sin

import pygame as pg
from pygame import Vector2 as V

from vale.gameplay import stories
from vale.ui import interface as ux
from vale.ui.design import GOLD, INK, MUTED, PAPER, C, button, card, fit, label, paragraph, shade
from vale.ui.duel import figure

NEXT = ux.YES
RECEIVE = pg.Rect(430, 400, 240, 48)
PICKS = (pg.Rect(400, 588, 310, 46), pg.Rect(722, 588, 310, 46))


@lru_cache(8)
def host(room, height=236):
    """Atendente de uma sala, com a roupa de lá."""
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion
    from vale.engine.stage import shrink
    from vale.world import indoors
    q = indoors.tables()[room]
    im = indoors.dyed(Motion(RIGS[q['who']], 1, seed=1).pose(0)[0], q['hue'])
    im = im.subsurface(im.get_bounding_rect())
    return shrink(im, (round(im.get_width() * height / im.get_height()), height))


def face(who, step):
    if who:
        return host(who) if who not in _rigs() else figure(who)
    return pokemon(step.pet) if step.pet else None


def _rigs():
    from vale.actors.actors import RIGS
    return RIGS


@lru_cache(4)
def pokemon(species):
    from vale.engine.spritesheet import gallery
    return gallery(species, 2, 230, 210)


def key(g, k):
    t = g.tale
    enter = k in (pg.K_RETURN, pg.K_KP_ENTER)
    if t.deciding:
        if k in (pg.K_1, pg.K_2) or enter:
            stories.choose(g, 0 if enter else k - pg.K_1)
        elif k == pg.K_ESCAPE and any(c.flag is None for c in t.choices):
            stories.leave(g)
    elif enter:
        stories.advance(g)
    elif k == pg.K_ESCAPE:
        # Sair sem perder nada: a etapa só termina na última fala, e a escolha feita já valeu.
        stories.complete(g, t) if t.prize else stories.leave(g)


def click(g, q):
    t = g.tale
    if t.prize:
        if RECEIVE.collidepoint(q):
            stories.advance(g)
    elif t.deciding:
        for i, r in enumerate(PICKS[:len(t.choices)]):
            if r.collidepoint(q):
                stories.choose(g, i)
    elif NEXT.collidepoint(q):
        stories.advance(g)


def draw(g, s):
    t = g.tale
    if t.prize:
        shade(s, 120)
        label(s, 550, 236, 'História concluída', 22, GOLD, title=True, tall=True)
        label(s, 550, 290, t.story.title, 54, PAPER, title=True, tall=True)
        s.fill(C(GOLD), (430, 330, 240, 2))
        label(s, 550, 362, t.prize, fit(t.prize, 700, 22), PAPER, title=True)
        button(s, g, *RECEIVE, 'Enter    Receber', True)
        return
    who, text = t.line
    name, role = stories.CAST[who] if who else (t.story.title, '')
    im = face(who, t.step)
    ux.speech(s, name, im or pg.Surface((1, 1), pg.SRCALPHA), text, role)
    if t.deciding:
        for i, (r, c) in enumerate(zip(PICKS, t.choices)):
            ok = stories.affordable(g, c)
            button(s, g, *r, f'{i + 1}    {c.label}' if ok else 'Você não tem frutas', i == 0 and ok)
    else:
        button(s, g, *NEXT, 'Enter    Continuar', True)
        if len(t.lines) > 1:
            label(s, 1040, 597, f'{t.at + 1} de {len(t.lines)}', 14, MUTED, 'midright')



# ----- no mundo ---------------------------------------------------------------
def sign(s, at, t, fresh):
    """Balão pequeno e dourado: cheio para história nova, vazado para quem espera a próxima etapa."""
    x, y = round(at.x), round(at.y + 2.5 * sin(t * 3.2))
    r = pg.Rect(x - 13, y - 20, 26, 19)
    pg.draw.polygon(s, C(INK), [(x - 6, y - 4), (x + 7, y - 4), (x, y + 6)])
    pg.draw.rect(s, C(INK), r.inflate(4, 4), border_radius=6)
    fill, dots = (GOLD, INK) if fresh else (INK, GOLD)
    pg.draw.rect(s, C(GOLD), r, border_radius=4)
    pg.draw.polygon(s, C(GOLD), [(x - 4, y - 2), (x + 5, y - 2), (x, y + 3)])
    if not fresh:
        pg.draw.rect(s, C(fill), r.inflate(-4, -4), border_radius=3)
    for i in (-6, 0, 6):
        pg.draw.circle(s, C(dots), (x + i, y - 10), 2)


def marks(g, s):
    """Sinais do campo. Somem em luta, com a interface oculta e durante uma conversa."""
    if g.hidden or g.active or g.duel or g.tale:
        return
    from vale.actors.actors import RIGS
    people = {k: (pos, a.rig.tag) for k, (a, pos) in g.residents.items()}
    people |= {q.key: (q.pos, q.actor.rig.tag) for q in g.travelers if q.pos}
    for q, step in stories.current(g):
        if step.who in people:
            pos, tall = people[step.who]
        elif step.spot:
            pos, tall = stories.vpoint(step.spot), RIGS[step.pet].tag if step.pet and not any(step.offset) else 34
        else:
            continue
        at = pos - g.cam - V(0, tall + 20)
        if s.get_rect().inflate(40, 40).collidepoint(at):
            sign(s, at, g.t, not stories.begun(g, q))


@lru_cache(None)
def thing(kind):
    """Rastro e objetos no chão."""
    from vale.engine.stage import sketch

    def leaves(s):
        for x, y, a, c in ((14, 20, -30, (96, 150, 62)), (30, 13, 20, (122, 172, 74)), (42, 24, 65, (84, 134, 58))):
            u = V(11, 0).rotate(a)
            w = u.rotate(90) * .45
            p = V(x, y)
            pg.draw.polygon(s, (38, 60, 34), [p - u * 1.2, p + w * 1.35, p + u * 1.2, p - w * 1.35])
            pg.draw.polygon(s, c, [p - u, p + w, p + u, p - w])
            pg.draw.line(s, (58, 96, 46), p - u, p + u)
            pg.draw.circle(s, (74, 96, 52), p + w * .9 + u * .3, 4)         # mordida

    def silk(s):
        for i, (a, b) in enumerate((((4, 28), (52, 6)), ((8, 8), (50, 28)), ((28, 2), (24, 32)))):
            pts = [V(a).lerp(b, k / 10) + V(0, 4 * sin(k / 10 * pi)) for k in range(11)]
            pg.draw.lines(s, (150, 160, 170), False, [q + V(0, 1) for q in pts])
            pg.draw.lines(s, (244, 248, 252), False, pts)
        pg.draw.circle(s, (250, 252, 255), (27, 17), 3)

    def prints(s):
        for x, y in ((9, 27), (22, 17), (34, 28), (47, 16)):
            pg.draw.ellipse(s, (214, 190, 138), (x - 7, y - 4, 15, 10))
            pg.draw.ellipse(s, (124, 96, 62), (x - 4, y - 1, 8, 6))
            for d in (-4, 0, 4):
                pg.draw.line(s, (124, 96, 62), (x + d, y - 3), (x + d * 1.3, y - 6), 2)

    def lantern(s):
        pg.draw.ellipse(s, (22, 20, 26), (12, 27, 34, 8))
        pg.draw.arc(s, (64, 58, 62), (19, 0, 18, 16), 0, pi, 2)
        pg.draw.rect(s, (52, 44, 48), (18, 7, 20, 5), border_radius=2)
        pg.draw.rect(s, (52, 44, 48), (17, 26, 22, 6), border_radius=2)
        pg.draw.rect(s, (255, 196, 92), (20, 12, 16, 14))
        pg.draw.ellipse(s, (255, 246, 200), (24, 13, 8, 12))
        for x in (20, 35):
            pg.draw.line(s, (52, 44, 48), (x, 12), (x, 26), 2)

    def quartz(s):
        for x, h, w in ((14, 20, 9), (42, 18, 9), (22, 30, 11), (34, 26, 11)):
            pts = [(x - w / 2, 34), (x - w / 2, 34 - h * .7), (x, 34 - h), (x + w / 2, 34 - h * .7), (x + w / 2, 34)]
            pg.draw.polygon(s, (196, 172, 226), pts)
            pg.draw.polygon(s, (240, 230, 252), [pts[1], pts[2], (x, 34 - h * .6), (x, 34), pts[0]])
            pg.draw.polygon(s, (84, 62, 118), pts, 1)

    def bed(s):
        pg.draw.ellipse(s, (48, 36, 28), (1, 14, 54, 20))
        pg.draw.ellipse(s, (104, 72, 46), (3, 14, 50, 17))
        for i, (x, y) in enumerate(((12, 21), (22, 26), (28, 18), (36, 26), (45, 21))):
            pg.draw.line(s, (54, 104, 48), (x, y), (x, y - 9), 2)
            pg.draw.line(s, (92, 156, 68), (x, y - 4), (x + (4 if i % 2 else -4), y - 7), 2)
            c = ((236, 92, 106), (250, 206, 84), (150, 124, 232))[i % 3]
            for a in range(4):
                pg.draw.circle(s, c, (x + 2.4 * cos(a * pi / 2), y - 11 + 2.4 * sin(a * pi / 2)), 2)
            pg.draw.circle(s, (255, 244, 206), (x, y - 11), 1)
    return sketch((56, 36), dict(folhas=leaves, seda=silk, pegadas=prints, lanterna=lantern, canteiro=bed, quartzo=quartz)[kind])


def paint(g, cam, area):
    for kind, pos in stories.objects(g):
        im = thing(kind)
        r = im.get_rect(midbottom=pos - cam + V(0, 8))
        if r.colliderect(area):
            flat = kind in ('folhas', 'pegadas', 'seda', 'canteiro')
            if kind == 'quartzo':      # aparece dos dois lados de quem dorme sobre ele
                r.move_ip(0, -4)
            g.vale_props.append((im, V(r.topleft), r.bottom - (40 if flat else 8)))
