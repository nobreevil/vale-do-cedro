"""All towns need a reachable center and market. Dialogue alone is free."""

from test_clinic import Game, Growth, V, p, walk, Path, TemporaryDirectory
from vale.world import cities, pallet
from vale.game import walkable

with TemporaryDirectory() as d:
    path = Path(d) / "town.json"
    g = Game(Growth.begin(path, "pikachu"), tactical=True)
    g.audio = lambda _: None
    for city in cities.CITIES:
        for point in (city.center, city.market):
            g.pos = V(point) + V(0, 48)
            assert walkable(g.pos), city
            assert cities.nearest(g.pos) == city
        g.keydown(p.K_RETURN)
        if g.room:
            walk(g, 34, V(0, -1))
            g.keydown(p.K_RETURN)
        assert g.shop, city
        g.keydown(p.K_ESCAPE)
        if g.room:
            g.keydown(p.K_ESCAPE)
    for key in (
        "lab",
        "vr_guard",
        "vr_garden",
        "vr_dojo",
        "vr_inn",
        "mill",
        "baker",
        "wharf",
        "beacon",
    ):
        g.pos = V(pallet.SITES[key][0]) + V(0, 47)
        g.keydown(p.K_RETURN)
        assert g.room == key
        walk(g, 34, V(0, -1))
        before = (g.progress.pack[:], g.progress.cleared.copy())
        for _ in range(2):
            g.keydown(p.K_RETURN)
        # O Viveiro abre a creche; as outras casas respondem com uma fala.
        assert (g.crib if key == "vr_garden" else g.room_note) and before == (g.progress.pack, g.progress.cleared), key
        if g.crib:
            g.keydown(p.K_ESCAPE)
            assert not g.crib and g.room == key
        g.keydown(p.K_ESCAPE)
