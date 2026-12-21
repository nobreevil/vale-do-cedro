from test_clinic import Game, Growth, p, V, Path, TemporaryDirectory, walk
from vale.world import pallet
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/demos"))
from pallet_demo import tour

if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "profile.json"
        tour(None, lambda _: None, None, path)
        g = Game(Growth(path), tactical=True)
        g.audio = lambda _: None

        def enter():
            g.keydown(p.K_RETURN)

        def visit(x, y):
            g.pos = V(x, y)
            assert pallet.allowed(g.pos)
            g.pet = g.pos.copy()
            enter()

        assert "survey" in g.progress.cleared
        berries = g.progress.pack[3]
        bait = g.progress.baits["special"]
        for _ in range(2):
            visit(-1402, 325)
            visit(-407, 437)
        saved = Growth(path)
        assert saved.pack[3] == berries + 2 and saved.baits["special"] == bait + 3
        visit(-430, -359)
        assert g.room == "herbs"
        walk(g, 15, V(0, -1))
        g.draw()
        enter()
        assert (
            Growth(path).pack[1] == saved.pack[1] + 1 and g.progress.pack[3] == berries
        )
        g.keydown(p.K_ESCAPE)
        for name in ("pidgey", "caterpie"):
            sp = next(s for s in g.spawns.spawns if s.species == name)
            g.pos = sp.pos + V(20, 0)
            g.pet = g.pos.copy()
            walk(g, 45)
            assert "seen_" + name in Growth(path).cleared
        pallet.start(g)
        enter()
        walk(g, 15, V(0, -1))
        n = g.balls
        enter()
        enter()
        assert "survey_paid" in Growth(path).cleared and Growth(path).pack[0] == n + 3
        assert pallet.allowed(V(-770, -740))  # Rota 1 now crosses the north exit.
        assert not any(
            pallet.allowed(V(*pt))
            for pt in [(-1016, 39), (-770, 701), (-900, 570), (-870, -740)]
        )
