from test_clinic import Game, Growth, p, V, Path, TemporaryDirectory, walk
from vale.world import viridian as city, pallet, east
from vale.game import walkable


def run(path):
    g = Game(Growth.begin(path, "pikachu"), tactical=True)
    g.audio = lambda _: None
    pallet.start(g)

    def go(x, y):
        for _ in range(450):
            d = V(x, y) - g.pos
            if d.length() < 4:
                break
            g.step(1 / 30, d)
        else:
            raise AssertionError((g.pos, x, y))
        assert g.pos.distance_to(g.pet) < 180, (g.pos, g.pet)

    def enter(name):
        x, y, *_ = city.DOORS["vr_" + name]
        go(x, y + 100)
        go(x, y + 42)
        g.keydown(p.K_RETURN)
        assert g.room == "vr_" + name, (name, g.pos, g.room)
        walk(g, 34, V(0, -1))
        assert g.world_state["layer"] == g.room
        g.keydown(p.K_RETURN)
        g.draw()
        assert g.room_note or g.shop, (g.room, g.indoor)

    def leave():
        x, y, *_ = city.DOORS[g.room]
        g.keydown(p.K_ESCAPE)
        assert not g.room
        go(x, y + 100)

    go(-770, -359)
    for q in city.ROUTE:
        go(*q)
    assert east.region(g) == "Viridian"
    go(city.CENTER, city.ROWS[0])
    enter("guard")
    g.keydown(p.K_RETURN)
    assert "vr_task" not in g.progress.cleared
    g.keydown(p.K_t)
    assert "vr_task" in g.progress.cleared
    leave()
    go(city.CENTER, city.ROWS[0])
    go(city.CENTER, city.ROWS[1])
    enter("shop")
    assert g.shop
    g.keydown(p.K_ESCAPE)
    assert not g.shop and g.room
    leave()
    enter("garden")
    leave()
    assert "vr_seed" in Growth(path).cleared
    go(-46, -2550)
    go(-46, -3260)
    enter("bees")
    saved = Growth(path)
    assert "vr_planted" in saved.cleared and "vr_seed" not in saved.cleared
    g.progress.pack[3] = 1
    bait = g.progress.baits["special"]
    g.keydown(p.K_RETURN)
    assert g.progress.pack[3] == 1
    g.keydown(p.K_RETURN)
    assert g.progress.pack[3] == 0 and g.progress.baits["special"] == bait + 1
    g.keydown(p.K_RETURN)
    assert g.progress.baits["special"] == bait + 1
    leave()
    before = (g.progress.pack[:], g.progress.cleared.copy())
    enter("dojo")
    g.keydown(p.K_2)
    g.keydown(p.K_RETURN)
    assert before == (g.progress.pack, g.progress.cleared)
    leave()
    coins = g.progress.pack[4]
    enter("guard")
    g.keydown(p.K_RETURN)
    assert Growth(path).pack[4] == coins + 180
    leave()
    before = g.progress.pack[:]
    enter("forge")
    assert Growth(path).pack[4] == before[4] - 65
    assert g.progress.pack[0] == before[0] - 2 and g.progress.pack[5] == before[5] + 1
    leave()
    go(-2690, -3260)
    go(-2690, -2550)
    enter("inn")
    leave()
    g.life = 1
    enter("care")
    assert g.life == g.progress.max_hp
    g.keydown(p.K_p)
    assert g.menu == "depot"
    g.draw()
    g.keydown(p.K_TAB)
    g.keydown(p.K_g)
    assert Growth(path).vault[0] == 1
    from vale.ui import box
    g.click(V(box.TAKE.center), 1)
    assert Growth(path).vault[0] == 0
    g.keydown(p.K_ESCAPE)
    assert not g.menu and g.room == "vr_care"
    leave()
    for q in reversed(city.ROUTE):
        go(*q)
    go(-770, -350)
    assert east.region(g).startswith("Pallet")
    for x, y, *_ in city.DOORS.values():
        assert not walkable(V(x, y - 12))


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        run(Path(d) / "save.json")
