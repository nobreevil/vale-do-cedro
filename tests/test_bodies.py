"""Caça: hunts cheias, corpo no chão, Pokébola sem parar a luta, ordens ao parceiro e golpes de área."""
import _bootstrap  # noqa: F401
from collections import Counter

from test_mob import group, run
from vale.catalog import get_catalog
from vale.engine import strikes
from vale.game import V, p
from vale.gameplay import bodies, mob, rules
from vale.gameplay.skills import BOOKS
from vale.world import vale


def fell(g, sp):
    """Derruba `sp`, seja ou não o alvo."""
    if sp is g.spawns.selected:
        g.hp = 0
        g.down()
    else:
        mob.enter(g, sp)
        with mob.lens(g, sp):
            g.hp = 0
            g.down()
    return g.bodies[-1]


# ----- hunts cheias e retorno rápido
g, pack = group()
count = Counter(sp.id.split('#')[0] for sp in g.spawns.spawns if sp.respawn_delay < 1000)
assert sum(count.values()) >= 110, count
assert all(n >= 2 for n in count.values()) and sum(n >= 5 for n in count.values()) >= 18, count
assert max(sp.respawn_delay for sp in g.spawns.spawns if sp.respawn_delay < 1000) <= 40
delays = sorted(sp.respawn_delay for sp in g.spawns.spawns)
assert delays[len(delays) // 2] <= 20
homes = [sp.home for sp in g.spawns.spawns if sp not in pack and sp.respawn_delay < 1000]
assert min(a.distance_to(b) for i, a in enumerate(homes) for b in homes[:i]) > 60, 'um em cima do outro'
assert all(vale.world().material(sp.home) not in (1, 2) for sp in g.spawns.spawns if '#' in sp.id), 'fora da trilha'

# ----- chance por espécie, bola, fruta e efeito
species = get_catalog().species
assert len({q['catch_rate'] for q in species.values()}) > 15, 'cada espécie tem a sua taxa'
chance = rules.body_chance
assert .45 <= chance('pokeball', 'pidgey') <= .65 and chance('pokeball', 'snorlax') < .2 < chance('pokeball', 'geodude')
for key in species:
    row = [chance(ball, key) for ball in ('pokeball', 'greatball', 'ultraball')]
    assert row == sorted(row) and 0 < row[0] < 1, key
    assert chance('pokeball', key, True) > row[0] and chance('pokeball', key, False, 'sleep') > row[0]
    assert chance('ultraball', key, True, 'sleep', True) < .1 and chance('masterball', key, shiny=True) == 1

# ----- várias bolas ao mesmo tempo, com a luta andando
g, pack = group('squirtle', 30, foes=20)
g.active = True
for sp in pack[1:]:
    mob.enter(g, sp)
first, second = fell(g, pack[0]), fell(g, pack[1])
assert g.spawns.selected is not pack[0] and g.active, 'a luta passa ao próximo'
run(g, .5)
g.pos = first.pos + V(-90, 0)
g.progress.pack[0] = 9
dice, g.roll.random = g.roll.random, lambda: 0.
g.keydown(p.K_e)
g.keydown(p.K_e)
g.roll.random = dice
assert first.throw and second.throw and g.progress.pack[0] == 7
owned, clock = len(g.progress.instances), g.t
g.life = g.progress.max_hp
run(g, .8)
assert g.active and g.t > clock and not g.attempt, 'nada para por causa da Pokébola'
for _ in range(240):
    g.step(1 / 60, V())
    g.life = g.progress.max_hp
    if not _ % 5:
        g.draw()
assert len(g.progress.instances) == owned + 2 and g.catch_chain == 2
assert first not in g.bodies and second not in g.bodies

# ----- escapar gasta o corpo, clique escolhe, longe não alcança e o tempo acaba
g, pack = group('squirtle', 30, foes=20)
near, far = fell(g, pack[0]), fell(g, pack[1])
mob.scatter(g)
g.active = False
run(g, .5)
g.progress.pack[0] = 9
g.pos = far.pos + V(-700, 0)
g.keydown(p.K_e)
assert g.progress.pack[0] == 9 and 'por perto' in g.note
g.pos = near.pos + V(-100, 0)
assert bodies.pick(g, far.pos - V(0, 10)) is far and bodies.pick(g, far.pos + V(0, 300)) is None
dice, g.roll.random = g.roll.random, lambda: .999
bodies.toss(g, far)
g.roll.random = dice
assert far.throw and not near.throw
assert run(g, 5, lambda: far not in g.bodies, True) and g.catch_chain == 0
assert near in g.bodies and run(g, rules.BODY_TIME, lambda: near not in g.bodies)
assert run(g, 3, lambda: not g.fallen)

# ----- vivo não se captura
g, pack = group()
g.progress.pack[0] = 9
g.hp = 1
g.keydown(p.K_e)
assert g.hp == 1 and not g.attempt and g.progress.pack[0] == 9 and 'errot' in g.note

# ----- ordens: ir e ficar, lutar do posto, atacar outro alvo e voltar
g, pack = group('squirtle', 30, foes=30)
g.active = True
g.next = g.t + 99
spot = next(q for a in range(0, 360, 20) for q in [g.pet + V(110, 0).rotate(a)] if vale.world().free(q) and vale.world().free(g.pet.lerp(q, .5)))
g.send(spot)
assert run(g, 4, lambda: g.posted)
run(g, 1.5)
assert g.goal is not None and g.pet.distance_to(spot) < 45, 'fica no posto'
g.draw()
g.spawns.command(g, pack[1].pos - V(0, 10))
assert g.spawns.selected is pack[1] and g.goal is None and g.target_locked
g.keydown(p.K_f)
assert g.goal is not None and g.goal.distance_to(g.pet) < 1 and g.posted
g.keydown(p.K_f)
assert g.goal is None

# Um alvo distante: ele corre até lá e começa a luta.
g, pack = group('squirtle', 30, foes=30)
prey = pack[0]
for sp in pack[1:]:
    sp.alive = False
g.pet = g.pos = next(q for a in range(0, 360, 15) for q in [prey.pos + V(330, 0).rotate(a)] if all(vale.world().free(q.lerp(prey.pos, k / 40)) for k in range(41))) + V()
g.pet = V(g.pet)
prey.wait = g.t + 99
assert g.spawns.command(g, prey.pos - V(0, 10)) and g.charge is prey and not g.active
assert run(g, 5, lambda: g.active) and g.pet.distance_to(prey.pos) < 260 and (run(g, .1) or g.charge is None)

# ----- área do golpe: maior, dentro do limite do servidor e desenhada inteira
wide = [m for m in {s.move for book in BOOKS.values() for s in book} if (mob.reach_of(m) or 'x')[0] == 'burst']
sizes = [mob.reach_of(m)[1] for m in wide]
assert 125 <= min(sizes) and 200 <= max(sizes) <= 235
move = next(m for m in wide if m.element == 'fire' and m.power)
im = p.Surface((700, 500))
strikes.spread(im, 1.5, move, V(350, 250), move.impact + .2, 200)
box = p.mask.from_threshold(im, (0, 0, 0), (12, 12, 12, 255))
box.invert()
box = box.get_bounding_rects()
assert max(r.right for r in box) - min(r.left for r in box) > 330, 'a matéria enche a área'

# ----- em grupo cada golpe pesa menos, e quem caça muito abaixo ganha menos
from vale.gameplay.contracts import worth
g, pack = group()
g.active = True
alone = mob.share(g)
for sp in pack[1:]:
    mob.enter(g, sp)
assert alone == 1 and .45 < mob.share(g) < .6
assert worth(10, 8) == 1 and worth(30, 5) == .3
print('Caça OK')
