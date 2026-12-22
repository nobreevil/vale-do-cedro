"""Grupos e trocas entre jogadores, no servidor.

Grupo: até quatro contas, guardadas pelo nome para resistir a uma queda de conexão.
Troca: cada lado monta uma oferta e os dois confirmam a mesma versão dela. Quem
executa é o servidor, nos dois personagens guardados de uma vez.
"""
from dataclasses import dataclass, field
from secrets import token_hex

from vale.net import ledger

KINDS = ('ask', 'answer', 'part', 'offer', 'agree', 'stop')
SIZE = 4                # jogadores num grupo
WAIT = 25.              # validade de um convite
GRACE = 120.            # quem caiu mantém o lugar no grupo por este tempo
CLOSE = 420             # distância para trocar
FAR = 700               # afastar-se além disto cancela a troca
MONS, HEAP = 4, 99999   # Pokémon por lado e maior quantidade de um item
KINDS_MAX = 10          # tipos de item por lado
ASSIST = 1000           # distância em que o grupo divide a experiência
HELPER, FRIEND, BONUS = 100, 50, 10     # % de XP de quem lutou, de quem acompanhou e por companheiro


@dataclass
class Group:
    names: list
    gone: dict = field(default_factory=dict)    # nome -> quando saiu do mundo


@dataclass
class Deal:
    a: object
    b: object
    offers: dict
    rev: int = 1
    ok: set = field(default_factory=set)

    def other(self, me):
        return self.b if me is self.a else self.a


def empty():
    return dict(mon=[], pack={}, stones={})


def clean_offer(raw):
    """Forma de uma oferta: Pokémon pelo identificador, itens pela posição na bolsa e pedras."""
    if not isinstance(raw, dict):
        return None
    mon, pack, stones = raw.get('mon'), raw.get('pack'), raw.get('stones')
    good = lambda q: isinstance(q, dict) and len(q) <= 20 and all(
        isinstance(k, str) and len(k) <= 24 and type(n) is int and 0 < n <= HEAP for k, n in q.items())
    if not (isinstance(mon, list) and len(mon) <= MONS and all(isinstance(u, str) and len(u) <= 40 for u in mon)
            and len(set(mon)) == len(mon) and good(pack) and good(stones) and len(pack) + len(stones) <= KINDS_MAX
            and all(k.isascii() and k.isdigit() and int(k) < ledger.size() for k in pack)):
        return None
    return dict(mon=list(mon), pack={str(int(k)): n for k, n in pack.items()}, stones=dict(stones))


