"""Os selvagens de todos, no servidor.

O servidor guarda quem existe, a vida, quem está lutando, a queda, a captura e a
volta ao mapa. Ele não conhece o terreno: os passos e os golpes de cada selvagem
são calculados pelo jogo de um jogador, o condutor (`own`), que é quem o selvagem
enfrenta ou, sem luta, quem está mais perto. Os outros jogos só acompanham.
"""
from dataclasses import dataclass, field
import json

from vale.gameplay.pokemon import STAT_KEYS, roll_wild_traits
from vale.net.protocol import WORD, number
from vale.paths import data_path

SIGHT = 1500            # distância em que um jogador recebe um selvagem
LEAD = 1100             # distância até onde alguém pode conduzir
REACH = 900             # maior distância de um golpe aceito
TOP = 999               # maior dano aceito num golpe
SHARE = .05             # parte da vida que dá direito ao prêmio
HOLD = 12.              # tempo máximo de uma Pokébola
CALM = 8.               # sem luta por este tempo, a vida volta
SHY = 45.               # as Clefairy assustadas ficam escondidas
WALK, FIGHT, ALERT = 1, 2, 4
KINDS = ('lead', 'hit', 'mend', 'cast', 'use', 'fx', 'claim', 'ball', 'free', 'shy')
EFFECTS = ('sleep', 'confusion', 'burn', 'paralysis', 'poison', 'freeze', 'stun')


def table():
    """Selvagens do mapa, na mesma ordem para o servidor e para os jogos."""
    return json.loads(data_path('wilds.json').read_text(encoding='utf-8'))


def dark(hour):
    return hour >= 19 or hour < 5.5


@dataclass
class Wild:
    i: int
    spec: dict
    gen: int = 0
    alive: bool = False
    back: float = 0.            # instante da volta ao mapa
    traits: dict = field(default_factory=dict)
    top: int = 1
    hp: int = 0
    x: float = 0.
    y: float = 0.
    face: int = 2
    flags: int = 0
    own: int = 0                # quem conduz, 0 se ninguém
    held: int = 0               # quem está com a Pokébola em cima dele
    until: float = 0.
    claimed: float = -9.
    struck: float = -99.
    threat: dict = field(default_factory=dict)
    rev: int = 0                # mudou alguma coisa
    core: int = 0               # mudou algo que também interessa ao condutor

    @property
    def group(self):
        return self.spec['id'].split('#')[0]

    def touch(self, core=True):
        self.rev += 1
        self.core += core

    def row(self):
        return [self.i, self.gen, self.hp, self.x, self.y, self.face, self.flags, self.own, self.held]

    def birth(self):
        q = self.traits
        return [self.i, self.gen, int(self.alive), q['level'], int(q['shiny']), [q['ivs'][k] for k in STAT_KEYS],
                q['nature'], self.hp, self.x, self.y]


