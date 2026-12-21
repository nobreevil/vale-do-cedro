"""Conectividade do mundo novo, serviços e volta dos dois mapas isolados."""

import _bootstrap
from vale.game import Game, Growth, V, p, ensure_display
from vale.world import vale, pallet, east
from vale.gameplay.field import BANKS, water
from tempfile import TemporaryDirectory
from pathlib import Path


def reachable(g, start):
    seen = set()
    queue = [start]
    while queue:
        x, y = queue.pop()
        if (x, y) in seen or not g.field.free(vale.point(x, y)):
            continue
        seen.add((x, y))
        for i, j in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            if all(
                g.field.free(vale.point(x + i * f, y + j * f))
                for f in (0.25, 0.5, 0.75)
            ):
                queue.append((x + i, y + j))
    return seen


ensure_display()
with TemporaryDirectory() as root:
    path = Path(root) / "save.json"
    g = Game(Growth.begin(path, "pikachu"), tactical=True)
    g.audio = lambda *args: None
    vale.start(g)
    outside = reachable(g, vale.cell(g.pos))
    cave = reachable(g, (81, 21))
    gym = reachable(g, (81, -10))
    assert not (outside & cave or outside & gym or gym & cave)
    for key, (x, y, *_) in vale.SPECIAL.items():
        area = (gym if y < 0 else cave) if x > 68 else outside
        assert any(vale.point(*c).distance_to(vale.point(x, y)) < 95 for c in area), key
    for sp in g.spawns.spawns:
        assert all(vale.cell(q) in outside | cave for q in sp.route_pts), sp.id
    for bank, water_pos in BANKS:
        if vale.here(bank):
            assert vale.cell(bank) in outside and water(water_pos), (bank, water_pos)
    for key, (x, y, *_) in vale.BUILDINGS.items():
        assert (x, y + 1) in outside, key
        vale.arrive(g, vale.point(x, y + 1))
        assert pallet.near(g) == key, key
        g.keydown(p.K_RETURN)
        if key == "gym":
            assert vale.cell(g.pos) in gym
            vale.arrive(g, vale.point(81, -8))
            g.keydown(p.K_RETURN)
            assert vale.cell(g.pos) in outside
            continue
        assert g.room, key
        g.step(0.02, V())
        g.draw()
        g.keydown(p.K_ESCAPE)
        assert not g.room
    for x, y, key in [(57, 10, "cave_in"), (81, 6, "chest"), (81, 22, "cave_out")]:
        vale.arrive(g, vale.point(x, y))
        assert pallet.near(g) == key
        g.keydown(p.K_RETURN)
        g.step(0.02, V())
        g.draw()
        assert east.inside(g.pos) == (key != "cave_out")
    assert Growth(path).crystal_loot
    for _, center, shop in vale.CITIES:
        for key in (center, shop):
            vale.arrive(g, vale.door(key))
            g.life = 1
            g.keydown(p.K_RETURN)
            for _ in range(32):
                g.step(1 / 30, V(0, -1))
            g.keydown(p.K_RETURN)
            if key == center:
                assert g.life == g.progress.max_hp
            else:
                assert g.shop
                g.keydown(p.K_ESCAPE)
            g.keydown(p.K_ESCAPE)
            assert not g.room
    assert Growth(path).delivered
    g.caught = True
    g.action(p.K_r)
    assert vale.here(g.pos) and vale.world().free(g.pos)
    g.progress.journal.select("patrol")
    for x in (31, 50, 31):
        vale.arrive(g, vale.point(x, 16))
        g.step(1 / 30, V())
    assert g.progress.journal.counts["patrol"] == 3

    # Sem voo, atalhos ou passagem através de árvores entre as três cidades.
    path_cells = [
        (16, 13),
        (16, 16),
        (43, 16),
        (43, -29),
        (35, -29),
        (32, -36),
        (24, -36),
        (24, -39),
        (13, -44),
        (13, -54),
        (12, -54),
        (12, -62),
    ]
    for src, dst in zip(path_cells, path_cells[1:]):
        a, b = vale.point(*src), vale.point(*dst)
        steps = round(a.distance_to(b) / 4)
        for i in range(steps + 1):
            q = a.lerp(b, i / steps)
            assert g.field.free(q), vale.cell(q)
