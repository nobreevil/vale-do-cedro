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
    moon = reachable(g, (75, -38))
    assert not (outside & cave or outside & gym or gym & cave or moon & (outside | cave | gym))
    deep = {vale.area(vale.point(*vale.depths.landing(link[3]))): reachable(g, tuple(map(round, vale.depths.landing(link[3]))))
            for link in vale.depths.LINKS.values() if link[3].split(':')[0] in vale.depths.FLOORS}
    assert len(deep) == 4 and not any(q & (outside | cave | gym | moon) for q in deep.values())
    # O leste é outro trecho: chega-se pelo Monte Lua ou pela Caverna de Diglett.
    east_ = reachable(g, vale.cell(vale.door("ce_care")))
    halls = {vale.areas.MISTY: reachable(g, (112, 68)), vale.areas.SURGE: reachable(g, (112, 100)), vale.areas.TOCA: reachable(g, (100, 120))}
    assert not east_ & (outside | cave | gym | moon) and all(len(q) > 60 and not q & east_ for q in halls.values())
    assert all(vale.cell(vale.door(k)) in east_ for k in vale.leste.BUILDINGS)
    # O Sul & Planalto de Kanto chega-se pelo portão de Saffron na Rota 5/6.
    south_ = reachable(g, vale.cell(vale.door("sf_care")))
    south_halls = {
        vale.areas.ERIKA: reachable(g, (112, 159)),
        vale.areas.SABRINA: reachable(g, (112, 178)),
        vale.areas.KOGA: reachable(g, (112, 197)),
        vale.areas.BLAINE: reachable(g, (112, 216)),
        vale.areas.LANCE: reachable(g, (112, 235)),
    }
    assert not south_ & (outside | east_ | cave | gym | moon) and all(len(q) > 60 and not q & south_ for q in south_halls.values())
    assert all(vale.cell(vale.door(k)) in south_ for k in vale.sul.BUILDINGS)
    deep |= halls | south_halls
    outside |= east_ | south_
    for key, (x, y, *_) in vale.SPECIAL.items():
        area = {None: outside, vale.areas.GYM: gym, vale.areas.CAVE: cave, vale.areas.LUA: moon, **deep}[vale.area(vale.point(x, y))]
        assert any(vale.point(*c).distance_to(vale.point(x, y)) < 95 for c in area), key
    for sp in g.spawns.spawns:
        assert all(vale.cell(q) in set().union(outside, cave, moon, *deep.values()) for q in sp.route_pts), sp.id
    for bank, water_pos in BANKS:
        if vale.here(bank):
            assert vale.cell(bank) in outside and water(water_pos), (bank, water_pos)
    for key, (x, y, *_) in vale.BUILDINGS.items():
        # A faixa de acesso deve ficar livre dos dois lados do eixo da porta.
        for dx in range(-36, 37, 2):
            for dy in range(16, 81, 2):
                assert g.field.free(vale.point(x, y) + V(dx, dy)), (key, dx, dy)
        assert vale.cell(vale.point(x, y + 1)) in outside, key
        vale.arrive(g, vale.point(x, y + 1))
        assert pallet.near(g) == key, key
        g.keydown(p.K_RETURN)
        hall = {
            "gym": gym, "ce_gym": halls[vale.areas.MISTY], "ve_gym": halls[vale.areas.SURGE],
            "cl_gym": south_halls[vale.areas.ERIKA], "sf_gym": south_halls[vale.areas.SABRINA],
            "fu_gym": south_halls[vale.areas.KOGA], "cn_gym": south_halls[vale.areas.BLAINE],
            "in_gym": south_halls[vale.areas.LANCE],
        }.get(key)
        if hall:
            assert vale.cell(g.pos) in hall
            out = dict(
                gym="gym_out", ce_gym="ce_out", ve_gym="ve_out",
                cl_gym="cl_out", sf_gym="sf_out", fu_gym="fu_out", cn_gym="cn_out", in_gym="in_out",
            )[key]
            vale.arrive(g, vale.point(*vale.SPECIAL[out][:2]))
            g.keydown(p.K_RETURN)
            assert vale.cell(g.pos) in outside
            continue
        if key == "r3_shop":
            assert g.shop and not g.room
            g.keydown(p.K_ESCAPE)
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
        assert bool(east.inside(g.pos)) == (key != "cave_out")
    assert Growth(path).crystal_loot
    for _, center, shop in vale.CITIES:
        for key in (center, shop):
            vale.arrive(g, vale.door(key))
            g.life = 1
            g.keydown(p.K_RETURN)
            if g.room:
                for _ in range(32):
                    g.step(1 / 30, V(0, -1))
                g.keydown(p.K_RETURN)
            if key == center:
                assert g.life == g.progress.max_hp
            else:
                assert g.shop
                g.keydown(p.K_ESCAPE)
            if g.room:
                g.keydown(p.K_ESCAPE)
            assert not g.room
    assert Growth(path).delivered
    assert vale.here(g.pos) and vale.world().free(g.pos)
    g.progress.journal.select("patrol")
    for x in (31, 50, 31):
        vale.arrive(g, vale.point(x, 16))
        g.step(1 / 30, V())
    assert g.progress.journal.counts["patrol"] == 3

    # Sem voo, atalhos ou passagem através de árvores entre as três cidades.
    path_cells = [
        (16, 13),
        (16, 14),
        (18, 14),
        (18, 16),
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

    # As bases antigas dos bancos não podem continuar bloqueando a praça.
    for x, y in [
        (14.42, 11.38),
        (17.58, 11.38),
        (14.37, 13.56),
        (17.63, 13.56),
        (14.38, 16.97),
        (17.62, 16.97),
    ]:
        assert g.field.free(vale.point(x, y)), (x, y)
    for (x, y), row in vale.world().props.items():
        if 13 <= x <= 19 and 11 <= y <= 17:
            assert all(abs(index) != 89 for index, _, _ in row)

    # A recepção preenche a janela, inclusive nos quatro cantos.
    reception = vale.reception()
    assert reception.get_size() == (1100, 660)
    for x in (0, 1068):
        for y in (0, 628):
            colors = {
                reception.get_at((x + i, y + j))[:3]
                for i in range(32)
                for j in range(32)
            }
            assert len(colors) > 32, (x, y)

    # Entre o túnel e a escada, sem atravessar a água nem os afloramentos.
    assert all(g.field.free(vale.point(81, i / 16)) for i in range(96, 353))
    for x, y in [(81, 5), (80, 21), (82.5, 22), (71, 16), (87.5, 17.2)]:
        assert not g.field.free(vale.point(x, y)), (x, y)
    for x, y in [(81, 6), (81, 22), (71, 11), (91, 10)]:
        view = p.Rect(
            vale.camera(vale.point(x, y), 1100, 660) - vale.GROTTO_TOP, (1100, 660)
        )
        assert vale.grotto().get_rect().contains(view.inflate(32, 32))

    # O poço, a mureta da ponte e o lago não são atalhos.
    for xy in [(16, 15), (31, 15), (31, 17), (31, 14), (31, 18)]:
        assert not g.field.free(vale.point(*xy)), xy

    # A escadaria deve permitir passagem entre as duas cotas.
    assert all(g.field.free(vale.point(8.5, y / 8)) for y in range(24, 73))
    # Verifica a câmera na borda de cada piso, não só no centro dos mapas.
    for x, y in [(-23, 19), (62, 31), (26, -70), (90, 22), (90, -30)]:
        vale.arrive(g, vale.point(x, y))
        g.draw()
        for dx in (0, g.view[0] - 1):
            for dy in (0, g.view[1] - 1):
                u, v = (g.cam + V(dx, dy) - vale.ORIGIN) / 64
                if x < 68:
                    assert -32 <= u < 64 and -80 <= v < 48, (u, v)
                else:
                    assert 68 <= u < 96, (u, v)

    # Apenas barcos podem ter a base no lago.
    for row in vale.world().props.values():
        for index, _, pos in row:
            if index not in (vale.BOAT, 315):       # lancha de Pallet e pedalinhos de Cerulean
                assert not water(pos), (index, vale.cell(pos))

    # O guia patrulha a estrada e conversa na posição atual, sem interação fantasma.
    vale.arrive(g, vale.point(48, 16))
    origin = g.guide_pos.copy()
    for _ in range(90):
        g.step(1 / 30, V())
        assert g.field.free(g.guide_pos)
    stop = g.guide_pos.copy()
    assert stop.x > origin.x + 180 and g.route_guide.walking
    vale.arrive(g, origin)
    assert pallet.near(g) != "ranger"
    vale.arrive(g, stop + V(0, 64))
    g.step(1 / 30, V())
    assert pallet.near(g) == "ranger"
    assert g.guide_pos == stop and not g.route_guide.walking
    assert g.route_guide.facing == 2

    # A encosta fecha a passagem atrás da entrada.
    for x in (55, 56, 57, 58, 59):
        for y in range(1, 9):
            assert not g.field.free(vale.point(x, y)), (x, y)
    assert all(g.field.free(vale.point(57, y)) for y in range(10, 17))

    # Uma lancha amarrada ao píer e um casco na areia, com usos distintos.
    boats = [
        (index, pos)
        for row in vale.world().props.values()
        for index, _, pos in row
        if index in (vale.BOAT, vale.WRECK)
    ]
    assert len(boats) == 2
    boat, wreck = dict(boats)[vale.BOAT], dict(boats)[vale.WRECK]
    assert water(boat) and boat.distance_to(vale.point(8, 35.1)) < 120
    assert not water(wreck) and water(wreck + V(0, 40))
    assert g.field.free(wreck - V(0, 92))
    vale.arrive(g, wreck - V(0, 92))
    assert pallet.near(g) == "wreck"
    g.keydown(p.K_RETURN)
    assert "pallet_wreck" in g.progress.cleared
    assert not g.field.free(vale.point(81.5, -27))
    assert g.field.free(vale.point(81.5, -26.15))

    # A posição e a colisão acompanham a ronda e a conversa interrompe o passo.
    for key, (actor, pos) in g.residents.items():
        origin = vale.point(*vale.SPECIAL[key][:2])
        vale.arrive(g, origin + V(0, 230))
        samples = []
        for _ in range(480):
            vale.step_residents(g, 1 / 30)
            assert g.field.free(pos), key
            samples.append(pos.copy())
        assert max(q.distance_to(origin) for q in samples) > 80, key
        assert any(a == b for a, b in zip(samples, samples[1:])), key
        if key == "miner":
            assert all(q.x > vale.point(12.5, -58).x for q in samples)
        if key == "leader":
            assert all(q.distance_to(vale.point(81, -25.7)) > 30 for q in samples)
        # A ronda precisa deixar livre o ponto de partida e voltar até ele.
        far = next(i for i, q in enumerate(samples) if q.distance_to(origin) > 80)
        assert any(q.distance_to(origin) < 2 for q in samples[far:]), key
        assert vale.occupied(g, pos)
        stop = pos.copy()
        approach = next(
            pos + offset
            for offset in (V(0, 65), V(60, 35), V(-60, 35))
            if g.field.free(pos + offset)
        )
        vale.arrive(g, approach)
        for _ in range(20):
            g.step(1 / 30, V())
        assert pos == stop and not actor.walking
        assert actor.behavior.face.notice > 0.9
        assert pallet.near(g) == key, key
        g.keydown(p.K_RETURN)
        if key in ("leader", "misty", "surge", "erika", "sabrina", "koga", "blaine", "lance"):
            assert g.trial == "offer"
            g.keydown(p.K_ESCAPE)
            assert g.trial is None
        elif key == "vendor":
            assert g.shop
            g.keydown(p.K_ESCAPE)
        elif key in ("nico", "lara", "tadeu", "ivo", "dalia", "bruna", "caue", "gil"):
            assert g.trial == "dare" and g.rival == key
            g.draw()
            g.keydown(p.K_ESCAPE)
            assert g.trial is None and g.duel is None
        elif key in ("helio", "guarda"):       # falam conforme a história
            assert len(g.note) > 20
        else:
            assert g.note == vale.DIALOG[key]
        g.draw()
    assert vale.world().material(g.residents["angler"][1]) == 4
    assert all(g.field.free(vale.point(30, y)) for y in range(-42, -35))
