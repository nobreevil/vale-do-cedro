"""Comprehensive tests for Etapa 4: tactical combat engine."""
import _bootstrap  # noqa: F401
from arena import arena
from random import Random
from vale.game import *
from vale.gameplay.tactics import (
    StatusTracker,
    compute_damage,
    effectiveness_label,
    type_multiplier,
)

# 1. 18-type effectiveness chart
assert type_multiplier('water', ('fire',)) == 2.0
assert type_multiplier('water', ('water',)) == 0.5
assert type_multiplier('normal', ('ghost',)) == 0.0
assert type_multiplier('electric', ('ground',)) == 0.0
assert type_multiplier('ice', ('grass', 'ground')) == 4.0
assert type_multiplier('fighting', ('normal',)) == 2.0
assert effectiveness_label(2.0)[0] == 'SUPER EFETIVO!'
assert effectiveness_label(0.5)[0] == 'POUCO EFETIVO'
assert effectiveness_label(0.0)[0] == 'SEM EFEITO'
assert effectiveness_label(1.0) is None

# 2. STAB, level scaling, critical hit & burn physical penalty
st_lo = {'atk': 40, 'def': 40, 'sp_atk': 40, 'sp_def': 40, 'speed': 40, 'hp': 40}
st_hi = {'atk': 90, 'def': 40, 'sp_atk': 90, 'sp_def': 40, 'speed': 40, 'hp': 90}
d_stab = compute_damage(20, 'water', 'special', 'blastoise', 36, st_hi, 'stantler', st_lo, force_crit=False)
d_non = compute_damage(20, 'normal', 'special', 'blastoise', 36, st_hi, 'stantler', st_lo, force_crit=False)
assert d_stab.stab and not d_non.stab and d_stab.amount > d_non.amount
d_crit = compute_damage(20, 'water', 'special', 'blastoise', 36, st_hi, 'stantler', st_lo, force_crit=True)
assert d_crit.crit and d_crit.amount > d_stab.amount
d_burn = compute_damage(20, 'normal', 'physical', 'stantler', 20, st_hi, 'blastoise', st_lo, attacker_burned=True, force_crit=False)
d_clean = compute_damage(20, 'normal', 'physical', 'stantler', 20, st_hi, 'blastoise', st_lo, attacker_burned=False, force_crit=False)
assert d_burn.amount < d_clean.amount
d_lv1 = compute_damage(20, 'water', 'special', 'squirtle', 1, st_lo, 'stantler', st_lo, force_crit=False)
d_lv50 = compute_damage(20, 'water', 'special', 'blastoise', 50, st_hi, 'stantler', st_lo, force_crit=False)
assert d_lv50.amount > d_lv1.amount

# 3. All 5 status effects & DoT ticks
st = StatusTracker()
for kind in ('sleep', 'confusion', 'burn', 'paralysis', 'poison'):
    eff = st.apply('t', kind, now=1.0)
    assert st.has('t', kind, 1.5)
st.apply('foe_b', 'burn', now=0.0)
st.apply('foe_p', 'poison', now=0.0)
ev1 = st.step(1.6)
assert ('foe_b', 'burn', 6) in ev1
assert ('foe_p', 'poison', 7) in ev1
ev2 = st.step(3.1)
assert ('foe_p', 'poison', 9) in ev2  # Escalating poison tick

# 4. Telegraphed enemy attack + Espaço dodge vs staying inside danger ring
g = arena(tactical=True)
g.primary_level = g.progress.level  # luta equilibrada, sem o peso do nível
g.audio = lambda _: None
g.wait = 100
g.herd.depart = 100
g.roll = Random(123)
g.action(p.K_1)
assert g.last_result is not None
# Wait for Stantler telegraph to spawn
for _ in range(95):
    g.step(1 / 30, V())
    if g.telegraphs:
        break
assert g.telegraphs, 'Expected enemy attack telegraph in tactical mode'
life_before = g.life
# Dodge with Space -> escapes danger circle, takes 0 damage, spawns ESQUIVOU!
assert g.dodge() is True
for _ in range(30):
    g.step(1 / 30, V())
g.draw()
assert g.life == life_before, f'Expected 0 damage after dodge, got {life_before - g.life}'
assert any('ESQUIV' in pp.text for pp in g.popups)

# Standing still inside telegraph deals tactical damage
g2 = arena(tactical=True)
g2.primary_level = g2.progress.level  # luta equilibrada, sem o peso do nível
g2.audio = lambda _: None
g2.wait = 100
g2.herd.depart = 100
g2.action(p.K_1)
for _ in range(130):
    g2.step(1 / 30, V())
assert g2.life < g2.progress.max_hp, 'Standing inside telegraph must take damage'

# 5. Auto-attack toggle ('V') and hitstop + camera lerp
g3 = arena(tactical=True)
g3.primary_level = g3.progress.level  # luta equilibrada, sem o peso do nível
g3.audio = lambda _: None
g3.wait = 100
g3.herd.depart = 100
assert g3.auto_attack is True
g3.action(p.K_v)
assert g3.auto_attack is False
g3.action(p.K_v)
assert g3.auto_attack is True
# Start move and check smooth camera lerp on hero move (lags smoothly toward target)
g3.pos = V(760, 433)
g3._cam_pos = g3._cam_target()
cam0 = g3._cam_pos.copy()
for _ in range(4):
    g3.step(1 / 30, V(1, 0))
assert g3._cam_pos.x > cam0.x and g3._cam_pos.x <= g3._cam_target().x
# Auto-attack fires after skill recovery
g3.pet = g3.foe + V(-180, 0)
g3.action(p.K_1)
fired_auto = False
for _ in range(120):
    g3.step(1 / 30, V())
    if g3.auto_shots:
        fired_auto = True
        break
assert fired_auto, 'Auto-attack bolt should fire between skills when engaged'

# 6. Total team defeat (whiteout) automatically returns Kaio to Nurse Lia healed!
g4 = arena(tactical=True)
g4.audio = lambda _: None
g4.life = 1
for k in party.roster(g4):
    if k != g4.progress.key:
        g4.reserve[k] = (0, 0)
g4.whiteout_age = 0.0
for _ in range(55):
    g4.step(1 / 30, V())
    if _ == 20:
        g4.draw()
assert g4.area == 'hall' and g4.menu == 'done'
assert not clinic.needed(g4), 'All party members must be healed after whiteout!'

print('Etapa 4 OK (18 tipos, STAB, stats, 5 status, telegraph/esquiva, auto-attack, lerp, whiteout)')
