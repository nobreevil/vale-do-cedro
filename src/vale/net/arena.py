"""Duelos entre jogadores, decididos no servidor.

Cada lado entra com a própria equipe, de vida cheia e com o nível limitado ao da equipe
mais fraca. O jogo só manda intenções: golpe, esquiva e troca. Nada do que acontece aqui
mexe no progresso guardado, então perder não custa vida, moedas nem experiência.
"""
from dataclasses import dataclass, field

from vale.catalog import get_catalog
from vale.gameplay import gear, rules
from vale.net.referee import AUTO, AUTO_POWER, AUTO_REACH, NEAR, SLACK, gap, moves

KINDS = ('dodge', 'swap', 'yield')
COUNT = 3.2             # contagem antes do primeiro golpe
POWER = .55             # os golpes doem menos do que contra selvagens, para a luta durar
GRACE = .12             # folga ao defensor, por causa do atraso da rede
SLIP, SLIP_WAIT = .34, rules.SLIP      # duração e recarga da esquiva
SWAP, SWAP_WAIT = 1.2, 3.6      # troca de parceiro
PICK = 6.               # tempo para escolher o próximo depois de um nocaute
LIMIT = 600.            # duração máxima
FAR = 700               # afastar-se do rival é desistir
SHOT = .24
HELPLESS = ('sleep', 'freeze', 'stun')
SHOW = .5               # intervalo do placar para quem assiste


@dataclass
class Side:
    me: object
    team: list
    cur: object
    ready: dict = field(default_factory=dict)
    busy: float = 0.
    slip: float = -9.           # começo da última esquiva
    slipped: float = 0.
    entered: float = -9.        # quando o parceiro em campo passa a valer
    swapped: float = 0.
    pick: float = 0.            # prazo para escolher o próximo
    guard: float = -9.
    status: list | None = None
    fed: float = 0.             # próxima vida devolvida pelo item
    immune: float = -9.
    mega: str | None = None     # forma Mega em cena, uma por duelo
    mega_until: float = 0.
    risen: bool = False

    @property
    def alive(self):
        return sum(q.hp > 0 for q in self.team)

    @property
    def rest(self):
        return self.alive, sum(q.hp / q.top for q in self.team)


@dataclass
class Match:
    a: Side
    b: Side
    begin: float
    cap: int
    blows: list = field(default_factory=list)   # (instante, lado que bate, golpe, mira, quem bate, quando lançou)
    told: float = 0.
    spot: tuple = (0., 0.)      # onde os dois se encontraram

    def sides(self):
        return self.a, self.b

    def side(self, me):
        return self.a if self.a.me is me else self.b

    def other(self, side):
        return self.b if side is self.a else self.a


def squad(me, cap=None):
    data = me.seat.data
    known = {q['uid']: q for q in data['instances']}
    return [rules.Fighter(known[u], cap) for u in data['party'] if u in known]


