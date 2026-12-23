"""Mundo online (F7): eventos, missões do dia, conquistas, ranking, clã e mercado."""
import pygame as pg

from vale import controls
from vale.catalog import get_catalog, type_ui_table
from vale.gameplay import economy, evolution, gear
from vale.gameplay.pokemon import PokemonInstance
from vale.net import clans, events, feats, market, social
from vale.net.realm import Field, Form
from vale.ui import focus
from vale.ui.design import (C, GOLD, INK, JADE, MUTED, PAPER, RED, SOFT, badge, box, button, card, clip, fit, heading, hot, label, meter, paragraph,
                            portrait, rule, shade, sheet, symbol, tab, width)
from vale.ui.trade import goods, lines, mons, picture

NAMES = ('Eventos', 'Missões', 'Conquistas', 'Ranking', 'Clã', 'Mercado')
SHEET = pg.Rect(90, 24, 920, 612)
CLOSE = pg.Rect(968, 32, 34, 32)
TABS = [pg.Rect(91 + 153 * i, 74, 153, 34) for i in range(len(NAMES))]
SUBS = [pg.Rect(108 + 148 * i, 118, 144, 30) for i in range(6)]
FOOT = [pg.Rect(108 + 222 * i, 580, 214, 42) for i in range(4)]
BOARDS = ('Equipe', 'Pokédex', 'Duelos', 'Chefes', 'Semana', 'Clãs')
UNITS = ('níveis somados', 'espécies', 'vitórias', 'chefes', 'selvagens nesta semana', 'pontos')
STALLS = ('mon', 'item', 'mine', 'sell')
STALL_NAMES = ('Pokémon', 'Itens', 'Meus anúncios', 'Vender')
RANKS = ('Membro', 'Oficial', 'Líder')
COLS, CELLS = 8, 24
ACTS_PER, WHO_PER = 7, 8
DETAIL = pg.Rect(700, 158, 294, 410)
FORM = pg.Rect(350, 170, 400, 0)
DONE = 'Enter    '
WARM = 'ff9a86'


def name(g):
    return NAMES[g.net.realm.panel]


def show(g, at=None):
    q = g.net.realm
    g.bag = g.hidden = False
    g.field.menu = False
    if at is None:      # abre onde há novidade
        at = NAMES.index('Missões') if q.ready() and not q.event else NAMES.index('Mercado') if q.box and not q.event else 0
    q.panel = at % len(NAMES)
    q.query, q.cheap = '', 0
    enter(g)
    g.audio('open')


def enter(g):
    """Aba nova: volta ao começo dela e pede os dados."""
    q = g.net.realm
    q.row = q.sub = q.page = 0
    q.form, q.sure, q.told = None, '', ('', True, -9.)
    q.look()


def close(g):
    g.net.realm.panel = g.net.realm.form = None
    g.audio('dismiss')


def turn(g, way):
    q = g.net.realm
    q.panel = (q.panel + way) % len(NAMES)
    enter(g)
    g.audio('tick')


def subs(g):
    return dict(Ranking=BOARDS, Mercado=STALL_NAMES).get(name(g), ())


def pick_sub(g, i):
    q = g.net.realm
    if i < len(subs(g)):
        q.sub, q.row, q.page, q.sure = i, 0, 0, ''
        q.look()
        g.audio('tick')


# ----- linhas de cada aba -----------------------------------------------------------
def wares(g):
    """O que dá para vender: ('mon', uid) ou (grupo, chave, nome, quantidade), sem as moedas."""
    return [('mon', u) for u in mons(g)] + [q for q in goods(g) if q[:2] != ('pack', str(economy.COIN_IDX))]


def rows(g):
    q, at = g.net.realm, name(g)
    if at == 'Missões':
        return q.jobs + ['all'] if q.jobs else []
    if at == 'Conquistas':
        # Prêmios esperando primeiro, depois as em andamento e, no fim, as recebidas.
        def order(a):
            have, ok = q.acts.get(a[0], (0, False))
            return ok, have < a[4]
        return sorted(feats.ACTS, key=order)
    if at == 'Clã':
        return q.clan['who'] if q.clan else []
    if at == 'Mercado':
        return wares(g) if STALLS[q.sub] == 'sell' else q.stall['lots'] if q.stall and q.stall['tab'] == STALLS[q.sub] else []
    return []


def chosen(g):
    items, q = rows(g), g.net.realm
    q.row = max(0, min(len(items) - 1, q.row))
    return items[q.row] if items else None


def selling(g):
    return name(g) == 'Mercado' and STALLS[g.net.realm.sub] == 'sell'


def per(g):
    return CELLS if selling(g) else dict(Conquistas=ACTS_PER, Clã=WHO_PER).get(name(g), 6)


