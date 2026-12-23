"""Viajantes: moradores do Vale que andam de cidade em cidade com um Pokémon.

O lugar de cada um sai do relógio do mundo, por isso quem joga junto vê todos quase no
mesmo ponto. Quem encontra o jogador para, olha e depois apressa o passo até alcançar o
próprio horário. Eles não barram o caminho, não lutam e não contam como jogadores.
"""
from dataclasses import dataclass, field
from functools import lru_cache
from heapq import heappop, heappush
from math import hypot

from pygame import Vector2 as V

from vale.engine.sky import DAY_SECONDS

SEE = 1100          # distância em que valem o desenho e os passos
GREET = 76
REST = 14.          # pausa em cada ponta, em segundos
CATCH = 1.35        # pressa de quem ficou para trás
GAP = 58            # distância do Pokémon que acompanha
TRAVELERS = (       # aparência, Pokémon, pontas do caminho e adiantamento no relógio
    ('duda', 'oddish', (13.5, 14.9), (42.2, -11.2), 0.),
    ('otto', 'rattata', (43.9, -10.2), (33.5, 15.4), 47.),
    ('celia', 'vulpix', (43.3, -18.6), (13.2, -57.3), 20.),
    ('nilo', 'sandshrew', (13.2, -57.3), (46.2, -64.2), 65.),
    ('breno', 'poliwag', (14.6, 19.2), (57.2, 16.2), 90.),
    ('vera', 'psyduck', (8.5, 67.2), (28, 103), 30.),
)
LINES = dict(
    duda='Duda: "Vendo mudas nas duas cidades. O Oddish escolhe o caminho."',
    otto='Otto: "Se achar um viajante cansado, deixe passar primeiro."',
    celia='Célia: "O museu de Pewter comprou um fóssil. Vou ver de perto."',
    nilo='Nilo: "Embaixo do Monte Lua tem mais andar do que eu consegui medir."',
    vera='Vera: "De Cerulean a Vermilion dá uma manhã de caminhada. O Psyduck reclama no meio."',
    breno='Breno: "Na Rota 1 a água é calma. Bom lugar para o Poliwag."',
)


@dataclass
class Traveler:
    key: str
    actor: object
    pet: object
    path: list
    marks: list             # distância acumulada em cada ponto
    late: float
    pos: V = None
    by: V = None
    u: float = 0.           # distância já andada no caminho
    shown: bool = field(default=False)


@lru_cache(None)
def road(a, b):
    """Caminho entre duas casas que prefere a estrada, já sem os degraus da grade."""
    from vale.world import vale
    world = vale.world()
    goal = V(vale.point(*b))
    home = V(vale.point(*a))
    size = 32
    spot = lambda c: home + V(c) * size
    cost, back, queue = {(0, 0): 0.}, {}, [(0., (0, 0))]
    end = None
    while queue:
        far, at = heappop(queue)
        q = spot(at)
        if q.distance_to(goal) < size:
            end = at
            break
        if far > cost[at] + q.distance_to(goal) + 1e-6:
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            to = at[0] + d[0], at[1] + d[1]
            r = spot(to)
            if vale.area(r) or not (world.free(r) and world.free(q.lerp(r, .5))):
                continue
            step = cost[at] + size * hypot(*d) * (1 if world.material(r) in (1, 2, 4) else 3)
            if step < cost.get(to, 1e9):
                cost[to], back[to] = step, at
                heappush(queue, (step + r.distance_to(goal), to))
    cells = []
    while end is not None:
        cells.append(spot(end))
        end = back.get(end)
    cells.reverse()

    def clear(p, q):
        n = max(1, round(p.distance_to(q) / 10))
        side = (q - p).normalize().rotate(90) * 12 if p != q else V()
        paved = world.material(p) in (1, 2, 4) and world.material(q) in (1, 2, 4)
        for i in range(n + 1):
            r = p.lerp(q, i / n)
            if not all(world.free(r + o) for o in (V(), side, -side)) or paved and world.material(r) not in (1, 2, 4):
                return False
        return True
    path, i = cells[:1], 0
    while i < len(cells) - 1:
        j = next((j for j in range(min(len(cells) - 1, i + 24), i + 1, -1) if clear(cells[i], cells[j])), i + 1)
        path.append(cells[j])
        i = j
    return tuple(path)


def born(i):
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion
    key, species, a, b, late = TRAVELERS[i]
    path = [V(q) for q in road(a, b)]
    marks = [0.]
    for p, q in zip(path, path[1:]):
        marks.append(marks[-1] + p.distance_to(q))
    return Traveler(key, Motion(RIGS[key], seed=120 + i), Motion(RIGS[species], seed=140 + i), path, marks, late)


def due(q, t):
    """Onde a pessoa deveria estar: vai, descansa, volta e descansa."""
    whole, speed = q.marks[-1], q.actor.rig.speed
    leg = whole / speed
    t = (t + q.late) % (2 * (leg + REST))
    if t < leg:
        return t * speed
    if t < leg + REST:
        return whole
    return max(0., whole - (t - leg - REST) * speed)


def at(q, u):
    for a, b, m, n in zip(q.path, q.path[1:], q.marks, q.marks[1:]):
        if u <= n:
            return a.lerp(b, (u - m) / (n - m) if n > m else 0)
    return V(q.path[-1])


def step(g, dt):
    from vale.world import vale
    if g.legacy or vale.area(g.pos):
        return
    if len(g.travelers) < len(TRAVELERS):       # um por passo, para não prender a abertura
        g.travelers.append(born(len(g.travelers)))
    now = g.hour / 24 * DAY_SECONDS       # a hora é a mesma para todos no mundo online
    for q in g.travelers:
        goal = due(q, now)
        spot = at(q, goal)
        if (q.pos or spot).distance_to(g.pos) > SEE:
            q.pos = None
            if spot.distance_to(g.pos) > SEE:
                continue
        if q.pos is None:
            q.pos, q.u, q.by = spot, goal, None
        focus = vale.closest(g, q.pos) - q.pos
        gap = goal - q.u
        q.actor.walking = False
        if focus.length() < GREET:
            q.actor.look(focus)
        elif abs(gap) > .5:
            pace = q.actor.rig.speed * dt * (CATCH if abs(gap) > 12 else 1)
            q.u += max(-pace, min(pace, gap))
            delta = at(q, q.u) - q.pos
            if delta:
                q.actor.move(q.pos, delta, dt * CATCH, lambda _: True, delta.length())
        q.actor.react(dt, focus=focus)
        # O Pokémon vem atrás, pelo mesmo caminho.
        way = -1 if gap >= 0 else 1
        if q.by is None:
            q.by = at(q, max(0., min(q.marks[-1], q.u + way * GAP)))
        delta = q.pos - q.by
        q.pet.walking = False
        if delta.length() > GAP:
            rush = min(1.6, .8 + delta.length() / GAP * .3) * q.actor.rig.speed / q.pet.rig.speed
            q.pet.move(q.by, delta, dt * rush, lambda _: True, delta.length() - GAP + 2)
        q.pet.react(dt, focus=q.pos - q.by)


def near(g):
    return next((q.key for q in getattr(g, 'travelers', ()) if q.pos and q.pos.distance_to(g.pos) < GREET), None)


def images(g, s, t):
    out = []
    field_ = s.get_rect().inflate(120, 190)
    for q in getattr(g, 'travelers', ()):
        for pos, actor in ((q.by, q.pet), (q.pos, q.actor)) if q.pos and q.by else ():
            pt = pos - g.cam
            if field_.collidepoint(pt):
                out.append((pt, actor.pose(t)[0], actor))
    return out
