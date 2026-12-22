"""Jogadores do mundo online (R): convites, grupo, troca, duelo, amigos e bloqueios."""
import pygame as pg

from vale import controls
from vale.net import social
from vale.net.orders import WHY
from vale.net.ties import ASKED
from vale.ui.design import (GOLD, JADE, MUTED, PAPER, SOFT, box, button, clip, fit, heading, hot, label, meter, portrait, rule,
                            shade, sheet, tab, tint)

SHEET = pg.Rect(300, 26, 500, 606)
CLOSE = pg.Rect(758, 34, 34, 32)
TABS = [pg.Rect(301 + 166 * i, 78, 166, 36) for i in range(3)]
DUEL, MORE = pg.Rect(316, 436, 230, 40), pg.Rect(554, 436, 230, 40)
LEFT, RIGHT = pg.Rect(316, 484, 230, 40), pg.Rect(554, 484, 230, 40)
TALK, BOND = pg.Rect(316, 532, 230, 40), pg.Rect(554, 532, 230, 40)
QUIT, BACK = pg.Rect(316, 580, 230, 40), pg.Rect(554, 580, 230, 40)
PAGE = 6
PROMPT = pg.Rect(370, 92, 360, 74)
YES, NO = pg.Rect(382, 128, 164, 30), pg.Rect(554, 128, 164, 30)
RING = 25.              # segundos em que um pedido de amizade fica no alto da tela


def show(g, uid=None):
    ties = g.net.ties
    g.bag = g.hidden = False
    g.field.menu = False
    if uid is not None:
        ties.tab = 0
    ties.more = ''
    ties.panel, ties.sure = next((i for i, q in enumerate(people(g)) if uid is not None and q[0] == uid and q[1] is None), 0), ''
    g.audio('open')


def close(g):
    g.net.ties.panel = None
    g.audio('dismiss')


def people(g):
    """Linhas da aba: (jogador, convite ou None, nome). Convites primeiro, depois o grupo e os mais perto, ou os amigos."""
    net, ties = g.net, g.net.ties
    calls = [(q[0], q, ties.name(q[0])) for q in ties.asks] + [(ties.uid(n), (ties.uid(n), 'friend', t), n) for n, t in ties.hails.items()]
    asked = {q[2] for q in calls}
    if ties.tab == 2:
        return [(ties.uid(n), None, n) for n in sorted(ties.blocks, key=str.casefold)]
    if ties.tab:
        return calls + [(q.uid, None, q.name) for q in sorted(ties.friends.values(), key=lambda q: (not q.uid, q.name.casefold())) if q.name not in asked]
    mates = [(m.uid, None, m.name) for m in ties.mates.values() if m.name not in asked]
    others = [(uid, None, name) for uid, (name, _) in net.people.items() if name not in ties.mates and name not in asked]
    near = {q.id: q.pos.distance_to(g.pos) for q in net.visible()}
    return calls + mates + sorted(others, key=lambda q: (near.get(q[0], 1e9), q[2].casefold()))


def row(i):
    return pg.Rect(301, 116 + 49 * i, 498, 48)


def chosen(g):
    rows, ties = people(g), g.net.ties
    ties.panel = max(0, min(len(rows) - 1, ties.panel))
    return rows[ties.panel] if rows else None


def reply(g, q, yes):
    """Responde a um convite ou pedido de amizade."""
    if q[1][1] == 'friend':
        g.net.ties.befriend(g, q[2], yes)
    else:
        g.net.ties.answer(g, q[1], yes)


def act(g, first):
    """Botão da esquerda (convite) ou da direita (troca) para quem está escolhido."""
    q, ties = chosen(g), g.net.ties
    if not q:
        return
    uid, ask, name = q
    if name in ties.blocks:
        if first:
            block(g)
        return
    if ask:
        reply(g, q, first)
        if not ties.asks and not ties.hails:
            ties.panel = None
    elif first and name in ties.mates or not uid:
        g.audio('dismiss')
    else:
        ties.invite(g, uid, 'group' if first else 'trade')


