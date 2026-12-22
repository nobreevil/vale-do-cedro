"""Clã, mercado, missões, ranking e eventos vistos por um jogo. As regras valem no servidor."""
from vale.gameplay.evolution import STONES
from vale.net import clans, feats, vault
from vale.net.protocol import clean_name, clean_text, number, plain
from vale.net.ties import clean_side

COLOR = range(len(clans.COLORS))
EVENTS = ('boss', 'swarm')


def whole(*values):
    return all(type(v) is int and 0 <= v < 10 ** 12 for v in values)


def rows(raw, n, many=200):
    return [q for q in raw[:many] if isinstance(q, list) and len(q) == n] if isinstance(raw, list) else []


def place(name):
    return ('nas ' if name.startswith('Encostas') else 'na ' if name.startswith(('Rota', 'Floresta', 'Costa')) else 'em ') + name


class Lot:
    """Um anúncio do mercado."""

    def __init__(self, uid, by, price, goods, hours):
        self.id, self.by, self.price, self.goods, self.hours = uid, by, price, goods, hours


class Field:
    def __init__(self, name, title, most, digits=False, text=''):
        self.name, self.title, self.most, self.digits, self.text = name, title, most, digits, text


class Form:
    """Janela pequena com campos de texto. `done(valores)` roda ao confirmar."""

    def __init__(self, title, fields, action, done, hint=None, color=None):
        self.title, self.fields, self.action, self.done = title, fields, action, done
        self.hint, self.color = hint or (lambda values: ''), color
        self.at, self.fresh = 0, True

    @property
    def values(self):
        return {q.name: (int(q.text or 0) if q.digits else q.text.strip()) for q in self.fields} | (dict(color=self.color) if self.color is not None else {})


