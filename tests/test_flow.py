"""Combate contínuo: golpes sobrepostos, fila de teclas, ataque básico dos dois lados e troca de alvo com golpe no ar."""
import _bootstrap  # noqa: F401
from random import Random
from test_mob import group, run
from vale.game import V
from vale.gameplay import flow, instinct, mob, party, peril, rules
from vale.gameplay.skills import CONTACT, KEYS


def fresh(starter='squirtle', level=20, count=1, foes=20, **more):
    g, pack = group(starter, level, count, foes, **more)
    g.next, g.foe_jab = g.t + 99, g.t + 99
    return g, pack


# Teclas apertadas de uma vez: todas saem em sequência e ficam no ar juntas.
g, (sp,) = fresh('charmander')
usable = [i for i, s in enumerate(g.book) if s.level <= 20 and s.move.power > 0][:4]
assert len(usable) >= 3
far = [i for i in usable if g.book[i].move not in CONTACT] + [i for i in usable if g.book[i].move in CONTACT]
start, hp, most, landed = g.t, g.hp, 0, []
wound = g.wound
g.wound = lambda n, by: (landed.append(by), wound(n, by))[1]
for i in far:
    g.keydown(KEYS[i])
    g.keydown(KEYS[i])          # apertar de novo não repete o golpe
assert len(g.queue) == len(far) - 1
for _ in range(180):
    g.step(1 / 60, V())
    most = max(most, len(g.flow) + (g.t - g.hit < g.move.duration))
    g.draw()
    if len(landed) == len(far):
        break
assert most >= 2 and sorted(m.name for m in landed) == sorted(g.book[i].name for i in far), (most, landed)
assert g.t - start < .75 * sum(g.book[i].move.duration for i in far), 'mais rápido do que um de cada vez'
assert g.hp < hp and not flow.loaded(g)
assert not party.choose(g) and all(g.ready_in(g.book[i]) > 1 for i in far)

# Uma investida chega antes de o golpe seguinte sair.
for move in {s.move for f in instinct.BOOKS.values() for s in f}:
    assert flow.gap(move) >= .3 and (move not in CONTACT or flow.gap(move) > move.impact)

# Ataque básico entre os golpes, dos dois lados.
g, (sp,) = fresh()
g.auto_attack, g.active, g.foe_jab, hp, life = True, True, 0, g.hp, g.life
g.auto_ready = 0
g.roll = Random(0)          # sem depender de quantos selvagens foram sorteados antes
run(g, 6)
assert g.hp < hp and g.life < life and g.pulse < 0, 'sem nenhum golpe especial'
rate = (hp - g.hp) / 6
assert rate < 10, rate
g.dodge_ready = 0
while not g.foe_shots:
    g.step(1 / 60, V())
life = g.life
g.dodge()
run(g, .3)
assert g.life == life, 'a esquiva também vale contra o ataque básico'

# O selvagem sobrepõe golpes, sempre com o aviso mínimo no chão, e anda entre eles.
overlap = walked = 0
for seed in range(4):
    g, (sp,) = fresh(foes=30, seed=seed)
    sp.max_hp = sp.hp = g.hp = 9999
    g.active, g.next = True, g.t
    seen = {}

    def look():
        global overlap, walked
        g.life = g.progress.max_hp
        for tg in g.telegraphs:
            seen.setdefault(id(tg), tg)
            assert tg.impact - tg.start >= rules.WINDUP - 1e-9
        overlap = max(overlap, len(g.foe_blows))
        walked += g.wild.walking and g.t - g.pulse < g.foe_duration
        if not int(g.t * 60) % 9:
            g.draw()
        return False
    run(g, 7, look)
    g.pet += V(-60, 0)
    g.pos += V(-60, 0)
    run(g, 7, look)
    assert len(seen) >= 4, len(seen)
assert overlap and walked, (overlap, walked)

# Trocar de alvo com um golpe no ar: ele acerta quem era o alvo.
g, pack = fresh('squirtle', 20, 2, 20)
other = pack[1]
other.pos += V(0, 130)
g.keydown(KEYS[1])
g.step(1 / 60, V())
g.auto_attack = False
first, hp = g.spawns.selected, g.hp
g.spawns.focus(g, other)
g.active = True
other_hp = g.hp
run(g, 1.2)
assert first.hp < hp and (g.hp == other_hp or mob.reach_of(g.move)), (first.hp, hp)

# O alvo cai com outros golpes no ar: nada fica preso.
g, (sp,) = fresh('charmander')
for i in far:
    g.keydown(KEYS[i])
g.hp = sp.hp = 1
run(g, 3)
assert not sp.alive and not g.active and not g.flow and not g.queue and not flow.loaded(g) and g.tally is None

# O parceiro vai atrás do alvo que se afasta, sem largar Kaio.
g, (sp,) = fresh('charmander')
g.active = True
g.foe += V(130, 0)
far_off = g.pet.distance_to(g.foe)
run(g, 2)
assert far_off > flow.CLOSE and g.pet.distance_to(g.foe) < flow.CLOSE and g.pet.distance_to(g.pos) <= flow.TETHER + 20

# Em luta, nenhum selvagem fica plantado: nem ferido, nem acuado, nem em grupo.
for temper, share, count in (('arisco', .2, 1), ('arisco', .2, 3), ('arisco', .9, 1), ('territorial', .9, 1),
                             ('territorial', .2, 3), ('agressivo', .5, 1)):
    g, pack = fresh('squirtle', 20, count, 20)
    g.auto_attack = False
    for sp in pack:
        sp.ai.profile = instinct.territory(temper)
        sp.max_hp, sp.hp = 200, round(200 * share)
        sp.engaged = sp is not g.spawns.selected
    g.ai.profile = instinct.territory(temper)
    g.next = g.foe_jab = 0
    g.hp = g.spawns.selected.hp
    g.active = True
    last, still, worst = {}, {}, 0
    for _ in range(20 * 30):
        g.life = g.progress.max_hp
        g.step(1 / 30, V())
        for sp in pack:
            at = V(g.foe) if sp is g.spawns.selected else V(sp.pos)
            busy = g.counter if sp is g.spawns.selected else sp.fight and sp.fight.get('counter')
            moved = sp.id not in last or at.distance_to(last[sp.id]) > .05
            still[sp.id] = 0 if moved or busy else still.get(sp.id, 0) + 1 / 30
            worst = max(worst, still[sp.id])
            last[sp.id] = at
    assert g.active and worst <= 1.0, (temper, share, count, worst)

# Kaio também leva o ataque básico, e mais fraco do que um golpe.
assert peril.NICK < peril.LEAST
print('Combate contínuo OK')
