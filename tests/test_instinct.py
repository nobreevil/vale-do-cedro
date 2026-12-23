"""Golpes por espécie, temperamentos, trilha segura e efeitos sobre o parceiro."""
from random import Random
import _bootstrap  # noqa: F401
from vale.game import Game, V, p, RIGS
from vale.gameplay import instinct
from vale.gameplay.combat import PSY
from vale.gameplay.progress import Growth
from vale.gameplay.skills import BOOKS
from vale.world import vale


def start(starter='squirtle', seed=1):
    g = Game(Growth.begin(None, starter), tactical=True)
    g.audio = lambda _: None
    vale.start(g)
    g.auto_attack = False
    g.roll = Random(seed)
    return g


def near(g, key, gap=95):
    sp = next(s for s in g.spawns.spawns if s.id == key)
    g.pos, g.pet = sp.pos + V(-gap - 50, 0), sp.pos + V(-gap, 0)
    g.calm_until = 0
    return sp


def fight(g, sp):
    g.spawns.focus(g, sp)
    g.active, g.next, g.target_locked = True, g.t, True


def run(g, seconds, d=V(), each=None):
    for _ in range(round(seconds * 30)):
        g.step(1 / 30, d)
        if each:
            each()


# Cada espécie usa somente golpes do próprio livro, no nível em que os aprende.
used = {}
for sp in start().spawns.spawns:
    g = start()
    foe = near(g, sp.id)
    fight(g, foe)
    seen = set()

    def watch():
        g.life = g.progress.max_hp
        if g.counter:
            seen.add(g.foe_move.name)
            assert g.foe_impact >= instinct.WINDUP - 1e-9
            assert bool(instinct.mark_of(g)) != (g.foe_move.name in instinct.SELF_MOVES)
    run(g, 32, each=watch)
    legal = {s.name for s in BOOKS[sp.species] if s.level <= foe.level and s.name not in instinct.UNUSED}
    assert seen and seen <= legal and PSY.name not in seen, (sp.species, seen)
    assert len(seen) > 1 or len(legal) == 1, (sp.species, seen)
    used.setdefault(sp.species, set()).update(seen)
assert 'Rock Throw' in used['geodude'] and 'Bite' in used['zubat'] and 'Tackle' in used['pidgey']

# Esquivar evita o dano e os efeitos.
g = start()
fight(g, near(g, 'galeria'))
while not g.counter:
    g.step(1 / 30, V())
g.pulse = g.t - g.foe_impact + .1
g.dodge_ready = 0
assert g.dodge()
life = g.life
run(g, .4)
assert g.life == life and not g.statuses.get('pet', g.t)

# Só os ariscos fogem; territoriais e agressivos lutam até o fim.
for key, state in (('capim', 'Fuga'), ('cristais', 'Defesa'), ('galeria', 'Defesa')):
    g = start()
    sp = near(g, key)
    fight(g, sp)
    sp.hp = g.hp = round(sp.max_hp * .2)
    g.next = g.t + 9
    run(g, .2)
    assert g.ai.state == state, (key, g.ai.state)
# Um arisco sem saída volta a atacar.
g = start()
sp = near(g, 'capim', 60)
fight(g, sp)
g.hp = 10
g.ai.step(g, 1 / 30, lambda q: False)
assert g.counter

# Quem é agressivo avisa e ataca; os ariscos nunca começam a luta.
g = start()
sp = near(g, 'galeria')
run(g, .1)
assert g.spawns.selected.id.startswith('galeria') and g.ai.state == 'Alerta' and not g.active and 'alerta' in g.note
run(g, 2)
assert g.active
for key in ('campina', 'r1_capim', 'vf_flores'):
    g = start()
    near(g, key)
    run(g, 3)
    assert not g.active and g.spawns.selected is None

# A trilha principal continua segura mesmo ao lado da colmeia.
g = start()
sp = next(s for s in g.spawns.spawns if s.id == 'vf_colmeia')
g.pos = vale.point(19, -41)
g.pet = g.pos + V(-50, 0)
g.calm_until = 0
assert instinct.on_trail(g) and sp.pos.distance_to(g.pos) < 150
run(g, 4)
assert not g.active

# Parar na borda do alcance não prende o selvagem no alerta.
g = start()
sp = near(g, 'galeria')
for other in g.spawns.spawns:
    other.alive = other is sp
run(g, .2)
g.pos, g.pet = sp.pos + V(-165, 0), sp.pos + V(-165, 20)
g.ai.step(g, 1 / 30, lambda q: False)
g.t = g.ai.until + 1.6
g.ai.step(g, 1 / 30, lambda q: False)
assert g.ai.state == 'Patrulha' and not g.active

# Sono, freio e atraso atingem o parceiro, com imunidade em seguida.
g = start()
fight(g, near(g, 'capim'))
g.next = g.t + 99
assert instinct.afflict(g, 'sleep')
hit = g.hit
g.cast(0)
assert g.hit == hit and not g.dodge()
run(g, 2.1)
assert not instinct.helpless(g) and not instinct.afflict(g, 'sleep')
g.cast(0)
assert g.hit > hit
from vale.gameplay.combat import MOVES_BY_ID
g.foe_move = MOVES_BY_ID['string_shot']
instinct.land(g)
assert all(g.ready_in(s) > 1.5 for s in g.book)

# Endurecer reduz o dano recebido e a Pokédex de tipos vale contra o jogador.
g = start()
fight(g, near(g, 'cristais'))
g.foe_move = MOVES_BY_ID['harden']
instinct.brace(g)
assert instinct.soften(g, 20) == 12
g = start('pikachu')
fight(g, near(g, 'cristais'))
g.foe_move = MOVES_BY_ID['rock_throw']
assert instinct.land(g) > 0

# Desenho de todos os golpes que os selvagens podem usar.
for move in {s.move for sp in g.spawns.spawns for s in BOOKS[sp.species]} | {
        s.move for k in ('gyarados', 'onix', 'snorlax', 'poliwag') for s in BOOKS[k]}:
    if move.name in instinct.UNUSED:
        continue
    g.foe_move, g.foe_delay = move, max(0, instinct.WINDUP - move.impact)
    g.foe_aim, g.counter, g.active = g.pet.copy(), False, True
    for age in (.1, .5, .8, .9, 1.1):
        g.pulse = g.t - age
        g.draw()
print('Instintos OK', {k: sorted(v) for k, v in used.items()})