class Realm:
    def __init__(self, net):
        self.net = net
        self.clan = None            # dict(name, tag, color, xp, note, who) do meu clã
        self.tags = {}              # jogador -> (sigla, cor, título)
        self.event = None           # evento em curso ou marcado
        self.end = 0.               # instante em que ele muda
        self.news = None            # (texto, detalhe, instante) do último evento
        self.box = False            # há entregas esperando
        self.jobs, self.all, self.streak = [], 0, 0
        self.acts, self.title = {}, ''
        self.stall = None           # página do mercado: dict(tab, page, pages, box, mine, lots)
        self.board = None           # (tabela, linhas, minha posição, meu valor)
        self.panel = None           # aba aberta, ou None
        self.row = self.sub = 0
        self.form = None
        self.sure = ''              # ação à espera do segundo toque
        self.told = ('', True, -9.)     # última resposta: texto, deu certo, instante
        self.query, self.cheap, self.page = '', 0, 0
        self.queue = []             # pedidos que esperam o progresso chegar ao servidor

    # ----- consultas ----------------------------------------------------------
    @property
    def rank(self):
        return next((q[1] for q in self.clan['who'] if q[0] == self.net.name), 0) if self.clan else -1

    @property
    def officer(self):
        return self.rank >= clans.OFFICER

    def mark(self, uid):
        return self.tags.get(uid, ('', 0, ''))

    @property
    def left(self):
        return max(0., self.end - self.net.t)

    def ready(self):
        """Quantos prêmios esperam um clique."""
        return (sum(q[3] >= q[2] and not q[5] for q in self.jobs) + int(bool(self.jobs) and not self.all and all(q[5] for q in self.jobs))
                + sum(have >= feats.ACT[k][4] and not ok for k, (have, ok) in self.acts.items()))

    # ----- pedidos ----------------------------------------------------------------
    def ask(self, what, k, **more):
        if self.net.on:
            self.net.link.send(dict(t=what, k=k, **more))
        else:
            self.say('Sem conexão. Tente de novo daqui a pouco.', False)

    def deal(self, g, what, k, **more):
        """Pedido que mexe na mochila ou na equipe: antes, o servidor precisa ter o progresso de agora."""
        if self.queue:
            return
        if not self.net.on:
            return self.say('Sem conexão. Tente de novo daqui a pouco.', False)
        g.progress.save()
        self.net.link.sent_at = -9.
        self.queue.append((dict(t=what, k=k, **more), self.net.t))

    def say(self, text, good=True):
        self.told = text, good, self.net.t

    def look(self):
        """Pede de novo o que a aba aberta mostra."""
        from vale.ui.realm import NAMES, STALLS
        name = NAMES[self.panel] if self.panel is not None else ''
        if name == 'Mercado' and STALLS[self.sub] != 'sell':
            self.ask('market', 'see', tab=STALLS[self.sub], page=self.page, q=self.query, o=self.cheap)
        elif name == 'Ranking':
            self.ask('feat', 'board', b=feats.BOARDS[self.sub])

    def type(self, text):
        form = self.form
        if form and not form.fresh:
            q = form.fields[form.at]
            good = (lambda c: c in '0123456789') if q.digits else str.isprintable
            q.text = (q.text + ''.join(c for c in text if good(c)))[:q.most]

    # ----- o que chega ----------------------------------------------------------------
    def receive(self, msg):
        call = getattr(self, 'on_' + msg['t'], None)
        if call is None or not self.net.hunt.g:
            return False
        call(self.net.hunt.g, msg)
        return True

    def on_clan(self, g, msg):
        c = msg.get('c')
        if c is None:
            self.clan = None
            self.net.chat.clanned = False
            return
        if not isinstance(c, dict) or not clean_name(c.get('name')) or not (whole(c.get('xp'), c.get('color')) and c['color'] in COLOR):
            return
        who = [(clean_name(q[0]), q[1], q[2], q[3]) for q in rows(c.get('who'), 4) if clean_name(q[0]) and whole(*q[1:]) and q[1] <= clans.LEADER]
        self.clan = dict(name=clean_name(c['name']), tag=plain(c.get('tag'), 4), color=c['color'], xp=c['xp'], note=clean_text(c.get('note')),
                         who=sorted(who, key=lambda q: (-q[1], not q[2], -q[3], q[0].casefold())))

    def on_tags(self, g, msg):
        for uid, tag, color, title in rows(msg.get('w'), 4):
            if whole(uid, color) and color in COLOR:
                self.tags[uid] = plain(tag, 4), color, plain(title, 24)

    def on_event(self, g, msg):
        from vale.actors.actors import RIGS
        kind, e, species = msg.get('k'), msg.get('e'), msg.get('s')
        left = msg['left'] if number(msg.get('left'), 0, 1e5) else 0.
        if kind == 'none':
            self.event, self.end = None, self.net.t + left
            return
        if e not in EVENTS or not isinstance(species, str) or species not in RIGS:
            return
        name = species.capitalize()
        if kind == 'end':
            old, self.event, self.end = self.event, None, self.net.t + left
            who = msg.get('who')
            best = ', '.join(n for q in who[:3] if (n := clean_name(q))) if isinstance(who, list) else ''
            if msg.get('win'):
                text = f'{name} foi vencido!' if e == 'boss' else f'A invasão de {name} acabou!'
                self.news = text, f'Destaques: {best}' if best else '', self.net.t
            else:
                self.news = (f'{name} foi embora.' if e == 'boss' else f'A invasão de {name} se espalhou.'), 'Ninguém conseguiu desta vez.', self.net.t
            self.net.chat.add('', ' '.join(q for q in self.news[:2] if q), 'note')
            if old and g.trip and g.trip.name == name:
                g.trip = None
            return
        at = msg.get('p')
        if kind not in ('soon', 'on') or not (isinstance(at, list) and len(at) == 2 and all(number(v, -1e6, 1e6) for v in at)) or not whole(msg.get('n'), msg.get('goal')):
            return
        from vale.world import vale
        fresh = not self.event or self.event['k'] != kind
        self.event = dict(k=kind, e=e, s=species, p=at, n=msg['n'], goal=max(1, msg['goal']), where=vale.region(vale.V(at)))
        self.end = self.net.t + left
        if fresh:
            what = f'{name}, chefe do mundo,' if e == 'boss' else f'Uma invasão de {name}'
            text = f"{what} {'vai aparecer' if kind == 'soon' else 'apareceu'} {place(self.event['where'])}!"
            self.net.chat.add('', text + ' F7 mostra o caminho.', 'note')
            g.audio('open' if kind == 'soon' else 'won')

    def on_feats(self, g, msg):
        self.jobs = [q for q in rows(msg.get('jobs'), 6) if q[0] in ('beat', 'foe', 'type', 'catch') and isinstance(q[1], str) and whole(*q[2:]) and q[2]]
        self.all, self.streak = (int(msg[k]) if whole(msg.get(k)) else 0 for k in ('all', 'streak'))
        self.acts = {q[0]: (q[1], bool(q[2])) for q in rows(msg.get('acts'), 3) if isinstance(q[0], str) and q[0] in feats.ACT and whole(q[1], q[2])}
        self.title = plain(msg.get('title'), 24)

    def on_box(self, g, msg):
        fresh, self.box = not self.box, bool(msg.get('n'))
        if self.box and fresh:
            self.net.chat.add('', 'Há uma entrega para você no Mercado, em F7.', 'note')

    def on_stall(self, g, msg):
        if not whole(msg.get('page'), msg.get('pages'), msg.get('mine')):
            return
        lots = []
        for uid, by, price, mon, pack, stones, hours in rows(msg.get('w'), 7):
            goods = clean_side(dict(mon=[mon] if mon else [], pack=pack, stones=stones))
            if goods and clean_name(by) and whole(uid, price, hours) and set(goods['stones']) <= set(STONES) and all(int(k) < vault.ledger.size() for k in goods['pack']):
                lots.append(Lot(uid, clean_name(by), price, goods, hours))
        self.stall = dict(tab=msg.get('tab'), page=msg['page'], pages=max(1, msg['pages']), box=clean_text(msg.get('box')), mine=msg['mine'], lots=lots)
        self.page = msg['page']

    def on_board(self, g, msg):
        me = msg.get('me')
        if msg.get('b') in feats.BOARDS and isinstance(me, list) and len(me) == 2 and whole(*me):
            self.board = msg['b'], [(clean_name(q[0]), q[1], q[2] if isinstance(q[2], str) else '', q[3]) for q in rows(msg.get('w'), 4) if clean_name(q[0]) and whole(q[1], q[3])], *me

    def on_sold(self, g, msg):
        self.say(clean_text(msg.get('why')), bool(msg.get('ok')))
        self.sure = ''
        if not msg.get('ok'):
            g.audio('dismiss')
        self.look()

    # ----- a cada passo ------------------------------------------------------------------
    def tick(self, g):
        if self.form:
            self.form.fresh = False
        if not self.net.on:
            self.queue, self.event = [], None
        if self.queue:
            msg, at = self.queue[0]
            link = self.net.link
            if link.kept >= link.n or self.net.t - at > 4:
                self.queue = []
                link.send(msg)
