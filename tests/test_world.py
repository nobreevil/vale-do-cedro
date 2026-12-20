from test_clinic import *
from vale.world import east


def journey(g, frame=lambda: None):
    g.wait = g.herd.depart = 100
    g.weather = Weather(10)
    g.hour = 14
    g.pos = V(1390, 430)
    g.pet = V(1300, 430)
    g._cam_pos = g._cam_target()

    def tick(d=V()):
        g.step(1 / 30, d)
        frame()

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
    g.keydown(p.K_RETURN)
    assert g.area == "grotto"
    pause(35)
    go(632, 393)
    go(653, 303)
    go(551, 236)
    go(551, 160)
    pause(20)
    old = g.balls
    g.keydown(p.K_RETURN)
    pause(66)
    assert g.balls == old + 3
    assert Growth(g.progress.path).crystal_loot
    go(555, 293)
    go(474, 367)
    go(544, 498)
    go(544, 576)
    pause(30)
    g.keydown(p.K_RETURN)
    assert not g.area
    pause(23)
    go(2650, 342)
    go(2570, 472)
    go(2200, 472)
    pause(54)


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        g = Game(Growth(Path(d) / "test.json"), tactical=True)
        journey(g)
        assert not walkable(east.FALL)
        assert not walkable(east.ORIGIN + V(780, 540))
        assert walkable(east.ORIGIN + V(780, 480))
        g.draw()
        assert g.progress.pack[1] == get_catalog().starting_pack[1] + 2
        g.pos = east.DOOR + V(0, 28)
        g.keydown(p.K_RETURN)
        g.local = V(554, 150)
        g.draw()
        count = g.balls
        g.keydown(p.K_RETURN)
        assert g.balls == count
        g.keydown(p.K_ESCAPE)
        before = g.clock
        walk(g, 12, V(0, 1))
        g.draw()
        assert g.clock == before
        assert east.water_volume(east.FALL) > east.water_volume(V(1300, 430)) == 0
        for sp in get_catalog().maps["trilha_cedro"]["extra_spawns"][-2:]:
            assert all(walkable(V(pt)) for pt in sp["route"])
