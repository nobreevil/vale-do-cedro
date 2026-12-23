"""Os selvagens de todos, no servidor.

O servidor guarda quem existe, a vida, quem está lutando, a queda, a captura e a
volta ao mapa. Dano, efeitos de status e o sorteio da Pokébola também saem daqui,
com o golpe conferido por `referee.py`. Ele não conhece o terreno: os passos e os golpes de cada selvagem
são calculados pelo jogo de um jogador, o condutor (`own`), que é quem o selvagem
enfrenta ou, sem luta, quem está mais perto. Os outros jogos só acompanham.
"""
from dataclasses import dataclass, field
import json

from vale.catalog import get_catalog
from vale.gameplay import career, rules
from vale.gameplay.pokemon import SHINY_WILD, STAT_KEYS, roll_wild_traits
from vale.net import events
from vale.net.protocol import WORD, number
from vale.net.referee import gap
from vale.paths import data_path

SIGHT = 1500            # distância em que um jogador recebe um selvagem
LEAD = 1100             # distância até onde alguém pode conduzir
REACH = 900             # distância em que um jogador ainda participa da luta
STRIDE = 340            # passo mais largo aceito de um selvagem por segundo
SHARE = .05             # parte da vida que dá direito ao prêmio
CALM = 8.               # sem luta por este tempo, a vida volta
SHY = 45.               # as Clefairy assustadas ficam escondidas
WALK, FIGHT, ALERT = 1, 2, 4
KINDS = ('lead', 'hit', 'mend', 'cast', 'use', 'fx', 'claim', 'ball', 'shy')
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
    claimed: float = -9.
    struck: float = -99.
    threat: dict = field(default_factory=dict)
    rev: int = 0                # mudou alguma coisa
    stats: dict = field(default_factory=dict)
    status: list | None = None  # [efeito, fim, próximo dano, contagem, de quem]
    guard: float = -9.          # defesa erguida até este instante
    cure: float = -9.           # começou um golpe que recupera vida
    cast: float = -9.
    moved: float = 0.
    core: int = 0               # mudou algo que também interessa ao condutor

    @property
    def group(self):
        return self.spec['id'].split('#')[0]

    def touch(self, core=True):
        self.rev += 1
        self.core += core

    def row(self):
        return [self.i, self.gen, self.hp, self.x, self.y, self.face, self.flags, self.own]

    def birth(self):
        q = self.traits
        return [self.i, self.gen, int(self.alive), q['level'], int(q['shiny']), [q['ivs'][k] for k in STAT_KEYS],
                q['nature'], self.hp, self.x, self.y, self.top]


@dataclass
class Body:
    """Corpo de um derrotado, à espera de uma Pokébola."""
    spec: dict
    traits: dict
    x: float
    y: float
    owners: set                 # quem ajudou, com preferência no começo
    kind: str | None            # efeito de status na hora da queda
    free: float                 # quando qualquer um pode lançar
    until: float
    balls: int
    busy: float = -9.           # há uma Pokébola nele até este instante