class Social:
    def __init__(self, world):
        self.world = world
        self.groups, self.deals = [], []
        self.asks = {}          # (quem pediu, a quem, tipo) -> validade
        self.wait = 0.

    # ----- entrada e saída do mundo -------------------------------------------
    def hello(self, me):
        group = self.group(me)
        if group:
            group.gone.pop(me.name, None)
            self.show(group)

    def leave(self, me):
        for deal in [d for d in self.deals if me in (d.a, d.b)]:
            self.over(deal, f'{me.name} saiu.')
        self.asks = {k: v for k, v in self.asks.items() if me.id not in k[:2]}
        group = self.group(me)
        if group:
            group.gone[me.name] = self.world.t
            self.show(group)

    # ----- grupo ----------------------------------------------------------------
    def group(self, me):
        return next((q for q in self.groups if me.name in q.names), None)

    def online(self, group):
        return [p for name in group.names if (p := self.world.named(name))]

    def show(self, group):
        who = [[name, p.id if (p := self.world.named(name)) else 0] for name in group.names]
        for p in self.online(group):
            p.send(dict(t='group', who=who))

    def quit(self, group, name):
        group.names.remove(name)
        group.gone.pop(name, None)
        p = self.world.named(name)
        if p:
            p.send(dict(t='group', who=[]))
        if len(group.names) < 2:
            for p in self.online(group):
                p.send(dict(t='group', who=[]))
            self.groups.remove(group)
        else:
            self.show(group)

    def shares(self, wild, helpers):
        """[[jogador, % da experiência]] de quem está em grupo perto da queda."""
        out = []
        for group in self.groups:
            near = [p for p in self.online(group) if self.world.wilds.near(p, wild, ASSIST)]
            if len(near) > 1 and any(p.id in helpers for p in near):
                extra = BONUS * (len(near) - 1)
                out += [[p.id, (HELPER if p.id in helpers else FRIEND) + extra] for p in near if p.id in helpers or p.state['a']]
        return out

    def part(self, a, b):
        """Um dos dois bloqueou o outro: acabam os convites e a troca em andamento."""
        self.asks = {k: v for k, v in self.asks.items() if {k[0], k[1]} != {a.id, b.id}}
        deal = self.dealing(a)
        self.world.arena.part(a, b)
        if deal and deal is self.dealing(b):
            self.over(deal, 'A troca foi cancelada.')

    # ----- mensagens ------------------------------------------------------------
    def receive(self, me, msg):
        return getattr(self, 'on_' + msg['t'])(me, msg)

    def note(self, me, text):
        me.send(dict(t='note', text=text))
        return True

    def beside(self, a, b, limit):
        if not self.world.near(a, b):
            return False
        dx, dy = (a.state['p'][i] - b.state['p'][i] for i in (0, 1))
        return (dx * dx + dy * dy) ** .5 <= limit

    def dealing(self, me):
        return next((d for d in self.deals if me in (d.a, d.b)), None)

    def barred(self, me, other, kind):
        """Motivo para não convidar, ou ''."""
        if self.world.friends.barred(me, other):
            return f'{other.name} não está aceitando convites.'
        if kind == 'duel':
            why = self.world.arena.fit(me) or self.world.arena.fit(other)
            return why or ('' if self.beside(me, other, CLOSE) else f'Chegue mais perto de {other.name} para duelar.')
        if kind == 'clan':
            return self.world.clans.fit(me, other)
        if kind == 'group':
            mine, theirs = self.group(me), self.group(other)
            if theirs:
                return f'{other.name} já está no seu grupo.' if theirs is mine else f'{other.name} já está em outro grupo.'
            if mine and len(mine.names) >= SIZE:
                return 'O grupo está cheio.'
            return ''
        if not me.seat or not other.seat or not me.seat.data or not other.seat.data:
            return f'{other.name} ainda não pode trocar.'
        if self.world.arena.of(me) or self.world.arena.of(other):
            return 'Espere o duelo terminar.'
        if self.dealing(me) or self.dealing(other):
            return f'{other.name} está em outra troca.'
        return '' if self.beside(me, other, CLOSE) else f'Chegue mais perto de {other.name} para trocar.'

    def on_ask(self, me, msg):
        kind, uid = msg.get('kind'), msg.get('to')
        if kind not in ('group', 'trade', 'duel', 'clan') or type(uid) is not int:
            return False
        other = self.world.players.get(uid)
        if other is None or other is me:
            return True
        why = self.barred(me, other, kind)
        if why:
            return self.note(me, why)
        if self.asks.get((uid, me.id, kind), 0) > self.world.t:     # os dois pediram a mesma coisa
            return self.on_answer(me, dict(kind=kind, to=uid, yes=True))
        if self.asks.get((me.id, uid, kind), 0) > self.world.t or sum(k[0] == me.id for k in self.asks) >= 6:
            return self.note(me, 'Aguarde a resposta do último convite.')
        self.asks[me.id, uid, kind] = self.world.t + WAIT
        other.send(dict(t='ask', kind=kind, id=me.id))
        return self.note(me, f'Pedido de troca enviado a {other.name}.' if kind == 'trade' else f'Convite enviado a {other.name}.')

    def on_answer(self, me, msg):
        kind, uid = msg.get('kind'), msg.get('to')
        if kind not in ('group', 'trade', 'duel', 'clan') or type(uid) is not int:
            return False
        until, other = self.asks.pop((uid, me.id, kind), 0), self.world.players.get(uid)
        if until <= self.world.t or other is None:
            return self.note(me, 'O convite não vale mais.')
        if msg.get('yes') is not True:
            return self.note(other, f'{me.name} recusou.')
        why = self.barred(other, me, kind)
        if why:
            self.note(other, why)
            return self.note(me, 'Não deu certo. ' + (why if kind != 'trade' else 'Fiquem perto um do outro para trocar.'))
        if kind == 'group':
            group = self.group(other)
            if not group:
                group = Group([other.name])
                self.groups.append(group)
            group.names.append(me.name)
            self.show(group)
        elif kind == 'clan':
            self.world.clans.enter(other, me)
        elif kind == 'duel':
            self.world.arena.start(other, me)
        else:
            deal = Deal(other, me, {other.id: empty(), me.id: empty()})
            self.deals.append(deal)
            self.display(deal)
        return True

    def on_part(self, me, msg):
        group = self.group(me)
        if group:
            self.quit(group, me.name)
        return True

    # ----- troca -----------------------------------------------------------------------
    def full(self, me, offer):
        """A oferta com os dados dos Pokémon, como o servidor os conhece."""
        known = {q['uid']: q for q in me.seat.data['instances']}
        return offer | dict(mon=[known[u] for u in offer['mon']])

    def display(self, deal):
        for me in (deal.a, deal.b):
            other = deal.other(me)
            me.send(dict(t='deal', id=other.id, rev=deal.rev, mine=deal.offers[me.id], theirs=self.full(other, deal.offers[other.id]),
                         ok=[int(me.id in deal.ok), int(other.id in deal.ok)]))

    def on_offer(self, me, msg):
        offer, deal = clean_offer(msg.get('o')), self.dealing(me)
        if offer is None:
            return False
        if deal:
            why = ledger.lacking(me.seat.data, offer)
            if why:
                self.note(me, why)
            else:
                deal.offers[me.id] = offer
                deal.rev += 1
                deal.ok.clear()
            self.display(deal)
        return True

    def on_agree(self, me, msg):
        deal = self.dealing(me)
        if type(msg.get('rev')) is not int:
            return False
        if not deal or msg['rev'] != deal.rev:      # confirmou uma oferta que já mudou
            return True
        if msg.get('yes') is True:
            deal.ok.add(me.id)
        else:
            deal.ok.discard(me.id)
        if len(deal.ok) == 2:
            self.settle(deal)
        else:
            self.display(deal)
        return True

    def on_stop(self, me, msg):
        deal = self.dealing(me)
        if deal:
            self.over(deal, f'{me.name} cancelou a troca.')
        return True

    def over(self, deal, why):
        self.deals.remove(deal)
        for p in (deal.a, deal.b):
            p.send(dict(t='over', why=why))

    def settle(self, deal):
        """Executa a troca nos dois personagens guardados, ou em nenhum."""
        sides = (deal.a, deal.b)
        if not any(any(q.values()) for q in deal.offers.values()):
            return self.over(deal, 'Nada foi oferecido.')
        plan = []
        for me in sides:
            give, get = deal.offers[me.id], self.full(deal.other(me), deal.offers[deal.other(me).id])
            get['mon'] = [q | dict(uid=f"{q['line']}~{token_hex(4)}", box=None) for q in get['mon']]
            why = ledger.lacking(me.seat.data, give) or ledger.crowded(me.seat.data, give, get)
            if why:
                deal.ok.clear()
                for p in sides:
                    self.note(p, f'{me.name}: {why}')
                return self.display(deal)
            plan.append((me, give, get))
        for me, give, get in plan:
            me.seat.trade(give, get)
        self.deals.remove(deal)
        for me, give, get in plan:
            me.seat.flush()
            me.send(dict(t='traded', e=me.seat.epoch, give=give, get=get))
            self.world.feats.count(me.name, 'trade')

    # ----- passagem do tempo --------------------------------------------------------------
    def tick(self, dt):
        self.wait -= dt
        if self.wait > 0:
            return
        self.wait = .5
        t = self.world.t
        self.asks = {k: v for k, v in self.asks.items() if v > t}
        for deal in list(self.deals):
            if not self.beside(deal.a, deal.b, FAR):
                self.over(deal, 'Vocês se afastaram.')
        for group in list(self.groups):
            for name, since in list(group.gone.items()):
                if t - since > GRACE and group in self.groups:
                    self.quit(group, name)
            if group not in self.groups:
                continue
            people = [p for p in self.online(group) if p.state]
            for me in people:
                rows = [[p.id, *(p.state[k] for k in ('p', 'k', 'l', 'h', 'r', 's'))] for p in people if p is not me]
                if rows != me.mates:
                    me.mates = rows
                    me.send(dict(t='mates', w=rows))
