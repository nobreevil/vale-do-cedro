"""Check artwork provenance, frame isolation and registered render dimensions."""

import _bootstrap
from vale.engine import detail
from vale.engine.spritesheet import gallery
from vale.paths import ASSETS_DIR
from vale.catalog import get_catalog
import pygame as pg

sources = detail.sources()
assert len(sources) == 151 + 41
for key in sources:
    path = ASSETS_DIR / key
    original = pg.image.load(path)
    enhanced, ratio = detail.atlas(path, original.get_size())
    assert enhanced.get_masks()[3] and original.get_masks()[3]
    for y in range(0, original.get_height(), 64):
        for x in range(0, original.get_width(), 64):
            raw = original.subsurface((x, y, 64, 64)).get_bounding_rect(min_alpha=100)
            r = enhanced.subsurface(
                (x * ratio, y * ratio, 64 * ratio, 64 * ratio)
            ).get_bounding_rect(min_alpha=100)
            assert r and all(
                abs(a - b / ratio) <= 3
                for a, b in zip(
                    (raw.left, raw.top, raw.right, raw.bottom),
                    (r.left, r.top, r.right, r.bottom),
                )
            ), (key, x, y, raw, r)
for name in get_catalog().species:
    for face in (0, 2, 4, 6):
        pic = gallery(name, face, 248, 185)
        assert 0 < pic.get_width() <= 248 and 0 < pic.get_height() <= 185
