"""Peso do nível, números de impacto, queda dos derrotados e selos de vantagem na barra."""
import _bootstrap  # noqa: F401
from random import Random
from vale.game import Game, V, p, ensure_display
from vale.engine import faint
from vale.gameplay import tactics
from vale.gameplay.progress import Growth, xp_for_level
from vale.gameplay.skills import BOOKS
from vale.ui import interface as ux
from vale.world import vale

ensure_display()
F = tactics.level_factor

# Níveis próximos não mudam nada. A vantagem cresce sem degraus e tem teto.
assert all(F(10, 10 + d) == F(10, 10 + d, True) == 1 for d in range(-3, 4))
for wild in (False, True):
    curve = [F(30, 30 + d, wild) for d in range(-25, 26)]
    assert curve == sorted(curve, reverse=True)
assert F(20, 4) > 2.5 and F(60, 4) == 3 and F(5, 40) == .7
assert F(60, 4, True) == 1.35 and F(5, 40, True) == .4


def play(starter, spawn, level=None):
    progress = Growth.begin(None, starter)
    progress.lesson = None
    if level:
        progress.instances[starter].xp_total = progress.total[starter] = xp_for_level(level)
        progress.refresh()
    g = Game(progress, tactical=True)
    g.sounds = []
    g.audio = g.sounds.append
    g.roll = Random(5)
    vale.start(g)
    g.life = progress.max_hp
    sp = next(s for s in g.spawns.spawns if s.id == spawn)
    g.pet = sp.pos + V(-110, 0)
    g.pos = g.pet + V(-60, 20)
    g.spawns.focus(g, sp)
    g.target_locked = True
    g._cam_pos = g._cam_target()
    g.auto_attack = False
    return g, sp


def until(g, test, seconds=8):
    for _ in range(int(seconds * 60)):
        if test():
            return
        g.step(1 / 60, V())
        g.draw()
    raise AssertionError('tempo esgotado')


# O mesmo golpe derruba em menos vezes quando o parceiro está muito acima.
low, high = [], []
for level, out in ((5, low), (20, high)):
    g, sp = play('charmander', 'campina', level)
    assert g.progress.level == level, (g.progress.level, level)
    sp.level = 4
    g.cast(0)
    out.append(g.damage)
assert high[0] > 2.5 * low[0], (low, high)

# Derrota: cai no lugar, faz som, toma o lugar do alvo e some depois.
g, sp = play('charmander', 'campina', 20)
g.hp = sp.hp = 1
spot = g.foe
g.cast(0)
until(g, lambda: not sp.alive)
assert len(g.fallen) == 1, g.fallen
assert g.fallen[0].pos.distance_to(spot) < 40 and 'faint' in g.sounds
assert not g.fallen[0].recall and g.progress.journal.xp > 0
born = g.fallen[0]
until(g, lambda: not g.fallen, 40)
assert faint.frame(born, born.born + faint.END + born.stay) is None

# Queda de todas as espécies nas oito direções: inteira, deitada e apoiada no chão.
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
for name in BOOKS:
    if name not in RIGS:
        continue
    for facing in range(8):
        actor = Motion(RIGS[name], facing, seed=1)
        im = actor.pose(0)[0]
        box = im.get_bounding_rect()
        for side in (-1, 1):
            down, base = faint.topple(im, actor.rig.anchor, 1.2, side)
            assert base == down.get_height() and down.get_bounding_rect() == down.get_rect(), (name, facing)
            assert abs(down.get_width() - box.height) < .5 * box.height + 10, (name, facing)

# Pokémon de líder volta para a Pokébola: encolhe e termina.
q = faint.Fallen(im, actor.rig.anchor, actor, V(), 1, 0, True)
assert faint.frame(q, 1.25)[0].get_width() < faint.frame(q, .7)[0].get_width() / 2

# O parceiro desmaiado fica caído e se levanta ao ser curado.
g, sp = play('squirtle', 'campina')
g.life = 0
for _ in range(60):
    g.step(1 / 60, V())
    g.draw()
assert g.pet_down
g.life = 10
g.step(1 / 60, V())
assert g.pet_down is None

# Números: crítico e supereficaz maiores que o comum, com salto de entrada que assenta.
pop = tactics.CombatPopup(V(), '80', 'ffffff', 0, 1, 36)
assert pop.scale(0) > pop.scale(.08) > pop.scale(.2) == 36
assert tactics.CombatPopup(V(), '8', 'ffffff', 0).scale(0) == 19
g, sp = play('squirtle', 'cristais')
for skill in range(3):
    if g.book[skill].move.element == 'water' and g.progress.level >= g.book[skill].level:
        g.cast(skill)
        break
until(g, lambda: any(q.text.isdigit() for q in g.popups))
assert next(q for q in g.popups if q.text.isdigit()).size >= 30
assert any('SUPER' in q.text for q in g.popups)

# Selos da barra: só com alvo, só em golpes de dano e iguais à tabela de tipos.
g, sp = play('pikachu', 'cristais', 30)
assert ux.versus(g) == 'geodude'
marks = [tactics.matchup(s.move, 'geodude') for s in g.book]
for s, m in zip(g.book, marks):
    assert (m is None) == (s.move.power <= 0)
    if s.move.element == 'electric' and s.move.power > 0:
        assert m == 0
drawn = []
real, ux.verdict = ux.verdict, lambda s, x, y, m: drawn.append(m)
g.draw()
assert drawn == [m for m, s in zip(marks, g.book) if m not in (None, 1) and s.level <= g.progress.level] and 0 in drawn
g.target_locked = g.active = False
drawn.clear()
g.bar_time = 1
g.draw()
assert ux.versus(g) is None and not drawn
ux.verdict = real

# O brilho de subir de nível não pode manchar a pose guardada em cache.
g.companion.facing = 2
clean = p.image.tobytes(g.companion.pose(g.t)[0], 'RGBA')
g.growing = 2.2
g.draw()
g.growing = None
assert p.image.tobytes(g.companion.pose(g.t)[0], 'RGBA') == clean
print('Impacto OK')
