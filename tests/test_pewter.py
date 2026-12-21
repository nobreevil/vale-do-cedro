"""Enter every door from the south and walk back without a teleport."""

from test_clinic import Game, Growth, V, p, walk, TemporaryDirectory, Path
from vale.world import pewter, woodlands, east

with TemporaryDirectory() as tmp:
    g = Game(Growth.begin(Path(tmp) / "pewter.json", "pikachu"), tactical=True)
    g.audio = lambda _: None
    g.pos = V(woodlands.GLADE)
    g.pet = g.pos + V(12, 22)
    seen = set()

    def go(x, y):
        for _ in range(300):
            delta = V(x, y) - g.pos
            if delta.length() < 3:
                break
            g.step(1 / 30, delta)
        else:
            raise AssertionError((g.pos, x, y))
        seen.update(a["species"] for a in g.spawns.targets(g, 260))
        assert g.pos.distance_to(g.pet) < 180

    for point in pewter.PASS:
        go(*point)
    assert east.region(g) == "Pewter"
    assert seen == {"geodude", "sandshrew"}, seen
    before = g.progress.cleared.copy()
    for key, (x, y, *_) in pewter.DOORS.items():
        go(-1370, y + 130)
        go(x, y + 130)
        go(x, y + 47)
        g.keydown(p.K_RETURN)
        assert g.room == key
        walk(g, 34, V(0, -1))
        g.draw()
        assert g.world_state["layer"] == key
        g.life = 1
        g.keydown(p.K_RETURN)
        if key == "pw_care":
            assert g.life == g.progress.max_hp
            g.keydown(p.K_p)
            assert g.menu == "depot"
            g.keydown(p.K_ESCAPE)
        elif key == "pw_shop":
            assert g.shop
            g.keydown(p.K_ESCAPE)
        else:
            assert g.room_note
        g.keydown(p.K_ESCAPE)
        assert not g.room
        go(x, y + 130)
        go(-1370, y + 130)
    for point in reversed(pewter.PASS):
        go(*point)
    assert before == g.progress.cleared
    assert "Arco" in east.region(g)
