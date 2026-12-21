"""Compile the existing art, seam blending and masks into independent disk sectors."""

from pathlib import Path
import sys, json, zlib
import pygame as p
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from vale.game import get_floor, ensure_display
from vale.world import east, village, viridian
from vale.paths import MAPS_DIR
from coastal import WEST, draw_maps, rooms, furniture

SIZE = 320
OUT = MAPS_DIR / "sectors"


def bake():
    ensure_display()
    OUT.mkdir(exist_ok=True)
    base, cave, hall = draw_maps()
    rooms()
    furniture()
    shift = p.Vector2(WEST, viridian.NORTH)
    atlas = base.copy()
    east.reveal(atlas, cave, east.CAVE + shift, 1, True)
    p.image.save(
        p.transform.smoothscale(atlas, (662 + WEST // 5, base.height // 5)), OUT / "chart.png"
    )
    index = dict(size=SIZE, layers={})
    with (OUT / "terrain.bin").open("wb") as f:

        def block(data):
            packed = zlib.compress(data, 1)
            start = f.tell()
            f.write(packed)
            return start, len(packed)

        def layer(name, s, origin, masks):
            cells = {}
            index["layers"][name] = dict(
                origin=list(map(int, origin)), extent=s.get_size(), cells=cells
            )
            for x in range(0, s.get_width(), SIZE):
                for y in range(0, s.get_height(), SIZE):
                    area = p.Rect(x, y, SIZE, SIZE).clip(s.get_rect())
                    im = s.subsurface(area)
                    if name == "surface" and y + SIZE <= viridian.NORTH and x >= WEST + 1461:
                        continue
                    cell = {"rgb": block(p.image.tobytes(im, "RGB"))}
                    for kind, mask, at in masks:
                        r = area.clip(mask.get_rect(topleft=at))
                        if not r:
                            continue
                        region = mask.subsurface(r.move(-int(at[0]), -int(at[1])))
                        bits = np.packbits(
                            (p.surfarray.array3d(region)[:, :, 0].T == 255),
                            axis=1,
                            bitorder="little",
                        )
                        cell[kind] = [list(r), block(bits.tobytes())]
                    cells[f"{x//SIZE},{y//SIZE}"] = cell

        layer(
            "surface",
            base,
            -shift,
            [
                ("trail", get_floor(), shift),
                ("falls", east.ground("queda"), east.ORIGIN + shift),
            ],
        )
        layer("cave", cave, east.CAVE, [("mine", east.ground("gruta"), (0, 0))])
        layer("clinic", hall, village.HALL, [])
    (OUT / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    bake()