class Wilds:
    def __init__(self, world):
        self.world = world
        self.all = [Wild(i, spec) for i, spec in enumerate(table())]
        self.centers = {w.spec['id']: w.spec['home'] for w in self.all}
        self.shy = 0.
        self.wait = 0.
        for w in self.all:
            self.born(w, not w.spec.get('night'))

    # ----- vida e morte -----------------------------------------------------
    def born(self, w, alive=True):
        w.gen += 1
        w.traits = roll_wild_traits(self.world.rng, w.spec['levels'])
        w.top = w.hp = 60 + 3 * w.traits['level']
        w.x, w.y = w.spec['home']
        w.alive, w.back = alive, 0.
        w.own = w.held = w.flags = 0
        w.struck = -99.
        w.threat = {}
        w.touch()
        return w

    def fall(self, w, ball=0):
        """Derrotado ou capturado. Quem ajudou de verdade e está por perto leva o prêmio."""
        by = [ball] if ball else [k for k, d in w.threat.items() if d >= SHARE * w.top and self.near(self.world.players.get(k), w)]
        shares = [] if ball else self.world.social.shares(w, by)
        w.alive, w.back = False, self.world.t + w.spec['respawn']
        w.own = w.held = w.flags = w.hp = 0
        self.world.tell(dict(t='fell', i=w.i, gen=w.gen, by=by, ball=ball, group=shares))

    def hello(self, me):
        me.send(dict(t='wilds', w=[w.birth() for w in self.all]))

    # ----- distâncias ---------------------------------------------------------
    @staticmethod
    def gap(p, x, y):
        if p is None or not p.state or p.state['r']:
            return 1e9
        dx, dy = p.state['p'][0] - x, p.state['p'][1] - y
        return (dx * dx + dy * dy) ** .5

    def near(self, p, w, limit=SIGHT):
        return self.gap(p, w.x, w.y) < limit

    def relay(self, w, msg, but):
        for p in self.world.players.values():
            if p is not but and self.near(p, w):
                p.send(msg)

    # ----- quem conduz ----------------------------------------------------------
    def lead(self, w, uid, fight=False):
        if fight:
            w.flags |= FIGHT
        if w.own != uid:
            w.own = uid
        w.touch()

    def assign(self, w):
        """Mantém o condutor enquanto ele serve. Senão, passa para quem luta ou para o mais perto."""
        players = self.world.players
        now = players.get(w.own)
        good = now is not None and self.near(now, w, LEAD)
        if w.flags & FIGHT:
            if good and now.state['a']:
                return
            rivals = [k for k in w.threat if k != w.own and self.near(players.get(k), w, REACH) and players[k].state['a']]
            if rivals:
                self.lead(w, max(rivals, key=w.threat.get), True)
                return
            if good:
                return
            w.flags &= ~FIGHT
        elif w.spec.get('night'):
            # A roda inteira segue um só jogo, para dançar no mesmo compasso.
            x, y = self.centers[w.group]
            best = min(players.values(), key=lambda p: (self.gap(p, x, y) - 150 * (p.id == self.ring), p.id), default=None)
            uid = best.id if best and self.gap(best, x, y) < LEAD else 0
            self.ring = uid
            if uid != w.own and not w.flags & ALERT:
                self.lead(w, uid)
            return
        elif good:
            return
        best = min(players.values(), key=lambda p: self.gap(p, w.x, w.y), default=None)
        uid = best.id if best and self.near(best, w, LEAD) else 0
        if uid != w.own:
            w.flags = 0
            self.lead(w, uid)

    ring = 0

    # ----- mensagens ---------------------------------------------------------------
    def receive(self, me, msg):
        kind = msg['t']
        if kind == 'lead':
            return self.steps(me, msg.get('w'))
        if kind == 'shy':
            if any(w.spec.get('night') and w.alive and self.near(me, w, 700) for w in self.all):
                self.shy = self.world.t + SHY
            return True
        if kind == 'use':
            return self.use(me, msg)
        i, gen = msg.get('i'), msg.get('gen')
        if type(i) is not int or type(gen) is not int or not 0 <= i < len(self.all):
            return False
        w = self.all[i]
        fresh = w.alive and w.gen == gen
        return getattr(self, 'on_' + kind)(me, w, fresh, msg)

    def steps(self, me, rows):
        if not isinstance(rows, list) or len(rows) > 60:
            return False
        for q in rows:
            if not (isinstance(q, list) and len(q) == 6 and all(type(v) is int for v in (q[0], q[1], q[4], q[5]))
                    and 0 <= q[0] < len(self.all) and number(q[2], -1e6, 1e6) and number(q[3], -1e6, 1e6)
                    and 0 <= q[4] < 8 and 0 <= q[5] < 8):
                return False
            w = self.all[q[0]]
            if w.own != me.id or w.gen != q[1] or not w.alive or w.held:
                continue
            hx, hy = w.spec['home']
            if abs(q[2] - hx) > 1200 or abs(q[3] - hy) > 1200:
                continue                    # longe demais do próprio território
            w.x, w.y, w.face, w.flags = q[2], q[3], q[4], q[5]
            w.touch(False)
        return True

    def on_hit(self, me, w, fresh, msg):
        n = msg.get('n')
        if type(n) is not int or not 0 <= n <= TOP:
            return False
        if not fresh or w.held or not self.near(me, w, REACH):
            me.send(dict(t='hurt', i=w.i, gen=msg['gen'], n=0, by=me.id, hp=w.hp))
            return True
        w.hp = max(0, w.hp - n)
        w.struck = self.world.t
        mine = w.threat[me.id] = w.threat.get(me.id, 0) + n
        hurt = dict(t='hurt', i=w.i, gen=w.gen, n=n, by=me.id, hp=w.hp)
        me.send(hurt)
        self.relay(w, hurt, me)
        if not w.hp:
            self.fall(w)
            return True
        if w.own != me.id and (not w.flags & FIGHT or mine > 1.25 * w.threat.get(w.own, 0) + 10):
            self.lead(w, me.id, True)       # vira-se contra quem mais o machuca
        w.touch()
        return True

    def on_mend(self, me, w, fresh, msg):
        n = msg.get('n')
        if type(n) is not int or n < 1:
            return False
        if fresh and w.own == me.id:
            w.hp = min(w.top, w.hp + min(n, w.top // 3))
            w.touch()
        return True

    def on_cast(self, me, w, fresh, msg):
        if not self.aimed(msg):
            return False
        if fresh and w.own == me.id and not w.held:
            self.relay(w, dict(t='cast', i=w.i, gen=w.gen, m=msg['m'], x=msg['x'], y=msg['y']), me)
        return True

    def on_fx(self, me, w, fresh, msg):
        if msg.get('k') not in EFFECTS or not number(msg.get('s'), 0, 10):
            return False
        if fresh and not w.held and self.near(me, w, REACH):
            w.struck = self.world.t
            w.threat[me.id] = w.threat.get(me.id, 0) + 1
            if w.own != me.id and not w.flags & FIGHT:
                self.lead(w, me.id, True)
            self.relay(w, dict(t='fx', i=w.i, gen=w.gen, k=msg['k'], s=msg['s']), me)
        return True

    def on_claim(self, me, w, fresh, msg):
        """Um jogador chegou perto de um selvagem calmo conduzido por outro."""
        t = self.world.t
        if fresh and not w.held and not w.flags & (FIGHT | ALERT) and t - w.claimed > 2 and self.near(me, w, 500):
            w.claimed = t
            self.lead(w, me.id)
        return True

    def on_ball(self, me, w, fresh, msg):
        """Só um jogador por vez lança a Pokébola em cada selvagem."""
        why = ''
        if not fresh:
            why = 'Ele não está mais aqui.'
        elif w.held and w.held != me.id:
            why = 'Outro treinador lançou a Pokébola antes.'
        elif not self.near(me, w, REACH):
            why = 'Chegue mais perto'
        elif msg.get('m') is not True and w.hp * 100 > 30 * w.top:
            why = 'Ele recuperou o fôlego. Reduza a vida de novo.'
        if not why:
            w.held, w.until = me.id, self.world.t + HOLD
            w.touch()
        me.send(dict(t='held', i=w.i, gen=msg['gen'], ok=int(not why), why=why))
        return True

    def on_free(self, me, w, fresh, msg):
        """Fim da Pokébola: `ok` diz se ele ficou."""
        if fresh and w.held == me.id:
            if msg.get('ok') is True:
                self.fall(w, me.id)
            else:
                w.held = 0
                self.lead(w, me.id, True)
        return True

    @staticmethod
    def aimed(msg):
        return (isinstance(msg.get('m'), str) and bool(WORD.fullmatch(msg['m']))
                and number(msg.get('x'), -1e6, 1e6) and number(msg.get('y'), -1e6, 1e6))

    def use(self, me, msg):
        """Golpe do parceiro de um jogador, para os outros verem."""
        if not self.aimed(msg):
            return False
        out = dict(t='use', id=me.id, m=msg['m'], x=msg['x'], y=msg['y'])
        for p in self.world.players.values():
            if p is not me and self.world.near(p, me):
                p.send(out)
        return True

    # ----- passagem do tempo ------------------------------------------------------------
    def tick(self, dt):
        world, t = self.world, self.world.t
        self.wait -= dt
        if self.wait <= 0:
            self.wait = .5
            awake, fresh, gone = dark(world.hour) and t >= self.shy, [], []
            for w in self.all:
                night = w.spec.get('night')
                if w.held and (t > w.until or w.held not in world.players):
                    w.held = 0
                    w.touch()
                if not w.alive:
                    if t >= w.back and (awake or not night):
                        fresh.append(self.born(w))
                elif night and not awake and not w.held and not w.flags & FIGHT:
                    w.alive, w.own = False, 0
                    gone.append([w.i, w.gen])
                if w.alive and not w.held:
                    self.assign(w)
                    if w.hp < w.top and not w.flags & FIGHT and t - w.struck > CALM:
                        w.hp, w.threat = w.top, {}
                        w.touch()
            if fresh:
                world.tell(dict(t='born', w=[w.birth() for w in fresh]))
            if gone:
                world.tell(dict(t='hid', w=gone))
        for me in list(world.players.values()):
            self.show(me)

    def show(self, me):
        """Só o que mudou, e só dos selvagens por perto. O condutor já sabe onde o dele está."""
        rows = []
        for w in self.all:
            if not w.alive or not self.near(me, w):
                me.wilds.pop(w.i, None)
                continue
            now = ('own', w.core) if w.own == me.id else ('see', w.rev)
            if me.wilds.get(w.i) != now:
                me.wilds[w.i] = now
                rows.append(w.row())
        if rows:
            me.send(dict(t='wild', w=rows))
