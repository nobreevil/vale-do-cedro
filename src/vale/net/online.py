"""O mundo online visto por um jogo: vizinhos, relógio, clima e conversa.

`Game.net` guarda uma instância. Sem ela (None) o jogo é o de sempre.
"""
from math import tau
from types import SimpleNamespace

from pygame import Vector2 as V

from vale.actors import looks
from vale.engine.motion import Motion
from vale.engine.sky import SKIES
from vale.gameplay import rules
from vale.net.folk import Folk
from vale.net.hunt import Hunt, stage
from vale.net.realm import Realm
from vale.net.ties import Ties
from vale.net.protocol import PLAIN, clean_look, clean_name, clean_state, clean_text, number
from vale.ui.chat import Chat

DELAY = .16             # os vizinhos são vistos um instante atrás, para andar sem saltos
RATE = 12               # posições enviadas por segundo
JUMP = 190              # deslocamento que conta como viagem, não como passo
OWN_SKY = 45            # Rain Dance vale só para quem usou, por este tempo


def place(g):
    """Sala em que o jogador está. Os Centros usam o mesmo cômodo, então a cidade entra no nome."""
    if not g.room:
        return ''
    from vale.world import vale
    city = vale.nearest(g.pos)[0]
    return f"{g.room}-{sum(map(ord, city)) % 1000}"


