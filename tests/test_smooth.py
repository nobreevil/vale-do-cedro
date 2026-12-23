"""Custo do quadro: o que não muda fica guardado, e quem está longe não é visitado."""
import _bootstrap  # noqa: F401
from math import tau

from vale.game import Game, Growth, V, ensure_display
from vale.actors import residents
from vale.engine.behavior import Expression
from vale.engine import stage
from vale.world import leste, vale

ensure_display()
g = Game(Growth.begin(None, 'charmander'), tactical=True)
g.audio = lambda *_: None
vale.start(g)
g.progress.lesson = None

# Andar não tinge a roupa nem recorta a perna de novo: uma vez por vista basta.
actor, _ = g.residents['courier']
actor.walking = True


def lap():
    for i in range(24):
        actor.phase = i * tau / 24
        stage.at(actor.pose(0)[0], 2)


lap()
before = residents.body.cache_info().misses, residents.leg.cache_info().misses
actor.rig.draw(0, 1.234, True, 'side', Expression())
seen = residents.body.cache_info().misses
for i in range(24):
    actor.rig.draw(0, i * tau / 24 + .01, True, 'side', Expression())
assert residents.body.cache_info().misses == seen
lap()
assert before[0] <= seen and residents.leg.cache_info().misses < 60

# Cada perna é uma peça só, sem pedaços da outra soltos no ar.
import pygame as pg
for row in range(len(residents.PEOPLE)):
    for col in range(5):
        for sign in (-1, 1):
            limb, _ = stage.raw(residents.leg(row, col, sign, None, True))
            mask = pg.mask.from_surface(limb, 40)
            if col != 2:
                assert mask.count() == mask.connected_component().count() > 60, (row, col, sign)

# A mata fechada é sorteada uma vez por casa e continua a mesma.
world = vale.world()
calls, real = [], leste.filler
leste.filler = lambda i, j: calls.append((i, j)) or real(i, j)
world.thickets.clear()
first = [world.thicket(i, j) for i in range(-10, 40) for j in range(60, 90)]
n = len(calls)
assert n and first == [world.thicket(i, j) for i in range(-10, 40) for j in range(60, 90)] and len(calls) == n
leste.filler = real

# O minimapa e a lista de batalha deixam de fora quem está longe, sem perder ninguém de perto.
vale.arrive(g, vale.point(43, -8))
near = [id(sp) for _, pos, sp in g.spawns.visible(g) if abs(pos.x - g.pos.x) < 460 and abs(pos.y - g.pos.y) < 460 and hasattr(sp, 'id')]
got = [id(sp) for _, _, sp in g.spawns.visible(g, 460) if hasattr(sp, 'id')]
assert near == got and len(got) < sum(1 for _ in g.spawns.visible(g))
print('Fluidez OK')
