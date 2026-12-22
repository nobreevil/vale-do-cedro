"""Os selvagens de todos, vistos por um jogo.

`WildSpawn.remote` diz que outro jogador conduz aquele selvagem: aqui ele só é
acompanhado. Os conduzidos por este jogo usam a inteligência de sempre e têm a
posição enviada. A vida, a queda e a captura valem quando o servidor confirma,
por isso `Game.wound` passa por `hit`.
"""
from math import inf, tau
from random import Random

from pygame import Vector2 as V

from vale.gameplay import contracts, flow, instinct, mob, tutorial
from vale.gameplay.combat import MOVES_BY_ID
from vale.gameplay.pokemon import NATURE_NAMES, STAT_KEYS
from vale.gameplay.skills import CONTACT
from vale.net.protocol import number
from vale.net.wilds import ALERT, EFFECTS, FIGHT, REACH, SIGHT, WALK, table

RATE = 8                # posições dos selvagens por segundo
DELAY = .26             # quanto atrás os conduzidos por outros são vistos
JUMP = 190
QUIET = 6.              # sem golpe meu por este tempo, a luta dos outros não é minha
MOVE_ID = {move: key for key, move in MOVES_BY_ID.items()}
BLUR = Random()


def primary(g):
    """O encontro principal do modo sozinho, como um selvagem igual aos outros."""
    from vale.gameplay.spawns import WildSpawn
    q = g.primary_spec
    return WildSpawn(dict(id=q['id'], species=q['species'], level_range=q['level_range'], temper='arisco',
                          route=[tuple(pt) for pt in g.initial_route]), 47, BLUR)


def whole(*values):
    return all(type(v) is int for v in values)


