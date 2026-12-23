"""O mundo de todos: relógio, clima, quem está nele e a conversa.

Não conhece tela, rede nem o jogo de ninguém. O servidor entrega o que chega
dos jogadores e chama `tick`. Os selvagens ficam em `wilds.py`.
O que é de um jogador só (equipe, mochila, missões) continua no `Game` de cada um.
"""
from dataclasses import dataclass, field
from random import Random

from vale.engine.sky import DAY_SECONDS, NEXT
from vale.gameplay import career, rules
from vale.net.protocol import clean_folk, clean_look, clean_state, clean_text
from vale.net import arena, clans, events, feats, friends, market, orders, social
from vale.net.referee import LEASH, Hands, Steps, gap
from vale.net.wilds import KINDS, Wilds

SIGHT = 1500            # distância em que um jogador enxerga outro
TALK, WINDOW = 5, 8.    # mensagens por janela de segundos
CLOCK = 5.              # intervalo entre os acertos de relógio
TURN = 8                # segundos de transição do clima


@dataclass
class Player:
    id: int
    name: str
    look: tuple
    send: object
    state: dict | None = None
    rev: int = 0
    seen: dict = field(default_factory=dict)    # id -> revisão já enviada
    wilds: dict = field(default_factory=dict)   # selvagem -> revisão já enviada
    talk: list = field(default_factory=list)
    seat: object = None         # personagem guardado (accounts.Seat)
    mates: list = field(default_factory=list)   # último aviso sobre o grupo
    steps: Steps = field(default_factory=Steps)
    hands: Hands = None
    pulled: float = -9.         # último aviso de que o passo não valeu
    admin: bool = False         # cuida do servidor
    changed: bool = False       # trocou de aparência e os outros ainda não sabem

    def __post_init__(self):
        self.hands = Hands(self)