class Wilds:
    def __init__(self, world):
        self.world = world
        self.bodies = {}        # (número, geração) -> Body
        self.news = []          # (instante, texto) para contar a todos depois da animação
        self.all = [Wild(i, spec) for i, spec in enumerate(table())]
        self.centers = {w.spec['id']: w.spec['home'] for w in self.all}
        self.shy = 0.
        self.wait = 0.
        for w in self.all:
            self.born(w, not w.spec.get('night') and not w.spec.get('event'), 0)
            if w.spec.get('event'):
                w.back = float('inf')       # só aparece quando events.py chama

    # ----- vida e morte -----------------------------------------------------
    def born(self, w, alive=True, odds=SHINY_WILD):
        w.gen += 1
        w.traits = roll_wild_traits(self.world.rng, w.spec['levels'], 0 if w.spec.get('event') == 'boss' else odds)
        w.top = w.hp = rules.wild_top(w.traits['level'], w.traits['ivs']['hp'], w.traits['shiny'])
        w.x, w.y = w.spec['home']
        w.alive, w.back = alive, 0.
        w.own = w.flags = 0
        w.stats = rules.wild_stats(w.spec['species'], w.traits)
        w.struck = -99.
        w.threat, w.status = {}, None
        w.guard = w.cure = -9.
        w.moved = self.world.t
        w.touch()
        return w

    def fall(self, w):
        """Derrotado. Quem ajudou de verdade e está por perto leva o prêmio e a preferência no corpo."""
        t = self.world.t
        by = [k for k, d in w.threat.items() if d >= (SHARE if w.spec.get('event') != 'boss' else events.SHARE) * w.top and self.near(self.world.players.get(k), w)]
        shares = self.shares(w, by)
        kind = w.status[0] if w.status and w.status[1] > t else None
        body = int(w.spec.get('event') != 'boss')
        if body:
            rare = w.traits['shiny']
            self.bodies[w.i, w.gen] = Body(w.spec, w.traits, w.x, w.y, {*by, *(q[0] for q in shares)}, kind, t + rules.BODY_OWNER,
                                           t + (rules.BODY_SHINY if rare else rules.BODY_TIME), rules.SHINY_BALLS if rare else 1)
        w.alive, w.back = False, t + w.spec['respawn']
        w.own = w.flags = w.hp = 0
        self.world.tell(dict(t='fell', i=w.i, gen=w.gen, by=by, group=shares, body=body, k=kind or ''))
        if w.spec.get('event'):
            self.world.events.fell(w, by, 0)
        self.world.feats.fell(w, by, 0)

    def shares(self, w, by):
        """% da experiência de cada um: a parte do grupo e o nível do clã."""
        out = dict(self.world.social.shares(w, by))
        for uid in {*out, *by}:
            more = self.world.clans.bonus(self.world.players[uid]) if uid in self.world.players else 0
            if more:
                out[uid] = out.get(uid, 100) + more
        return [[uid, n] for uid, n in out.items()]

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
        if not isinstance(rows, list) or len(rows) > 120:
            return False
        for q in rows:
            if not (isinstance(q, list) and len(q) == 6 and all(type(v) is int for v in (q[0], q[1], q[4], q[5]))
                    and 0 <= q[0] < len(self.all) and number(q[2], -1e6, 1e6) and number(q[3], -1e6, 1e6)
                    and 0 <= q[4] < 8 and 0 <= q[5] < 8):
                return False
            w = self.all[q[0]]
            if w.own != me.id or w.gen != q[1] or not w.alive:
                continue
            hx, hy = w.spec['home']
            if abs(q[2] - hx) > 1200 or abs(q[3] - hy) > 1200:
                continue                    # longe demais do próprio território
            if gap((w.x, w.y), q[2:4]) > 90 + STRIDE * (self.world.t - w.moved):
                continue                    # nenhum selvagem corre tanto
            w.moved = self.world.t
            w.x, w.y, w.face, w.flags = q[2], q[3], q[4], q[5]
            w.touch(False)
        return True

    def wet(self, me, w):
        t = self.world.t
        return 0. if w.spec.get('cave') else float(self.world.sky in ('Chuva', 'Tempestade') or t - me.hands.dance < 45)

    def reply(self, w, me, key, n=0, e=1., c=0):
        """Conta o golpe para quem bateu e, se doeu, para quem está perto."""
        msg = dict(t='hurt', i=w.i, gen=w.gen, n=n, by=me.id, hp=w.hp, m=key, e=e, c=c)
        me.send(msg)
        if n:
            self.relay(w, msg, me)

    def on_hit(self, me, w, fresh, msg):
        """O jogo avisa que um golpe já lançado alcançou o selvagem. O dano é calculado aqui.

        `most` limita o dano e só serve para bater mais fraco, nas aulas de Carvalho.
        """
        key, most, t = msg.get('m'), msg.get('most'), self.world.t
        if not isinstance(key, str) or not WORD.fullmatch(key) or most is not None and not (type(most) is int and most >= 0):
            return False
        if not fresh or not self.near(me, w, REACH):
            me.send(dict(t='hurt', i=w.i, gen=msg['gen'], n=0, by=me.id, hp=w.hp, m=key, e=1., c=0))
            return True
        if key == 'confusion_hit':          # confuso, ele se machuca sozinho
            good = w.own == me.id and w.status and w.status[0] == 'confusion' and t - w.struck > .2
            self.hurt(me, w, key, 10 if good else 0)
            return True
        cast = me.hands.land(key, w.i, (w.x, w.y), t)
        if cast is None or key != 'shot' and cast.move['power'] <= 0:
            self.reply(w, me, key)
            return True
        res = me.hands.damage(cast, w.spec['species'], w.traits['level'], w.stats, self.world.rng, self.wet(me, w))
        n = max(1, round(res.amount * .6)) if res.amount and t < w.guard else res.amount
        self.hurt(me, w, key, n if most is None else min(n, most), res.effectiveness, int(res.crit))
        chance = rules.move_status_chance(cast.move['name']) if key != 'shot' else None
        if chance and w.alive and n and self.world.rng.random() < chance[1]:
            self.afflict(me, w, chance[0])
        return True

    def hurt(self, me, w, key, n, e=1., c=0):
        w.hp = max(0, w.hp - n)
        w.struck = self.world.t
        mine = w.threat[me.id] = w.threat.get(me.id, 0) + n
        self.reply(w, me, key, n, e, c)
        if w.spec.get('event') == 'boss':
            self.world.events.hit(me, w, n)
        if not w.hp:
            return self.fall(w)
        if w.own != me.id and (not w.flags & FIGHT or mine > 1.25 * w.threat.get(w.own, 0) + 10):
            self.lead(w, me.id, True)       # vira-se contra quem mais o machuca
        w.touch()

    def afflict(self, me, w, kind, seconds=None, but=None):
        """Efeito de status, igual para todos os que estão vendo."""
        t = self.world.t
        _, _, time, every = rules.STATUS_META[kind]
        time = seconds or time
        w.status = [kind, t + time, t + every if every else 1e18, 0, me.id]
        self.relay(w, dict(t='fx', i=w.i, gen=w.gen, k=kind, s=time), but)

    def ache(self, w):
        """Queimadura e veneno."""
        kind, end, due, n, uid = w.status
        t = self.world.t
        if t >= end:
            w.status = None
            return
        me = self.world.players.get(uid)
        if t < due or me is None:
            return
        w.status[2] += rules.STATUS_META[kind][3]
        w.status[3] = n + 1
        self.hurt(me, w, kind, 6 if kind == 'burn' else 5 + 2 * (n + 1))

    def on_mend(self, me, w, fresh, msg):
        n = msg.get('n')
        if type(n) is not int or n < 1:
            return False
        if fresh and w.own == me.id and self.world.t - w.cure < 4:
            w.cure = -9.
            most = w.top // (50 if w.spec.get('event') == 'boss' else 4)    # um chefe não recupera a luta inteira
            w.hp = min(w.top, w.hp + min(n, most))
            w.touch()
        return True

    def on_cast(self, me, w, fresh, msg):
        if not self.aimed(msg):
            return False
        key, t = msg['m'], self.world.t
        known = rules.book(w.spec['species']).get(key)
        if fresh and w.own == me.id and known and known[0] <= w.traits['level'] and t - w.cast > .7:
            w.cast = t
            if key in ('soft_boiled', 'absorb'):
                w.cure = t
            if key in ('harden', 'barrier'):
                impact = get_catalog().moves[key]['impact']
                w.guard = t + max(rules.WINDUP, impact) + 4
            self.relay(w, dict(t='cast', i=w.i, gen=w.gen, m=key, x=msg['x'], y=msg['y']), me)
        return True

    def on_fx(self, me, w, fresh, msg):
        """Golpe de efeito que alcançou o selvagem."""
        key = msg.get('m')
        if not isinstance(key, str) or not WORD.fullmatch(key):
            return False
        if fresh and self.near(me, w, REACH):
            cast = me.hands.land(key, w.i, (w.x, w.y), self.world.t)
            kind = 'sleep' if key == 'support' else rules.INFLICTS.get(cast.move['name']) if cast else None
            if cast and kind:
                w.struck = self.world.t
                w.threat[me.id] = w.threat.get(me.id, 0) + 1
                if w.own != me.id and not w.flags & FIGHT:
                    self.lead(w, me.id, True)
                self.afflict(me, w, kind, but=me)
        return True

    def on_claim(self, me, w, fresh, msg):
        """Um jogador chegou perto de um selvagem calmo conduzido por outro."""
        t = self.world.t
        if fresh and not w.flags & (FIGHT | ALERT) and t - w.claimed > 2 and self.near(me, w, 500):
            w.claimed = t
            self.lead(w, me.id)
        return True

    def on_ball(self, me, w, fresh, msg):
        """Pokébola no corpo. Um lance por vez, e o resultado é sorteado aqui."""
        ball, seat, t, why = msg.get('m'), me.seat, self.world.t, ''
        if ball not in rules.BALL_CATCH_RATE:
            return False
        body = self.bodies.get((w.i, msg['gen']))
        gone = not fresh and (body is None or t > body.until + 1)
        if fresh:
            why = 'Chefes do mundo não podem ser capturados.' if w.spec.get('event') == 'boss' else 'Derrote o selvagem primeiro.'
        elif gone:
            why = 'O corpo não está mais aqui.'
        elif t < body.busy:
            why = 'Outro treinador lançou a Pokébola antes.'
        elif t < body.free and me.id not in body.owners:
            why = 'Este ainda é de quem o derrotou.'
        elif self.gap(me, body.x, body.y) > REACH:
            why = 'Chegue mais perto do corpo'
        elif not seat or not seat.throw(ball):
            why = 'O servidor ainda está conferindo a sua mochila. Tente de novo.'
        won = False
        if not why:
            species, rare = body.spec['species'], body.traits['shiny']
            won = self.world.rng.random() < rules.body_chance(ball, species, msg.get('b') is True, body.kind, rare,
                                                                      career.skill(me.hands.journal, 'rastreador'))
            body.balls -= 1
            body.busy = t + rules.ball_time(species, rare, won)
            if won:
                me.hands.fresh[species] = body.traits['level']
                self.world.feats.fell(w, [me.id], me.id)
                if rare:
                    seat.lucky += 1
                    self.news.append((body.busy, f'{me.name} capturou um {species.capitalize()} Shiny!'))
            if won or not body.balls:
                del self.bodies[w.i, msg['gen']]
            for p in self.world.players.values():
                if p is not me and self.gap(p, body.x, body.y) < SIGHT:
                    p.send(dict(t='toss', i=w.i, gen=msg['gen'], by=me.id, m=ball, s=int(won)))
        me.send(dict(t='held', i=w.i, gen=msg['gen'], ok=int(not why), why=why, s=int(won), gone=int(gone)))
        return True

    @staticmethod
    def aimed(msg):
        return (isinstance(msg.get('m'), str) and bool(WORD.fullmatch(msg['m']))
                and number(msg.get('x'), -1e6, 1e6) and number(msg.get('y'), -1e6, 1e6))

    def use(self, me, msg):
        """Golpe do parceiro de um jogador, para os outros verem."""
        if not self.aimed(msg):
            return False
        key, support = msg['m'], msg['m'] == 'support'
        match = self.world.arena.of(me)
        if match:
            return not support and self.world.arena.use(match, me, key, msg.get('u'), (msg['x'], msg['y'])) or True
        cast = me.hands.begin(key, msg.get('u'), (msg['x'], msg['y']), self.world.t)
        if cast is None or support:
            return True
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
            self.bodies = {k: b for k, b in self.bodies.items() if t < max(b.until, b.busy)}
            awake, fresh, gone = dark(world.hour) and t >= self.shy, [], []
            for w in self.all:
                night = w.spec.get('night')
                if not w.alive:
                    if t >= w.back and (awake or not night):
                        fresh.append(self.born(w))
                elif night and not awake and not w.flags & FIGHT:
                    w.alive, w.own = False, 0
                    gone.append([w.i, w.gen])
                if w.alive:
                    self.assign(w)
                    if w.hp < w.top and not w.flags & FIGHT and t - w.struck > (CALM if w.spec.get('event') != 'boss' else 40):
                        w.hp, w.threat, w.status = w.top, {}, None
                        if w.spec.get('event') == 'boss':
                            self.world.events.reset(w)
                        w.touch()
            if fresh:
                world.tell(dict(t='born', w=[w.birth() for w in fresh]))
            if gone:
                world.tell(dict(t='hid', w=gone))
        for q in [q for q in self.news if t >= q[0]]:
            self.news.remove(q)
            world.tell(dict(t='note', text=q[1]))
        for w in self.all:
            if w.status and w.alive:
                self.ache(w)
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