class Hunt:
    def __init__(self, net):
        self.net = net
        self.g = None
        self.all = []
        self.ready = False      # a lista do servidor já chegou
        self.wait = 0.
        self.sent = {}
        self.asked = None       # Pokébola esperando a resposta
        self.casts = []         # golpes de selvagens conduzidos por outros, até o impacto

    def start(self, g):
        from vale.gameplay.spawns import WildSpawn
        self.g = g
        known = {sp.id: sp for sp in g.spawns.spawns}
        self.all = []
        for i, q in enumerate(table()):
            sp = known.get(q['id'])
            if sp is None and q.get('event'):
                x, y = q['home']
                sp = WildSpawn(dict(id=q['id'], species=q['species'], level_range=q['levels'], temper='territorial' if q['event'] == 'boss' else 'agressivo',
                                    route=[(x, y), (x + 48, y + 20), (x - 48, y + 20)]), 300 + i, BLUR)
                sp.titan, sp.alive = q['event'] == 'boss', False
                g.spawns.spawns.append(sp)
            elif sp is None:
                sp = primary(g)
                g.spawns.spawns.append(sp)
            sp.net = i
            self.all.append(sp)
        if g.spawns.selected:
            g.spawns.release(g)
        self.alone()

    def alone(self):
        """No mundo online o encontro principal é um selvagem comum, então o campo dele fica vazio."""
        g = self.g
        if g.spawns.selected is None and not g.herd.selected:
            g.hp, g.primary_respawn_at = 0, inf

    # ----- consultas ----------------------------------------------------------
    def shared(self, sp):
        return self.ready and sp is not None and sp.net is not None

    def target(self, g):
        sp = g.spawns.selected
        return sp if self.shared(sp) else None

    def shadowed(self, g):
        """O alvo é conduzido por outro jogador."""
        sp = g.spawns.selected
        return sp is not None and sp.remote

    def find(self, msg):
        i, gen = msg.get('i'), msg.get('gen')
        if whole(i, gen) and 0 <= i < len(self.all) and self.all[i].gen == gen:
            return self.all[i]

    def tell(self, kind, sp, **more):
        self.net.link.send(dict(t=kind, i=sp.net, gen=sp.gen, **more))

    # ----- o que este jogador faz ------------------------------------------------
    @staticmethod
    def key(by):
        """Nome do golpe na rede. `by` é um Move ou 'shot', 'support' e 'confusion_hit'."""
        return by if isinstance(by, str) else MOVE_ID.get(by, '')

    def hit(self, g, amount, by):
        """O golpe `by` alcançou o alvo. `amount` é só a previsão: o servidor calcula o dano.

        False quando o selvagem é só deste jogo.
        """
        sp = self.target(g)
        if sp is None:
            return False
        n = int(amount)
        if n > 0:
            self.tell('hit', sp, m=self.key(by), **(dict(most=n) if tutorial.active(g) else {}))
            sp.debt.append((self.net.t, n))
            sp.mine = g.t
            g.hp = max(1, g.hp - n)
        return True

    def mend(self, g, amount):
        sp = self.target(g)
        if sp and not sp.remote and amount > 0:
            self.tell('mend', sp, n=int(amount))

    def inflict(self, g, effect, by):
        sp = self.target(g)
        if sp:
            sp.mine = g.t
            effect.next_tick = inf      # queimadura e veneno contam no servidor
            self.tell('fx', sp, m=self.key(by))

    def cast(self, g):
        """O selvagem conduzido aqui começou um golpe."""
        sp = self.target(g)
        if sp and not sp.remote and g.foe_move in MOVE_ID:
            self.tell('cast', sp, m=MOVE_ID[g.foe_move], x=round(g.foe_aim.x, 1), y=round(g.foe_aim.y, 1))

    def use(self, g, move, aim):
        """Golpe do parceiro. O servidor confere e mostra aos vizinhos."""
        if self.ready and self.key(move):
            self.net.link.send(dict(t='use', m=self.key(move), u=g.progress.key, x=round(aim.x, 1), y=round(aim.y, 1)))

    def claim(self, sp):
        """Um selvagem calmo percebeu este jogador: pede para conduzir."""
        if not sp.flags & (FIGHT | ALERT) and self.net.t - sp.asked > 1:
            sp.asked = self.net.t
            self.tell('claim', sp)

    def ask(self, g, ball):
        """Pede a vez para lançar a Pokébola. False quando o selvagem é só deste jogo."""
        sp = self.target(g)
        if sp is None:
            return False
        if self.asked is None or self.net.t - self.asked[2] > 2:
            self.asked = sp, ball, self.net.t
            self.tell('ball', sp, m=ball, b=bool(g.berry_buff))
        return True

    def free(self, g, success):
        """A Pokébola terminou."""
        sp = self.target(g)
        if sp:
            self.tell('free', sp, ok=bool(success))

    def scare(self):
        if self.ready:
            self.net.link.send(dict(t='shy'))

    # ----- o que chega ---------------------------------------------------------------
    def receive(self, msg):
        call = getattr(self, 'on_' + msg['t'], None)
        if call is None or not self.g:
            return False
        call(msg)
        return True

    def adopt(self, row):
        """Um indivíduo como o servidor o descreve."""
        if not (isinstance(row, list) and len(row) == 11):
            return
        i, gen, alive, level, shiny, ivs, nature, hp, x, y, top = row
        if not (whole(i, gen, alive, level, shiny, hp, top) and 0 <= i < len(self.all) and 1 <= level <= 100 and hp >= 0 and 0 < top <= 10 ** 6
                and isinstance(ivs, list) and len(ivs) == len(STAT_KEYS) and whole(*ivs) and all(0 <= v <= 31 for v in ivs)
                and nature in NATURE_NAMES and number(x, -1e6, 1e6) and number(y, -1e6, 1e6)):
            return
        g, sp = self.g, self.all[i]
        self.drop(sp)
        sp.spawn(BLUR, g.t)
        sp.traits = dict(level=level, ivs=dict(zip(STAT_KEYS, ivs)), nature=nature, shiny=bool(shiny))
        sp.level, sp.shiny = level, bool(shiny)
        sp.max_hp = top
        sp.hp = sp.truth = max(1, min(sp.max_hp, hp))
        sp.pos.update(x, y)
        sp.gen, sp.alive, sp.remote, sp.away = gen, bool(alive), True, False
        sp.flags, sp.held, sp.samples, sp.debt = 0, 0, [], []
        sp.mine, sp.born = -99., g.t
        self.sent.pop(i, None)

    def drop(self, sp):
        """Tira o selvagem da luta deste jogador, sem prêmio."""
        g = self.g
        if g.spawns.selected is sp:
            g.statuses.clear('foe')
            g.telegraphs.clear()
            g.spawns.release(g)
            mob.follow(g)
        g.statuses.clear(sp)
        sp.engaged = False
        sp.fight = None

    def on_wilds(self, msg):
        g = self.g
        rows = msg.get('w')
        if not isinstance(rows, list):
            return
        if g.attempt and g.spawns.selected in self.all:     # a conexão voltou no meio de uma captura
            g.progress.pack[g.progress.ball_indices()[g.attempt.ball]] += 1
            g.attempt = None
            g.msg('A conexão voltou. A Pokébola foi devolvida.')
        self.ready, self.asked = True, None
        self.casts, self.sent = [], {}
        for row in rows:
            self.adopt(row)
        self.alone()

    def on_born(self, msg):
        for row in msg.get('w') if isinstance(msg.get('w'), list) else ():
            self.adopt(row)

    def on_hid(self, msg):
        for q in msg.get('w') if isinstance(msg.get('w'), list) else ():
            if isinstance(q, list) and len(q) == 2:
                sp = self.find(dict(i=q[0], gen=q[1]))
                if sp:
                    self.drop(sp)
                    sp.alive = False

    def on_wild(self, msg):
        g = self.g
        for q in msg.get('w') if isinstance(msg.get('w'), list) else ():
            if not (isinstance(q, list) and len(q) == 9 and whole(q[0], q[1], q[2], *q[5:]) and 0 <= q[5] < 8
                    and number(q[3], -1e6, 1e6) and number(q[4], -1e6, 1e6)):
                continue
            sp = self.find(dict(i=q[0], gen=q[1]))
            if sp is None:
                continue
            _, _, hp, x, y, face, flags, own, held = q
            mine = own == self.net.id
            if held and held != self.net.id and not sp.held:
                self.drop(sp)
                sp.alive = False
            elif sp.held and not held:
                sp.alive = True
            sp.held = held if held != self.net.id else 0
            if mine:
                if sp.remote:
                    self.take(sp)
            else:
                sp.remote, sp.flags = True, flags
                self.push(sp, V(x, y), face)
            self.truth(sp, hp)

    def take(self, sp):
        """Este jogo passa a conduzir, a partir de onde o selvagem aparece."""
        g = self.g
        sp.remote, sp.samples = False, []
        sp.actor.walking = False
        sp.ai.state = 'Patrulha'
        self.casts = [c for c in self.casts if c[1] is not sp]
        if g.spawns.selected is sp:
            g.wait = g.t + .6
            g.next = max(g.next, g.t + 1.)
            g.counter = False
        else:
            sp.wait = g.t + .6
            if sp.fight:
                sp.fight['next'] = max(sp.fight['next'], g.t + 1.)
                sp.fight['counter'] = False

    def push(self, sp, pos, face):
        now, old = self.net.t, sp.samples[-1] if sp.samples else None
        if old:
            if old[1].distance_to(pos) > JUMP:
                sp.samples = []
            elif now - old[0] > 2 / RATE:
                sp.samples.append((now - 1 / RATE, *old[1:]))
        elif sp.pos.distance_to(pos) < JUMP:
            sp.samples = [(now - DELAY, sp.pos.copy(), face)]
        sp.samples = (sp.samples + [(now, pos, face)])[-24:]

    def truth(self, sp, hp=None):
        """Vida do servidor menos os golpes que ele ainda não respondeu."""
        g = self.g
        if hp is not None:
            sp.truth = max(0, min(sp.max_hp, hp))
        sp.debt = [d for d in sp.debt if self.net.t - d[0] < 3]
        sp.hp = max(1, sp.truth - sum(n for _, n in sp.debt))
        if g.spawns.selected is sp:
            g.hp = sp.hp

    def on_hurt(self, msg):
        sp, n, by, hp = self.find(msg), msg.get('n'), msg.get('by'), msg.get('hp')
        if sp is None or not whole(n, by, hp):
            return
        if by == self.net.id:
            if msg.get('m') not in ('burn', 'poison'):
                sp.debt = sp.debt[1:]
            if n and sp.alive:
                self.show(sp, n, msg)
        elif n and sp.alive:
            sp.struck = self.g.t
            if self.seen(sp):
                self.g.popup(sp.pos + V(38, -sp.actor.rig.tag + 14), str(n), 'b9d4e8', 16, .8)
        self.truth(sp, hp)

    def show(self, sp, n, msg):
        """Número do meu golpe, como o servidor calculou."""
        from vale.gameplay.tactics import STATUS_META, DamageResult
        g, key, e, crit = self.g, msg.get('m'), msg.get('e'), bool(msg.get('c'))
        at, tall = (g.foe if sp is g.spawns.selected else sp.pos), sp.actor.rig.tag
        if key in ('burn', 'poison'):
            g.popup(at + V(-38, -tall + 10), f'-{n}', STATUS_META[key][1], 15, .85)
        elif key == 'shot':
            g.popup(at + V(38, -tall + 20), str(n), 'ffe259' if crit else 'ffe6a0', 20 if crit else 15, .65)
        elif isinstance(key, str) and key in MOVES_BY_ID and number(e, 0, 4):
            move = MOVES_BY_ID[key]
            res = DamageResult(n, e, False, crit, move.element)
            if sp is g.spawns.selected:
                g.show_hit(res, move, True)
            else:
                with mob.lens(g, sp):
                    g.show_hit(res, move, True)

    def seen(self, sp):
        g = self.g
        return not g.room and sp.pos.distance_to(g.pos) < 1000

    def on_fell(self, msg):
        """O servidor confirmou a queda. O prêmio vai para quem ajudou."""
        g, sp, by, ball = self.g, self.find(msg), msg.get('by'), msg.get('ball')
        if sp is None or not isinstance(by, list) or type(ball) is not int:
            return
        me = self.net.id
        rows = msg.get('group')
        part = next((q[1] / 100 for q in rows if isinstance(q, list) and len(q) == 2 and q[0] == me and number(q[1], 0, 200)), 0) if isinstance(rows, list) else 0
        prize = part or float(me in by)
        if not sp.alive and not sp.held:
            return
        if ball or not self.seen(sp):
            if ball and ball != me and self.seen(sp) and ball in self.net.people:
                g.msg(f'{self.net.people[ball][0]} capturou {sp.species.capitalize()}!')
            self.drop(sp)
        elif g.spawns.selected is sp:
            self.finish(g, prize, me in by)
        else:
            with mob.lens(g, sp):
                self.finish(g, prize, me in by)
        sp.alive, sp.held, sp.remote = False, 0, True
        self.alone()

    @staticmethod
    def finish(g, prize, helped=True):
        target = contracts.encounter(g)
        g.hp = 0
        g.down()
        if prize:
            contracts.victory(g, target, share=prize, helped=helped)

    def on_cast(self, msg):
        """Golpe de um selvagem conduzido por outro jogador."""
        g, sp = self.g, self.find(msg)
        move = MOVES_BY_ID.get(msg.get('m')) if isinstance(msg.get('m'), str) else None
        if (sp is None or not sp.alive or not sp.remote or move is None
                or not (number(msg.get('x'), -1e6, 1e6) and number(msg.get('y'), -1e6, 1e6))):
            return
        from vale.gameplay.tactics import Telegraph
        aim = V(msg['x'], msg['y'])
        delay = max(0., instinct.WINDUP - move.impact)
        marks = []
        if move.name not in instinct.SELF_MOVES:
            marks = [Telegraph(aim.copy(), instinct.size_of(move), g.t, g.t + delay + move.impact, move.name, instinct.color(move))]
        if move.name in ('Harden', 'Barrier'):
            sp.ai.guard_until = g.t + delay + move.impact + 4
        now = dict(foe_move=move, foe_delay=delay, foe_aim=aim, pulse=g.t, counter=False, foe_sound=False, telegraphs=marks)
        if g.spawns.selected is sp:
            if last := instinct.held(g):
                g.foe_blows.append(dict(last, counter=False))
            for name, value in now.items():
                setattr(g, name, value)
        else:
            old = sp.fight or mob.fresh()
            if g.t - old['pulse'] < old['foe_delay'] + old['foe_move'].duration:
                old['foe_blows'].append({name: old[name] for name in instinct.CAST})
            old['foe_blows'] = [b for b in old['foe_blows'] if g.t - b['pulse'] < 3]
            sp.fight = {**old, **now}
        sp.landed = False
        if marks:
            self.casts.append((marks[0].impact, sp, move, marks[0]))
        if self.seen(sp) and sp.pos.distance_to(g.pos) < 620:
            g.audio(move.sound)

    def on_fx(self, msg):
        g, sp, kind, time = self.g, self.find(msg), msg.get('k'), msg.get('s')
        if sp is None or not sp.alive or kind not in EFFECTS or not number(time, 0, 10):
            return
        effect = g.statuses.apply('foe' if g.spawns.selected is sp else sp, kind, g.t, time)
        effect.next_tick = inf          # a queimadura e o veneno contam no servidor
        if self.seen(sp):
            g.popup(sp.pos - V(0, sp.actor.rig.tag), effect.label, effect.color, 15, 1.1)

    def on_held(self, msg):
        g, sp = self.g, self.find(msg)
        asked, self.asked = self.asked, None
        if not msg.get('ok'):
            why = msg.get('why')
            g.msg(why[:80] if isinstance(why, str) and why else 'Ele não está mais aqui.')
            return
        if sp is None:
            return
        if asked and asked[0] is sp and g.spawns.selected is sp and sp.alive and g.life and not (g.attempt or g.swapping or g.room or g.whiteout_age is not None):
            g.throw(asked[1], bool(msg.get('s')))
        else:
            self.tell('free', sp, ok=False)

    def on_use(self, msg):
        peer = self.net.peers.get(msg.get('id')) if whole(msg.get('id')) else None
        key = msg.get('m')
        if peer and isinstance(key, str) and number(msg.get('x'), -1e6, 1e6) and number(msg.get('y'), -1e6, 1e6):
            move = MOVES_BY_ID.get(key)
            if move or key == 'shot':
                peer.use(move, V(msg['x'], msg['y']), self.g.t)
                if move and not peer.room and not self.g.room and peer.pos.distance_to(self.g.pos) < 620:
                    self.g.audio(move.sound)

    # ----- a cada passo ------------------------------------------------------------------
    def tick(self, g, dt):
        if self.ready and not self.net.on:
            self.lost()
        self.alone()
        if not self.ready:
            return
        self.wait -= dt
        if self.wait <= 0:
            self.wait = 1 / RATE if self.net.people else 1.
            self.send(g)
        for cast in [c for c in self.casts if g.t >= c[0]]:
            self.casts.remove(cast)
            self.land(g, *cast[1:])

    def lost(self):
        """Sem conexão cada jogo volta a cuidar dos próprios selvagens."""
        self.ready, self.asked, self.casts = False, None, []
        for sp in self.all:
            if sp.remote and sp.alive:
                self.take(sp)
            elif sp.held:
                sp.alive = True
            elif not sp.alive:
                sp.respawn_at = self.g.t + sp.respawn_delay
            sp.remote, sp.held, sp.debt = False, 0, []

    def send(self, g):
        rows = []
        for sp in self.all:
            if sp.remote or not sp.alive or g.attempt and sp is g.spawns.selected:
                continue
            own = sp is g.spawns.selected
            pos = g.foe if own else sp.pos
            flags = (WALK * sp.actor.walking | FIGHT * bool(own and g.active or sp.engaged)
                     | ALERT * (sp.ai.state in ('Alerta', 'Retorno')))
            now = [sp.net, sp.gen, round(pos.x, 1), round(pos.y, 1), int(sp.actor.facing) % 8, flags]
            if self.sent.get(sp.net) != now:
                self.sent[sp.net] = now
                rows.append(now)
        for i in range(0, len(rows), 40):
            self.net.link.send(dict(t='lead', w=rows[i:i + 40]))

    def land(self, g, sp, move, mark):
        """O golpe foi mirado em outro parceiro, mas a área alcança quem estiver lutando nela."""
        mark.resolved = True
        if (g.duel or not sp.alive or not g.active or not g.standing or g.room or g.attempt or g.swapping or g.t < g.dodge_invuln
                or mark.outside(g.prey)):
            return
        sp.landed = True
        if g.spawns.selected is sp:
            now, g.foe_move = g.foe_move, move
            g.take_hit()
            g.foe_move = now
        else:
            with mob.lens(g, sp):
                g.foe_move = move
                g.take_hit()

    def follow(self, g, sp, dt):
        """Um passo de um selvagem conduzido por outro jogador."""
        own = sp is g.spawns.selected
        pos, actor = g.foe if own else sp.pos, sp.actor
        t = self.net.t - DELAY
        while len(sp.samples) > 2 and sp.samples[1][0] <= t:
            sp.samples.pop(0)
        step = 0
        if sp.samples:
            a, b = sp.samples[0], sp.samples[min(1, len(sp.samples) - 1)]
            k = max(0., min(1., (t - a[0]) / (b[0] - a[0]))) if b[0] > a[0] else 1.
            new = a[1].lerp(b[1], k)
            step = pos.distance_to(new)
            pos.update(new)
            actor.facing = (b if k > 0 else a)[2]
        actor.walking = .01 < step < 60
        if actor.walking:
            actor.phase = (actor.phase + tau * step / actor.rig.stride) % tau
        fight = bool(sp.flags & FIGHT)
        sp.ai.state = 'Alerta' if sp.flags & ALERT and not fight else 'Perseguição' if fight else 'Patrulha'
        sp.ai.record(pos)
        if own:
            sp.hp = g.hp
            return                  # o alvo reage junto com o resto da cena, em Game
        if sp.fight:
            sp.fight['telegraphs'] = [q for q in sp.fight['telegraphs'] if not q.resolved and g.t <= q.impact + .12]
        if sp.engaged and g.t - sp.mine > QUIET:
            sp.engaged = False
        actor.react(dt, fight, sp.hp / sp.max_hp)

    def shadow(self, g):
        """O alvo deste jogador está com outro: aqui só se decide se a luta continua para mim."""
        sp = g.spawns.selected
        dist = min(g.foe.distance_to(pt) for pt in g.bait)
        if g.active:
            if not flow.loaded(g) and (dist > 365 or not g.life and g.foe.distance_to(g.pos) > 365
                                  or g.t - sp.mine > QUIET and g.t - g.hit > QUIET):
                g.active = False
        elif (dist < sp.ai.profile.notice and g.standing and g.t >= g.calm_until and not g.duel and not g.field.busy
              and not instinct.on_trail(g)):
            self.claim(sp)

    # ----- desenho --------------------------------------------------------------------------
    def images(self, g, s):
        """Pokébolas de outros treinadores, no lugar do selvagem que está dentro."""
        from vale.gameplay.capture import world_frame
        out = []
        area = s.get_rect().inflate(100, 100)
        for sp in self.all:
            at = sp.pos - g.cam
            if sp.held and area.collidepoint(at):
                sway = int(g.t * 2.2) % 4
                out.append((at, world_frame('pokeball', (0, 3, 0, 4)[sway]), sp.actor, 27))
        return out


def stage(g, peer, move, aim, at):
    """O que `foe_fx` precisa para desenhar o golpe do parceiro de um vizinho."""
    from types import SimpleNamespace as N
    return N(foe_move=move, foe_delay=0., foe_duration=move.duration, foe_aim=aim, pulse=at, t=g.t, cam=g.cam, active=True,
             effects=g.effects, foe_shots=(), foe_blows=(), foe=peer.pet_pos, wild=peer.pet, companion=N(rig=N(tag=70)))
