"""Feitos de cada conta, no servidor: missões do dia, conquistas, títulos e o ranking.

O servidor conta sozinho, a partir do que ele mesmo confirma (quedas, capturas, duelos,
eventos). O jogo só pede a recompensa. Os dias e as semanas seguem o relógio do servidor.
"""
from datetime import date
from random import Random

from vale.catalog import get_catalog
from vale.gameplay import rules
from vale.net import clans, vault

FOES = 3                    # vitórias por dia contra a mesma pessoa que contam
BOARDS = ('team', 'dex', 'duel', 'boss', 'week', 'clan')
ROWS = 10
EVERY = 10.                 # intervalo das gravações
KINDS = dict(fire='Fogo', water='Água', grass='Planta', electric='Elétrico', bug='Inseto', poison='Veneno', rock='Pedra', ground='Terra',
             flying='Voador', normal='Normal', fairy='Fada')

# id, nome, o que fazer, contador, meta, moedas, título
ACTS = (
    ('beat1', 'Primeiros passos', 'Vença 10 selvagens', 'beat', 10, 200, ''),
    ('beat2', 'Treino pesado', 'Vença 200 selvagens', 'beat', 200, 1500, 'Treinador Dedicado'),
    ('beat3', 'Sem descanso', 'Vença 2000 selvagens', 'beat', 2000, 8000, 'Incansável'),
    ('catch1', 'Boa pontaria', 'Capture 10 Pokémon', 'catch', 10, 500, ''),
    ('catch2', 'Colecionador', 'Capture 100 Pokémon', 'catch', 100, 4000, 'Colecionador'),
    ('dex1', 'Pesquisa de campo', 'Capture 10 espécies', 'dex', 10, 1000, 'Pesquisador'),
    ('dex2', 'Olhar de professor', 'Capture 25 espécies', 'dex', 25, 5000, 'Professor'),
    ('level1', 'Crescendo juntos', 'Tenha um Pokémon no nível 20', 'level', 20, 1000, ''),
    ('level2', 'Força do Vale', 'Tenha um Pokémon no nível 50', 'level', 50, 8000, 'Veterano'),
    ('badge1', 'Pedra sobre pedra', 'Vença o ginásio de Pewter', 'badge', 1, 1000, 'Desafiante'),
    ('badge2', 'Maré vencida', 'Conquiste duas insígnias', 'badge', 2, 2000, ''),
    ('badge3', 'Para-raios', 'Conquiste três insígnias', 'badge', 3, 4000, 'Portador do Trovão'),
    ('duel1', 'Primeiro duelo', 'Vença um duelo contra outro jogador', 'duel', 1, 300, ''),
    ('duel2', 'Duelista', 'Vença 25 duelos', 'duel', 25, 5000, 'Duelista'),
    ('boss1', 'Gigante no chão', 'Ajude a vencer um chefe do mundo', 'boss', 1, 800, ''),
    ('boss2', 'Caçador de gigantes', 'Ajude a vencer 20 chefes', 'boss', 20, 6000, 'Caçador de Gigantes'),
    ('swarm1', 'Defesa do Vale', 'Ajude a conter uma invasão', 'swarm', 1, 800, ''),
    ('swarm2', 'Guardião', 'Ajude a conter 20 invasões', 'swarm', 20, 6000, 'Guardião do Vale'),
    ('trade1', 'Bom negócio', 'Complete 3 trocas', 'trade', 3, 500, ''),
    ('sale1', 'Banca cheia', 'Venda 10 anúncios no Mercado', 'sale', 10, 1500, 'Comerciante'),
    ('job1', 'Rotina', 'Complete 10 missões do dia', 'job', 10, 1500, ''),
    ('job2', 'Faça chuva ou sol', 'Complete 100 missões do dia', 'job', 100, 8000, 'Presença Certa'),
)
ACT = {q[0]: q for q in ACTS}


def today():
    return date.today()


def week(day):
    y, w, _ = day.isocalendar()
    return f'{y}-{w}'


def kinds(species):
    return get_catalog().species[species]['types']


def jobs(name, day, top, table):
    """Três missões do dia, ao alcance de quem tem um Pokémon no nível `top`."""
    rng = Random(f'{day}|{name.casefold()}')
    near = [q for q in table if not q.get('event') and not q.get('night') and q['levels'][0] <= top + 2]
    near.sort(key=lambda q: -q['levels'][0])
    pool = sorted({q['species'] for q in near[:14]}) or ['pidgey']
    types = sorted({t for q in near for t in kinds(q['species']) if t in KINDS}) or ['normal']
    pay = 120 + 12 * min(50, top)
    kind = rng.choice(types)
    return [dict(k='beat', a='', n=rng.choice((10, 12, 15)), have=0, pay=pay, ok=0),
            dict(k='foe', a=rng.choice(pool), n=rng.choice((4, 5, 6)), have=0, pay=round(pay * 1.25), ok=0),
            dict(k='catch', a='', n=2, have=0, pay=round(pay * 1.25), ok=0) if rng.random() < .5 else
            dict(k='type', a=kind, n=rng.choice((6, 8)), have=0, pay=round(pay * 1.1), ok=0)]


