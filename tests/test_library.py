"""Atlas coverage, Y ordering, animated water and sector-independent blending."""

import _bootstrap
import pygame as pg
import sys
from pathlib import Path
from vale.world.library import BIOMES, ITEMS, sprite, prop, Current, rapids
from vale.world.depth import load_map_props

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from world.terrain import paint

pg.init()
pg.display.set_mode((20, 20))
assert len(ITEMS) == 48 and len(BIOMES) == 13
for name, (_, _, size) in ITEMS.items():
    im = sprite(name)
    assert im.get_flags() & pg.SRCALPHA
    assert max(im.get_size()) == size
    assert pg.mask.from_surface(im).count() > 0.14 * im.width * im.height, name
    assert sprite(name, 100, True).get_size() == im.get_size()
    art, pos, sort = prop(name, (160, 240))
    assert pos.y < sort == 240 and pos.y + art.height >= sort
for color, *group in BIOMES.values():
    assert pg.Color("#" + color)
    assert group and set(group) <= ITEMS.keys()
assert len(load_map_props("trilha_cedro")) >= 8


def check(x, y):
    habitats = [(0, "bosque"), (x + 100, "campina")]
    rect = pg.Rect(x, y, 320, 240)
    whole = paint(rect, habitats)
    stitched = pg.Surface(rect.size)
    for dx in (0, 160):
        for dy in (0, 120):
            stitched.blit(paint(pg.Rect(x + dx, y + dy, 160, 120), habitats), (dx, dy))
    assert pg.image.tobytes(whole, "RGB") == pg.image.tobytes(stitched, "RGB")


check(-120, 310)
check(1570, 250)
flow = Current(lambda y: 260, 230, 510, 57, prop("bridge", (260, 300)))


def render(t):
    canvas = pg.Surface((520, 520))
    flow.draw(canvas, pg.Vector2(), t)
    rapids(canvas, (260, 240), t)
    return pg.image.tobytes(canvas, "RGB")


assert render(0) != render(0.5)

from vale.world.library import layers

for scale in (74, 100, 115):
    obj = prop("bridge", (300, 500), scale)
    (deck, origin, back), (rail, _, front) = layers("bridge", obj)
    assert back < front
    x, y = deck.width // 2, round(deck.height * 0.3)
    assert deck.get_at((x, y)).a > 150 and not rail.get_at((x, y)).a
    assert rail.get_at((x, round(deck.height * 0.47))).a > 150
    assert (
        pg.mask.from_surface(deck).count() + pg.mask.from_surface(rail).count()
        == pg.mask.from_surface(obj[0]).count()
    )
