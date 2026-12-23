"""Grupo, convites e troca vistos por um jogo. As regras valem em `social.py`, no servidor."""
from pygame import Vector2 as V

from vale.gameplay import party
from vale.net import social
from vale.net.protocol import clean_text, number, clean_name

ASKED = dict(group='chamou você para o grupo', trade='quer trocar com você', friend='quer ser seu amigo', duel='desafiou você para um duelo', clan='chamou você para o clã')
PAUSE = 1.5             # depois de uma mudança na oferta, tempo para ler antes de confirmar
SHOW = 6.               # resultado da troca na tela


class Mate:
    """Companheiro de grupo. `uid` 0 é quem está fora do mundo."""

    def __init__(self, name, uid):
        self.name, self.uid = name, uid
        self.pos, self.form, self.level, self.hp, self.room, self.shiny = None, None, 0, 0, '', False


class Friend:
    """Amigo da lista. `uid` 0 é quem está fora do mundo."""

    def __init__(self, name, uid, form, level, pos, room):
        self.name, self.uid, self.form, self.level, self.pos, self.room = name, uid, form, level, V(pos), room

    @property
    def place(self):
        from vale.world import vale
        if not self.uid:
            return 'Fora do Vale agora'
        if self.room:
            return 'Dentro de um prédio'
        return vale.region(self.pos) if self.form and vale.here(self.pos) else 'No Vale'


class Deal:
    def __init__(self, uid, name):
        self.uid, self.name = uid, name
        self.mine, self.theirs = social.empty(), social.empty()
        self.ok, self.rev, self.fresh = [0, 0], 0, 0.
        self.done = None        # o que chegou, depois de concluída
        self.tab = self.row = 0


def clean_side(raw):
    """Oferta com os dados completos dos Pokémon."""
    from vale.net.ledger import individual
    if not isinstance(raw, dict) or not isinstance(raw.get('mon'), list) or not all(map(individual, raw['mon'])):
        return None
    slim = social.clean_offer(raw | dict(mon=[q['uid'] for q in raw['mon']]))
    return slim and slim | dict(mon=raw['mon'])


