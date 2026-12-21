"""Offline checks for the planning graph and alignment with the running game."""

from mapa import D, P, ROOT, W, H, route, terrain
import mapa, math
from collections import Counter
import json
from itertools import pairwise
import numpy as np


def validate():
    maps = json.loads((ROOT / "data/maps.json").read_text())
    assert maps["praca_cedro"]["clinic_door"] == D["local"]["praça"]
    for place, area, key in [("gruta", "queda", "door"), ("baú", "gruta", "chest")]:
        assert [a + b for a, b in zip(maps[area]["offset"], maps[area][key])] == D[
            "local"
        ][place]
    assert [a + b for a, b in zip(D["origin_px"], D["local"]["praça"])] == [
        a * D["pixels_per_unit"] for a in P["cedro"]["xy"]
    ]
    assert Counter(p["kind"] for p in P.values()) == {"cidade": 11, "vila": 11}
    terrain()
    for place in P.values():
        x, y = place["xy"]
        assert mapa.ground[y, x], place
    reached = {"cedro"}
    for modes in [["trilha"], ["trilha", "mar"]]:
        for _ in P:
            for r in D["routes"]:
                ends = {r["start"], r["end"]}
                if r["mode"] in modes and ends & reached:
                    reached |= ends
        assert set(P) - reached == (
            {"agulha", "brasa", "coral", "sul"} if len(modes) == 1 else set()
        )
    stops = []
    for r in D["routes"]:
        path = route(r)
        if r["mode"] == "mar":
            stops.extend(path)
        for a, b in pairwise(path):
            assert math.dist(a, b) > 0
            for x, y in np.rint(
                np.linspace(a, b, 1 + math.ceil(math.dist(a, b)))
            ).astype(int):
                assert 0 <= x < W and 0 <= y < H
                if r["mode"] == "trilha":
                    assert mapa.ground[y, x], (r, x, y)
    islands = [q for group in D["islands"].values() for q in group]
    assert len(islands) == 21
    for x, y, w, h in islands:
        assert any(((xx - x) / w) ** 2 + ((yy - y) / h) ** 2 < 1 for xx, yy in stops), (
            x,
            y,
        )
    print("22 localidades, 21 ilhas e", len(D["routes"]), "ligações verificadas")


if __name__ == "__main__":
    validate()