class Feats:
    def __init__(self, world):
        self.world = world
        self.cards = {}         # nome em minúsculas -> ficha de quem está no mundo
        self.dirty = set()
        self.board = None       # nome -> linha do ranking
        self.moved = False
        self.marks = {}         # jogador -> sigla e título mostrados
        self.wait = EVERY

    @property
    def store(self):
        return self.world.friends.store

    # ----- fichas -------------------------------------------------------------------
    def card(self, name):
        key = name.casefold()
        if key not in self.cards:
            raw = self.store.read(self.store.key(name), 'feitos') if self.store else None
            self.cards[key] = dict(name=name, n={}, day='', jobs=[], all=0, streak=0, last='', done=[], title='', week='', beat=0, foes={}) | (raw or {})
        return self.cards[key]

    def seen(self, me):
        """Números que vêm do personagem guardado."""
        data = me.seat.data if me.seat else None
        if not data:
            return dict(dex=0, level=5, badge=0, team=0)
        levels = {q['uid']: rules.Fighter(q).level for q in data['instances']}
        return dict(dex=len(data.get('caught', ())), level=max(levels.values()), badge=len(data.get('badges', ())), team=sum(levels[u] for u in data.get('party', ())))

    def fresh(self, me):
        """Vira o dia, se virou."""
        card, day = self.card(me.name), today()
        if card['day'] != str(day):
            card.update(day=str(day), all=0, foes={}, jobs=jobs(me.name, day, self.seen(me)['level'], [w.spec for w in self.world.wilds.all]))
            self.dirty.add(me.name)
        if card['week'] != week(day):
            card.update(week=week(day), beat=0)
        return card

    def have(self, me, card, what):
        return self.seen(me)[what] if what in ('dex', 'level', 'badge') else card['n'].get(what, 0)

    # ----- contagem -----------------------------------------------------------------------
    def count(self, name, what, n=1):
        """Soma um feito, mesmo com a pessoa fora do mundo."""
        card = self.card(name)
        card['n'][what] = card['n'].get(what, 0) + n
        self.dirty.add(name)
        me = self.world.named(name)
        if me:
            self.show(me)

    def progress(self, me, test):
        """Avança as missões do dia que combinam com o que aconteceu."""
        card = self.fresh(me)
        for q in card['jobs']:
            if q['have'] < q['n'] and test(q):
                q['have'] += 1
                self.dirty.add(me.name)
                if q['have'] == q['n']:
                    vault.note(me, 'Missão do dia concluída. Receba o prêmio em Mundo, F7.')

    def fell(self, w, by, ball):
        """Um selvagem caiu ou foi capturado."""
        species = w.spec['species']
        for uid in by:
            me = self.world.players.get(uid)
            if not me:
                continue
            card = self.fresh(me)
            if ball:
                self.progress(me, lambda q: q['k'] == 'catch')
                self.count(me.name, 'catch')
            else:
                card['beat'] += 1
                self.progress(me, lambda q: q['k'] == 'beat' or q['k'] == 'foe' and q['a'] == species or q['k'] == 'type' and q['a'] in kinds(species))
                self.count(me.name, 'beat')

    def won(self, me, foe):
        """Vitória num duelo. Repetir a mesma pessoa no mesmo dia para de contar."""
        card = self.fresh(me)
        card['foes'][foe.name] = card['foes'].get(foe.name, 0) + 1
        if card['foes'][foe.name] <= FOES:
            self.count(me.name, 'duel')

    # ----- o que o jogo mostra --------------------------------------------------------------
    def hello(self, me):
        card = self.card(me.name)
        me.send(dict(t='tags', w=[[uid, *q] for uid, q in self.marks.items()]))
        self.fresh(me)
        self.show(me)
        self.mark(me, card)

    def leave(self, me):
        self.marks.pop(me.id, None)
        self.rank(me)
        self.flush(me.name)
        if self.store:
            self.cards.pop(me.name.casefold(), None)

    def show(self, me):
        card = self.fresh(me)
        me.send(dict(t='feats', jobs=[[q['k'], q['a'], q['n'], q['have'], q['pay'], q['ok']] for q in card['jobs']], all=card['all'], streak=card['streak'],
                     acts=[[q[0], min(q[4], self.have(me, card, q[3])), int(q[0] in card['done'])] for q in ACTS], title=card['title']))

    def mark(self, me, card=None):
        """Sigla do clã e título, vistos por todos."""
        clan, card = self.world.clans.of(me.name), card or self.card(me.name)
        now = [clan['tag'] if clan else '', clan['color'] if clan else 0, card['title']]
        if self.marks.get(me.id) != now:
            self.marks[me.id] = now
            self.world.tell(dict(t='tags', w=[[me.id, *now]]))

    # ----- mensagens ---------------------------------------------------------------------------
    def receive(self, me, msg):
        call = getattr(self, 'on_' + msg['k'], None) if msg.get('k') in ('job', 'all', 'act', 'title', 'board') else None
        return bool(call) and call(me, msg)

    def pay(self, me, goods, text):
        why = vault.change(self.world, me, goods, text=f'{text}: {vault.words(goods)}.')
        me.send(dict(t='sold', ok=int(not why), why=why or 'Prêmio recebido.'))
        return not why

    def on_job(self, me, msg):
        card, i = self.fresh(me), msg.get('i')
        if type(i) is not int or not 0 <= i < len(card['jobs']):
            return False
        q = card['jobs'][i]
        if q['have'] >= q['n'] and not q['ok'] and self.pay(me, vault.empty(q['pay'], [dict(pokeball=3), dict(potion=2), dict(berry=3)][i]), 'Missão do dia'):
            q['ok'] = 1
            self.world.clans.grow(me.name, 100)
            self.count(me.name, 'job')
        return True

    def on_all(self, me, msg):
        """Prêmio por fechar as três. Sete dias seguidos rendem uma pedra."""
        card, day = self.fresh(me), today()
        if card['all'] or not all(q['ok'] for q in card['jobs']):
            return True
        streak = card['streak'] + 1 if card['last'] and (day - date.fromisoformat(card['last'])).days == 1 else 1
        stone = Random(f'{day}|{me.name}').choice(('fire_stone', 'water_stone', 'leaf_stone', 'rock_stone')) if streak % 7 == 0 else None
        if self.pay(me, vault.empty(400 + 50 * min(7, streak), dict(greatball=3), {stone: 1} if stone else None), 'Dia completo'):
            card.update(all=1, streak=streak, last=str(day))
            self.dirty.add(me.name)
            self.show(me)
        return True

    def on_act(self, me, msg):
        q, card = ACT.get(msg.get('id')) if isinstance(msg.get('id'), str) else None, self.fresh(me)
        if q is None:
            return False
        if q[0] not in card['done'] and self.have(me, card, q[3]) >= q[4] and self.pay(me, vault.empty(q[5]), q[1]):
            card['done'].append(q[0])
            self.dirty.add(me.name)
            if q[6] and not card['title']:
                card['title'] = q[6]
                self.mark(me, card)
            self.show(me)
        return True

    def on_title(self, me, msg):
        """Escolhe um título já ganho, ou nenhum."""
        key, card = msg.get('id'), self.card(me.name)
        if key != '' and not (isinstance(key, str) and key in card['done'] and ACT[key][6]):
            return True
        card['title'] = ACT[key][6] if key else ''
        self.dirty.add(me.name)
        self.mark(me, card)
        self.show(me)
        return True

    # ----- ranking --------------------------------------------------------------------------------
    @property
    def rows(self):
        if self.board is None:
            self.board = (self.store.read(vault.SHARED, 'placar') if self.store else None) or {}
        return self.board

    def rank(self, me):
        """Linha de quem está no mundo."""
        if not me.seat or not me.seat.data:
            return
        card, seen = self.fresh(me), self.seen(me)
        row = dict(team=seen['team'], dex=seen['dex'], duel=card['n'].get('duel', 0), boss=card['n'].get('boss', 0), week=card['beat'], w=card['week'],
                   k=me.state['k'] if me.state else '')
        if self.rows.get(me.name) != row:
            self.rows[me.name] = row
            self.moved = True

    def on_board(self, me, msg):
        what = msg.get('b')
        if what not in BOARDS:
            return False
        if what == 'clan':
            rows = [[q['name'], q['xp'], q['tag'], clans.level(q['xp'])] for q in self.world.clans.all]
            clan = self.world.clans.of(me.name)
            own = clan and clan['name']
        else:
            for p in self.world.players.values():
                self.rank(p)
            now = week(today())
            rows = [[name, q[what], q['k'], 0] for name, q in self.rows.items() if q[what] and (what != 'week' or q['w'] == now)]
            own = me.name
        rows.sort(key=lambda q: (-q[1], q[0].casefold()))
        at = next((i for i, q in enumerate(rows) if q[0] == own), -1)
        me.send(dict(t='board', b=what, w=rows[:ROWS], me=[at + 1, rows[at][1]] if at >= 0 else [0, 0]))
        return True

    def erase(self, name):
        """Conta banida sai do ranking."""
        if self.rows.pop(name, None):
            self.moved = True

    # ----- passagem do tempo --------------------------------------------------------------------------
    def flush(self, name):
        if name in self.dirty and self.store:
            try:
                self.store.write(self.store.key(name), 'feitos', self.card(name))
                self.dirty.discard(name)
            except OSError:
                self.store.failed = True

    def keep(self):
        for name in list(self.dirty):
            self.flush(name)
            if self.store and not self.world.named(name):
                self.cards.pop(name.casefold(), None)
        for me in self.world.players.values():
            self.rank(me)
        if self.moved and self.store:
            try:
                self.store.write(vault.SHARED, 'placar', self.rows)
                self.moved = False
            except OSError:
                self.store.failed = True

    def tick(self, dt):
        self.wait -= dt
        if self.wait <= 0:
            self.wait = EVERY
            self.keep()
