"""Compile the existing art, seam blending and masks into independent disk sectors."""

from pathlib import Path
import sys, json, zlib
import pygame as p
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from vale.game import get_floor, get_terrain, ensure_display
from vale.world import east, village
from vale.world.village_art import scenery, OFFSET
from vale.paths import MAPS_DIR
from pallet import WEST, build

SIZE = 320
OUT = MAPS_DIR / "sectors"


def bake():
    ensure_display()
    OUT.mkdir(exist_ok=True)
    base = p.Surface((3310+WEST, 1947))
    base.fill((17, 16, 22))
    shift = p.Vector2(WEST, 923)
    base.blit(get_terrain(), shift)
    base.blit(scenery(False), OFFSET + shift)
    base.blit(east.landscape("queda"), east.ORIGIN + shift)
    base.blit(east.ridge(), east.ORIGIN + shift + (1440, 0))
    cave = east.landscape("gruta")
    hall = scenery(True).subsurface((0, 27, 1100, 660))
    build(base,shift)
    atlas = base.copy()
    east.reveal(atlas, cave, east.CAVE + shift, 1, True)
    p.image.save(p.transform.smoothscale(atlas, (662+WEST//5, 389)), OUT / "chart.png")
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
                    if name == "surface" and y + SIZE <= 923 and x >= WEST+1461:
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
