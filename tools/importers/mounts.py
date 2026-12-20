"""Import only the original RGBA action sheets from the two player-supplied ZIPs."""

import json
from pathlib import Path
from zipfile import ZipFile
from sys import argv
from io import BytesIO
import pygame as pg

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "field"


def extract(players, pokemon):
    species = json.loads((ROOT / "data/kanto.json").read_text())["species"]
    ids = {d["dex_number"]: sid for sid, d in species.items()}
    result = {}
    for path, user in [(players, True), (pokemon, False)]:
        with ZipFile(path) as z:
            for name in z.namelist():
                if (
                    "/64x64_transparente/" not in name
                    or "sheet" not in name
                    or not name.endswith(".png")
                ):
                    continue
                parts = name.split("/")
                mode = parts[0]
                if mode not in ("fly", "ride", "surf", "surf_prancha", "teleport"):
                    raise ValueError(mode)
                actor = "player" if user else ids[int(parts[1][:3])]
                if not user and actor.replace("-", "_") != parts[1][4:]:
                    raise ValueError(name)
                raw = z.read(name)
                image = pg.image.load(BytesIO(raw))
                shape = ((4, 1) if user else (2, 2)) if mode == "teleport" else (3, 4)
                assert (
                    image.get_size() == tuple(64 * i for i in shape)
                    and image.get_masks()[3]
                )
                for y in range(shape[1]):
                    for x in range(shape[0]):
                        assert image.subsurface(
                            (64 * x, 64 * y, 64, 64)
                        ).get_bounding_rect(), name
                key = mode + "/" + actor
                assert key not in result
                result[key] = raw
    assert len(result) == 46
    for key, data in result.items():
        target = OUT / (key + ".png")
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)


if __name__ == "__main__":
    extract(*argv[1:])
