"""Jogadores do mundo online (R): convites, grupo e pedido de troca."""
import pygame as pg

from vale import controls
from vale.net import social
from vale.net.ties import ASKED
from vale.ui.design import (GOLD, JADE, MUTED, PAPER, SOFT, box, button, clip, fit, heading, hot, label, meter, portrait, rule,
                            shade, sheet, tint)

SHEET = pg.Rect(300, 50, 500, 560)
CLOSE = pg.Rect(758, 58, 34, 32)
LEFT, RIGHT = pg.Rect(316, 514, 230, 40), pg.Rect(554, 514, 230, 40)
QUIT = pg.Rect(316, 560, 230, 36)
BACK = pg.Rect(554, 560, 230, 36)
PAGE = 8
PROMPT = pg.Rect(370, 92, 360, 74)
YES, NO = pg.Rect(382, 128, 164, 30), pg.Rect(554, 128, 164, 30)


def show(g, uid=None):
    ties = g.net.ties
    g.bag = g.hidden = False
    g.field.menu = False
    rows = people(g)
    ties.panel = next((i for i, q in enumerate(rows) if uid is not None and q[0] == uid and q[1] is None), 0)
    g.audio('open')


def close(g):
    g.net.ties.panel = None
    g.audio('dismiss')


def people(g):
    """Linhas da janela: (jogador, convite ou None, nome). Convites primeiro, depois o grupo e os mais perto."""
    net, ties = g.net, g.net.ties
    asks = [(q[0], q, ties.name(q[0])) for q in ties.asks]
    mates = [(m.uid, None, m.name) for m in ties.mates.values() if not m.uid or all(m.uid != q[0] for q in ties.asks)]
    names = set(ties.mates)
    others = [(uid, None, name) for uid, (name, _) in net.people.items() if name not in names and all(uid != q[0] for q in ties.asks)]
    near = {q.id: q.pos.distance_to(g.pos) for q in net.visible()}
    return asks + mates + sorted(others, key=lambda q: (near.get(q[0], 1e9), q[2].casefold()))


def row(i):
    return pg.Rect(301, 104 + 49 * i, 498, 48)


def chosen(g):
    rows, ties = people(g), g.net.ties
    ties.panel = max(0, min(len(rows) - 1, ties.panel))
    return rows[ties.panel] if rows else None


def act(g, first):
    """Botão da esquerda (convite) ou da direita (troca) para quem está escolhido."""
    q, ties = chosen(g), g.net.ties
    if not q:
        return
    uid, ask, name = q
    if ask:
        ties.answer(g, ask, first)
        if not ties.asks:
            ties.panel = None
    elif first and name in ties.mates or not uid:
        g.audio('dismiss')
    else:
        ties.invite(g, uid, 'group' if first else 'trade')


def leave(g):
    if g.net.ties.grouped:
        g.net.ties.send('part')
        g.audio('dismiss')


