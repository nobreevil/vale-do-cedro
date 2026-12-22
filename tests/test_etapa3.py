"""Tests for Etapa 3: individual Pokémon instances, 6-slot party (F1-F6), PC Boxes, multi-spawns & respawn."""
import _bootstrap  # noqa: F401
from random import Random
from tempfile import TemporaryDirectory
from vale.game import *
from vale.gameplay.pokemon import MAX_PARTY, NUM_BOXES, PokemonInstance, roll_wild_traits
from vale.gameplay import clinic, party
from vale.world import village

# 1. Individual instances, distinct UIDs, IVs, natures, shiny, stats, v2 save/reload
with TemporaryDirectory() as tmp:
    path = Path(tmp) / 'save_v2.json'
    gr = Growth(path)
    assert len(gr.party_uids) == 2
    rng = Random(42)

    # Capture 4 more -> fills party to 6/6
    u1, d1 = gr.add_captured('stantler', 16, rng=rng)
    u2, d2 = gr.add_captured('stantler', 18, shiny=True, rng=rng)
    u3, d3 = gr.add_captured('squirtle', 7, rng=rng)
    u4, d4 = gr.add_captured('wartortle', 19, rng=rng)
    assert (d1, d2, d3, d4) == ('party',) * 4
    assert len({u1, u2, u3, u4}) == 4
    assert len(gr.party_uids) == MAX_PARTY
    assert gr.instance(u2).shiny is True
    assert gr.instance(u1).shiny is False

    # Capture 7th Pokémon -> automatically goes to Box 1 (index 0)
    u5, d5 = gr.add_captured('squirtle', 8, rng=rng)
    assert d5 == 'Box 1'
    assert u5 in gr.stored and gr.instance(u5).box == 0
    assert len(gr.party_uids) == MAX_PARTY

    # Withdraw while full is rejected cleanly
    ok, _ = gr.withdraw_from_box(u5)
    assert not ok

    # Store one to Box 2 (index 1), then withdraw u5 into the open slot
    ok, info = gr.store_to_box(u4, box=1)
    assert ok and info == 'Box 2' and gr.instance(u4).box == 1
    assert len(gr.party_uids) == 5
    ok, _ = gr.withdraw_from_box(u5)
    assert ok and u5 in gr.party_uids and u5 not in gr.stored

    # Reload from disk and verify full v2 fidelity
    reloaded = Growth(path)
    assert len(reloaded.instances) == 7
    assert len(reloaded.party_uids) == 6
    assert reloaded.instance(u2).shiny is True
    assert reloaded.instance(u4).box == 1
    assert reloaded.instance(u5).box is None
    assert reloaded.instance(u1).ivs == gr.instance(u1).ivs
    assert reloaded.instance(u1).nature == gr.instance(u1).nature
    assert reloaded.instance(u2).stat_block(18, 'stantler')['atk'] > 0

    # Game with 6-slot team: F1..F6 switching, compact HUD draw, PC Boxes UI & healing all 6
    g = Game(reloaded)
    g.audio = lambda _: None
    g.draw()
    g.keydown(p.K_F4)
    for _ in range(40):
        g.step(1 / 30, V())
    assert g.progress.key == reloaded.party_uids[3]
    g.keydown(p.K_F6)
    for _ in range(100):
        g.step(1 / 30, V())
    assert g.progress.key == reloaded.party_uids[5]

    # Hurt all 6 party members, enter Centro Pokémon, heal all 6 cleanly
    g.life = 10
    for k in party.roster(g):
        if k != g.progress.key:
            g.reserve[k] = (5, 0)
    village.change(g, 'hall', 548, 390, 6)
    g.keydown(p.K_RETURN)
    g.keydown(p.K_RETURN)
    assert g.care is not None
    for _ in range(170):
        g.step(1 / 30, V())
        if _ % 20 == 0:
            g.draw()
    assert not clinic.needed(g), 'All 6 party members must be healed!'

    # Open PC de Kaio, cycle Box via Q/E, paginate across >5 owned Pokémon
    g.keydown(p.K_RETURN)
    g.local = V(900, 380)
    g.keydown(p.K_RETURN)
    assert g.menu == 'depot'
    g.draw()
    g.keydown(p.K_e)
    assert g.box_index == 1
    g.keydown(p.K_q)
    assert g.box_index == 0
    g.keydown(p.K_DOWN)
    assert g.row == 6 and g.page == 0
    g.draw()

# 2. Multi-enemy world spawns, target cycling ('T'), open-world capture & respawn
g = Game()
g.audio = lambda _: None
from vale.world import east
g.pos = east.CAVE + V(550,350)
north_ids = {sp["id"] for sp in east.MAPS["woodlands"]["extra_spawns"]}
assert len(g.spawns.spawns) == 6 + len(north_ids)
ids = {sp.id for sp in g.spawns.spawns}
assert ids == north_ids | {'cristais','galeria','campina','capim','pomar','margem'}

# Cycle target via 'T' to select an extra spawn
g.keydown(p.K_t)
g.draw()
prev_selected = g.spawns.selected
for _ in range(4):
    if g.spawns.selected and g.spawns.selected.id == 'cristais':
        break
    g.keydown(p.K_t)
assert g.spawns.selected is not None and g.spawns.selected.id == 'cristais'
sq_sp = g.spawns.selected
assert g.target_info()[0] == 'geodude'

# Move next to wild Geodude, defeat it, capture into open party slot, verify respawn timer
g.pos = sq_sp.pos + V(-70, 20)
g.pet = sq_sp.pos + V(-35, 35)
g.hp = 0
g.tactical = True
g.down()
g.tactical = False
before_count = len(g.progress.instances)
for _ in range(20):
    g.step(1 / 30, V())
from vale.gameplay import bodies
g.roll.random = lambda: 0.
assert bodies.toss(g)
del g.roll.random
for _ in range(210):
    g.step(1 / 30, V())
assert len(g.progress.instances) == before_count + 1
assert not sq_sp.alive and sq_sp.respawn_at is not None
assert not g.caught, 'Capturing extra spawn must keep open world active'

# Advance time past respawn delay -> Geodude respawns alive with fresh stats
respawn_steps = int((sq_sp.respawn_delay + 1.0) * 30)
for _ in range(respawn_steps):
    g.step(1 / 30, V())
assert sq_sp.alive and sq_sp.hp == sq_sp.max_hp

print('Etapa 3 OK (instâncias, equipe 6/6 F1-F6, PC em Boxes, spawns e respawn)')
