"""Clãs, no servidor: fundação, convites, cargos, caixa e nível.

O clã cresce com o que os membros doam e fazem juntos. Cada nível abre vagas e soma
experiência nas vitórias de quem é do clã. O que entra no caixa não volta em moedas.
"""
from math import isqrt
import re

from vale.net import ledger, vault
from vale.net.protocol import clean_name, clean_text, plain

COST = 3000                 # moedas para fundar
TOP = 10                    # maior nível
SEATS, MORE = 10, 2         # vagas no nível 1 e a cada nível
COLORS = ('8fdc98', 'ffb35c', '7fc4ff', 'ff8f86', 'dcc0ff', 'ffe680', '7fe3d4', 'ff9fd0')
TAG = re.compile(r'[A-Z0-9]{2,4}')
MEMBER, OFFICER, LEADER = 0, 1, 2
GIFT = 1_000_000            # maior doação de uma vez


def level(xp):
    return min(TOP, 1 + isqrt(max(0, xp) // 1000))


def step(n):
    """Pontos em que o nível n começa."""
    return 1000 * (n - 1) ** 2


def seats(clan):
    return SEATS + MORE * (level(clan['xp']) - 1)


class Clans:
    def __init__(self, world):
        self.world = world
        self.data = None

    @property
    def all(self):
        if self.data is None:
            store = self.world.friends.store
            self.data = (store.read(vault.SHARED, 'clas') if store else None) or []
        return self.data

    def save(self):
        store = self.world.friends.store
        if store:
            try:
                store.write(vault.SHARED, 'clas', self.all)
            except OSError:
                store.failed = True

    # ----- consultas ---------------------------------------------------------------
    def of(self, name):
        return next((q for q in self.all if name in q['members']), None)

    def online(self, clan):
        return [p for name in clan['members'] if (p := self.world.named(name))]

    def rank(self, me):
        clan = self.of(me.name)
        return clan['members'][me.name][0] if clan else -1

    def bonus(self, me):
        """% de experiência a mais nas vitórias."""
        clan = self.of(me.name)
        return level(clan['xp']) if clan else 0

    # ----- avisos ----------------------------------------------------------------------
    def show(self, clan):
        rows = []
        for name, (rank, given) in clan['members'].items():
            p = self.world.named(name)
            rows.append([name, rank, p.id if p else 0, given])
        for p in self.online(clan):
            p.send(dict(t='clan', c=dict(name=clan['name'], tag=clan['tag'], color=clan['color'], xp=clan['xp'], note=clan['note'], who=rows)))

    def none(self, me):
        me.send(dict(t='clan', c=None))

    def tell(self, clan, text):
        for p in self.online(clan):
            vault.note(p, text)

    def hello(self, me):
        clan = self.of(me.name)
        if clan:
            self.show(clan)
        else:
            self.none(me)

    def leave(self, me):
        clan = self.of(me.name)
        if clan:
            self.show(clan)

    def grow(self, name, n):
        """Pontos por algo que um membro fez."""
        clan = self.of(name)
        if not clan:
            return
        old = level(clan['xp'])
        clan['xp'] += n
        if level(clan['xp']) > old:
            self.tell(clan, f"O clã {clan['name']} chegou ao nível {level(clan['xp'])}!")
        self.save()
        self.show(clan)

    # ----- convite, respondido em social.py -----------------------------------------------
    def fit(self, me, other):
        """Motivo para `me` não chamar `other`, ou ''."""
        clan = self.of(me.name)
        if not clan:
            return 'Você não está em um clã.'
        if self.rank(me) < OFFICER:
            return 'Só o líder e os oficiais chamam para o clã.'
        if self.of(other.name):
            return f'{other.name} já está em um clã.'
        return 'O clã está cheio.' if len(clan['members']) >= seats(clan) else ''

    def enter(self, me, other):
        """`other` aceitou o convite de `me`."""
        clan = self.of(me.name)
        clan['members'][other.name] = [MEMBER, 0]
        self.save()
        self.tell(clan, f"{other.name} entrou no clã {clan['name']}.")
        self.show(clan)
        self.world.feats.mark(other)

    # ----- mensagens -----------------------------------------------------------------------
    def receive(self, me, msg):
        call = getattr(self, 'on_' + msg['k'], None) if msg.get('k') in ('make', 'quit', 'kick', 'rank', 'give', 'note') else None
        return bool(call) and call(me, msg)

    def on_make(self, me, msg):
        name, tag, color = clean_name(msg.get('name')), plain(msg.get('tag'), 4).upper(), msg.get('color')
        if type(color) is not int or not 0 <= color < len(COLORS):
            return False
        why = ''
        if self.of(me.name):
            why = 'Você já está em um clã.'
        elif not name:
            why = 'O nome precisa de 2 a 14 letras ou números.'
        elif not TAG.fullmatch(tag):
            why = 'A sigla precisa de 2 a 4 letras ou números, sem acento.'
        elif any(q['name'].casefold() == name.casefold() or q['tag'] == tag for q in self.all):
            why = 'Já existe um clã com esse nome ou essa sigla.'
        else:
            why = vault.change(self.world, me, give=vault.empty(COST), text=f'O clã {name} foi fundado!')
        if why:
            me.send(dict(t='sold', ok=0, why=why))
            return True
        clan = dict(name=name, tag=tag, color=color, xp=0, note='', members={me.name: [LEADER, 0]})
        self.all.append(clan)
        self.save()
        me.send(dict(t='sold', ok=1, why='Clã fundado.'))
        self.show(clan)
        self.world.feats.mark(me)
        return True

    def gone(self, clan, name):
        del clan['members'][name]
        if not clan['members']:
            self.all.remove(clan)
        elif not any(q[0] == LEADER for q in clan['members'].values()):
            heir = max(clan['members'], key=lambda n: tuple(clan['members'][n]))
            clan['members'][heir][0] = LEADER
            self.tell(clan, f'{heir} agora lidera o clã.')
        self.save()
        self.show(clan)
        p = self.world.named(name)
        if p:
            self.none(p)
            self.world.feats.mark(p)

    def on_quit(self, me, msg):
        clan = self.of(me.name)
        if clan:
            self.gone(clan, me.name)
            self.tell(clan, f'{me.name} saiu do clã.')
            vault.note(me, f"Você saiu do clã {clan['name']}.")
        return True

    def below(self, me, msg):
        """(clã, nome) de alguém abaixo de quem pede, ou None."""
        clan, name = self.of(me.name), msg.get('name')
        if clan and isinstance(name, str) and name in clan['members'] and clan['members'][name][0] < self.rank(me) >= OFFICER:
            return clan, name

    def on_kick(self, me, msg):
        q = self.below(me, msg)
        if q:
            clan, name = q
            self.gone(clan, name)
            self.tell(clan, f'{name} foi retirado do clã.')
            p = self.world.named(name)
            if p:
                vault.note(p, f"Você foi retirado do clã {clan['name']}.")
        return True

    def on_rank(self, me, msg):
        """Sobe ou desce um cargo. Subir um oficial passa a liderança."""
        up, q = msg.get('up'), self.below(me, msg)
        if type(up) is not bool:
            return False
        if q and self.rank(me) == LEADER:
            clan, name = q
            now = clan['members'][name][0]
            new = max(MEMBER, now + (1 if up else -1))
            clan['members'][name][0] = new
            if new == LEADER:
                clan['members'][me.name][0] = OFFICER
            if new != now:
                self.tell(clan, f"{name} agora é {('membro', 'oficial', 'líder')[new]} do clã.")
            self.save()
            self.show(clan)
        return True

    def on_give(self, me, msg):
        n, clan = msg.get('n'), self.of(me.name)
        if type(n) is not int or not 1 <= n <= GIFT:
            return False
        if clan:
            why = vault.change(self.world, me, give=vault.empty(n), text=f"Você doou {n} moedas ao clã {clan['name']}.")
            me.send(dict(t='sold', ok=int(not why), why=why or 'Doação entregue.'))
            if not why:
                row = clan['members'][me.name]
                row[1] = min(ledger.MANY * 100, row[1] + n)
                self.grow(me.name, n)
        return True

    def on_note(self, me, msg):
        """Recado do clã."""
        clan = self.of(me.name)
        if clan and self.rank(me) >= OFFICER and not self.world.orders.silenced(me):
            clan['note'] = clean_text(msg.get('text'))[:80]
            self.save()
            self.show(clan)
        return True

    def erase(self, tag):
        """Comando de quem cuida do servidor."""
        clan = next((q for q in self.all if q['tag'] == tag.upper()), None)
        if clan:
            people = self.online(clan)
            self.all.remove(clan)
            self.save()
            for p in people:
                self.none(p)
                self.world.feats.mark(p)
                vault.note(p, f"O clã {clan['name']} foi desfeito por quem cuida do servidor.")
        return clan
