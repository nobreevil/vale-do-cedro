"""Andares da montanha: passagens, avisos, encontros, clima, luz, música e caminho no mapa."""
import tempfile
from pathlib import Path

import pygame as p

from vale.engine import lighting, music
from vale.game import Game, Growth, V, ensure_display
from vale.gameplay import contracts, field, records
from vale.gameplay.pokemon import xp_for_level
from vale.net import referee
from vale.ui import atlas, jobs
from vale.world import areas, depths, east, moon, travelers, vale

ensure_display()
world = vale.world()


def begin(tmp, level=5):
    pr = Growth.begin(Path(tmp) / f'{level}.json', 'squirtle')
    pr.lesson = None
    pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(level)
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda *_: None
    vale.start(g)
    return g


# Toda passagem chega em chão livre, no andar certo, e tem volta.
for key, link in depths.LINKS.items():
    a = areas.at(vale.cell(vale.point(*link[:2])))
    if key != 'lua_lift':       # o elevador pergunta o andar
        assert vale.area(vale.point(*depths.landing('moon:lua_lift' if link[3] == 'lift' else link[3]))) is not a, key        # leva a outro trecho
for spot in depths.arrivals():
    q = vale.point(*spot)
    assert world.free(q) and (vale.area(q) or vale.region(q) in ('Rota 2', 'Rota 4', 'Vermilion')), spot
    assert any(referee.gap((q.x, q.y), r) < 2 for r in referee.places()), spot      # o servidor conhece
for f in depths.FLOORS.values():
    a = next(q for q in areas.ALL if q.key == f.key) if hasattr(areas, 'ALL') else vale.area(vale.point(*f.entry))
    assert a.leave in depths.SPECIAL and music.place is not None

# Os selvagens de cada andar nascem e passeiam em chão livre, e o nível sobe com a profundidade.
levels = {}
for f in depths.FLOORS.values():
    specs = east.MAPS[f.key]['extra_spawns']
    assert len(specs) == 5
    levels[f.key] = min(s['level_range'][0] for s in specs), max(s['level_range'][1] for s in specs)
    for s in specs:
        assert s['id'] in f.hunts
        for q in vale.patrol_route(*vale.HUNTS[s['id']]):
            assert world.free(V(q)) and vale.area(V(q)).key == f.key, s['id']
order = sorted(levels.values())
assert order[0][0] >= 20 and order[-1][1] >= 95 and all(a[0] < b[0] for a, b in zip(order, order[1:]))

with tempfile.TemporaryDirectory() as tmp:
    g = begin(tmp)
    trail = atlas.Route('x', vale.point(*moon.ENTRY))
    for key in ('lua_poco', 'lua_cume', 'lua_lift'):
        x, y = depths.SPECIAL[key][:2]
        assert trail.start(vale.point(x, y + .9)) is not None, key           # alcançável a pé
        g.pos = vale.point(x, y + .5)

    # Nível baixo: a primeira tentativa só avisa, a segunda desce.
    x, y = depths.SPECIAL['lua_poco'][:2]
    g.pos = vale.point(x, y + .6)
    assert vale.near(g) == 'lua_poco'
    vale.interact(g, 'lua_poco')
    assert vale.area(g.pos) is areas.LUA
    vale.interact(g, 'lua_poco')
    assert vale.area(g.pos).key == 'fundas' and 'andar_fundas' in g.progress.cleared

    # O destino marcado atravessa os andares até a Fornalha.
    i = [q[0] for q in atlas.PLACES].index(depths.FLOORS['forno'].name)
    vale.arrive(g, vale.point(*moon.ENTRY))
    atlas.show(g)
    atlas.select(g, i)
    g.keydown(p.K_RETURN)
    for _ in range(5):
        g.step(1 / 30, V())
        if not g.trip:
            break
        assert g.trip.trail(g.pos), vale.region(g.pos)
        key = min((k for k, v in depths.SPECIAL.items() if vale.area(vale.point(*v[:2])) is vale.area(g.pos)),
                  key=lambda k: vale.point(*depths.SPECIAL[k][:2]).distance_to(g.trip.goal))
        g.dare = None, -9
        here = vale.region(g.pos)
        vale.interact(g, key)
        if vale.region(g.pos) == here:
            vale.interact(g, key)
    assert g.trip is None and vale.region(g.pos) == depths.FLOORS['forno'].name

    # Cada andar: luz, abrigo, música, desenho e caminho até a saída.
    for f in depths.FLOORS.values():
        g.pos = vale.point(*f.entry)
        g.pet = g.pos + V(40, 0)
        g._cam_pos = g._cam_target()
        for _ in range(3):
            g.step(1 / 30, V())
        g.veil = 0
        g.draw()
        inner = vale.area(g.pos)
        assert east.roofed(g.pos) != inner.sky and bool(lighting.underground(g.pos)) == inner.cave
        assert atlas.way_out(inner).trail(g.pos), f.key
        assert g.trip is None and depths.travel
    # Lava não é lugar de pescar.
    x, y = depths.FLOORS['forno'].entry
    assert not any(field.water(vale.point(x + i, y + k)) for i in range(-20, 21) for k in range(-20, 21)
                   if vale.region(vale.point(x + i, y + k)) == depths.FLOORS['forno'].name)

    # Contratos dos andares no mural e selvagens fracos demais pagam pouco.
    assert sum(k in f.hunts for f, page in zip(depths.FLOORS.values(), jobs.PAGES[9:13]) for k in page) == 12
    goal = next(q for q in records.GOALS if q.key == 'andares')
    g.progress.cleared.update('andar_' + k for k in depths.FLOORS)
    assert goal.done(g)

    # Viajantes: caminho livre, mesmo lugar para todos na mesma hora, param perto de Kaio e nunca barram.
    vale.arrive(g, vale.point(16, 12.8))
    for _ in range(8):
        g.step(1 / 30, V())
    assert len(g.travelers) == len(travelers.TRAVELERS)
    for q in g.travelers:
        assert all(world.free(a.lerp(b, k / 8)) for a, b in zip(q.path, q.path[1:]) for k in range(9)), q.key
        whole = 2 * (q.marks[-1] / q.actor.rig.speed + travelers.REST)
        spots = [travelers.due(q, whole * k / 400) for k in range(401)]
        assert max(abs(a - b) for a, b in zip(spots, spots[1:])) <= q.actor.rig.speed * whole / 400 + 1
        assert min(spots) >= 0 and max(spots) <= q.marks[-1] + 1e-6
    q = g.travelers[0]
    g.hour = (270 - q.late) / travelers.DAY_SECONDS * 24
    q.pos = None
    g.pos = travelers.at(q, travelers.due(q, 270 - q.late)) + V(0, 60)
    g.pet = g.pos + V(-60, 30)
    for _ in range(20):
        g.step(1 / 30, V())
    old = V(q.pos)
    for _ in range(60):
        g.step(1 / 30, V())
    assert q.pos == old and not q.actor.walking and q.by.distance_to(q.pos) < 90
    assert vale.near(g) and vale.title(q.key)
    g.pos = g.pos + V(0, 260)
    for _ in range(60):
        g.step(1 / 30, V())
    assert q.pos != old
    # Terminal da rua abre o mural da cidade quando se joga sozinho.
    x, y, page = vale.TERMINALS['pewter']
    vale.arrive(g, vale.point(x, y))
    vale.interact(g, 'terminal_pewter')
    assert g.board and g.board_page == page and jobs.TABS[page] == 'Pewter'
    assert contracts.JOBS
print('ok depths')