class Arena:
    def __init__(self, world):
        self.world = world
        self.matches = []

    def of(self, me):
        return next((m for m in self.matches if me in (m.a.me, m.b.me)), None)

    # ----- começo e fim ---------------------------------------------------------
    def fit(self, me):
        """O que impede esta pessoa de duelar agora, ou ''."""
        st = me.state
        if not me.seat or not me.seat.data or not st:
            return f'{me.name} ainda não pode duelar.'
        if self.of(me):
            return f'{me.name} já está em um duelo.'
        if self.world.social.dealing(me) or st['r'] or st['m']:
            return f'{me.name} não pode duelar agora.'
        if any(w.held == me.id or me.id in w.threat and w.alive and self.world.t - w.struck < 6 for w in self.world.wilds.all):
            return f'{me.name} está no meio de uma luta.'
        return ''

    def start(self, a, b):
        cap = min(max(q.real for q in squad(p)) for p in (a, b))
        sides = [Side(p, team := squad(p, cap), team[0]) for p in (a, b)]
        t = self.world.t
        m = Match(*sides, t + COUNT, cap)
        m.spot = tuple((a.state['p'][i] + b.state['p'][i]) / 2 for i in (0, 1))
        self.matches.append(m)
        for s in sides:
            foe = m.other(s)
            s.me.send(dict(t='vs', k='start', id=foe.me.id, cap=cap, wait=COUNT, mine=[[q.uid, q.top] for q in s.team],
                           foes=[[q.form, q.level, q.top, int(q.shiny)] for q in foe.team]))
        self.crowd(m, dict(t='note', text=f'{a.name} e {b.name} vão duelar!'))

    def end(self, m, win, why):
        """`win` é o lado vencedor, ou None no empate."""
        if m not in self.matches:
            return
        self.matches.remove(m)
        if win:
            self.world.feats.won(win.me, m.other(win).me)
        for s in m.sides():
            s.me.send(dict(t='vs', k='end', win=win.me.id if win else 0, why=why))
        names = m.a.me.name, m.b.me.name
        text = f'{win.me.name} venceu o duelo contra {m.other(win).me.name}!' if win else f'O duelo entre {names[0]} e {names[1]} terminou empatado.'
        self.crowd(m, dict(t='note', text=text))
        self.crowd(m, dict(t='ring', a=m.a.me.id, b=m.b.me.id, end=win.me.id if win else -1))

    def leave(self, me):
        m = self.of(me)
        if m:
            self.end(m, m.other(m.side(me)), f'{me.name} saiu do Vale.')

    def part(self, a, b):
        m = self.of(a)
        if m and m is self.of(b):
            self.end(m, None, 'O duelo foi interrompido.')

    def crowd(self, m, msg):
        """Quem assiste de perto."""
        for p in list(self.world.players.values()):
            if p not in (m.a.me, m.b.me) and (self.world.near(p, m.a.me) or self.world.near(p, m.b.me)):
                p.send(msg)

    def both(self, m, msg, show=True):
        for s in m.sides():
            s.me.send(msg)
        if show:
            self.crowd(m, msg)

    # ----- intenções ---------------------------------------------------------------
    def receive(self, me, msg):
        m, kind = self.of(me), msg['t']
        if kind == 'swap' and not isinstance(msg.get('u'), str):
            return False
        if m is None:
            return True
        side, t = m.side(me), self.world.t
        if kind == 'yield':
            self.end(m, m.other(side), f'{me.name} desistiu.')
        elif kind == 'dodge':
            if t >= m.begin and side.cur.hp and t >= side.slipped - SLACK / 3 and not self.helpless(side):
                side.slip, side.slipped = t, max(t, side.slipped) + SLIP_WAIT * side.cur.tempo
        elif kind == 'swap':
            new = next((q for q in side.team if q.uid == msg['u'] and q.hp and q is not side.cur), None)
            if new and t >= m.begin and (not side.cur.hp or t >= max(side.swapped - SLACK, side.busy - SLACK)):
                self.send(m, side, new)
            else:
                me.send(dict(t='vs', k='no', why='A troca ainda não está pronta.'))
        return True

    def send(self, m, side, new):
        t = self.world.t
        self.calm(m, side)
        side.cur, side.entered, side.swapped = new, t + SWAP, t + SWAP_WAIT
        side.status, side.guard, side.immune, side.pick, side.busy = None, -9., -9., 0., t + SWAP
        self.both(m, dict(t='vs', k='swap', by=side.me.id, i=side.team.index(new), u=new.uid, hp=new.hp), False)

    def surge(self, me, uid):
        """Mega Evolução, uma vez por duelo para cada lado."""
        m, t = self.of(me), self.world.t
        side = m.side(me)
        who = side.cur
        form = rules.mega_for(who.held, who.form)
        if side.risen or uid != who.uid or not form or not who.hp or t < max(m.begin, side.entered) - SLACK or self.helpless(side):
            return me.send(dict(t='vs', k='no', why='A Mega Evolução não está pronta.'))
        side.risen, side.mega, side.mega_until = True, form, t + rules.MEGA_TIME
        who.change(form)
        self.both(m, dict(t='vs', k='mega', to=me.id, f=form, time=rules.MEGA_TIME), False)

    def calm(self, m, side):
        if side.mega:
            side.mega = None
            side.cur.change(None)
            self.both(m, dict(t='vs', k='mega', to=side.me.id, f='', time=0), False)

    def helpless(self, side):
        return bool(side.status and side.status[0] in HELPLESS)

    def use(self, m, me, key, uid, aim):
        """Um golpe. Conferido aqui e resolvido em `tick`, no instante do impacto."""
        side, t = m.side(me), self.world.t
        foe, who = m.other(side), side.cur

        def no(why=''):
            me.send(dict(t='vs', k='no', m=key, why=why))
            return True
        if t < m.begin or not who.hp or uid != who.uid or t < side.entered - SLACK or not foe.cur.hp or self.helpless(side):
            return no()
        here, there = me.state['q'], foe.me.state['q']
        if gap(aim, there) > 220:
            aim = there
        if key == 'shot':
            if gap(here, there) > AUTO_REACH + NEAR or t < side.ready.get((uid, key), 0) - SLACK:
                return True
            side.ready[uid, key] = max(t, side.ready.get((uid, key), 0)) + AUTO * who.tempo
            m.blows.append((t + SHOT, side, key, tuple(aim), who, t))
            self.watch(m, me, key, aim, 0)
            return True
        q = who.knows(key)
        if q is None or key in ('transform', 'support'):
            return no('Esse golpe não vale no duelo.')
        d = moves()[key]
        own = d['power'] < 0 or d['name'] in rules.GUARDS + ('Soft-Boiled', 'Splash', 'Teleport')
        if t < side.busy - SLACK or t < side.ready.get((uid, key), 0) - SLACK:
            return no()
        if not own and gap(here, there) > q[1] + NEAR:
            return no('Chegue mais perto')
        side.ready[uid, key] = max(t, side.ready.get((uid, key), 0)) + max(q[2] * who.tempo, 14 if not d['power'] or own else 0)
        wait = 0. if own else max(0., rules.WINDUP - d['impact'])
        side.busy = max(t, side.busy) + rules.chain(d['release'], d['impact'], d.get('contact'))
        m.blows.append((t + wait + d['impact'] + (0 if own else GRACE), side, key, tuple(aim), who, t))
        self.watch(m, me, key, aim, wait)
        return True

    def watch(self, m, me, key, aim, wait):
        """Mostra o golpe ao rival, com o aviso no chão, e a quem assiste."""
        aim = [round(v, 1) for v in aim]
        m.other(m.side(me)).me.send(dict(t='vs', k='cast', m=key, x=aim[0], y=aim[1], wait=round(wait, 3)))
        self.crowd(m, dict(t='use', id=me.id, m=key, x=aim[0], y=aim[1]))

    # ----- resolução ----------------------------------------------------------------
    def land(self, m, side, key, aim, who, cast):
        foe, t, rng = m.other(side), self.world.t, self.world.rng
        if side.cur is not who or not who.hp:
            return
        d = moves().get(key, dict(name='shot', power=AUTO_POWER))
        name = d['name']
        if d['power'] < 0 or name == 'Soft-Boiled':
            return self.heal(m, side, min(-d['power'], who.top // 2) if d['power'] < 0 else round(.3 * who.top))
        if name in rules.GUARDS:
            side.guard = t + 4
            return
        if name == 'Teleport':
            side.slip = t + .7          # um segundo sem ser atingido
            return
        if name == 'Splash' or not foe.cur.hp:
            return
        if side.status and side.status[0] == 'confusion' and key != 'shot' and rng.random() < .25:
            return self.hurt(m, side, 6, 'confusion_hit')
        blind = side.status and side.status[0] == 'paralysis' and rng.random() < .25
        dodged = -GRACE <= t - foe.slip <= SLIP + GRACE * 2
        out = key != 'shot' and gap(foe.me.state['q'], aim) > rules.size_of(d)
        if cast < foe.entered or key != 'shot' and (blind or dodged or out) or key == 'shot' and dodged:
            if cast >= foe.entered:
                self.both(m, dict(t='vs', k='miss', to=foe.me.id))
            return
        if name in rules.DELAYS:
            for q in foe.team:
                for k in rules.book(q.form):
                    foe.ready[q.uid, k] = max(foe.ready.get((q.uid, k), 0), t + 1.6)
            foe.me.send(dict(t='vs', k='late'))
            return
        if name in rules.INFLICTS:
            return self.afflict(m, foe, rules.INFLICTS[name])
        a, b = who, foe.cur
        if key == 'shot':
            element = get_catalog().body(a.body)['types'][0]
            kind = 'special' if element == 'water' else 'physical'
        else:
            element, kind = d['element'], d.get('category', 'special')
        wet = float(self.world.sky in ('Chuva', 'Tempestade'))
        res = rules.compute_damage(d['power'], element, kind, a.body, a.level, a.stats, b.body, b.stats, weather_rain=wet,
                                   torrent=element == 'water' and key != 'shot' and a.hp * 3 <= a.top,
                                   intimidate=b.form == 'stantler' and kind == 'physical' and key != 'shot',
                                   attacker_burned=bool(side.status and side.status[0] == 'burn'), rng=rng, defender_level=b.level,
                                   held=a.held, foe_held=b.held)
        n = res.amount * (POWER if key != 'shot' else .7) * (.6 if t < foe.guard else 1)
        n = max(1, round(n)) if res.amount else 0
        self.hurt(m, foe, n, key, res.effectiveness, int(res.crit))
        if name == 'Absorb' and n:
            self.heal(m, side, n // 2)
        chance = rules.move_status_chance(name)
        if n and foe.cur.hp and chance and rng.random() < chance[1]:
            self.afflict(m, foe, chance[0])

    def hurt(self, m, side, n, key, e=1., c=0):
        q = side.cur
        q.hp = max(0, q.hp - n)
        self.both(m, dict(t='vs', k='hit', to=side.me.id, n=n, hp=q.hp, m=key, e=e, c=c))
        if q.hp:
            return
        self.calm(m, side)
        side.status, m.blows = None, [x for x in m.blows if x[1] is not side]
        if side.alive:
            side.pick = self.world.t + PICK
        else:
            self.end(m, m.other(side), 'Toda a equipe ficou sem energia.')

    def heal(self, m, side, n):
        q = side.cur
        n = min(q.top - q.hp, n)
        q.hp += n
        self.both(m, dict(t='vs', k='heal', to=side.me.id, n=n, hp=q.hp))

    def afflict(self, m, side, kind):
        t = self.world.t
        if side.status or t < side.immune:
            return
        time, every = rules.PET_TIME[kind], rules.STATUS_META[kind][3]
        side.status, side.immune = [kind, t + time, t + every if every else 1e18, 0], t + time + rules.IMMUNE
        self.both(m, dict(t='vs', k='status', to=side.me.id, s=kind, time=time))

    # ----- passagem do tempo -----------------------------------------------------------
    def tick(self, dt):
        t = self.world.t
        for m in list(self.matches):
            due = sorted((q for q in m.blows if q[0] <= t), key=lambda q: q[0])
            m.blows = [q for q in m.blows if q[0] > t]
            for q in due:
                if m in self.matches:
                    self.land(m, *q[1:])
            for s in m.sides():
                if m not in self.matches:
                    break
                if s.mega and t >= s.mega_until:
                    self.calm(m, s)
                part = gear.of(s.cur.held, 'regen', 0)
                if part and 0 < s.cur.hp < s.cur.top and t >= max(s.fed, m.begin):
                    s.fed = t + gear.PULSE
                    self.heal(m, s, max(1, round(part * s.cur.top)))
                if s.status and s.cur.hp:
                    if t >= s.status[1]:
                        s.status = None
                    elif t >= s.status[2]:
                        s.status[2] += rules.STATUS_META[s.status[0]][3]
                        s.status[3] += 1
                        self.hurt(m, s, 6 if s.status[0] == 'burn' else 5 + 2 * s.status[3], s.status[0])
                elif not s.cur.hp and t >= s.pick:
                    self.send(m, s, next(q for q in s.team if q.hp))
            if m not in self.matches:
                continue
            a, b = m.a.me, m.b.me
            if a.state['r'] or b.state['r'] or gap(a.state['p'], b.state['p']) > FAR:
                # Quem se afastou mais do ponto de encontro foi quem saiu.
                gone = max(m.sides(), key=lambda s: (bool(s.me.state['r']), gap(s.me.state['p'], m.spot)))
                self.end(m, m.other(gone), f'{gone.me.name} deixou o duelo.')
            elif t > m.begin + LIMIT:
                x, y = m.a.rest, m.b.rest
                self.end(m, None if x == y else m.a if x > y else m.b, 'O tempo acabou.')
            elif t >= m.told:
                m.told = t + SHOW
                self.crowd(m, dict(t='ring', a=a.id, b=b.id, x=[m.a.alive, len(m.a.team)], y=[m.b.alive, len(m.b.team)]))
