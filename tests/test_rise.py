"""Subida de nível sem parar a luta e a cena da evolução."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.actors.actors import RIGS
from vale.game import Game, ensure_display
from vale.gameplay import rise
from vale.gameplay.evolution import LEVEL_EVOS, STONE_EVOS
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.skills import BOOKS
from vale.gameplay.progress import Growth
from vale.net.online import rises
from vale.ui import evolve, focus, interface as ux
from vale.world import vale

ensure_display()
folder = TemporaryDirectory()
count = 0


def journey(starter='charmander', level=14, fight=True):
    global count
    count += 1
    pr = Growth.begin(Path(folder.name) / f'{count}.json', starter)
    pr.lesson, pr.crystal_loot = None, True
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    pr.refresh()
    g = Game(pr, tactical=True)
    g.heard = []
    g.audio = lambda key, *a: g.heard.append(key)
    vale.start(g)
    g.life = pr.max_hp
    g.step(1 / 30, V())
    if fight:
        sp = next(s for s in g.spawns.spawns if s.id == 'campina')
        g.pos = sp.pos + V(-170, 0)
        g.pet = sp.pos + V(-90, 0)
        sp.hp = sp.max_hp = 4000
        g.spawns.focus(g, sp)
        g.target_locked = g.active = True
        g.auto_attack = False
    return g


def up(g, level):
    g.earn(xp_for_level(level) - g.progress.instance().xp_total)
    assert g.progress.level == level


def run(g, seconds):
    for _ in range(round(seconds * 30)):
        g.life = max(g.life, 40)
        g.step(1 / 30, V())


# Subir de nível não para a luta: o tempo anda e o selvagem continua agindo.
g = journey('squirtle', 9)
known = {s.name for s in g.book if s.level <= 9}
up(g, 10)
q = rise.cheer(g)
assert q and q.level == 10 and q.gains['hp'] > 0 and g.heard[-1] == 'level' and 'xp' not in g.heard
t = g.t
run(g, 1)
assert g.t - t > .9 and g.growing is None and not g.window() and not g.evolution and g.active
g.draw()
r = evolve.card_rect(g)
assert r and r in ux.hud_rects(g) and not any(r.colliderect(k) for k in ux.hud_rects(g) if k is not r and k != r)

# Níveis seguidos somam no mesmo cartão, com os golpes dos dois.
up(g, 11)
up(g, 12)
q = rise.cheer(g)
assert q.before['level'] == 9 and q.level == 12
new = {s.name for s in g.book if s.level <= 12} - known
assert {s.name for _, s in q.moves} == new and evolve.fresh_moves(g) == {i for i, s in enumerate(g.book) if s.name in new}
g.draw()
while g.t < q.born + q.length:      # as pancadas congelam o relógio por instantes
    run(g, 1 / 30)
assert rise.cheer(g) is None and evolve.card_rect(g) is None and not evolve.fresh_moves(g)

# Só experiência, sem nível, não comemora.
g.heard.clear()
g.earn(3)
assert rise.cheer(g) is None and g.heard[-1] == 'xp'

# A evolução espera o fim da luta, com o corpo antigo em campo.
g = journey()
up(g, 16)
assert g.progress.form == 'charmeleon' and len(g.morphs) == 1 and g.companion.rig is RIGS['charmander']
assert rise.title(g, g.cheer) == 'Charmander' and not g.cheer.moves
run(g, 2)
assert not g.evolution and g.active
g.active = g.target_locked = False
sp, g.spawns.selected = g.spawns.selected, None
g.spawns.spawns.clear()
run(g, 1.4)
q = g.evolution
assert q and g.window() and g.modal() and (q.old, q.new, q.level) == ('charmander', 'charmeleon', 16) and not g.morphs
assert q.now == dict(g.progress.instance().stat_block(16, 'charmeleon'), hp=g.progress.max_hp)
assert {s.name for _, s in q.moves} == {s.name for s in g.book if s.level <= 16} - set(q.before['known'])

# A cena não anda pelas teclas de quem estava jogando, e o jogo espera por ela.
t = g.t
g.keydown(p.K_SPACE)
assert q.age < .5 and g.evolution
seen = set()
while q.age < evolve.OPEN + .1:
    run(g, 1 / 30)
    if int(q.age * 6) not in seen:
        seen.add(int(q.age * 6))
        g.draw()
assert g.t == t and g.heard.count('evo_rise') == g.heard.count('evo_done') == 1
g.draw()
assert len(focus.marks) == 2 and not focus.lost()
p.event.clear()
g.click(V(evolve.GO.center), 1)
assert not g.evolution and g.companion.rig is RIGS['charmeleon'] and g.cheer.evolved and evolve.card_rect(g) is None and evolve.fresh_moves(g)
g.draw()
assert any('evoluiu para Charmeleon' in x[0] for x in g.journal.lines)
run(g, 1)
assert not g.evolution

# Enter pula para o resultado e depois fecha; Y abre a ficha.
g.progress.instance().evolved_form = 'charmander'
g.progress.refresh()
before = rise.snapshot(g)
g.progress.instance().evolved_form = 'charmeleon'
g.progress.refresh()
rise.await_scene(g, before)
run(g, 2)
assert g.evolution.age > .5
g.keydown(p.K_RETURN)
assert g.evolution.age == evolve.TURN
run(g, .1)
g.keydown(p.K_RETURN)
assert g.evolution.age >= evolve.OPEN
g.keydown(p.K_y)
assert not g.evolution and g.summary
g.draw()
g.summary = None

# Luta que não acaba: o corpo muda no campo, sem cena e sem parar.
g = journey()
up(g, 16)
still = 0
while g.morphs:
    t = g.t
    run(g, 1 / 30)
    g.active, g.spawns.selected.hp, g.hp = True, 4000, 4000
    still = 0 if g.t > t else still + 1
    assert still < 5 and g.t < 40
assert not g.evolution and g.companion.rig is RIGS['charmeleon'] and g.cheer.evolved and evolve.card_rect(g) and g.active
g.draw()

# Trocar de parceiro enquanto espera não perde a cena nem troca o corpo errado.
g = journey(fight=False)
g.spawns.spawns.clear()
g.progress.add_captured('pidgey', 8)
g.progress.refresh()
up(g, 16)
g.keydown(p.K_F2)
run(g, 4)
assert g.evolution and g.progress.form == 'pidgey'
run(g, 5)
g.draw()
g.keydown(p.K_RETURN)
assert g.companion.rig is RIGS['pidgey'] and not evolve.fresh_moves(g)

# Pedra evolutiva usa a mesma cena.
g = journey(fight=False)
g.spawns.spawns.clear()
uid, _ = g.progress.add_captured('eevee', 12, shiny=False)
g.progress.key = uid
g.progress.refresh()
g.progress.add_stone('thunder_stone', 1)
assert g.use_stone('thunder_stone')
run(g, 1.4)
assert (g.evolution.old, g.evolution.new) == ('eevee', 'jolteon')

# Toda forma que evolui cabe na cena, inclusive com efeitos desligados.
g.effects = False
pairs = [(a, r['to'], int(r['level'])) for a, r in LEVEL_EVOS.items()] + [(a, b, 30) for a, q in STONE_EVOS.items() for b in q.values()]
assert len(pairs) > 60
q = g.evolution
for a, b, level in pairs:
    q.old, q.new = a, b
    sizes = [evolve.art(k, evolve.size_of(q, k)).get_size() for k in (a, b)]
    assert all(max(k) <= 392 for k in sizes) and min(map(max, sizes)) > 200, (a, b, sizes)
    had = {s.name for s in BOOKS[a] if s.level < level}
    assert sum(s.level <= level and s.name not in had for s in BOOKS[b]) <= 6, (a, b)
for age in (.4, 2, 3.7, 5.2):
    g.evolution.age = age
    g.draw()
evolve.art.cache_clear()

# F8 desliga a luz do campo e mantém o cartão.
g = journey('squirtle', 9)
up(g, 10)
run(g, .4)
from vale.engine import rise_fx
g.draw()
im = p.Surface((400, 300), p.SRCALPHA)
rise_fx.over(im, g, V(200, 250))
assert im.get_bounding_rect().w > 20
im.fill((0, 0, 0, 0))
g.effects = False
rise_fx.over(im, g, V(200, 250))
assert not im.get_bounding_rect().w and evolve.card_rect(g)

# No mundo online o vizinho vê a luz ao subir de nível ou evoluir, e não numa troca.
s = lambda k, l, shiny=0: dict(k=k, l=l, s=shiny)
assert rises(s('pidgey', 8), s('pidgey', 9)) and rises(s('charmander', 15), s('charmeleon', 16)) and rises(s('eevee', 12), s('jolteon', 12))
assert not rises(s('pidgey', 8), s('pidgey', 8)) and not rises(s('pidgey', 8), s('rattata', 9)) and not rises(s('pidgey', 8), s('pidgey', 30))

for f in ('level', 'evo_rise', 'evo_done'):
    assert (Path(__file__).resolve().parents[1] / f'assets/audio/{f}.wav').stat().st_size > 50000
print('Nível e evolução OK')
