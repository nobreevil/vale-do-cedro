"""Moradores no mesmo lugar para todos.

Cada jogo calcula a ronda como sempre. Quando há mais de um jogador por perto, um
deles diz onde cada morador está e em que ponto da ronda, e os outros se acertam
por ele. Quem chega escuta primeiro. No empate vale o jogador mais antigo.
"""
from pygame import Vector2 as V

from vale.net.protocol import clean_folk

EVERY = .4              # intervalo entre os avisos
LISTEN = 1.6            # silêncio antes de falar por um morador
RANGE = 880
JUMP = 150              # diferença grande demais para acertar andando


class Folk:
    def __init__(self, net):
        self.net = net
        self.heard = {}         # morador -> (jogador, instante)
        self.since = {}         # morador -> desde quando está por perto
        self.goal = {}          # morador -> posição que vale
        self.wait = 0.

    def people(self, g):
        """(número, chave, posição). O guia da Rota 1 vem por último."""
        out = [(i, key, pos) for i, (key, (_, pos)) in enumerate(g.residents.items())]
        return out + [(len(out), 'route_guide', g.guide_pos)]

    def busy(self, g, key):
        return bool(g.duel) and key == g.duel.cfg['who']

    def tick(self, g, dt):
        from vale.world import vale
        if not vale.here(g.pos) or not getattr(g, 'residents', None):
            return
        t = self.net.t
        everyone = self.people(g)
        for i, _, pos in everyone:
            if pos.distance_to(g.pos) >= RANGE:
                self.since.pop(i, None)
                self.goal.pop(i, None)
            else:
                self.since.setdefault(i, t)
            if i in self.goal:          # acerta aos poucos, sem salto visível
                gap = self.goal[i] - pos
                if gap.length() > JUMP:
                    pos += gap
                else:
                    pos += gap * min(1., 3 * dt)
                self.goal[i] = pos + gap * max(0., 1 - 3 * dt) if gap.length() <= JUMP else pos.copy()
        self.wait -= dt
        if self.wait > 0 or not self.net.on or not self.net.peers:
            return
        self.wait = EVERY
        rows = []
        for i, key, pos in everyone:
            who, when = self.heard.get(i, (0, -9.))
            if i not in self.since or t - self.since[i] < LISTEN or t - when < LISTEN or self.busy(g, key):
                continue
            stop, rest = (g.guide_stop, g.guide_wait) if key == 'route_guide' else g.rounds[key]
            rows.append([i, round(pos.x, 1), round(pos.y, 1), stop, round(max(0, rest), 2)])
        if rows:
            talk = [round(g.chat_left, 2), max(0, g.chat_count)] if g.chat_left > 0 else None
            self.net.link.send(dict(t='folk', w=rows, c=talk))

    def receive(self, g, msg):
        from vale.world import vale
        rows, uid = msg.get('w'), msg.get('id')
        if not clean_folk(rows, msg.get('c')) or type(uid) is not int or not getattr(g, 'residents', None):
            return
        everyone, t, heard = self.people(g), self.net.t, set()
        for i, x, y, stop, rest in rows:
            if i >= len(everyone):
                continue
            key, pos = everyone[i][1:]
            last, when = self.heard.get(i, (uid, -9.))
            if t - when < LISTEN and last < uid or i not in self.since or self.busy(g, key):
                continue                # já ouve alguém mais antigo
            self.heard[i] = uid, t
            heard.add(key)
            self.goal[i] = V(x, y)
            if key == 'route_guide':
                g.guide_stop, g.guide_wait = stop % 2, rest
            elif stop < (4 if key == 'leader' else 2):
                g.rounds[key] = stop, rest
        pair = vale.life.PAIRS.get(vale.region(g.pos))
        if pair and heard.issuperset(pair):
            if msg.get('c'):
                left, count = msg['c']
                if g.chat_left <= 0 or g.chat_count != count or abs(g.chat_left - left) > .5:
                    city = vale.region(g.pos)
                    g.chat_left, g.chat_count = min(left, vale.life.TALK), count
                    g.chat_pair, g.chat_city, g.encounters[city] = pair, city, count
            else:
                g.chat_left = 0
