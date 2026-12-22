"""Monte Lua: ida e volta pelos braseiros, luz, Clefairy à noite, tesouros, mapa e música."""
import _bootstrap  # noqa: F401
from pathlib import Path
from tempfile import TemporaryDirectory

from vale.game import Game, V, ensure_display, p
from vale.engine import music
from vale.engine.lighting import Lighting
from vale.gameplay import economy, mob, records, session
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.ui import atlas
from vale.world import areas, moon, vale

ui = ensure_display()[1]
W = vale.world()


def play(path=None, starter='squirtle', level=14, hour=11):
    pr = Growth.begin(path, starter)
    pr.lesson, pr.delivered = None, True
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda *a: None
    vale.start(g)
    g.life, g.hour = pr.max_hp, hour
    return g


def follow(g, points, sprint=False):
    for q in points:
        q, t = vale.point(*q), 0
        while g.pos.distance_to(q) > 12:
            g.sprint = sprint
            g.step(1 / 30, (q - g.pos).normalize())
            t += 1
            assert t < 900, (q, vale.cell(g.pos))
            assert g.pos.distance_to(g.pet) < 330
    g.sprint = False


def pause(g, seconds):
    for _ in range(round(seconds * 30)):
        g.step(1 / 30, V())


way = moon.PATH[0][1:]
# O piso todo é ligado e o caminho dos braseiros é trilha, livre e segura.
for a, b in zip(way, way[1:]):
    for k in range(21):
        q = vale.point(*a).lerp(vale.point(*b), k / 20)
        assert W.free(q) and W.material(q) == 1, (a, b, k)
        assert vale.area(q) is areas.LUA and vale.region(q) == 'Monte Lua'
trip = atlas.way_out(areas.LUA)
for key, (x, y, _) in moon.SPECIAL.items():
    assert any(vale.point(x, y).distance_to(trip.spot(c)) < 95 for c in trip.steps), key
for key in ('ivo', 'dalia'):
    for x, y in (vale.SPECIAL[key][:2], vale.ROUNDS[key][0]):
        assert any(vale.point(x, y).distance_to(trip.spot(c)) < 70 for c in trip.steps), key
assert not W.free(vale.point(80, -54.5)) and W.material(vale.point(80, -54.5)) == 3

# Os quatro iniciais entram, atravessam e voltam a pé sem lutar.
for starter in ('bulbasaur', 'charmander', 'squirtle', 'pikachu'):
    g = play(starter=starter)
    vale.arrive(g, vale.point(54, -65.4))
    assert vale.near(g) == 'moon'
    g.keydown(p.K_RETURN)
    assert vale.region(g.pos) == 'Monte Lua'
    follow(g, way[1:-1])
    assert not g.active and not mob.fighting(g) and g.life == g.progress.max_hp, starter
    # A volta segue a seta dourada até a boca da gruta.
    out, t = atlas.Route('Pewter', vale.door('pw_care')), 0
    goal = vale.point(*moon.SPECIAL['lua_out'][:2])
    while g.pos.distance_to(goal) > 60:
        g.step(1 / 30, (out.ahead(g.pos) - g.pos).normalize())
        t += 1
        assert t < 2400, vale.cell(g.pos)
    assert vale.near(g) == "lua_out" and not g.active, (starter, vale.near(g), g.active)
    g.keydown(p.K_RETURN)
    assert vale.region(g.pos) == 'Acampamento do Sopé' and not g.active

# Selvagens: espécies, níveis, chão livre e casa fora da trilha.
g = play()
wild = [s for s in g.spawns.spawns if s.id.startswith('lua_')]
assert {s.species for s in wild} == {'zubat', 'geodude', 'paras', 'golbat', 'clefairy'}
for key in moon.HUNTS:
    group = [s for s in wild if s.id.split('#')[0] == key]
    assert len(group) >= 2, key
    for s in group:
        assert 13 <= s.level_range[0] <= s.level_range[1] <= 18 and vale.region(s.home) == 'Monte Lua'
        assert W.material(s.home) not in (1, 2), s.id
        for a, b in zip(s.route_pts, s.route_pts[1:]):
            assert all(W.free(V(a).lerp(V(b), k / 12)) for k in range(13)), s.id

# A luz é da gruta: igual ao meio-dia e à meia-noite, e não vaza para fora.
bases = set()
for hour in (0, 12):
    g = play(hour=hour)
    vale.arrive(g, vale.point(80, -41.4))
    g.draw()
    scene = Lighting(g, ui)
    bases.add((scene.base, scene.night, scene.moon))