def rect(g, i):
    """Lugar da linha `i` da página."""
    at = name(g)
    if selling(g):
        return pg.Rect(108 + 73 * (i % COLS), 158 + 84 * (i // COLS), 69, 80)
    if at == 'Missões':
        return pg.Rect(108, 128 + 92 * i, 884, 84)
    if at == 'Conquistas':
        return pg.Rect(108, 120 + 62 * i, 884, 60)
    if at == 'Clã':
        return pg.Rect(108, 226 + 41 * i, 884, 40)
    return pg.Rect(108, 158 + 66 * i, 580, 64)


# ----- ações -------------------------------------------------------------------------------
def sure(g, what):
    """Segundo toque para o que não volta."""
    q = g.net.realm
    if q.sure == what:
        q.sure = ''
        return True
    q.sure = what
    g.audio('tick')
    return False


def go(g):
    """Marca no mapa o lugar do evento."""
    from vale.ui import atlas
    from vale.world import vale
    e = g.net.realm.event
    if not e or g.room or not vale.here(g.pos):
        return g.audio('dismiss')
    g.trip = atlas.trip(e['s'].capitalize(), g.pos, vale.V(e['p']))
    close(g)
    g.msg(f"Destino: {e['where']}   •   Siga a seta dourada")


def claim(g):
    q, now = g.net.realm, chosen(g)
    if now == 'all':
        if not q.all and all(j[5] for j in q.jobs):
            return q.deal(g, 'feat', 'all')
    elif now and name(g) == 'Missões' and now[3] >= now[2] and not now[5]:
        return q.deal(g, 'feat', 'job', i=q.row)
    elif now and name(g) == 'Conquistas':
        have, ok = q.acts.get(now[0], (0, False))
        if have >= now[4] and not ok:
            return q.deal(g, 'feat', 'act', id=now[0])
    g.audio('dismiss')


def wear_title(g):
    q, now = g.net.realm, chosen(g)
    if now and now[6] and q.acts.get(now[0], (0, False))[1]:
        q.ask('feat', 'title', id='' if q.title == now[6] else now[0])
        g.audio('tick')


def found(g):
    def done(v):
        g.net.realm.deal(g, 'clan', 'make', name=v['name'], tag=v['tag'], color=v['color'])
    g.net.realm.form = Form('Fundar um clã', [Field('name', 'Nome, de 2 a 14 letras', 14), Field('tag', 'Sigla, de 2 a 4 letras ou números', 4)],
                            f'Fundar por {clans.COST}', done, lambda v: 'A sigla aparece ao lado do seu nome.', 0)


def donate(g):
    def done(v):
        if v['n']:
            g.net.realm.deal(g, 'clan', 'give', n=min(v['n'], clans.GIFT))
    g.net.realm.form = Form('Doar ao clã', [Field('n', 'Moedas', 7, True)], 'Doar', done,
                            lambda v: f'Você tem {economy.coins(g.progress)}. Cada moeda vale 1 ponto.')


def memo(g):
    q = g.net.realm
    if q.officer:
        q.form = Form('Recado do clã', [Field('text', 'Todos os membros veem', 80, text=q.clan['note'])], 'Guardar', lambda v: q.ask('clan', 'note', text=v['text']))


def manage(g, what):
    """Cargo ou saída de um membro."""
    q, now = g.net.realm, chosen(g)
    if not now or now[0] == g.net.name or now[1] >= q.rank or not q.officer or what != 'kick' and q.rank < clans.LEADER:
        return g.audio('dismiss')
    if what == 'up' and now[1] == clans.OFFICER or what == 'kick':
        if not sure(g, what + now[0]):
            return
    q.ask('clan', 'kick' if what == 'kick' else 'rank', name=now[0], **({} if what == 'kick' else dict(up=what == 'up')))
    g.audio('tick')


def quit_clan(g):
    if sure(g, 'quit'):
        g.net.realm.ask('clan', 'quit')
        g.audio('dismiss')


def search(g):
    q = g.net.realm

    def done(v):
        q.query, q.page, q.row = v['q'], 0, 0
        q.look()
    q.form = Form('Procurar no Mercado', [Field('q', 'Espécie, apelido ou item', 20, text=q.query)], 'Procurar', done, lambda v: 'Deixe vazio para ver tudo.')


def order(g):
    q = g.net.realm
    q.cheap, q.page, q.row = 1 - q.cheap, 0, 0
    q.look()
    g.audio('tick')


def take(g):
    if g.net.realm.stall and g.net.realm.stall['box']:
        g.net.realm.deal(g, 'market', 'take')


def buy(g):
    q, lot = g.net.realm, chosen(g)
    if not lot:
        return
    if lot.by == g.net.name:
        if sure(g, f'drop{lot.id}'):
            q.deal(g, 'market', 'drop', id=lot.id)
    elif economy.coins(g.progress) < lot.price:
        q.say('Faltam moedas na mochila.', False)
        g.audio('dismiss')
    elif sure(g, f'buy{lot.id}'):
        q.deal(g, 'market', 'buy', id=lot.id, price=lot.price)


def sell(g):
    q, now = g.net.realm, chosen(g)
    if not now:
        return
    if g.active or g.attempt or g.swapping:
        q.say('Termine o que está fazendo antes.', False)
        return g.audio('dismiss')
    many = now[0] != 'mon'
    least = 1 if many else market.floor(g.progress.instances[now[1]].to_dict())

    def done(v):
        n = v.get('n', 1)
        if not v['price'] or not n:
            return q.say('Digite o preço e a quantidade.', False)
        if v['price'] < least:
            return q.say(f'Um Shiny vale pelo menos {least} moedas.', False)
        offer = social.empty()
        if many:
            offer[now[0]][now[1]] = min(n, now[3], social.HEAP)
        else:
            offer['mon'].append(now[1])
        q.deal(g, 'market', 'sell', o=offer, price=min(v['price'], market.TOP))
    title = 'Vender ' + (now[2] if many else g.progress.name(now[1]))
    fields = [Field('n', f'Quantidade, até {now[3]}', 5, True, '1')] if many else []
    q.form = Form(title, fields + [Field('price', 'Preço total, em moedas' if least == 1 else f'Preço, a partir de {least} moedas', 7, True)], 'Anunciar', done,
                  lambda v: f"Você recebe {max(1, v['price'] - int(v['price'] * market.FEE)) if v['price'] else 0} depois da taxa de {round(market.FEE * 100)}%.")


def leaf(g, way):
    """Página seguinte ou anterior."""
    q = g.net.realm
    if name(g) == 'Mercado' and not selling(g):
        if q.stall and 0 <= q.page + way < q.stall['pages']:
            q.page, q.row = q.page + way, 0
            q.look()
            g.audio('tick')
        return
    n = len(rows(g))
    if n > per(g):
        q.row = max(0, min(n - 1, (q.row // per(g) + way) * per(g)))
        g.audio('tick')


def buttons(g):
    """Botões da aba: (lugar, texto, em destaque, ação, teclas). Desenho, teclas e cliques usam a mesma lista."""
    q, at, now = g.net.realm, name(g), chosen(g)
    enter_, out = (pg.K_RETURN, pg.K_KP_ENTER), []
    if at == 'Eventos' and q.event:
        out.append((FOOT[0], DONE + 'Marcar no mapa', True, go, enter_))
    elif at == 'Missões' and now:
        good = not q.all and all(j[5] for j in q.jobs) if now == 'all' else now[3] >= now[2] and not now[5]
        if good:
            out.append((FOOT[0], DONE + 'Receber', True, claim, enter_))
    elif at == 'Conquistas' and now:
        have, ok = q.acts.get(now[0], (0, False))
        if ok and now[6]:
            out.append((FOOT[0], 'T    ' + ('Tirar título' if q.title == now[6] else 'Usar título'), True, wear_title, (pg.K_t,)))
        elif have >= now[4] and not ok:
            out.append((FOOT[0], DONE + 'Receber', True, claim, enter_))
    elif at == 'Clã' and not q.clan:
        out.append((pg.Rect(440, 440, 220, 42), DONE + 'Fundar um clã', True, found, enter_))
    elif at == 'Clã':
        out.append((pg.Rect(782, 164, 100, 32), 'D    Doar', True, donate, (pg.K_d,)))
        if q.officer:
            out.append((pg.Rect(890, 164, 102, 32), 'C    Recado', False, memo, (pg.K_c,)))
        if now and now[0] == g.net.name:
            out.append((FOOT[0], 'X    ' + ('Sair mesmo?' if q.sure == 'quit' else 'Sair do clã'), False, quit_clan, (pg.K_x,)))
        elif now and q.officer and now[1] < q.rank:
            if q.rank == clans.LEADER:
                up = 'Passar a liderança' if now[1] else 'Tornar oficial'
                out.append((FOOT[0], 'P    ' + ('Tem certeza?' if q.sure == 'up' + now[0] else up), False, lambda g: manage(g, 'up'), (pg.K_p,)))
                if now[1]:
                    out.append((FOOT[1], 'B    Tirar o cargo', False, lambda g: manage(g, 'down'), (pg.K_b,)))
            out.append((FOOT[2], 'X    ' + ('Tem certeza?' if q.sure == 'kick' + now[0] else 'Tirar do clã'), False, lambda g: manage(g, 'kick'), (pg.K_x,)))
    elif at == 'Mercado':
        if selling(g):
            if now:
                out.append((FOOT[0], DONE + 'Pôr à venda', True, sell, enter_))
        else:
            if now:
                own, again = now.by == g.net.name, q.sure in (f'buy{now.id}', f'drop{now.id}')
                text = 'Confirmar' if again else 'Retirar anúncio' if own else 'Comprar'
                out.append((FOOT[0], DONE + text, True, buy, enter_))
            if STALLS[q.sub] != 'mine':
                out.append((FOOT[1], 'F    ' + (f'Busca: {q.query}' if q.query else 'Procurar'), False, search, (pg.K_f,)))
                out.append((FOOT[2], 'O    ' + ('Mais baratos' if q.cheap else 'Mais novos'), False, order, (pg.K_o,)))
            if q.stall and q.stall['box']:
                out.append((pg.Rect(700, 118, 292, 30), 'R    Receber entregas', True, take, (pg.K_r,)))
    out.append((FOOT[3], 'Esc    Voltar', False, close, (pg.K_ESCAPE, pg.K_F7)))
    return out


# ----- teclas e cliques --------------------------------------------------------------------------
def form_rects(form):
    """(janela, campos, cores, confirmar, cancelar)"""
    n, extra = len(form.fields), 52 if form.color is not None else 0
    r = pg.Rect(FORM.x, 0, FORM.w, 170 + 66 * n + extra)
    r.centery = 330
    fields = [pg.Rect(r.x + 24, r.y + 78 + 66 * i, r.w - 48, 36) for i in range(n)]
    dots = [pg.Rect(r.x + 24 + 44 * i, r.y + 62 + 66 * n, 38, 30) for i in range(len(clans.COLORS))] if extra else []
    return r, fields, dots, pg.Rect(r.x + 24, r.bottom - 56, 172, 40), pg.Rect(r.x + 204, r.bottom - 56, 172, 40)


def confirm(g):
    q = g.net.realm
    form, q.form = q.form, None
    g.audio('tick')
    form.done(form.values)


def form_key(g, k):
    q = g.net.realm
    form = q.form
    n = len(form.fields)
    if k == pg.K_ESCAPE:
        q.form = None
        g.audio('dismiss')
    elif k == pg.K_BACKSPACE:
        form.fields[form.at].text = form.fields[form.at].text[:-1]
    elif k in (pg.K_TAB, pg.K_DOWN, pg.K_UP):
        form.at = (form.at + (-1 if k == pg.K_UP else 1)) % n
    elif k in (pg.K_LEFT, pg.K_RIGHT) and form.color is not None:
        form.color = (form.color + (1 if k == pg.K_RIGHT else -1)) % len(clans.COLORS)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        if form.at < n - 1:
            form.at += 1
        else:
            confirm(g)


def key(g, k):
    q = g.net.realm
    if q.form:
        return form_key(g, k)
    for _, _, _, do, ks in buttons(g):
        if k in ks:
            return do(g)
    n = len(rows(g))
    step = COLS if selling(g) else 1
    if k == pg.K_TAB:
        turn(g, 1)
    elif pg.K_1 <= k <= pg.K_9:
        pick_sub(g, k - pg.K_1)
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        way = 1 if k in (pg.K_DOWN, pg.K_s) else -1
        if n:
            q.row = (q.row + way) % n if step == 1 else max(0, min(n - 1, q.row + way * step))
            q.sure = ''
            g.audio('tick')
    elif k in (pg.K_LEFT, pg.K_a, pg.K_RIGHT, pg.K_d):
        way = 1 if k in (pg.K_RIGHT, pg.K_d) else -1
        if selling(g):
            q.row = max(0, min(n - 1, q.row + way))
            g.audio('tick')
        elif name(g) == 'Mercado':
            leaf(g, way)
        elif name(g) == 'Ranking':
            pick_sub(g, (q.sub + way) % len(BOARDS))
        else:
            turn(g, way)


def click(g, pt):
    q = g.net.realm
    if q.form:
        r, fields, dots, yes, no = form_rects(q.form)
        for i, f in enumerate(fields):
            if f.collidepoint(pt):
                q.form.at = i
        for i, d in enumerate(dots):
            if d.collidepoint(pt):
                q.form.color = i
        if yes.collidepoint(pt):
            confirm(g)
        elif no.collidepoint(pt) or not r.collidepoint(pt):
            form_key(g, pg.K_ESCAPE)
        return
    if CLOSE.collidepoint(pt) or not SHEET.collidepoint(pt):
        return close(g)
    for r, _, _, do, _ in buttons(g):
        if r.collidepoint(pt):
            return do(g)
    for i, r in enumerate(TABS):
        if r.collidepoint(pt):
            return turn(g, i - q.panel)
    for i in range(len(subs(g))):
        if SUBS[i].collidepoint(pt):
            return pick_sub(g, i)
    for r, way in zip(pager(g), (-1, 1)):
        if r.collidepoint(pt):
            return leaf(g, way)
    top = q.row // per(g) * per(g)
    for i in range(len(rows(g)[top:top + per(g)])):
        if rect(g, i).collidepoint(pt):
            q.row, q.sure = top + i, ''
            return g.audio('tick')


def pages(g):
    """(página, total)"""
    q = g.net.realm
    if name(g) == 'Mercado' and not selling(g):
        return q.page, q.stall['pages'] if q.stall else 1
    return q.row // per(g), max(1, -(-len(rows(g)) // per(g)))


def pager(g):
    if pages(g)[1] < 2:
        return ()
    y = dict(Clã=200, Conquistas=556).get(name(g), 554)
    x = 932 if name(g) == 'Clã' else 550 if name(g) == 'Conquistas' else 398
    return pg.Rect(x - 60, y, 28, 24), pg.Rect(x + 32, y, 28, 24)


# ----- desenho ---------------------------------------------------------------------------------------
def draw(g, s):
    q = g.net.realm
    shade(s)
    sheet(s, *SHEET)
    heading(s, 108, 28, 'Mundo online', 'map')
    label(s, 952, 48, f'{economy.coins(g.progress)} moedas', 17, GOLD, 'midright', True)
    button(s, g, *CLOSE, '×')
    news = {'Eventos': bool(q.event), 'Mercado': q.box, 'Missões': any(j[3] >= j[2] and not j[5] for j in q.jobs),
            'Conquistas': any(have >= feats.ACT[k][4] and not ok for k, (have, ok) in q.acts.items())}
    for i, text in enumerate(NAMES):
        tab(s, TABS[i], text, i == q.panel, TABS[i].collidepoint(g.cursor))
        if news.get(text):
            pg.draw.circle(s, C(RED), (TABS[i].centerx + width(text, 16, True) // 2 + 12, TABS[i].centery - 5), 4)
    for i, text in enumerate(subs(g)):
        tab(s, SUBS[i], text, i == q.sub, SUBS[i].collidepoint(g.cursor))
    dict(Eventos=draw_events, Missões=draw_jobs, Conquistas=draw_acts, Ranking=draw_board, Clã=draw_clan, Mercado=draw_market)[name(g)](g, s)
    for r, text, on, _, _ in buttons(g):
        button(s, g, *r, text, on)
    turns = pager(g)
    if turns:
        at, n = pages(g)
        button(s, g, *turns[0], '<')
        button(s, g, *turns[1], '>')
        label(s, (turns[0].right + turns[1].x) // 2, turns[0].centery, f'{at + 1} de {n}', 14, SOFT)
    text, good, when = q.told
    if q.queue:
        text, good, when = 'Falando com o servidor…', True, g.net.t
    if text and g.net.t - when < 5:
        w = width(text, 16, True) + 40
        card(s, 550 - w // 2, 536, w, 34, INK, 0, 244, JADE if good else WARM)
        label(s, 550, 552, text, 16, PAPER if good else WARM, title=True)
    if q.form:
        draw_form(g, s)


def draw_form(g, s):
    form = g.net.realm.form
    r, fields, dots, yes, no = form_rects(form)
    shade(s, 150)
    sheet(s, *r)
    label(s, r.x + 24, r.y + 28, clip(form.title, r.w - 48, 21, True), 21, PAPER, 'midleft', True)
    for i, (q, f) in enumerate(zip(form.fields, fields)):
        label(s, f.x, f.y - 12, q.title, 14, SOFT, 'midleft')
        card(s, *f, '101114', 0, 235, GOLD if i == form.at else '4a4f58')
        focus.mark(f)
        if i == form.at:
            focus.typing(f)
        text = q.text + ('|' if i == form.at and g.net.t % 1 < .55 else '')
        while width(text, 17) > f.w - 24:
            text = text[1:]
        label(s, f.x + 12, f.centery, text, 17, PAPER, 'midleft')
    for i, d in enumerate(dots):
        card(s, *d, clans.COLORS[i])
        focus.mark(d)
        if i == form.color:
            pg.draw.rect(s, C(PAPER), d.inflate(6, 6), 2)
    hint = form.hint(form.values)
    label(s, r.centerx, yes.y - 18, hint, fit(hint, r.w - 40, 14, False), MUTED)
    button(s, g, *yes, DONE + form.action, True)
    button(s, g, *no, 'Esc    Cancelar')


def clock(seconds):
    seconds = max(0, round(seconds))
    return f'{seconds // 60}:{seconds % 60:02}'


def draw_events(g, s):
    q = g.net.realm
    e = q.event
    if e:
        card(s, 108, 128, 884, 200, '000000', 0, 90, RED if e['k'] == 'on' else GOLD)
        s.blit(portrait(e['s'], 168), (124, 144))
        boss, x = e['e'] == 'boss', 316
        label(s, x, 158, 'Chefe do mundo' if boss else 'Invasão', 16, RED if e['k'] == 'on' else GOLD, 'midleft', True)
        label(s, x, 190, e['s'].capitalize(), 34, PAPER, 'midleft', True)
        label(s, x, 224, e['where'], 18, SOFT, 'midleft')
        label(s, 972, 160, 'Começa em' if e['k'] == 'soon' else 'Vai embora em', 14, MUTED, 'midright')
        label(s, 972, 190, clock(q.left), 34, GOLD, 'midright', True)
        if boss:
            paragraph(s, x, 262, 'Tem muita vida e enfrenta todos juntos. Quem tirar pelo menos 2% dela leva o prêmio. Não pode ser capturado.', 640, 16)
        else:
            label(s, x, 262, f"{e['n']} de {e['goal']} vencidos por todos", 16, PAPER, 'midleft', True)
            meter(s, x, 278, 640, 12, e['n'] / e['goal'], GOLD)
            label(s, x, 308, 'Vencer ou capturar conta. Quem ajudar leva o prêmio.', 15, SOFT, 'midleft')
    else:
        card(s, 108, 128, 884, 200, '000000', 0, 90, (255, 255, 255, 30))
        symbol(s, 'map', 200, 226, 90)
        label(s, 316, 180, 'Tudo calmo no Vale', 28, PAPER, 'midleft', True)
        label(s, 316, 222, f'Próximo evento em {clock(q.left)}', 18, GOLD, 'midleft', True)
        label(s, 316, 256, f'Um aviso aparece na tela {round(events.SOON)} segundos antes.', 16, SOFT, 'midleft')
    label(s, 108, 356, 'Prêmios', 20, PAPER, 'midleft', True)
    rule(s, 108, 374, 884)
    for i, (title, text) in enumerate((
            ('Todos que ajudaram', '500 moedas, 2 ou 3 Great Balls e 2 Poções'),
            ('Os três que mais ajudaram', '900, 750 e 650 moedas'),
            ('Chefes', 'Chance de uma pedra de evolução, maior para quem mais ajudou'),
            ('Clã', 'Pontos para o clã de cada um'))):
        label(s, 108, 400 + 32 * i, title, 16, GOLD, 'midleft', True)
        label(s, 360, 400 + 32 * i, text, 16, SOFT, 'midleft')
    if q.news and g.net.t - q.news[2] < 600:
        label(s, 108, 546, 'Último: ' + ' '.join(q.news[:2]), fit('Último: ' + ' '.join(q.news[:2]), 880, 15, False), MUTED, 'midleft')


def job_text(q):
    kind, what, n = q[:3]
    if kind == 'beat':
        return f'Vença {n} selvagens', 'Qualquer lugar do Vale vale'
    if kind == 'foe':
        return f'Vença {n} {what.capitalize()}', 'Veja onde aparece na Pokédex'
    if kind == 'type':
        return f'Vença {n} selvagens do tipo {type_ui_table().get(what, (what.capitalize(),))[0]}', 'Tipos duplos também contam'
    return f'Capture {n} Pokémon', 'Qualquer espécie'


GIFTS = ('3 Pokébolas', '2 Poções', '3 Frutas')


def draw_jobs(g, s):
    q = g.net.realm
    now = chosen(g)
    for i, j in enumerate(rows(g)):
        r = rect(g, i)
        card(s, *r, '000000', 0, 80, (255, 255, 255, 26))
        hot(s, r, j is now, r.collidepoint(g.cursor))
        if j == 'all':
            done = sum(k[5] for k in q.jobs)
            title, text, have, n, ok = 'Dia completo', 'Receba as três missões', done, len(q.jobs), q.all
            gift = f'{400 + 50 * min(7, q.streak + (not q.all))} moedas e 3 Great Balls'
            symbol(s, 'sun', r.x + 42, r.centery, 40)
        else:
            (title, text), have, n, ok = job_text(j), j[3], j[2], j[5]
            gift = f'{j[4]} moedas e {GIFTS[i]}'
            if j[0] == 'foe':
                s.blit(portrait(j[1], 60), (r.x + 12, r.y + 12))
            else:
                symbol(s, 'pokedex' if j[0] == 'catch' else 'claw', r.x + 42, r.centery, 40)
        label(s, r.x + 88, r.y + 24, title, 20, MUTED if ok else PAPER, 'midleft', True)
        label(s, r.x + 88, r.y + 46, text, 15, MUTED if ok else SOFT, 'midleft')
        meter(s, r.x + 88, r.y + 62, 420, 8, have / n, JADE if have >= n else GOLD)
        label(s, r.x + 520, r.y + 65, f'{have} de {n}', 15, PAPER, 'midleft', True)
        label(s, r.right - 18, r.y + 28, gift, 16, MUTED if ok else GOLD, 'midright', True)
        side, c = ('Recebido', JADE) if ok else ('Pronto para receber', PAPER) if have >= n else ('', MUTED)
        label(s, r.right - 18, r.y + 56, side, 15, c, 'midright')
    streak = f'{q.streak} dias seguidos completos. ' if q.streak > 1 else ''
    label(s, 108, 516, streak + 'A cada 7 dias seguidos vem uma pedra de evolução. As missões mudam à meia-noite do servidor.', 15, SOFT, 'midleft')
    label(s, 108, 542, 'Cada missão recebida também dá 100 pontos ao seu clã.', 15, MUTED, 'midleft')


SIGNS = dict(beat='claw', dex='pokedex', level='goals', badge='cap', duel='claw', boss='map', swarm='map', trade='bag', sale='bag', job='jobs')


def draw_acts(g, s):
    q, items, now = g.net.realm, rows(g), chosen(g)
    top = q.row // ACTS_PER * ACTS_PER
    for i, a in enumerate(items[top:top + ACTS_PER]):
        r = rect(g, i)
        have, ok = q.acts.get(a[0], (0, False))
        hot(s, r, a is now, r.collidepoint(g.cursor))
        if ok:
            symbol(s, 'check', r.x + 30, r.centery, 24, JADE)
        elif a[3] == 'catch':
            badge(s, r.x + 30, r.centery, 11)
        else:
            symbol(s, SIGNS[a[3]], r.x + 30, r.centery, 26)
        label(s, r.x + 62, r.y + 20, a[1], 18, MUTED if ok else PAPER, 'midleft', True)
        label(s, r.x + 62, r.y + 41, a[2], 15, MUTED if ok else SOFT, 'midleft')
        if a[6]:
            label(s, r.x + 400, r.centery, f'Título: {a[6]}', 15, JADE if q.title == a[6] else GOLD if ok else SOFT, 'midleft')
        if ok:
            label(s, r.right - 16, r.centery, 'Título em uso' if a[6] and q.title == a[6] else 'Concluída', 15, JADE, 'midright')
        else:
            label(s, r.right - 16, r.y + 20, f'{a[5]} moedas', 16, GOLD, 'midright', True)
            meter(s, r.right - 156, r.y + 38, 140, 7, have / a[4], JADE if have >= a[4] else GOLD)
            label(s, r.right - 166, r.y + 41, f'{have} de {a[4]}', 14, PAPER, 'midright')
        rule(s, r.x + 12, r.bottom, r.w - 24)


def draw_board(g, s):
    q = g.net.realm
    if not q.board or q.board[0] != feats.BOARDS[q.sub]:
        label(s, 550, 330, 'Falando com o servidor…', 17, MUTED)
        return
    _, who, at, mine = q.board
    if not who:
        label(s, 550, 320, 'Ninguém aqui ainda.', 20, PAPER, title=True)
    for i, (who_, n, extra, level) in enumerate(who):
        r = pg.Rect(108, 158 + 38 * i, 884, 37)
        own = i == at - 1
        hot(s, r, own)
        label(s, r.x + 32, r.centery, i + 1, 20, GOLD if i < 3 else MUTED, title=True)
        x = r.x + 64
        if q.sub == 5:
            label(s, x, r.centery, f'[{extra}]', 17, SOFT, 'midleft', True)
            label(s, x + 66, r.centery, who_, 18, GOLD if own else PAPER, 'midleft', True)
            label(s, r.x + 480, r.centery, f'Nível {level}', 16, SOFT, 'midleft')
        else:
            from vale.actors.actors import RIGS
            if extra in RIGS:
                s.blit(portrait(extra, 32), (x, r.y + 2))
            label(s, x + 48, r.centery, who_, 18, GOLD if own else PAPER, 'midleft', True)
        label(s, r.right - 18, r.centery, f'{n}', 18, PAPER, 'midright', True)
        rule(s, r.x + 12, r.bottom, r.w - 24)
    what = UNITS[q.sub]
    text = f'Você está em {at}º, com {mine} {what}.' if at else 'Você ainda não aparece nesta lista.'
    if q.sub == 5:
        text = f'Seu clã está em {at}º, com {mine} pontos.' if at else 'Você não está em um clã.'
    label(s, 108, 601, text, 17, GOLD if at else SOFT, 'midleft', True)


def draw_clan(g, s):
    q = g.net.realm
    c = q.clan
    if not c:
        symbol(s, 'cap', 550, 180, 80)
        label(s, 550, 250, 'Você não está em um clã', 26, PAPER, title=True)
        for i, text in enumerate(('Um clã tem conversa própria, nível, cargos e uma sigla ao lado do nome.',
                                  'Cada nível dá mais 1% de experiência nas vitórias e abre mais 2 vagas.',
                                  'Para entrar em um, peça um convite ao líder ou a um oficial.')):
            label(s, 550, 292 + 28 * i, text, 17, SOFT)
        have = economy.coins(g.progress)
        label(s, 550, 408, f'Fundar custa {clans.COST} moedas. Você tem {have}.', 16, GOLD if have >= clans.COST else WARM)
        return
    n = clans.level(c['xp'])
    label(s, 108, 138, f"[{c['tag']}]", 28, clans.COLORS[c['color']], 'midleft', True)
    label(s, 120 + width(f"[{c['tag']}]", 28, True), 138, c['name'], 28, PAPER, 'midleft', True)
    note = c['note'] or ('Escreva um recado para o clã.' if q.officer else 'Sem recado por enquanto.')
    label(s, 108, 172, note, fit(note, 660, 16, False), SOFT, 'midleft')
    last = n >= clans.TOP
    label(s, 992, 134, f'Nível {n}', 20, GOLD, 'midright', True)
    if not last:
        lo, hi = clans.step(n), clans.step(n + 1)
        meter(s, 700, 130, 200, 10, (c['xp'] - lo) / (hi - lo), GOLD)
        label(s, 690, 135, f"{c['xp']} de {hi} pontos", 14, SOFT, 'midright')
    on = sum(bool(m[2]) for m in c['who'])
    label(s, 108, 206, f"Membros: {len(c['who'])} de {clans.seats(c)}, {on} no Vale. Bônus do clã: +{n}% de XP", 15, PAPER, 'midleft', True)
    rule(s, 108, 222, 884)
    now, top = chosen(g), q.row // WHO_PER * WHO_PER
    for i, m in enumerate(c['who'][top:top + WHO_PER]):
        r = rect(g, i)
        who, rank, uid, given = m
        hot(s, r, m is now, r.collidepoint(g.cursor))
        pg.draw.circle(s, C(JADE if uid else '5a5f68'), (r.x + 18, r.centery), 5)
        label(s, r.x + 36, r.centery, who, 18, GOLD if who == g.net.name else PAPER if uid else MUTED, 'midleft', True)
        label(s, r.x + 260, r.centery, RANKS[rank], 16, GOLD if rank == clans.LEADER else PAPER if rank else SOFT, 'midleft')
        label(s, r.x + 420, r.centery, 'No Vale' if uid else 'Fora do Vale agora', 15, SOFT if uid else MUTED, 'midleft')
        label(s, r.right - 16, r.centery, f'Doou {given}' if given else 'Sem doações', 15, SOFT if given else MUTED, 'midright')
        rule(s, r.x + 12, r.bottom, r.w - 24)
    if on < 2:
        text = f"{controls.of('people')} abre a lista de jogadores. Em Mais opções você chama alguém para o clã."
        label(s, 108, 563, text, 14, MUTED, 'midleft')


def ware(s, r, goods_, n=48):
    """Desenho e nome do que está à venda. Devolve (nome, detalhe, cor)."""
    if goods_['mon']:
        inst = PokemonInstance.from_dict(goods_['mon'][0])
        level, _, _, form, *_ = inst.compute(lines())
        s.blit(portrait(form, n, inst.shiny), portrait(form, n, inst.shiny).get_rect(center=r.center))
        kind = f'{form.capitalize()}, ' if inst.nickname else ''
        return inst.nickname or form.capitalize(), f"{kind}nível {level}, potencial {inst.iv_pct}%{', shiny' if inst.shiny else ''}", GOLD if inst.shiny else PAPER
    part = 'pack' if goods_['pack'] else 'stones'
    k, count = next(iter(goods_[part].items()))
    im = picture(part, k, n * 3 // 4)
    s.blit(im, im.get_rect(center=r.center))
    title = get_catalog().items[int(k)]['name'] if part == 'pack' else evolution.STONES[k]['name']
    return title, f'{count} ' + ('unidade' if count == 1 else 'unidades'), PAPER


def draw_market(g, s):
    q, now = g.net.realm, chosen(g)
    if selling(g):
        return draw_sell(g, s, now)
    if not q.stall or q.stall['tab'] != STALLS[q.sub]:
        label(s, 398, 340, 'Falando com o servidor…', 17, MUTED)
        return
    if not q.stall['lots']:
        a, b = (('Você não tem anúncios.', 'Escolha Vender para criar o primeiro.') if q.sub == 2 else
                ('Nada encontrado.', 'Tente outro nome.') if q.query else ('Nenhum anúncio aqui agora.', 'Escolha Vender para criar o primeiro.'))
        label(s, 398, 310, a, 20, PAPER, title=True)
        label(s, 398, 340, b, 16, SOFT)
    for i, lot in enumerate(q.stall['lots']):
        r = rect(g, i)
        hot(s, r, lot is now, r.collidepoint(g.cursor))
        title, text, c = ware(s, pg.Rect(r.x + 10, r.y + 6, 52, 52), lot.goods)
        label(s, r.x + 76, r.y + 21, title, fit(title, 270, 18), c, 'midleft', True)
        label(s, r.x + 76, r.y + 43, text, fit(text, 300, 15, False), SOFT, 'midleft')
        label(s, r.right - 14, r.y + 21, f'{lot.price}', 19, GOLD if economy.coins(g.progress) >= lot.price or lot.by == g.net.name else WARM, 'midright', True)
        label(s, r.right - 14, r.y + 43, 'Seu anúncio' if lot.by == g.net.name else lot.by, 14, MUTED, 'midright')
        rule(s, r.x + 12, r.bottom, r.w - 24)
    side(g, s, now)


def side(g, s, lot):
    """Detalhes do anúncio escolhido e entregas."""
    q, r = g.net.realm, DETAIL
    card(s, *r, '000000', 0, 90, (255, 255, 255, 30))
    y = r.y + 20
    if q.stall['box']:
        label(s, r.x + 16, y, 'Entregas esperando', 16, GOLD, 'midleft', True)
        y = paragraph(s, r.x + 16, y + 24, clip(q.stall['box'], 500, 15), r.w - 32, 15) + 14
        rule(s, r.x + 16, y - 14, r.w - 32)
    if not lot:
        paragraph(s, r.x + 16, y + 8, f'Cada pessoa pode ter {market.LOTS} anúncios por {market.LAST // 86400} dias. O dinheiro das vendas fica em Entregas, mesmo com você fora do Vale.', r.w - 32, 15)
        return
    if lot.goods['mon']:
        inst = PokemonInstance.from_dict(lot.goods['mon'][0])
        level, _, _, form, *_ = inst.compute(lines())
        im = portrait(form, 120, inst.shiny)
        s.blit(im, im.get_rect(midtop=(r.centerx, y - 6)))
        y += 130
        for title, value in (('Espécie', form.capitalize()), ('Nível', level), ('Natureza', inst.nature), ('Potencial', f'{inst.iv_pct}%'), *carried(inst)):
            label(s, r.x + 16, y, title, 15, MUTED, 'midleft')
            label(s, r.right - 16, y, value, 16, PAPER, 'midright', True)
            y += 24
    else:
        im_r = pg.Rect(r.centerx - 45, y, 90, 90)
        _, text, _ = ware(s, im_r, lot.goods, 90)
        y += 112
        label(s, r.centerx, y, text, 17, PAPER, title=True)
        y += 28
        part = 'pack' if lot.goods['pack'] else 'stones'
        n = next(iter(lot.goods[part].values()))
        if n > 1:
            label(s, r.centerx, y, f'{lot.price / n:.0f} moedas cada', 15, SOFT)
    foot = r.bottom - 50
    label(s, r.x + 16, foot, 'Preço', 16, MUTED, 'midleft')
    label(s, r.right - 16, foot, f'{lot.price} moedas', 20, GOLD, 'midright', True)
    label(s, r.x + 16, foot + 28, f'Sai do Mercado em {lot.hours} h' if lot.hours else 'Sai do Mercado em menos de 1 h', 14, MUTED, 'midleft')


def carried(inst):
    return (('Item', gear.name(inst.held)),) if inst.held else ()


def draw_sell(g, s, now):
    q, pr, items = g.net.realm, g.progress, rows(g)
    if not items:
        label(s, 398, 320, 'Nada para vender agora.', 20, PAPER, title=True)
        label(s, 398, 350, 'O primeiro parceiro e o que está em campo não podem ser vendidos.', 15, SOFT)
    top = q.row // CELLS * CELLS
    for i, it in enumerate(items[top:top + CELLS]):
        r, on = rect(g, i), top + i == q.row
        focus.mark(r)
        card(s, *r, '000000', 0, 120, (255, 255, 255, 30))
        if it[0] == 'mon':
            inst = pr.instances[it[1]]
            level, _, _, form, *_ = inst.compute(lines())
            im = portrait(form, 56, inst.shiny)
            s.blit(im, im.get_rect(midtop=(r.centerx, r.y + 4)))
            label(s, r.centerx, r.bottom - 11, f'Nv. {level}', 13, GOLD, title=True)
        else:
            im = picture(it[0], it[1], 38)
            s.blit(im, im.get_rect(center=(r.centerx, r.y + 34)))
            label(s, r.centerx, r.bottom - 11, it[3], 13, PAPER)
        if on or r.collidepoint(g.cursor):
            pg.draw.rect(s, C(GOLD if on else PAPER), r, 2 if on else 1)
    r = DETAIL
    card(s, *r, '000000', 0, 90, (255, 255, 255, 30))
    if now:
        if now[0] == 'mon':
            inst = pr.instances[now[1]]
            level, _, _, form, *_ = inst.compute(lines())
            title, facts = pr.name(now[1]), (('Espécie', form.capitalize()), ('Nível', level), ('Natureza', inst.nature), ('Potencial', f'{inst.iv_pct}%'), *carried(inst))
            if inst.shiny:
                facts += ('Preço mínimo', market.SHINY_FLOOR),
        else:
            title, facts = now[2], (('Na mochila', now[3]),)
        label(s, r.centerx, r.y + 28, title, fit(title, r.w - 30, 22), PAPER, title=True)
        for i, (a, b) in enumerate(facts):
            label(s, r.x + 16, r.y + 64 + 26 * i, a, 15, MUTED, 'midleft')
            label(s, r.right - 16, r.y + 64 + 26 * i, b, 16, PAPER, 'midright', True)
    mine = f"Você tem {q.stall['mine']} de {market.LOTS} anúncios. " if q.stall else ''
    paragraph(s, r.x + 16, r.y + 210, mine + f'O que você anuncia sai da mochila ou da equipe na hora. Se ninguém comprar em {market.LAST // 86400} dias, volta em Entregas.', r.w - 32, 15)


# ----- no campo --------------------------------------------------------------------------------------------
BANNER = pg.Rect(405, 68, 290, 40)
FRESH = 9.


def banner(g, s):
    """Evento em curso ou resultado do último, no alto da tela."""
    from vale.ui import people
    q = g.net.realm
    if g.hidden or g.window() or g.duel or g.bag or people.visible(g):
        return
    r, e = BANNER, q.event
    if g.active or g.target_locked:     # abaixo do cartão do alvo
        if getattr(g.spawns.selected, 'titan', False):
            return
        r = r.move(0, 22)
    if q.news and g.net.t - q.news[2] < FRESH:
        box(s, *r, 226)
        label(s, r.centerx, r.y + 13 if q.news[1] else r.centery, q.news[0], fit(q.news[0], r.w - 16, 16), GOLD, title=True)
        if q.news[1]:
            label(s, r.centerx, r.y + 30, q.news[1], fit(q.news[1], r.w - 16, 13, False), SOFT)
        return
    if not e:
        return
    live = e['k'] == 'on'
    box(s, *r, 214)
    s.fill(C(RED if live else GOLD), (r.x, r.y, 3, r.h))
    s.blit(portrait(e['s'], 34), (r.x + 7, r.y + 3))
    title = ('Chefe: ' if e['e'] == 'boss' else 'Invasão: ') + e['s'].capitalize()
    label(s, r.x + 50, r.y + 12, title, 15, PAPER, 'midleft', True)
    label(s, r.x + 50, r.y + 29, e['where'], 13, SOFT, 'midleft')
    label(s, r.right - 10, r.y + 12, clock(q.left) if live else f'em {clock(q.left)}', 15, GOLD, 'midright', True)
    label(s, r.right - 10, r.y + 29, f"{e['n']} de {e['goal']}" if live and e['e'] == 'swarm' else 'F7', 13, SOFT, 'midright')


def pin(g, s, shown=lambda pos: True):
    """Evento no mapa do Vale."""
    from vale.ui.atlas import screen
    from vale.world import vale
    e = g.net.realm.event
    if e and shown(vale.V(e['p'])):
        at = screen(vale.V(e['p']))
        pg.draw.circle(s, C(INK), at, 17)
        pg.draw.circle(s, C(RED if e['k'] == 'on' else GOLD), at, 16, 2)
        s.blit(portrait(e['s'], 24), (at.x - 12, at.y - 12))
