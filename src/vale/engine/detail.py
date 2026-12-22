"""Optional high-resolution artwork. All registration stays in source units."""

from functools import lru_cache
from hashlib import sha256
import json
import pygame as pg
from vale.paths import ASSETS_DIR

ROOT = ASSETS_DIR / "detail"


@lru_cache(1)
def sources():
    path = ROOT / "sources.json"
    return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}


def atlas(path, original_size):
    key = path.relative_to(ASSETS_DIR).as_posix()
    baked = ROOT / key
    if (
        not baked.is_file()
        or sources().get(key) != sha256(path.read_bytes()).hexdigest()
    ):
        return None
    image = pg.image.load(baked)
    w, h = original_size
    ratio = image.get_width() // w
    if ratio not in (2, 3, 4) or image.get_size() != (w * ratio, h * ratio):
        return None
    return image, ratio
