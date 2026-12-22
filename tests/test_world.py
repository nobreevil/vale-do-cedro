from test_clinic import *
from vale.gameplay import bodies
from vale.world import east


def journey(g, frame=lambda: None, battle=False, tour=False):
    if battle:
        g.auto_attack = False
        g.roll.seed(23)
        next(sp for sp in g.spawns.spawns if sp.id == "cristais").spawn(g.roll)
    g.wait = g.herd.depart = 100
    g.weather = Weather(10)
    g.hour = 14
    if not g.progress.starter:
        g.pos = V(1390, 430)
        g.pet = V(1300, 430)
    g._cam_pos = g._cam_target()

    def tick(d=V()):
        before = g._cam_pos.copy()
        g.step(1 / 30, d)
        assert before.distance_to(g._cam_pos) < 12, (before, g._cam_pos, g.pos)
        frame()

    # O percurso histórico mede o trajeto; a iniciativa dos selvagens está em test_instinct.
    g.calm_until = float('inf')

    def pause(n):
        for i in range(n):
            tick()

    def go(x, y):
        pos = g.local if g.area else g.pos
        for i in range(240):
            if pos.distance_to((x, y)) < 4:
                break
            tick(V(x, y) - pos)
        else:
            raise AssertionError((pos, x, y))
        if not g.area:
            assert g.pet.distance_to(g.pos) < 160

    if tour and g.progress.starter:
        pause(70)
        go(693, 433)
        go(1390, 430)
        g.wait = g.t
    elif tour:
        g.pos = V(635, 433)
        g.pet = V(767, 457)
        g.wait = 1
        g._cam_pos = g._cam_target()
        g.keydown(p.K_b)
        pause(82)
        g.keydown(p.K_b)
        go(1390, 430)
    pause(30)
    go(1600, 445)
    go(1800, 478)
    go(2210, 478)
    pause(75)
    go(2570, 478)
    go(2660, 345)
    go(2751, 259)
    assert g.pet.distance_to(g.pos) < 160
    pause(44)
    rock = next(sp for sp in g.spawns.spawns if sp.id == "cristais")
    assert not g.spawns.challenge(g, rock.pos - V(0, 48))
    assert not any(e["species"] == "geodude" for e in g.spawns.targets(g))
    go(2760, 172)
    assert east.inside(g.pos)

    def cave(x, y):
        go(*(east.CAVE + V(x, y)))

    cave(548, 510)
    cave(632, 393)
    cave(653, 303)
    if battle:
        pause(18)
        g.keydown(p.K_t)
        rock = g.spawns.selected
        assert rock and rock.species == "geodude"
        assert east.inside(g.pet)
        # Alvo de nível próximo: com 20 níveis de vantagem um golpe só derruba.
        rock.level = g.progress.level - 3
        ivs = rock.traits["ivs"]
        for _ in range(80):
            if not rock.alive:
                break
            g.life = g.progress.max_hp      # aqui se testa o percurso, não a luta
            g.keydown(p.K_1)
            pause(54)
        assert not rock.alive, (g.hp, rock.max_hp, g.note,g.pet.distance_to(g.foe))
        body = next(b for b in g.bodies if b.traits["ivs"] == ivs)
        g.pos.update(body.pos + V(-60, 0))
        dice, g.roll.random = g.roll.random, lambda: 0.
        assert bodies.toss(g, body)
        g.roll.random = dice
        pause(221)
        saved = Growth(g.progress.path)
        caught = saved.instance(saved.party_uids[-1])
        assert caught.line == "geodude" and caught.captured_at == east.region(g), (
            caught,
            g.note,
        )
        assert caught.ivs == ivs
    cave(551, 236)
    cave(551, 160)
    pause(20)
    old = g.balls
    g.keydown(p.K_RETURN)
    pause(66)
    assert g.balls == old + 3
    assert Growth(g.progress.path).crystal_loot
    cave(555, 293)
    cave(474, 367)
    cave(544, 498)
    cave(544, 576)
    go(2760, 260)
    assert not east.inside(g.pos)
    go(2650, 342)
    go(2570, 472)
    go(2200, 472)
    pause(54)
    if battle or tour:
        go(1800, 478)
        go(1600, 445)
        go(1390, 430)
        go(693, 433)
        go(693, -480)
        for _ in range(55):
            tick(V(0, -1))
        assert g.area == "hall" and village.spot(g) == "talk", g.pos
        if tour and g.progress.starter:
            pause(18)
            old = g.progress.pack[2]
            g.keydown(p.K_RETURN)
            assert g.menu == "delivery"
            pause(90)
            saved = Growth(g.progress.path)
            assert saved.delivered and saved.pack[2] == old + 1
            g.keydown(p.K_RETURN)
            pause(32)
            g.keydown(p.K_ESCAPE)
            g.keydown(p.K_RETURN)
            assert g.menu == "talk" and g.progress.pack[2] == old + 1
            return
        if tour:
            pause(38)
            for _ in range(96):
                tick(V(0, 1))
            assert not g.area
            pause(40)
            return
        g.life = min(g.life, g.progress.max_hp - 20)    # aqui se testa o atendimento
        g.keydown(p.K_RETURN)
        pause(42)
        g.keydown(p.K_RETURN)
        pause(185)
        assert g.menu == "done", g.menu
        assert rock.alive and east.inside(rock.pos)
        g.keydown(p.K_RETURN)
        for _ in range(90):
            tick(V(0, 1))
        assert not g.area
        pause(30)


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        for starter in ("pikachu", "charmander", "squirtle", "bulbasaur"):
            journey(
                Game(Growth.begin(Path(d) / "first.json", starter), tactical=True),
                tour=True,
            )
        g = Game(Growth(Path(d) / "test.json"), tactical=True)
        journey(g, battle=True)
        assert not walkable(east.FALL)
        assert not walkable(east.ORIGIN + V(780, 540))
        assert walkable(east.ORIGIN + V(780, 480))
        g.draw()
        assert g.progress.pack[1] == get_catalog().starting_pack[1] + 2
        g.pos = east.DOOR + V(0, 28)
        g.keydown(p.K_RETURN)
        g.pos = east.CAVE + V(554, 150)
        g.draw()
        count = g.balls
        g.keydown(p.K_RETURN)
        assert g.balls == count
        g.keydown(p.K_ESCAPE)
        before = g.t
        walk(g, 12, V(0, 1))
        g.draw()
        assert g.t == before
        assert east.water_volume(east.FALL) > east.water_volume(V(1300, 430)) == 0
        assert all(walkable(pt) for pt in g.initial_route)
