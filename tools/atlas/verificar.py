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
        a * D["pixels_per_unit"] for a in P["pallet"]["xy"]
    ]
    assert set(r["number"] for r in D["routes"] if r["number"]) == set(range(1, 26))
    towns = {k for k, p in P.items() if p["kind"] in ("vila", "cidade", "ilha")}
    assert towns == set(
        "pallet viridian pewter cerulean lavender vermilion celadon saffron fuchsia cinnabar".split()
    )
    terrain()
    for k, place in P.items():
        x, y = place["xy"]
        if k not in ("cross", "surf", "seafoam"):
            assert mapa.ground[y, x], k
    reached = {"pallet"}
    for modes in [("trilha",), ("trilha", "mar", "galeria")]:
        for _ in P:
            for r in D["routes"]:
                ends = {r["start"], r["end"]}
                if r["mode"] in modes and ends & reached:
                    reached |= ends
        assert towns - reached == ({"cinnabar"} if len(modes) == 1 else set())
    assert reached == set(P)
    for r in D["routes"]:
        for a, b in pairwise(route(r)):
            assert math.dist(a, b) > 0
            for x, y in np.rint(
                np.linspace(a, b, 1 + math.ceil(math.dist(a, b)))
            ).astype(int):
                assert 0 <= x < W and 0 <= y < H
                if r["mode"] == "trilha" and r["number"] not in (17, 18):
                    assert mapa.ground[y, x], (r, x, y)
    print("Kanto • dez localidades, Liga, Rotas 1 a 25 e pontos de Pallet verificados")


if __name__ == "__main__":
    validate()
