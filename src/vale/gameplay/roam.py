"""Passeio individual dos selvagens: cada um sorteia destino, ritmo e pausas próprios.

O território continua sendo o do percurso cadastrado. O sorteio é separado do sorteio do jogo,
para não mudar capturas, níveis e golpes.
"""
from math import tau
from random import Random
from pygame import Vector2 as V

MARGIN = 26      # quanto pode sair do contorno do percurso
SPACE = 52       # distância mínima do destino a outro selvagem


def steady(a, b, free):
    n = int(a.distance_to(b) / 8) + 1
    return all(free(a.lerp(b, i / n)) for i in range(1, n + 1))


class Roam:
    def __init__(self, key, home, route):
        self.random = Random(key)
        self.home, self.route = home.copy(), [V(q) for q in route]
        self.dest = None
        self.limit = self.last = 0
        # Passeio tranquilo, bem abaixo da velocidade de luta; uns mais apressados, outros preguiçosos.
        self.pace = self.random.uniform(.32, .52)
        self.calm = self.random.uniform(.75, 1.45)
        self.fresh = True
        self.glance = 0

    def choose(self, pos, allowed, others):
        from vale.world import vale
        world, r = vale.world(), self.random
        # Quem já está no mato não pisa na trilha nem na praça.
        path = world.material(self.home) in (1, 2)
        free = lambda q: allowed(q) and (path or world.material(q) not in (1, 2))
        for _ in range(14):
            q = r.choice(self.route).lerp(r.choice(self.route), r.random())
            q += V(r.uniform(-MARGIN, MARGIN), r.uniform(-MARGIN, MARGIN))
            if (22 < q.distance_to(pos) and all(q.distance_to(o) > SPACE for o in others)
                    and free(q) and steady(pos, q, free)):
                return q
        return self.home.copy() if pos.distance_to(self.home) > 30 and steady(pos, self.home, allowed) else None

    def rest(self):
        """Pausas de tamanhos variados: às vezes só um instante, às vezes um bom descanso."""
        r = self.random
        return (r.uniform(.25, .9) if r.random() < .25 else r.uniform(1.1, 3.8)) * self.calm

    def step(self, actor, pos, dt, allowed, now, wait, others=()):
        """Anda ou descansa e devolve o instante até quando deve ficar parado."""
        r = self.random
        if self.fresh:
            self.fresh = False
            self.last = now
            actor.phase = r.random() * tau
            actor.facing = r.randrange(8)
            return max(wait, now + r.uniform(0, 4.5))
        slept, self.last = now - self.last > 1, now
        if slept:
            # Voltou à cena ou saiu de uma luta: o grupo não parte junto.
            self.dest = None
            return max(wait, now + r.uniform(.2, 4))
        if now < wait:
            # No meio da pausa, vira a cabeça para outro lado e às vezes volta a olhar para onde estava.
            if self.glance and now >= self.glance:
                self.glance = now + r.uniform(1.1, 2.6) if r.random() < .6 else 0
                actor.facing = (actor.facing + r.choice((-2, -1, 1, 2))) % 8
            return wait
        if self.dest is None:
            if r.random() < .18:
                actor.facing = (actor.facing + r.choice((-2, -1, 1, 2))) % 8
                return now + self.rest() * .6
            self.dest = self.choose(pos, allowed, others)
            if self.dest is None:
                return now + self.rest()
            self.speed = self.pace * r.uniform(.85, 1.12) * (1.3 if actor.rig.hovering else 1)
            self.limit = now + 8
        gap = pos.distance_to(self.dest)
        moved = gap > 1 and actor.move(pos, self.dest - pos, dt * self.speed, allowed, gap)
        if not moved or gap < 2 or now > self.limit:
            self.dest = None
            self.glance = now + r.uniform(.8, 2)
            return now + self.rest()
        return wait


def neighbours(g, pos):
    """Onde estão, ou para onde vão, os outros selvagens por perto."""
    out = []
    for sp in g.spawns.spawns:
        if sp.alive and sp.pos is not pos and sp.pos.distance_squared_to(pos) < 420 ** 2:
            out.append(sp.pos)
            if sp.ai.roam and sp.ai.roam.dest:
                out.append(sp.ai.roam.dest)
    return out


def step(g, ai, actor, pos, dt, allowed, wait, route, key):
    if ai.roam is None:
        ai.roam = Roam(f'{key} {g.t:.2f}', ai.home, route)
    busy = ai.roam.dest is None and g.t >= wait
    return ai.roam.step(actor, pos, dt, allowed, g.t, wait, neighbours(g, pos) if busy else ())


def active(g, pos):
    from vale.world import vale
    return g.tactical and vale.here(pos)