class Ties:
    def __init__(self, net):
        self.net = net
        self.mates = {}         # nome -> Mate, sem o próprio jogador
        self.asks = []          # (jogador, 'group' ou 'trade', instante)
        self.friends = {}       # nome -> Friend
        self.blocks = []        # nomes bloqueados
        self.more = ''          # mais opções da janela: '', 'menu' ou 'report'
        self.hails = {}         # nome de quem pediu amizade -> instante em que chegou
        self.tab = 0            # Jogadores: 0 no Vale, 1 amigos
        self.sure = ''          # amizade a desfazer, à espera do segundo toque
        self.deal = None
        self.panel = None       # linha escolhida na janela de jogadores, ou None

    @property
    def grouped(self):
        return bool(self.mates)

    def near(self, g):
        """Companheiros perto o bastante para dividir a experiência."""
        return [m for m in self.mates.values() if m.uid and m.pos and not m.room and not g.room and m.pos.distance_to(g.pos) <= social.ASSIST]

    def name(self, uid):
        return self.net.people[uid][0] if uid in self.net.people else 'Alguém'

    def uid(self, name):
        return next((uid for uid, q in self.net.people.items() if q[0] == name), 0)

    # ----- pedidos ------------------------------------------------------------
    def send(self, what, **more):
        if self.net.on:
            self.net.link.send(dict(t=what, **more))

    def busy(self, g):
        """Motivo para não trocar nem duelar agora, ou ''."""
        if g.duel:
            return 'Termine o desafio antes.'
        if g.active or g.attempt or g.swapping or g.growing is not None or g.field.busy or g.whiteout_age is not None:
            return 'Termine o que está fazendo antes.'
        return ''

    def invite(self, g, uid, kind):
        why = self.busy(g) if kind not in ('group', 'clan') else ''
        if why:
            g.audio('dismiss')
            self.net.chat.add('', why, 'note')
            return
        g.audio('tick')
        self.send('ask', kind=kind, to=uid)

    def befriend(self, g, name, yes=True):
        """Pede ou aceita uma amizade, ou a recusa e desfaz."""
        self.hails.pop(name, None)
        self.sure = ''
        g.audio('tick' if yes else 'dismiss')
        self.send('friend' if yes else 'unfriend', name=name)

    def answer(self, g, ask, yes):
        uid, kind, _ = ask
        if yes and kind not in ('group', 'clan') and (why := self.busy(g)):
            g.audio('dismiss')
            self.net.chat.add('', why, 'note')
            return
        self.asks = [q for q in self.asks if q != ask]
        g.audio('tick' if yes else 'dismiss')
        self.send('answer', kind=kind, to=uid, yes=yes)

    def offer(self, g, offer):
        self.deal.mine, self.deal.ok = offer, [0, 0]
        g.audio('tick')
        self.send('offer', o=offer)

    # ----- o que chega ----------------------------------------------------------
    def receive(self, g, msg):
        """True quando a mensagem é daqui."""
        kind = msg['t']
        if kind == 'ask':
            uid, what = msg.get('id'), msg.get('kind')
            if type(uid) is int and uid in self.net.people and what in ASKED:
                self.asks = [q for q in self.asks if q[:2] != (uid, what)][-3:] + [(uid, what, self.net.t)]
                g.audio('open')
        elif kind == 'friends':
            self.meet(g, msg)
        elif kind == 'whisper':
            name, text = clean_name(msg.get('name')), clean_text(msg.get('text'))
            if name and text and (msg.get('mine') or name not in self.net.muted):
                self.net.chat.private(name, text, bool(msg.get('mine')))
                if not msg.get('mine'):
                    g.audio('open')
        elif kind == 'group':
            who = msg.get('who')
            rows = [(clean_name(q[0]), q[1]) for q in who if isinstance(q, list) and len(q) == 2 and type(q[1]) is int] if isinstance(who, list) else []
            old, had = self.mates, set(self.mates)
            self.mates = {}
            for name, uid in rows[:social.SIZE]:
                if name and name != self.net.name:
                    self.mates[name] = old.get(name) or Mate(name, uid)
                    self.mates[name].uid = uid
            for name in self.mates.keys() - had:
                self.net.chat.add('', f'{name} está no seu grupo.', 'note')
            for name in had - self.mates.keys():
                self.net.chat.add('', f'{name} não está mais no grupo.', 'note')
            if not self.mates:
                self.net.chat.grouped = False
        elif kind == 'mates':
            for q in msg.get('w') if isinstance(msg.get('w'), list) else ():
                self.place(q)
        elif kind == 'deal':
            self.show(g, msg)
        elif kind == 'over':
            if self.deal and not self.deal.done:
                self.deal = None
                g.audio('dismiss')
                self.net.chat.add('', clean_text(msg.get('why')) or 'A troca foi cancelada.', 'note')
        elif kind == 'traded':
            self.traded(g, msg)
        else:
            return False
        return True

    def meet(self, g, msg):
        from vale.actors.actors import RIGS
        who, asks = msg.get('who'), msg.get('asks')
        if not isinstance(who, list) or not isinstance(asks, list):
            return
        self.friends = {}
        for q in who[:200]:
            if (isinstance(q, list) and len(q) == 6 and clean_name(q[0]) and type(q[1]) is int and isinstance(q[2], str) and number(q[3], 0, 100)
                    and isinstance(q[4], list) and len(q[4]) == 2 and all(number(v, -1e6, 1e6) for v in q[4]) and isinstance(q[5], str)):
                self.friends[clean_name(q[0])] = Friend(clean_name(q[0]), q[1], q[2] if q[2] in RIGS else '', int(q[3]), q[4], q[5])
        blocks = msg.get('blocks')
        self.blocks = [n for q in blocks[:100] if (n := clean_name(q))] if isinstance(blocks, list) else []
        names = [n for q in asks[:50] if (n := clean_name(q))]
        if any(n not in self.hails for n in names):
            g.audio('open')
        self.hails = {n: self.hails.get(n, self.net.t) for n in names}
        if self.net.chat.to and self.net.chat.to not in self.friends:
            self.net.chat.to = ''

    def place(self, q):
        from vale.actors.actors import RIGS
        if not (isinstance(q, list) and len(q) == 7 and isinstance(q[1], list) and len(q[1]) == 2 and all(number(v, -1e6, 1e6) for v in q[1])
                and isinstance(q[2], str) and q[2] in RIGS and number(q[3], 1, 100) and number(q[4], 0, 100) and isinstance(q[5], str)):
            return
        mate = next((m for m in self.mates.values() if m.uid == q[0]), None)
        if mate:
            mate.pos, mate.form, mate.level, mate.hp, mate.room, mate.shiny = V(q[1]), q[2], int(q[3]), int(q[4]), q[5], bool(q[6])

    def show(self, g, msg):
        mine, theirs, uid, rev, ok = social.clean_offer(msg.get('mine')), clean_side(msg.get('theirs')), msg.get('id'), msg.get('rev'), msg.get('ok')
        if mine is None or theirs is None or type(uid) is not int or type(rev) is not int or not (isinstance(ok, list) and len(ok) == 2):
            return
        d = self.deal
        if d is None or d.uid != uid or d.done:
            d = self.deal = Deal(uid, self.name(uid))
            self.shut(g)
            g.audio('open')
        if rev < d.rev:
            return
        if theirs != d.theirs:
            d.fresh = self.net.t + PAUSE
        d.mine, d.theirs, d.rev, d.ok = mine, theirs, rev, [bool(q) for q in ok]

    @staticmethod
    def shut(g):
        """Fecha o que estiver aberto: a troca ocupa a tela."""
        g.net.ties.panel = g.net.realm.panel = g.net.realm.form = None
        g.tale = g.shop = g.atlas = g.goals = g.summary = g.dex = g.options = g.wardrobe = None
        g.board = g.bag = g.paused = False
        g.menu = None
        g.field.menu = False
        g.freeing = None
        if g.trial and not g.duel:
            g.trial = None

    def traded(self, g, msg):
        """O servidor já trocou. Este jogo faz o mesmo no seu progresso."""
        give, get, epoch = social.clean_offer(msg.get('give')), clean_side(msg.get('get')), msg.get('e')
        if give is None or get is None or type(epoch) is not int or epoch <= self.net.link.epoch:
            return
        self.net.link.epoch = epoch
        old = g.progress.key
        g.progress.trade(give, get)
        for uid in give['mon']:
            g.reserve.pop(uid, None)
        if g.progress.key != old:
            party.deploy(g, g.progress.key)
            g.life = min(g.life, g.progress.max_hp)
        if g.summary is not None:
            g.summary = None
        g.freeing = None
        g.audio('won')
        text = clean_text(msg.get('w'))
        if text:
            self.net.chat.add('', text, 'note')
            return
        name = self.deal.name if self.deal else ''
        self.net.chat.add('', f'Troca concluída com {name}.' if name else 'A troca foi concluída enquanto você estava sem conexão.', 'note')
        if self.deal:
            self.deal.done, self.deal.fresh, self.deal.mine = get, self.net.t + SHOW, social.empty()

    # ----- a cada passo ---------------------------------------------------------------
    def tick(self, g):
        t = self.net.t
        self.asks = [q for q in self.asks if t - q[2] < social.WAIT - 1 and q[0] in self.net.people]
        if not self.net.on:
            self.asks = []
            if self.deal and not self.deal.done:
                self.deal = None
        if self.deal:
            g.calm_until = max(g.calm_until, g.t + 1)
            if self.deal.done and t > self.deal.fresh:
                self.deal = None