class World:
    def __init__(self, seed=None, hour=11.):
        self.rng = Random(seed)
        self.t, self.hour = 0., hour
        self.sky, self.turn = 'Limpo', self.rng.uniform(45, 85)
        self.players, self.count = {}, 0
        self.clock = 0.
        self.wilds = Wilds(self)
        self.social = social.Social(self)
        self.friends = friends.Friends(self)
        self.orders = orders.Orders(self)
        self.arena = arena.Arena(self)
        self.clans = clans.Clans(self)
        self.market = market.Market(self)
        self.feats = feats.Feats(self)
        self.events = events.Events(self)

    # ----- entrada e saída ----------------------------------------------
    def named(self, name):
        return next((p for p in self.players.values() if p.name.casefold() == name.casefold()), None)

    def join(self, name, look, send, admin=False, **own):
        self.count += 1
        me = Player(self.count, name, look, send, admin=admin)
        send(dict(t='welcome', id=me.id, name=name, admin=int(admin), hour=self.hour, sky=self.sky,
                  who=[[p.id, p.name, p.look] for p in self.players.values()], **own))
        self.players[me.id] = me
        self.wilds.hello(me)
        self.tell(dict(t='join', id=me.id, name=name, look=look), me)
        self.social.hello(me)
        self.friends.hello(me)
        self.orders.hello(me)
        self.clans.hello(me)
        self.events.hello(me)
        return me

    def leave(self, me):
        if self.players.pop(me.id, None):
            self.tell(dict(t='leave', id=me.id))
            self.arena.leave(me)
            self.social.leave(me)
            self.clans.leave(me)
            self.feats.leave(me)
            self.friends.leave(me)

    def expel(self, me, why):
        """Tira alguém do mundo. O jogo da pessoa mostra o motivo e não tenta voltar."""
        me.send(dict(t='no', why=why))
        self.leave(me)

    def tell(self, msg, but=None):
        for p in list(self.players.values()):
            if p is not but:
                p.send(msg)

    def breath(self, me):
        """Conta uma fala. False quando a pessoa está falando depressa demais."""
        me.talk = [at for at in me.talk if self.t - at < WINDOW]
        if len(me.talk) >= TALK:
            me.send(dict(t='note', text='Espere um pouco para falar de novo.'))
            return False
        me.talk.append(self.t)
        return True

    # ----- mensagens dos jogadores ---------------------------------------
    def receive(self, me, msg):
        """Aplica uma mensagem. Devolve False quando ela não tem forma válida."""
        kind = msg['t']
        if kind == 'state':
            state = clean_state(msg.get('s'))
            if state is None:
                return False
            if state != me.state:
                if not me.steps.allow(state, self.t, career.pace(me.hands.journal)):
                    if self.t - me.pulled > 1:
                        me.pulled = self.t
                        me.send(dict(t='back', p=me.steps.pos))
                    return True
                if not state['r'] and gap(state['p'], state['q']) > LEASH:
                    state['q'] = list(state['p'])
                me.state, me.rev = state, me.rev + 1
            self.crown(me)
        elif kind == 'mega':
            if self.arena.of(me):
                self.arena.surge(me, msg.get('u'))
            elif any(w.alive and me.id in w.threat for w in self.wilds.all) or self.fighting(me):
                me.hands.surge(msg.get('u'), self.t)
            self.crown(me)
        elif kind == 'say':
            text = clean_text(msg.get('text'))
            if text.startswith('/'):
                return self.orders.run(me, text)
            if not text or self.orders.silenced(me) or not self.breath(me):
                return True
            if msg.get('g'):
                group = self.social.group(me)
                if not group:
                    me.send(dict(t='note', text='Você não está em um grupo.'))
                for p in self.social.online(group) if group else ():
                    if not self.friends.barred(p, me):
                        p.send(dict(t='say', id=me.id, name=me.name, text=text, g=1))
                return True
            if msg.get('c'):
                clan = self.clans.of(me.name)
                if not clan:
                    me.send(dict(t='note', text='Você não está em um clã.'))
                for p in self.clans.online(clan) if clan else ():
                    if not self.friends.barred(p, me):
                        p.send(dict(t='say', id=me.id, name=me.name, text=text, c=1))
                return True
            self.orders.heard.append((me.name, text))
            for p in list(self.players.values()):
                if not self.friends.barred(p, me):
                    p.send(dict(t='say', id=me.id, name=me.name, text=text))
        elif kind == 'look':
            look = clean_look(msg.get('look'))
            if look is None:
                return False
            me.changed = me.changed or look != me.look
            me.look = look
        elif kind == 'folk':
            if not clean_folk(msg.get('w'), msg.get('c')):
                return False
            for p in self.players.values():
                if p is not me and self.near(p, me):
                    p.send(dict(t='folk', id=me.id, w=msg['w'], c=msg.get('c')))
        elif kind in social.KINDS:
            return self.social.receive(me, msg)
        elif kind in friends.KINDS:
            return self.friends.receive(me, msg)
        elif kind in ('clan', 'market', 'feat'):
            return getattr(self, dict(clan='clans', market='market', feat='feats')[kind]).receive(me, msg)
        elif kind in arena.KINDS:
            return self.arena.receive(me, msg)
        elif kind in KINDS:
            return self.wilds.receive(me, msg)
        elif kind != 'ping':
            return False
        return True

    def fighting(self, me):
        """Há um selvagem ao alcance do parceiro. A luta pode começar antes do primeiro acerto."""
        return bool(me.state) and any(w.alive and gap((w.x, w.y), me.state['q']) < 420 for w in self.wilds.all)

    def crown(self, me):
        """A forma Mega que os vizinhos veem é sempre a que o servidor confirmou."""
        if me.state:
            duel = self.arena.of(me)
            form = duel.side(me).mega if duel else me.hands.rise(self.t)
            mark = rules.mega_mark(form)
            if me.state['b'] != mark:
                me.state, me.rev = dict(me.state, b=mark), me.rev + 1

    # ----- passagem do tempo ----------------------------------------------
    def tick(self, dt):
        self.t += dt
        self.clock += dt
        self.hour = (self.hour + 24 * dt / DAY_SECONDS) % 24
        if self.t >= self.turn:
            self.sky = self.rng.choice(NEXT[self.sky])
            self.turn = self.t + TURN + self.rng.uniform(40, 90)
            self.clock = CLOCK
        if self.clock >= CLOCK:
            self.clock = 0.
            self.tell(dict(t='sky', hour=round(self.hour, 4), sky=self.sky))
        for me in list(self.players.values()):
            if me.changed:          # no máximo um aviso por passo, por mais que a pessoa troque
                me.changed = False
                self.tell(dict(t='look', id=me.id, look=me.look), me)
        for me in list(self.players.values()):
            self.crown(me)
        for me in list(self.players.values()):
            self.show(me)
        self.wilds.tick(dt)
        self.arena.tick(dt)
        self.social.tick(dt)
        self.friends.tick(dt)
        self.events.tick(dt)
        self.market.tick(dt)
        self.feats.tick(dt)

    def near(self, me, other):
        a, b = me.state, other.state
        if a is None or b is None or a['r'] != b['r']:
            return False
        dx, dy = a['p'][0] - b['p'][0], a['p'][1] - b['p'][1]
        return bool(a['r']) or dx * dx + dy * dy < SIGHT * SIGHT

    def show(self, me):
        """Só o que mudou, e só de quem está por perto."""
        now, fresh = set(), []
        for other in self.players.values():
            if other is me or not self.near(me, other):
                continue
            now.add(other.id)
            if me.seen.get(other.id) != other.rev:
                me.seen[other.id] = other.rev
                fresh.append([other.id, other.state])
        gone = [i for i in me.seen if i not in now]
        for i in gone:
            del me.seen[i]
        if fresh or gone:
            me.send(dict(t='near', on=fresh, off=gone))