def key(g, k):
    ties = g.net.ties
    n = max(1, len(people(g)))
    if k in (pg.K_ESCAPE, pg.K_r):
        close(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        ties.panel = (ties.panel + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % n
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        act(g, True)
    elif k == pg.K_t:
        act(g, False)
    elif k == pg.K_x:
        leave(g)


def click(g, q):
    ties = g.net.ties
    if CLOSE.collidepoint(q) or BACK.collidepoint(q) or not SHEET.collidepoint(q):
        return close(g)
    if LEFT.collidepoint(q) or RIGHT.collidepoint(q):
        return act(g, LEFT.collidepoint(q))
    if QUIT.collidepoint(q):
        return leave(g)
    top = ties.panel // PAGE * PAGE
    for i in range(len(people(g)[top:top + PAGE])):
        if row(i).collidepoint(q):
            ties.panel = top + i
            g.audio('tick')


def draw(g, s):
    net, ties = g.net, g.net.ties
    shade(s)
    sheet(s, *SHEET)
    heading(s, 318, 56, 'Jogadores', 'cap')
    label(s, 742, 76, f'{net.count} no Vale', 15, SOFT, 'midright')
    button(s, g, *CLOSE, '×')
    rule(s, 301, 102, 498)
    now, rows = chosen(g), people(g)
    if not rows:
        label(s, 550, 270, 'Só você está no Vale agora.', 18, PAPER)
        label(s, 550, 298, 'Quando mais alguém entrar, o nome aparece aqui.', 15, SOFT)
    top = ties.panel // PAGE * PAGE
    for i, (uid, ask, name) in enumerate(rows[top:top + PAGE]):
        r, mate, peer = row(i), ties.mates.get(name), net.peers.get(uid)
        hot(s, r, top + i == ties.panel, r.collidepoint(g.cursor))
        form, level = (mate.form, mate.level) if mate and uid else (peer.form, peer.state['l']) if peer and peer.state else (None, 0)
        if form:
            s.blit(portrait(form, 38), (r.x + 12, r.y + 5))
        label(s, r.x + 62, r.y + 15, name, 18, GOLD if ask else JADE if mate else PAPER, 'midleft', True)
        text = (ASKED[ask[1]][0].upper() + ASKED[ask[1]][1:] if ask else 'Fora do mundo agora' if not uid else f'{form.capitalize()}, nível {level}' if form else 'Longe daqui')
        label(s, r.x + 62, r.y + 34, text, 14, SOFT, 'midleft')
        if ask:
            label(s, r.right - 16, r.centery, 'Convite', 15, GOLD, 'midright', True)
        elif mate:
            label(s, r.right - 16, r.centery, 'No seu grupo', 14, JADE, 'midright')
        elif peer and peer.state and peer.room == '' and not g.room and peer.pos.distance_to(g.pos) <= social.CLOSE:
            label(s, r.right - 16, r.centery, 'Perto', 14, SOFT, 'midright')
        rule(s, r.x + 14, r.bottom, r.w - 28)
    if len(rows) > PAGE:
        label(s, 550, 505, f'{top // PAGE + 1} de {-(-len(rows) // PAGE)}', 13, MUTED)
    if now and now[1]:
        button(s, g, *LEFT, 'Enter    Aceitar', True)
        button(s, g, *RIGHT, 'T    Recusar')
    elif now:
        if now[2] in ties.mates:
            n = len(ties.near(g))
            label(s, *LEFT.center, f'Grupo perto: +{social.BONUS * n}% de XP' if n else 'XP dividida quando perto', 15, GOLD if n else MUTED)
        else:
            button(s, g, *LEFT, 'Enter    Chamar para o grupo', True)
        button(s, g, *RIGHT, 'T    Pedir troca')
    if ties.grouped:
        button(s, g, *QUIT, 'X    Sair do grupo')
    else:
        label(s, *QUIT.center, f'Grupos têm até {social.SIZE} jogadores', 14, MUTED)
    button(s, g, *BACK, 'Esc    Voltar')


# ----- no campo --------------------------------------------------------------
def visible(g):
    """Há um convite para mostrar no alto da tela?"""
    return bool(g.net and g.net.ties.asks and not (g.window() or g.hidden or g.bag or g.field.menu))


def prompt(g, s):
    if not visible(g):
        return
    uid, kind, _ = g.net.ties.asks[0]
    box(s, *PROMPT, 232)
    text = f'{g.net.ties.name(uid)} {ASKED[kind]}'
    label(s, PROMPT.centerx, 110, text, fit(text, 336, 17), PAPER, title=True)
    button(s, g, *YES, controls.of('people') + '    Responder', True)
    button(s, g, *NO, 'Recusar')


def prompt_click(g, q):
    if not visible(g) or not PROMPT.collidepoint(q):
        return False
    if NO.collidepoint(q):
        g.net.ties.answer(g, g.net.ties.asks[0], False)
    elif YES.collidepoint(q):
        show(g)
    return True


def rects(g):
    """Cartões do grupo, abaixo da equipe."""
    from vale.ui import interface as ux
    if not g.net or not g.net.ties.grouped:
        return []
    top = max((r.bottom for _, r in ux.team_rects(g)), default=14) + 10
    if g.swap_ready > g.t:
        top += 24
    return [(m, pg.Rect(14, top + 36 * i, 140, 33)) for i, m in enumerate(g.net.ties.mates.values())]


def bars(g, s):
    near = g.net.ties.near(g) if g.net else ()
    for m, r in rects(g):
        away = not m.uid
        box(s, *r, 225 if r.collidepoint(g.cursor) else 200)
        s.fill('#8fdc98' if m in near else '#5a5f68', (r.x, r.y, 3, r.h))
        if m.form and not away:
            s.blit(portrait(m.form, 27, m.shiny), (r.x + 6, r.y + 3))
        label(s, r.x + 39, r.y + 11, clip(m.name, 72, fit(m.name, 72, 14, False)), fit(m.name, 72, 14, False), MUTED if away else JADE, 'midleft')
        if away:
            label(s, r.x + 39, r.y + 24, 'fora do mundo', 11, MUTED, 'midleft')
        elif m.form:
            label(s, r.right - 6, r.y + 11, m.level, 12, GOLD, 'midright')
            meter(s, r.x + 39, r.y + 21, 95, 6, m.hp / 100, tint(m.hp / 100))


def pick(g, pt):
    """Jogador sob o ponto do mapa."""
    return next((q for q in g.net.visible() if q.hero.rig.contains(q.pos, pt)), None) if g.net else None
