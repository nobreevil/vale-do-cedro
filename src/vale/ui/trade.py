"""Troca entre dois jogadores: o que é meu à esquerda, as duas ofertas à direita."""
import pygame as pg

from vale.catalog import get_catalog
from vale.gameplay import breeding, evolution, gear
from vale.gameplay.pokemon import PokemonInstance
from vale.net import social
from vale.ui import focus
from vale.ui.design import (C, GOLD, JADE, MUTED, PAPER, SOFT, button, card, fit, heading, label, portrait, rule, shade,
                            sheet, symbol, tab)

SHEET = pg.Rect(90, 24, 920, 612)
TABS = [pg.Rect(104 + 132 * i, 80, 130, 34) for i in range(2)]
PREV, NEXT = pg.Rect(372, 82, 28, 28), pg.Rect(404, 82, 28, 28)
COLS, PER = 5, 20
AGREE, STOP = pg.Rect(462, 584, 330, 42), pg.Rect(800, 584, 198, 42)
PANES = [pg.Rect(462, 82, 536, 244), pg.Rect(462, 334, 536, 244)]
TALK = pg.Rect(90, 452, 356, 180)


def cell(i):
    return pg.Rect(104 + 66 * (i % COLS), 122 + 82 * (i // COLS), 62, 78)


def mons(g):
    """Pokémon que podem ser oferecidos: nem o inicial, nem quem está em campo ou na creche."""
    pr = g.progress
    return [u for u in pr.owned_uids() if u not in (pr.starter, pr.key, *breeding.pair(pr))]


def goods(g):
    """Itens e pedras da mochila: (grupo da oferta, chave, nome, quantidade)."""
    pr = g.progress
    out = [('pack', str(i), q['name'], pr.pack[i]) for i, q in enumerate(get_catalog().items)]
    out += [('stones', k, q['name'], pr.stone_count(k)) for k, q in evolution.STONES.items()]
    return [q for q in out if q[3] > 0]


def rows(g):
    return goods(g) if g.net.ties.deal.tab else mons(g)


def picture(part, k, n):
    from vale.ui.interface import ICONS, item_art
    return item_art(ICONS[int(k)], n) if part == 'pack' else evolution.stone_icon(k, n)


def copy(offer):
    return dict(mon=list(offer['mon']), pack=dict(offer['pack']), stones=dict(offer['stones']))


def put(g, part, k, n):
    """Oferece `n` unidades de um item."""
    d = g.net.ties.deal
    have = next((q[3] for q in goods(g) if q[:2] == (part, k)), 0)
    n, new = max(0, min(have, n, social.HEAP)), copy(d.mine)
    if n:
        new[part][k] = n
    else:
        new[part].pop(k, None)
    if len(new['pack']) + len(new['stones']) > social.KINDS_MAX:
        g.audio('dismiss')
    elif new != d.mine:
        g.net.ties.offer(g, new)


def toggle(g, step=1):
    d, items = g.net.ties.deal, rows(g)
    if d.row >= len(items):
        return
    if d.tab:
        part, k, _, _ = items[d.row]
        put(g, part, k, d.mine[part].get(k, 0) + step)
        return
    uid, new = items[d.row], copy(d.mine)
    if uid in new['mon']:
        new['mon'].remove(uid)
    elif len(new['mon']) < social.MONS and step > 0:
        new['mon'].append(uid)
    else:
        return g.audio('dismiss')
    g.net.ties.offer(g, new)


def ready(g):
    d = g.net.ties.deal
    return not d.done and g.net.t >= d.fresh and any(any(q.values()) for q in (d.mine, d.theirs))


def agree(g):
    d = g.net.ties.deal
    if d.ok[0] or ready(g):
        g.audio('tick')
        g.net.ties.send('agree', rev=d.rev, yes=not d.ok[0])
    else:
        g.audio('dismiss')


def stop(g):
    d = g.net.ties.deal
    if d.done:
        g.net.ties.deal = None
    else:
        g.net.ties.send('stop')
    g.audio('dismiss')


def turn(g, way):
    d, n = g.net.ties.deal, len(rows(g))
    d.row = max(0, min(n - 1, (d.row // PER + way) * PER))
    g.audio('tick')


def key(g, k):
    d = g.net.ties.deal
    if d.done:
        if k in (pg.K_ESCAPE, pg.K_RETURN, pg.K_KP_ENTER):
            stop(g)
        return
    n = max(1, len(rows(g)))
    d.row = min(d.row, n - 1)
    steps = {pg.K_LEFT: -1, pg.K_a: -1, pg.K_RIGHT: 1, pg.K_d: 1, pg.K_UP: -COLS, pg.K_w: -COLS, pg.K_DOWN: COLS, pg.K_s: COLS}
    if k == pg.K_ESCAPE:
        stop(g)
    elif k == pg.K_c:
        agree(g)
    elif k == pg.K_o:
        g.net.chat.open(g)
    elif k == pg.K_TAB:
        d.tab, d.row = 1 - d.tab, 0
        g.audio('tick')
    elif k in steps:
        d.row = max(0, min(n - 1, d.row + steps[k]))
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        toggle(g)
    elif d.tab and d.row < len(rows(g)) and (pg.K_0 <= k <= pg.K_9 or k == pg.K_BACKSPACE):
        part, name, _, _ = rows(g)[d.row]
        now = d.mine[part].get(name, 0)
        put(g, part, name, now // 10 if k == pg.K_BACKSPACE else now * 10 + k - pg.K_0)


def click(g, q, button_=1):
    d = g.net.ties.deal
    if STOP.collidepoint(q):
        return stop(g)
    if d.done:
        return
    if AGREE.collidepoint(q):
        return agree(g)
    for i, r in enumerate(TABS):
        if r.collidepoint(q):
            d.tab, d.row = i, 0
            return g.audio('tick')
    if len(rows(g)) > PER and (PREV.collidepoint(q) or NEXT.collidepoint(q)):
        return turn(g, 1 if NEXT.collidepoint(q) else -1)
    top = d.row // PER * PER
    for i in range(len(rows(g)[top:top + PER])):
        if cell(i).collidepoint(q):
            d.row = top + i
            return toggle(g, -1 if button_ == 3 else 1)
    if TALK.collidepoint(q):
        g.net.chat.open(g)


# ----- desenho -----------------------------------------------------------------
def draw(g, s):
    net, d = g.net, g.net.ties.deal
    shade(s)
    sheet(s, *SHEET)
    heading(s, 104, 32, 'Troca concluída!' if d.done else f'Troca com {d.name}', 'bag')
    rule(s, 91, 74, 918)
    rule(s, 450, 75, h=560)
    mine(g, s)
    pr = g.progress
    if d.done:
        side(s, PANES[0], 'Você recebeu', [PokemonInstance.from_dict(q) for q in d.done['mon']], d.done, True)
        label(s, 730, 440, 'Já está com você, na equipe ou no PC.', 18, PAPER)
        label(s, 730, 470, 'O servidor guardou a troca.', 15, SOFT)
        button(s, g, *STOP, 'Esc    Fechar', True)
    else:
        side(s, PANES[0], 'Você dá', [pr.instances[u] for u in d.mine['mon'] if u in pr.instances], d.mine, d.ok[0])
        side(s, PANES[1], f'{d.name} dá', [PokemonInstance.from_dict(q) for q in d.theirs['mon']], d.theirs, d.ok[1], net.t < d.fresh)
        text = 'C    Voltar atrás' if d.ok[0] else 'C    Confirmar troca'
        if ready(g) or d.ok[0]:
            button(s, g, *AGREE, text, not d.ok[0])
        else:
            label(s, *AGREE.center, 'A oferta mudou. Confira.' if net.t < d.fresh and d.rev > 1 else 'Escolham o que trocar', 16, MUTED)
        button(s, g, *STOP, 'Esc    Cancelar')
    # A conversa continua aqui dentro.
    sub = s.subsurface(TALK)
    focus.mark(TALK)
    net.chat.draw(g, sub, TALK.h - 4, 4)
    if focus.field:
        focus.typing(focus.field.move(TALK.topleft))


def mine(g, s):
    d, pr, items = g.net.ties.deal, g.progress, rows(g)
    d.row = max(0, min(len(items) - 1, d.row))
    for i, name in enumerate(('Pokémon', 'Itens')):
        tab(s, TABS[i], name, d.tab == i, TABS[i].collidepoint(g.cursor))
    top = d.row // PER * PER
    if len(items) > PER:
        button(s, g, *PREV, '<')
        button(s, g, *NEXT, '>')
    if not items:
        label(s, 268, 240, 'Nenhum item na mochila.' if d.tab else 'Nenhum Pokémon para trocar.', 16, SOFT)
        if not d.tab:
            label(s, 268, 264, 'O primeiro parceiro e o que está em campo ficam.', 13, MUTED)
    if not d.done and 0 < len(items) - top <= PER - COLS:      # a última fileira está livre
        tips = ('Clique soma, botão direito tira.', 'Ou digite a quantidade.') if d.tab else ('Clique para oferecer ou tirar.', 'O que está em campo não pode ser trocado.')
        for i, text in enumerate(tips):
            label(s, 104, 398 + 20 * i, text, 14, SOFT, 'midleft')
    for i, q in enumerate(items[top:top + PER]):
        r, on = cell(i), top + i == d.row
        focus.mark(r)
        card(s, *r, '000000', 0, 120, (255, 255, 255, 30))
        if d.tab:
            part, k, _, n = q
            im = picture(part, k, 34)
            s.blit(im, im.get_rect(center=(r.centerx, r.y + 32)))
            label(s, r.centerx, r.bottom - 12, n, fit(str(n), 54, 13, False), PAPER)
            given = d.mine[part].get(k, 0)
        else:
            inst = pr.instances[q]
            level, _, _, form, *_ = inst.compute(lines())
            s.blit(portrait(form, 56, inst.shiny), (r.x + 3, r.y + 2))
            label(s, r.x + 5, r.bottom - 10, level, 13, GOLD, 'midleft', True)
            if q in pr.party_uids:
                label(s, r.right - 5, r.bottom - 10, 'Equipe', 11, MUTED, 'midright')
            given = q in d.mine['mon']
        if given:
            card(s, *r, JADE, 0, 40)
            symbol(s, 'check', r.right - 10, r.y + 11, 16, JADE)
        if on or r.collidepoint(g.cursor):
            pg.draw.rect(s, C(GOLD if on else PAPER), r, 2 if on else 1)


def lines():
    from vale.gameplay.progress import LINES
    return LINES


def side(s, r, title, team, offer, ok, fresh=False):
    card(s, *r, '000000', 0, 90, JADE if ok else GOLD if fresh else (255, 255, 255, 30))
    label(s, r.x + 14, r.y + 18, title, 18, PAPER, 'midleft', True)
    if ok:
        label(s, r.right - 14, r.y + 18, 'Confirmado', 15, JADE, 'midright', True)
    elif fresh:
        label(s, r.right - 14, r.y + 18, 'Mudou agora', 15, GOLD, 'midright')
    items = [(part, k, n) for part in ('pack', 'stones') for k, n in offer[part].items()]
    if not team and not items:
        label(s, r.centerx, r.centery + 8, 'Nada ainda', 17, MUTED)
    for i, inst in enumerate(team):
        q = pg.Rect(r.x + 10 + 260 * (i % 2), r.y + 38 + 72 * (i // 2), 256, 68)
        card(s, *q, 'ffffff', 0, 14)
        level, _, _, form, *_ = inst.compute(lines())
        s.blit(portrait(form, 60, inst.shiny), (q.x + 4, q.y + 4))
        name = inst.nickname or form.capitalize()
        label(s, q.x + 72, q.y + 15, name, fit(name, 120, 17), GOLD if inst.shiny else PAPER, 'midleft', True)
        label(s, q.right - 8, q.y + 15, f'Nv. {level}', 14, GOLD, 'midright')
        kind = form.capitalize() if inst.nickname else ''
        label(s, q.x + 72, q.y + 35, ', '.join(t for t in (kind, 'Shiny' if inst.shiny else '', inst.nature) if t), 14, SOFT, 'midleft')
        text = f'Potencial {inst.iv_pct}%' + (f', {gear.name(inst.held)}' if inst.held else '')
        label(s, q.x + 72, q.y + 54, text, fit(text, 176, 14, False), SOFT, 'midleft')
    for i, (part, k, n) in enumerate(items):
        x = r.x + 34 + 52 * i
        im = picture(part, k, 28)
        s.blit(im, im.get_rect(center=(x, r.bottom - 34)))
        label(s, x, r.bottom - 11, n, 13, PAPER, title=True)
