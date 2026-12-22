"""Walk both branches, target each habitat and restore a forest cooldown."""

from unittest.mock import patch
from test_clinic import Game, Growth, V, TemporaryDirectory, Path
from vale.world import viridian, woodlands as woods, east
from vale.game import walkable


def run(path, clock):
    g = Game(Growth.begin(path, "pikachu"), tactical=True)
    g.audio = lambda _: None
    g.pos = V(viridian.ROUTE[1])
    g.pet = g.pos + V(0, 40)
    seen = set()
    for point in (
        viridian.ROUTE[2:]
        + woods.APPROACH
        + woods.WEST_PATH[1:]
        + woods.EAST_PATH[-2::-1]
        + woods.APPROACH[-2::-1]
    ):
        for _ in range(500):
            d = V(point) - g.pos
            if d.length() < 3:
                break
            g.step(1 / 30, d)
        else:
            raise AssertionError((point, g.pos))
        assert g.pos.distance_to(g.pet) < (270 if g.active else 180)     # em luta ele vai atrás do alvo
        seen.update(t["species"] for t in g.spawns.targets(g, 300))
        if point == woods.GLADE:
            assert "Arco" in east.region(g)
    assert east.region(g) == "Viridian"
    assert seen == {
        "pidgey",
        "rattata",
        "caterpie",
        "weedle",
        "metapod",
        "butterfree",
        "kakuna",
        "beedrill",
    }, seen
    assert not walkable(V(-1940, -5156))

    def resident(game):
        return next(s for s in game.spawns.spawns if s.id == "vf_colmeia")

    bee = resident(g)
    g.pos = bee.home.copy()
    g.spawns.focus(g, bee)
    g.spawns.release(g, True)
    g.progress.save()
    clock.return_value += 7
    assert not resident(Game(Growth(path))).alive
    clock.return_value += bee.respawn_delay
    assert resident(Game(Growth(path))).alive


with TemporaryDirectory() as folder, patch(
    "vale.gameplay.spawns.time", return_value=1000
) as clock:
    run(Path(folder) / "walk.json", clock)