def whisper(g):
    q, ties = chosen(g), g.net.ties
    if q and not q[1] and q[0] and q[2] in ties.friends:
        ties.panel = None
        g.net.chat.write(g, q[2])


def bond(g):
    """Pede amizade, ou desfaz com um segundo toque."""
    q, ties = chosen(g), g.net.ties
    if not q or q[1]:
        return
    name = q[2]
    if name not in ties.friends:
        ties.befriend(g, name)
    elif ties.sure == name:
        ties.befriend(g, name, False)
    else:
        ties.sure = name
        g.audio('tick')


def challenge(g):
    q, ties = chosen(g), g.net.ties
    if q and q[0] and not q[1] and q[2] not in ties.blocks:
        ties.invite(g, q[0], 'duel')


def more(g):
    q = chosen(g)
    if q and not q[1]:
        g.net.ties.more = 'menu'
        g.audio('tick')


def block(g):
    """Bloqueia ou desbloqueia. O servidor avisa o resultado e manda a lista nova."""
    q, ties = chosen(g), g.net.ties
    ties.send('unblock' if q[2] in ties.blocks else 'block', name=q[2])
    ties.more = ''
    g.audio('tick')


def option(g, i):
    """Mais opções: bloquear, silenciar e denunciar, ou o motivo da denúncia."""
    q, ties = chosen(g), g.net.ties
    if not q:
        ties.more = ''
    elif ties.more == 'report':
        if i < len(WHY):
            ties.send('report', name=q[2], why=i)
            ties.more = ''
            g.audio('tick')
    elif i == 0:
        block(g)
    elif i == 1:
        g.net.mute(g, q[2])
        g.audio('tick')
    elif i == 2:
        ties.more = 'report'
        g.audio('tick')
    elif i == 3 and len(choices(g)) > 3:
        ties.invite(g, q[0], 'clan')
        ties.more = ''


def choices(g):
    q, ties = chosen(g), g.net.ties
    if ties.more == 'report':
        return WHY
    return ('Desbloquear' if q[2] in ties.blocks else 'Bloquear', 'Voltar a ouvir' if q[2] in g.net.muted else 'Silenciar', 'Denunciar') + (('Chamar para o clã',) if q[0] and g.net.realm.officer and q[2] not in ties.blocks else ())


def option_rect(i):
    return pg.Rect(316, 200 + 50 * i, 468, 42)


def leave(g):
    if g.net.ties.grouped:
        g.net.ties.send('part')
        g.audio('dismiss')


def pick_row(g, i):
    g.net.ties.panel, g.net.ties.sure = i, ''
    g.audio('tick')


def turn(g, i):
    g.net.ties.tab = i % 3
    pick_row(g, 0)