assert len(bases) == 1 and scene.night == 1 and scene.moon
vale.arrive(g, vale.point(44, -65.4))
g.hour = 12
g.draw()
assert not Lighting(g, ui).moon and Lighting(g, ui).night == 0

# Clefairy: escondidas de dia, em roda à noite, somem com corrida e voltam depois.
center = vale.point(*moon.RING)
g = play()
vale.arrive(g, vale.point(82.6, -65.8))
pause(g, 1)
assert len(moon.dancers(g)) == moon.DANCERS and not any(s.alive for s in moon.dancers(g))
assert all(e['species'] != 'clefairy' for e in g.spawns.targets(g))
g.hour = 21
pause(g, 1)
before = [s.pos.copy() for s in moon.dancers(g)]
assert all(s.alive for s in moon.dancers(g))
pause(g, 6)
assert all(s.pos.distance_to(q) > 40 for s, q in zip(moon.dancers(g), before))
gaps = [s.pos.distance_to(center) for s in moon.dancers(g)]
assert 70 < min(gaps) and max(gaps) < 170, gaps
shift = [g.t, [s.pos.copy() for s in moon.dancers(g)]]
g.paused = True
pause(g, 2)
assert [s.pos for s in moon.dancers(g)] == shift[1]
g.paused = False
follow(g, [(82, -67.6)])
assert all(s.alive for s in moon.dancers(g)), 'andar não assusta'
follow(g, [(82.6, -65.8)], sprint=True)
assert not any(s.alive for s in moon.dancers(g)) and 'assustaram' in g.note
pause(g, moon.SHY + 1)
assert all(s.alive for s in moon.dancers(g))
g.hour = 8
pause(g, .5)
assert not any(s.alive for s in moon.dancers(g))

# Uma Clefairy pode ser enfrentada e a roda para durante a luta.
g = play(level=20, hour=22)
vale.arrive(g, vale.point(82, -67.5))
pause(g, 1)
s = min(moon.dancers(g), key=lambda q: q.pos.distance_to(g.pos))
g.spawns.lock(g, next(e for e in g.spawns.targets(g, limit=99) if e['obj'] is s))
for n in range(30 * 20):
    if n % 12 == 0:
        g.keydown((p.K_1, p.K_2, p.K_3)[n // 12 % 3])
    g.step(1 / 30, V())
    if not s.alive or not g.life:
        break
assert not s.alive and g.life and not s.away and s.respawn_at
g.draw()

# Baú e Pedra da Lua: uma vez por jornada, inclusive depois de recarregar.
with TemporaryDirectory() as tmp:
    path = Path(tmp) / 'save.json'
    g = play(path)
    goal = next(q for q in records.GOALS if q.title == 'Luar no Monte Lua')
    assert not goal.done(g)
    for key, spot in (('lua_bau', (73.4, -53.8)), ('lua_pedra', (80.4, -68.2))):
        vale.arrive(g, vale.point(*spot))
        g.draw()
        coins, balls = economy.coins(g.progress), g.progress.pack[0]
        assert vale.near(g) == key, (key, vale.near(g))
        g.keydown(p.K_RETURN)
        assert key in g.progress.cleared and vale.near(g) != key
        g.keydown(p.K_RETURN)
        g.draw()
        if key == 'lua_bau':
            assert economy.coins(g.progress) == coins + 250 and g.progress.pack[0] == balls + 5
    assert g.progress.stone_count('moon_stone') == 1 and goal.done(g)
    session.capture(g)
    g.progress.save()
    h = Game(Growth(path), tactical=True)
    h.audio = lambda *a: None
    vale.start(h)
    session.restore(h)
    assert vale.region(h.pos) == 'Monte Lua' and h.progress.stone_count('moon_stone') == 1
    assert vale.near(h) != 'lua_pedra'
    # Quem desmaia aqui volta ao acampamento.
    assert vale.nearest(h.pos)[1] == 'r3_care'

# Mapa, Pokédex, objetivos e música.
g = play()
vale.arrive(g, vale.point(80, -41.4))
names = [q[0] for q in atlas.PLACES]
i = names.index('Monte Lua')
assert atlas.current(g) == i and set(atlas.dwellers(g, i)) == {'zubat', 'geodude', 'paras', 'golbat', 'clefairy'}
assert any('Monte Lua' in q for q in records.where(g, 'clefairy'))
assert music.place(g) == 'lua' and music.surface(g) == 'stone'
g.atlas = i
g.draw()
print('Monte Lua OK')
