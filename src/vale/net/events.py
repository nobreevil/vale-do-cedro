"""Eventos do mundo, no servidor: chefes e invasões.

Os lugares e as espécies vêm de data/wilds.json, nas linhas com `event`. Elas ficam
escondidas até o evento começar e usam as mesmas regras de luta dos outros selvagens.
"""
from vale.net import vault

FIRST, EVERY = 300., 1200.  # primeiro evento e intervalo entre eles, com alguém no mundo
SOON = 45.                  # aviso antes de começar
LAST = dict(boss=600., swarm=420.)
LIFE, MORE, CROWD = 900, .6, 10     # vida do chefe sozinho, a mais por jogador e até quantos contam
WAVE, EACH = 10, 5          # selvagens da invasão: fixos e por jogador
AGAIN = 3.                  # um novo invasor toma o lugar do que caiu
SHARE = .02                 # parte da vida do chefe que dá direito ao prêmio
NAMES = dict(boss='chefe', swarm='invasao')


class Events:
    def __init__(self, world):
        self.world = world
        self.now = None         # dict(k, e, den, ...) do evento em curso
        self.next = FIRST
        self.used = dict(boss=0, swarm=0)
        self.last = 'swarm'
        self.wait = 0.
        self.dens = {}
        for w in world.wilds.all:
            if w.spec.get('event'):
                self.dens.setdefault(w.group, []).append(w)

    def crowd(self):
        return max(1, min(CROWD, len(self.world.players)))

    # ----- avisos ------------------------------------------------------------------
    def row(self):
        q = self.now
        w = q['den'][0]
        return dict(t='event', k=q['k'], e=q['e'], s=w.spec['species'], p=w.spec['home'], left=round(max(0., q['until'] - self.world.t), 1), n=q['n'], goal=q['goal'],
                    i=w.i)

    def hello(self, me):
        if self.now:
            me.send(self.row())
        else:
            me.send(dict(t='event', k='none', left=round(max(0., self.next - self.world.t), 1)))

    # ----- começo e fim ---------------------------------------------------------------
    def call(self, kind=None):
        """Marca o próximo evento. Alterna os tipos e percorre os lugares."""
        kind = kind or ('boss' if self.last == 'swarm' else 'swarm')
        order = [den for den in self.dens.values() if den[0].spec['event'] == kind]
        if self.now or not order:
            return False
        den = order[self.used[kind] % len(order)]
        self.used[kind] += 1
        self.last = kind
        self.now = dict(k='soon', e=den[0].spec['event'], den=den, until=self.world.t + SOON, n=0, goal=1, by={})
        self.world.tell(self.row())
        return True

    def begin(self):
        q = self.now
        q.update(k='on', until=self.world.t + LAST[q['e']], goal=1 if q['e'] == 'boss' else WAVE + EACH * self.crowd())
        for w in q['den']:
            self.world.wilds.born(w)
            if q['e'] == 'boss':
                w.top = w.hp = round(LIFE * (1 + MORE * (self.crowd() - 1)))
        self.world.tell(dict(t='born', w=[w.birth() for w in q['den']]))
        self.world.tell(self.row())

    def hit(self, me, w, n):
        """O dano no chefe fica no nome da pessoa: quem cai ou sai antes do fim não perde o prêmio."""
        if self.now and w in self.now['den']:
            self.now['by'][me.name] = self.now['by'].get(me.name, 0) + n

    def reset(self, w):
        if self.now and w in self.now['den']:
            self.now['by'].clear()

    def fell(self, w, by, ball):
        """Um selvagem do evento caiu. `by` são os que ajudaram."""
        q = self.now
        if not q or w not in q['den']:
            w.back = float('inf')
            return
        if q['e'] == 'boss':
            q['by'] = {name: n for name, n in q['by'].items() if n >= SHARE * w.top}
        for uid in by if q['e'] == 'swarm' else ():
            p = self.world.players.get(uid)
            if p:
                q['by'][p.name] = q['by'].get(p.name, 0) + 1
        q['n'] += 1
        w.back = self.world.t + AGAIN if q['n'] < q['goal'] else float('inf')
        if q['n'] >= q['goal']:
            self.end(True)
        else:
            self.world.tell(self.row())

    def end(self, win):
        q, self.now = self.now, None
        self.next = self.world.t + EVERY
        for w in q['den']:
            w.back = float('inf')
        self.clear()
        best = sorted(q['by'], key=lambda name: (-q['by'][name], name))
        self.world.tell(dict(t='event', k='end', e=q['e'], s=q['den'][0].spec['species'], win=int(win), who=best[:3] if win else [], left=EVERY))
        if win:
            for i, name in enumerate(best):
                self.prize(q, name, i)

    def clear(self):
        """Fora do evento ninguém dele fica no mapa. Quem está numa Pokébola espera ela terminar."""
        gone = []
        for den in self.dens.values():
            for w in den:
                if w.alive and not w.held and not (self.now and self.now['k'] == 'on' and w in self.now['den']):
                    w.alive, w.own, w.flags = False, 0, 0
                    gone.append([w.i, w.gen])
        if gone:
            self.world.tell(dict(t='hid', w=gone))

    def prize(self, q, name, i):
        boss = q['e'] == 'boss'
        stone = q['den'][0].spec.get('stone')
        lucky = boss and stone and self.world.rng.random() < (.6 if i == 0 else .25)
        from vale.gameplay.boss import MEGA_EVENT, mega_stones
        gem = boss and self.world.rng.random() < MEGA_EVENT / (1 if i == 0 else 3)
        gems = {self.world.rng.choice(mega_stones(q['den'][0].spec['species'])): 1} if gem else {}
        goods = vault.empty((900, 750, 650)[i] if i < 3 else 500, dict(greatball=3 if boss else 2, potion=2) | gems, {stone: 1} if lucky else None)
        text = ('Chefe vencido: ' if boss else 'Invasão contida: ') + vault.words(goods) + '.'
        me = self.world.named(name)
        if me:
            self.world.market.deliver(me, goods, text)
        else:
            self.world.market.mail(name, goods)
        self.world.feats.count(name, q['e'])
        self.world.clans.grow(name, 200 if boss else 150)

    # ----- passagem do tempo ----------------------------------------------------------------
    def tick(self, dt):
        self.wait -= dt
        if self.wait > 0:
            return
        self.wait = .5
        self.clear()
        t, q = self.world.t, self.now
        if q is None:
            if not self.world.players:
                self.next = max(self.next, t + FIRST)
            elif t >= self.next:
                self.call()
        elif t >= q['until']:
            if q['k'] == 'soon':
                self.begin()
            else:
                self.end(False)