def key(g, k):
    ties = g.net.ties
    n = max(1, len(people(g)))
    if ties.more:
        if k in (pg.K_ESCAPE, pg.K_b):
            ties.more = ''
            g.audio('dismiss')
        elif pg.K_1 <= k <= pg.K_9:
            option(g, k - pg.K_1)
        return
    if k in (pg.K_ESCAPE, pg.K_r):
        close(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        pick_row(g, (ties.panel + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % n)
    elif k in (pg.K_TAB, pg.K_LEFT, pg.K_RIGHT):
        turn(g, ties.tab + (-1 if k == pg.K_LEFT else 1))
    elif k == pg.K_d:
        challenge(g)
    elif k == pg.K_b:
        more(g)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        act(g, True)
    elif k == pg.K_t:
        act(g, False)
    elif k == pg.K_c:
        whisper(g)
    elif k == pg.K_f:
        bond(g)
    elif k == pg.K_x:
        leave(g)


def click(g, q):
    ties = g.net.ties
    if ties.more and SHEET.collidepoint(q) and not CLOSE.collidepoint(q):
        for i in range(len(choices(g)) if chosen(g) else 0):
            if option_rect(i).collidepoint(q):
                return option(g, i)
        if BACK.collidepoint(q):
            ties.more = ''
        return
    if CLOSE.collidepoint(q) or BACK.collidepoint(q) or not SHEET.collidepoint(q):
        return close(g)
    for r, do in ((LEFT, lambda: act(g, True)), (RIGHT, lambda: act(g, False)), (TALK, lambda: whisper(g)), (BOND, lambda: bond(g)), (QUIT, lambda: leave(g)),
                  (DUEL, lambda: challenge(g)), (MORE, lambda: more(g)), *((r, lambda i=i: turn(g, i)) for i, r in enumerate(TABS))):
        if r.collidepoint(q):
            return do()
    top = ties.panel // PAGE * PAGE
    for i in range(len(people(g)[top:top + PAGE])):
        if row(i).collidepoint(q):
            pick_row(g, top + i)


def draw(g, s):
    net, ties = g.net, g.net.ties
    shade(s)
    sheet(s, *SHEET)
    heading(s, 318, 32, 'Jogadores', 'cap')
    label(s, 742, 52, f'{net.count} no Vale', 15, SOFT, 'midright')
    button(s, g, *CLOSE, '×')
    if ties.more and chosen(g):
        return extra(g, s)
    ties.more = ''
    on = sum(bool(q.uid) for q in ties.friends.values())
    for i, text in enumerate(('No Vale', f'Amigos ({on} de {len(ties.friends)})' if ties.friends else 'Amigos', 'Bloqueados')):
        tab(s, TABS[i], text, i == ties.tab, TABS[i].collidepoint(g.cursor))
    now, rows = chosen(g), people(g)
    if not rows:
        a, b = (('Ninguém bloqueado.', 'Quem você bloqueia não fala com você nem envia convites.') if ties.tab == 2 else
                ('Sua lista de amigos está vazia.', 'Escolha alguém na aba No Vale e peça amizade.') if ties.tab else
                ('Só você está no Vale agora.', 'Quando mais alguém entrar, o nome aparece aqui.'))
        label(s, 550, 270, a, 18, PAPER)
        label(s, 550, 298, b, 15, SOFT)
    top = ties.panel // PAGE * PAGE
    for i, q in enumerate(rows[top:top + PAGE]):
        person(g, s, row(i), q, top + i == ties.panel)
    if len(rows) > PAGE:
        label(s, 550, 423, f'{top // PAGE + 1} de {-(-len(rows) // PAGE)}', 13, MUTED)
    if now and now[1]:
        button(s, g, *LEFT, 'Enter    Aceitar', True)
        button(s, g, *RIGHT, 'T    Recusar')
    elif now and now[2] in ties.blocks:
        button(s, g, *LEFT, 'Enter    Desbloquear', True)
        button(s, g, *MORE, 'B    Mais opções')
    elif now:
        uid, _, name = now
        if uid:
            button(s, g, *DUEL, 'D    Desafiar para duelo')
        button(s, g, *MORE, 'B    Mais opções')
        if name in ties.mates:
            n = len(ties.near(g))
            label(s, *LEFT.center, f'Grupo perto: +{social.BONUS * n}% de XP' if n else 'XP dividida quando perto', 15, GOLD if n else MUTED)
        elif uid:
            button(s, g, *LEFT, 'Enter    Chamar para o grupo', True)
        else:
            label(s, *LEFT.center, 'Fora do Vale agora', 15, MUTED)
        if uid:
            button(s, g, *RIGHT, 'T    Pedir troca')
        if name not in ties.friends:
            label(s, *TALK.center, 'Mensagem privada é entre amigos', 13, MUTED)
            button(s, g, *BOND, 'F    Pedir amizade')
        else:
            if uid:
                button(s, g, *TALK, 'C    Mensagem privada')
            button(s, g, *BOND, 'F    Desfazer mesmo?' if ties.sure == name else 'F    Desfazer amizade')
    if ties.grouped:
        button(s, g, *QUIT, 'X    Sair do grupo')
    else:
        label(s, *QUIT.center, f'Grupos têm até {social.SIZE} jogadores', 14, MUTED)
    button(s, g, *BACK, 'Esc    Voltar')


def extra(g, s):
    q, ties = chosen(g), g.net.ties
    label(s, 550, 104, q[2], 24, GOLD, title=True)
    label(s, 550, 134, 'Por que você quer denunciar?' if ties.more == 'report' else 'O que você quer fazer?', 16, SOFT)
    label(s, 550, 160, 'As últimas falas públicas dessa pessoa vão junto.' if ties.more == 'report' else 'A outra pessoa não é avisada.', 14, MUTED)
    for i, text in enumerate(choices(g)):
        button(s, g, *option_rect(i), f'{i + 1}    {text}')
    if ties.more == 'menu':
        for i, text in enumerate(('Bloquear corta falas, mensagens, convites e a amizade.', 'Silenciar esconde as falas só para você.',
                                  'A denúncia chega a quem cuida do servidor.')):
            label(s, 550, 422 + 24 * i, text, 14, SOFT)
    button(s, g, *BACK, 'Esc    Voltar')


def person(g, s, r, q, on):
    net, ties = g.net, g.net.ties
    uid, ask, name = q
    mate, peer, friend = ties.mates.get(name), net.peers.get(uid), ties.friends.get(name)
    hot(s, r, on, r.collidepoint(g.cursor))
    known = mate if mate and uid and mate.form else friend if friend and friend.uid and friend.form else None
    form, level = (peer.form, peer.state['l']) if peer and peer.state else (known.form, known.level) if known else (None, 0)
    if form:
        s.blit(portrait(form, 38), (r.x + 12, r.y + 5))
    label(s, r.x + 62, r.y + 15, name, 18, GOLD if ask else JADE if mate else PAPER if uid else MUTED, 'midleft', True)
    if ask:
        text = ASKED[ask[1]][0].upper() + ASKED[ask[1]][1:]
    elif not uid:
        text = 'Fora do Vale agora'
    else:
        text = f'{form.capitalize()}, nível {level}' if form else 'Longe daqui'
        if friend and ties.tab:
            text = f'{friend.place}, com {form.capitalize()} nível {level}' if form else friend.place
    label(s, r.x + 62, r.y + 34, text, fit(text, 330, 14, False), SOFT if uid else MUTED, 'midleft')
    near = peer and peer.state and peer.room == '' and not g.room and peer.pos.distance_to(g.pos) <= social.CLOSE
    if ask:
        side, c = 'Amizade' if ask[1] == 'friend' else 'Convite', GOLD
    elif mate:
        side, c = 'No seu grupo', JADE
    elif friend and not ties.tab:
        side, c = 'Amigo', PAPER
    else:
        side, c = 'Perto' if near else '', SOFT
    if name in ties.blocks:
        side, c = 'Bloqueado', 'ff9a86'
    elif name in net.muted and not side:
        side, c = 'Silenciado', MUTED
    if side:
        label(s, r.right - 16, r.centery, side, 14, c, 'midright', bool(ask))
    rule(s, r.x + 14, r.bottom, r.w - 28)


# ----- no campo --------------------------------------------------------------
def visible(g):
    """Convite a mostrar no alto da tela, no formato das linhas da janela, ou None."""
    if not g.net or g.window() or g.hidden or g.bag or g.field.menu:
        return None
    ties = g.net.ties
    if ties.asks:
        return ties.asks[0][0], ties.asks[0], ties.name(ties.asks[0][0])
    return next(((0, (0, 'friend', t), n) for n, t in ties.hails.items() if g.net.t - t < RING), None)


def prompt(g, s):
    q = visible(g)
    if not q:
        return
    box(s, *PROMPT, 232)
    text = f'{q[2]} {ASKED[q[1][1]]}'
    label(s, PROMPT.centerx, 110, text, fit(text, 336, 17), PAPER, title=True)
    button(s, g, *YES, controls.of('people') + '    Responder', True)
    button(s, g, *NO, 'Recusar')


def prompt_click(g, pt):
    q = visible(g)
    if not q or not PROMPT.collidepoint(pt):
        return False
    if NO.collidepoint(pt):
        reply(g, q, False)
    elif YES.collidepoint(pt):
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