def outline(g):
    """O que os outros precisam saber para desenhar este jogador."""
    at = g.indoor if g.room else g.pos
    inst = g.progress.instance()
    return dict(p=[round(at.x, 1), round(at.y, 1)], q=[round(g.pet.x, 1), round(g.pet.y, 1)],
                f=int(g.hero.facing) % 8, g=int(g.companion.facing) % 8,
                w=int(bool(g.hero.walking)), u=int(bool(g.companion.walking)),
                r=place(g), k=g.progress.form, l=min(100, int(g.progress.level)), n=min(999, g.progress.journal.level), s=int(bool(inst.shiny)),
                a=int(g.life > 0), h=min(100, -(-100 * int(g.life) // max(1, g.progress.max_hp))), m=g.field.mode or '',
                b=rules.mega_mark(g.mega.form if g.mega else None))


def rises(old, new):
    """O mesmo parceiro com nível maior ou na forma seguinte. Troca de parceiro não conta."""
    if old['k'] == new['k']:
        return 0 < new['l'] - old['l'] <= 3 and old['s'] == new['s']
    from vale.gameplay.evolution import resolve_level_form, required_stones
    after = {resolve_level_form(old['k'], new['l']), *required_stones(old['k']).values()}
    return new['k'] in after and 0 <= new['l'] - old['l'] <= 3 and not new['s']


class Peer:
    """Outro jogador, com os mesmos Motion do elenco local."""

    def __init__(self, uid, name, look):
        self.id, self.name = uid, name
        self.look = looks.fixed(look)
        self.hero = Motion(looks.rig(self.look), seed=uid)
        self.pet = None
        self.form = self.shape = None
        self.samples = []
        self.state = None
        self.pos, self.pet_pos = V(), V()
        self.text, self.said = '', -99.
        self.move, self.aim, self.at = None, V(), -99.      # último golpe do parceiro
        self.shots, self.busy = [], -99.
        self.rose = -99.            # quando o parceiro subiu de nível ou evoluiu
        self.ports = []

    def use(self, move, aim, now):
        """Golpe do parceiro. `move` None é o disparo automático."""
        self.busy = now
        if move:
            self.move, self.aim, self.at = move, aim, now
            if self.pet and aim != self.pet_pos:
                self.pet.look(aim - self.pet_pos)
        elif self.pet:
            self.shots.append((self.pet_pos - V(0, self.pet.rig.tag * .55), aim, now))

    def push(self, state, now):
        old = self.samples[-1] if self.samples else None
        item = (now, V(state['p']), V(state['q']), state)
        if old:
            far = old[1].distance_to(item[1]) > JUMP or old[3]['r'] != state['r']
            if far:
                self.samples, self.state = [], None
            elif now - old[0] > 2 / RATE:
                self.samples.append((now - 1 / RATE, *old[1:]))     # estava parado até agora há pouco
        self.samples = (self.samples + [item])[-24:]

    def step(self, now, dt):
        from vale.actors.actors import RIGS
        if not self.samples:
            return
        t = now - DELAY
        while len(self.samples) > 2 and self.samples[1][0] <= t:
            self.samples.pop(0)
        a, b = self.samples[0], self.samples[min(1, len(self.samples) - 1)]
        k = max(0., min(1., (t - a[0]) / (b[0] - a[0]))) if b[0] > a[0] else 1.
        first, state = self.state is None, (b if k > 0 else a)[3]
        pos, pet_pos = a[1].lerp(b[1], k), a[2].lerp(b[2], k)
        if not first and rises(self.state, state):
            self.rose = now
        shape = rules.mega_of(state['b'], state['k']) or state['k']
        if shape != self.shape:
            self.form, self.shape = state['k'], shape
            self.pet = Motion(RIGS[shape], seed=self.id + 50) if shape in RIGS else None
            first = True
        moves = [(self.hero, self.pos, pos, state['f'], state['w'])]
        if self.pet:
            moves.append((self.pet, self.pet_pos, pet_pos, state['g'], state['u'] or state['m'] and state['w']))
        for actor, old, new, face, walking in moves:
            step = 0 if first else old.distance_to(new)
            actor.facing = face
            actor.walking = bool(step > .01 and (walking or step > .5))
            if actor.walking:
                actor.phase = (actor.phase + tau * step / actor.rig.stride) % tau
            actor.react(dt)
        self.pos, self.pet_pos, self.state = pos, pet_pos, state

    @property
    def room(self):
        return self.state['r'] if self.state else None


class Online:
    def __init__(self, link, name, look, note=''):
        self.link, self.name, self.look = link, name, look
        self.id = None
        self.t, self.wait, self.last = 0., 0., None
        self.hour, self.sky, self.pace = 11., 'Limpo', 1 / 60
        self.people = {}        # id -> (nome, aparência) de todos no mundo
        self.peers = {}         # id -> Peer de quem está por perto
        self.chat = Chat(self)
        self.hunt = Hunt(self)
        self.folk = Folk(self)
        self.ties = Ties(self)
        self.realm = Realm(self)
        self.rings = {}         # duelos por perto: (id, id) -> placar
        self.secret = None      # janela de troca de senha (ui/secret.py)
        self.muted = set()      # nomes que este jogador não quer ouvir
        self.result = None      # fim do último duelo deste jogador
        self.text, self.said = '', -99.
        self.synced = False
        self.was = 'on'
        if note:
            self.chat.add('', note, 'note')

    @property
    def on(self):
        return self.link.status == 'on' and self.id is not None

    @property
    def count(self):
        return len(self.people) + 1

    def start(self, g):
        """Liga este mundo ao jogo de quem entrou."""
        g.net = self
        self.muted = set(g.settings.net['muted'])
        g.wear(self.look)
        self.hunt.start(g)

    def close(self):
        if self.hunt.g and self.hunt.g.progress.sink:
            self.link.flush()
        self.link.close()

    def wear(self, look):
        """Troca de aparência no meio do jogo: os vizinhos ficam sabendo."""
        self.look = self.link.hello['look'] = look      # vale também se a conexão cair e voltar
        self.link.send(dict(t='look', look=look))

    def mute(self, g, name):
        """Deixa de ouvir alguém, ou volta a ouvir. Fica guardado neste computador."""
        self.muted ^= {name}
        g.settings.identify(muted=sorted(self.muted))
        for q in self.peers.values():
            if q.name == name:
                q.text = ''
        self.chat.add('', f'Você não vê mais as falas de {name}.' if name in self.muted else f'Você voltou a ver as falas de {name}.', 'note')

    def whisper(self, name, text):
        text = clean_text(text)
        if text and self.on:
            self.link.send(dict(t='whisper', name=name, text=text))
        elif text:
            self.chat.add('', 'Sem conexão. A mensagem não foi enviada.', 'note')

    def say(self, text, group=False, clan=False):
        text = clean_text(text)
        if text:
            if self.on:
                self.link.send(dict(t='say', text=text, g=int(group), c=int(clan)))
            else:
                self.chat.add('', 'Sem conexão. A mensagem não foi enviada.', 'note')

    # ----- o que chega ------------------------------------------------------
    def receive(self, msg):
        kind = msg['t']
        if self.hunt.g and self.ties.receive(self.hunt.g, msg):
            return
        if self.hunt.receive(msg) or self.realm.receive(msg):
            return
        if kind == 'welcome':
            self.id, self.peers, self.people = msg.get('id'), {}, {}
            for row in self.rows(msg.get('who')):
                self.meet(*row)
            self.clock(msg)
            self.synced, self.last = False, None
            if msg.get('admin') and not self.admin:
                self.admin = True
                self.chat.add('', 'Você cuida deste servidor. Escreva /ajuda para ver os comandos.', 'note')
        elif kind == 'join':
            for row in self.rows([[msg.get('id'), msg.get('name'), msg.get('look')]]):
                self.meet(*row)
                self.chat.add('', f'{row[1]} entrou no Vale.', 'note')
        elif kind == 'leave':
            uid = msg.get('id')
            if type(uid) is int and uid in self.people:
                self.chat.add('', f'{self.people.pop(uid)[0]} saiu.', 'note')
                self.peers.pop(uid, None)
                self.realm.tags.pop(uid, None)
        elif kind == 'look':
            uid, look = msg.get('id'), clean_look(msg.get('look'))
            if type(uid) is int and uid in self.people and look:
                self.people[uid] = self.people[uid][0], look
                if uid in self.peers:
                    peer = self.peers[uid]
                    peer.look, peer.hero.rig = look, looks.rig(look)
        elif kind == 'near':
            for uid in msg.get('off') or ():
                if type(uid) is int:
                    self.peers.pop(uid, None)
            for item in msg.get('on') or ():
                if isinstance(item, list) and len(item) == 2 and type(item[0]) is int and item[0] in self.people:
                    state = clean_state(item[1])
                    if state:
                        peer = self.peers.get(item[0]) or Peer(item[0], *self.people[item[0]])
                        self.peers[item[0]] = peer
                        peer.push(state, self.t)
        elif kind == 'say':
            name, text, uid = clean_name(msg.get('name')), clean_text(msg.get('text')), msg.get('id')
            if name and text and name not in self.muted:
                self.chat.add(name, text, 'group' if msg.get('g') else 'clan' if msg.get('c') else 'mine' if uid == self.id else 'say')
                who = self if uid == self.id else self.peers.get(uid) if type(uid) is int else None
                if who:
                    who.text, who.said = text, self.t
        elif kind == 'folk':
            if self.hunt.g:
                self.folk.receive(self.hunt.g, msg)
        elif kind == 'vs':
            self.clash(msg)
        elif kind == 'ring':
            self.ring(msg)
        elif kind == 'back':
            self.pull(msg.get('p'))
        elif kind == 'sky':
            self.clock(msg)
        elif kind == 'saved':
            why = '' if msg.get('ok') else clean_text(msg.get('why'))
            if why and why != self.denied:
                self.chat.add('', why + ' O progresso não está sendo guardado.', 'note')
            self.denied = why
        elif kind == 'renewed':
            if self.secret and self.hunt.g:
                self.secret.answer(self.hunt.g, msg)
        elif kind == 'note':
            self.chat.add('', clean_text(msg.get('text')), 'note')
            if msg.get('loud') and self.hunt.g:
                self.hunt.g.msg(clean_text(msg.get('text')))

    @staticmethod
    def rows(raw):
        for q in raw if isinstance(raw, list) else ():
            if isinstance(q, list) and len(q) == 3 and type(q[0]) is int and clean_name(q[1]):
                yield q[0], clean_name(q[1]), q[2]

    def meet(self, uid, name, look):
        self.people[uid] = (name, clean_look(look) or PLAIN)

    # ----- duelos entre jogadores ------------------------------------------------
    def clash(self, msg):
        from vale.net import versus
        g = self.hunt.g
        if not g:
            return
        if msg.get('k') == 'start':
            versus.begin(g, self, msg)
        elif g.versus:
            g.versus.receive(g, msg)
        else:
            self.cheer(g, msg)

    def ring(self, msg):
        """Placar de um duelo por perto: (nome, de pé, equipe) de cada lado."""
        a, b, side = msg.get('a'), msg.get('b'), lambda q: isinstance(q, list) and len(q) == 2 and all(type(v) is int and 0 <= v <= 6 for v in q)
        if a not in self.people or b not in self.people:
            return
        if 'end' in msg:
            self.rings.pop((a, b), None)
        elif side(msg.get('x')) and side(msg.get('y')):
            self.rings[a, b] = msg['x'], msg['y'], self.t

    def cheer(self, g, msg):
        """O que quem assiste vê sobre os parceiros dos outros."""
        peer, n = self.peers.get(msg.get('to')), msg.get('n')
        if not peer or not peer.pet or g.room:
            return
        head = peer.pet_pos - V(0, peer.pet.rig.tag + 8)
        if msg.get('k') == 'hit' and type(n) is int:
            g.popup(head, str(n), 'ffe259' if msg.get('c') else 'e6eef5', 22 if msg.get('c') else 18, .9)
            if msg.get('hp') == 0:
                g.audio('faint')
        elif msg.get('k') == 'miss':
            g.popup(head, 'ESQUIVOU!', '66f6ff', 16, .9)
        elif msg.get('k') == 'heal' and type(n) is int:
            g.popup(head, f'+{n} HP', '78ffaa', 16, .9)

    def pull(self, at):
        """O servidor não aceitou o deslocamento: volta para o último lugar conferido."""
        g = self.hunt.g
        if g and not g.room and isinstance(at, list) and len(at) == 2 and all(number(v, -1e6, 1e6) for v in at):
            from vale.world import vale
            vale.arrive(g, V(at))
            g.field.mode = g.field.casting = None
            self.last = None
            self.chat.add('', 'O servidor corrigiu a sua posição.', 'note')

    def clock(self, msg):
        if number(msg.get('hour'), 0, 24):
            self.hour = float(msg['hour']) % 24
        if isinstance(msg.get('sky'), str) and msg['sky'] in SKIES:
            self.sky = msg['sky']

    # ----- a cada passo do jogo ------------------------------------------------
    def tick(self, g, dt):
        self.t += dt
        for msg in self.link.take():
            self.receive(msg)
        status = self.link.status
        if status != self.was:
            if status == 'lost':
                self.chat.add('', 'A conexão caiu. Tentando voltar.', 'note')
            elif status == 'closed':
                self.chat.add('', self.link.why or 'Você saiu do mundo online.', 'note')
            elif status == 'on':
                self.chat.add('', 'Conexão refeita.', 'note')
            self.was = status
        if not self.on:
            self.peers.clear()
            self.people.clear()
        if g.versus and (not self.on or g.versus.uid not in self.people):
            g.versus.close(g)
        self.rings = {k: q for k, q in self.rings.items() if self.t - q[2] < 2}
        self.weather(g, dt)
        for peer in self.peers.values():
            peer.step(self.t, dt)
        self.hunt.tick(g, dt)
        self.folk.tick(g, dt)
        self.ties.tick(g)
        self.realm.tick(g)
        self.chat.step(dt)
        self.wait -= dt
        if self.on and self.wait <= 0:
            self.wait = 1 / RATE
            now = outline(g)
            if now != self.last:
                self.last = now
                self.link.send(dict(t='state', s=now))

    def weather(self, g, dt):
        """Todos veem a mesma hora e o mesmo céu, inclusive quem está numa sala ou num menu."""
        sky = g.weather
        sky.led = self.on
        self.hour = (self.hour + 24 * dt / g.day_seconds) % 24
        if not self.on:
            self.hour = g.hour
            return
        g.hour = self.hour
        if not self.synced:
            self.synced = True
            sky.transition(self.sky, .01)
        elif sky.target != self.sky and not g.duel and sky.t - sky.start > (OWN_SKY if self.last_sky == self.sky else 0):
            sky.transition(self.sky)
        self.last_sky = self.sky
        if g.room:
            sky.step(dt, lambda key: None, g.cam)

    last_sky = None
    admin = False
    denied = ''

    # ----- desenho ---------------------------------------------------------------
    def visible(self, room=''):
        return [q for q in self.peers.values() if q.state and q.room == room]

    @staticmethod
    def posed(g, q):
        """Parceiro do vizinho, na pose do golpe em curso."""
        from vale.engine import body
        from vale.gameplay.combat import fade, pulse
        age, move = g.t - q.at, q.move
        if move is None or not 0 <= age < move.duration or move.power < 0:
            return q.pet.pose(g.t)
        lean = Online.stance(g, q)
        brace = fade(age, 0, move.release) * (1 - fade(age, move.impact + move.sustain - .12, move.duration))
        if q.form == 'stantler':
            return body.pose(q.pet, g.t, lean, ram=brace)
        return body.pose(q.pet, g.t, lean, kick=pulse(age - move.release, .31) * 1.35, brace=brace)

    @staticmethod
    def stance(g, q):
        from vale.engine import body, foe_fx
        jabs = [g.t - born for _, _, born in q.shots]
        now = foe_fx.stance(stage(g, q, q.move, q.aim, q.at)) if q.move else body.Stance()
        return now + body.jab(min(jabs)) if jabs else now

    @staticmethod
    def lunge(g, q):
        from vale.engine import foe_fx
        return foe_fx.lunge(stage(g, q, q.move, q.aim, q.at)) if q.move else V()

    def fights(self, g, s):
        """Golpes dos parceiros vizinhos, por cima da cena."""
        from vale.engine import foe_fx, render, status_vfx, strikes
        area = s.get_rect().inflate(500, 500)
        for q in self.visible():
            q.shots = [shot for shot in q.shots if g.t - shot[2] < .24]
            at = q.pet_pos - g.cam
            if not q.pet or not q.state['a'] or q.state['m'] or not area.collidepoint(at):
                continue
            for a, b, born in q.shots:
                strikes.bolt(s, g.t, SimpleNamespace(src=a, dst=b, color='ffe6a0'), g.cam, (g.t - born) / .24)
            age = g.t - q.at
            if q.move and 0 <= age < q.move.duration + .2 and not (g.versus and g.versus.uid == q.id):
                if q.move.power < 0:
                    if age < 1.1:
                        status_vfx.draw(s, 'heal_buff', at, q.pet.rig.tag, age)
                else:
                    foe_fx.draw(s, stage(g, q, q.move, q.aim, q.at), at, q.ports)
                    if q.aim is not None:
                        render.wide(s, g.t, q.move, q.aim - g.cam, age, g.effects)

    def images(self, g, s):
        """Peças dos vizinhos para render.draw_group, na mesma ordem de profundidade."""
        from vale.engine import body, field_fx, shiny
        from vale.gameplay.field import Field
        out, area = [], s.get_rect().inflate(340, 340)
        for q in self.visible():
            at, by, st = q.pos - g.cam, q.pet_pos - g.cam, q.state
            if not area.collidepoint(at):
                continue
            human = q.hero.pose(g.t)[0]
            if st['m'] and q.pet:
                f = SimpleNamespace(mode=st['m'], casting=None, phase=1, exiting=False, start_pet=q.pos, g=g)
                f.elevation = Field.elevation.fget(f)
                out.append(field_fx.mount(SimpleNamespace(field=f, companion=q.pet, progress=SimpleNamespace(form=q.form), t=g.t,
                                                          cam=g.cam, hero=q.hero, look=q.look), s, at, human))
                continue
            out.append((at, human, q.hero))
            if q.pet and st['a'] and not (g.versus and g.versus.uid == q.id):
                im, q.ports = self.posed(g, q)
                by = by + self.lunge(g, q)
                out.append(body.entry(by, shiny.recolor_shiny(im, q.shape) if st['s'] else im, q.pet, self.stance(g, q)))
        return out
