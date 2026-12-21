"""2.5D foreground map prop loader for Y-sorted depth rendering."""

from dataclasses import dataclass
from functools import lru_cache
import pygame as pg
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.paths import map_prop_path, MAPS_DIR


@dataclass(frozen=True)
class MapProp:
    image: pg.Surface
    pos: V  # top-left in world (or interior screen) coords
    sort_y: float  # world/screen Y line where actors switch behind <-> in front


@lru_cache(16)
def load_map_props(map_id: str) -> tuple[MapProp, ...]:
    cat = get_catalog()
    mdata = cat.maps.get(map_id, {})
    entries = mdata.get("props", [])
    props = []
    for entry in entries:
        if "asset" in entry:
            if map_id != "trilha_cedro" or entry["asset"] not in {
                "hydrangea",
                "fern",
                "sunflowers",
            }:
                from vale.world.library import prop, layers

                name = entry["asset"]
                asset = prop(
                    name,
                    entry["foot"],
                    entry.get("scale", 100),
                    entry.get("flip", False),
                )
                props.extend(MapProp(*part) for part in layers(name, asset))
                continue
            img = pg.image.load(MAPS_DIR / "pallet" / "bouquet.png")
            pos = V(entry["foot"])
            props.append(MapProp(img, pos - V(img.width / 2, img.height), pos.y))
            continue
        path = MAPS_DIR / "pallet" / entry["image"]
        if not path.exists():
            path = map_prop_path(entry["image"])
        if not path.exists():
            continue
        img = pg.image.load(str(path))
        if pg.display.get_surface() is not None:
            img = img.convert_alpha()
        pos = V(entry["pos"][0], entry["pos"][1])
        props.append(MapProp(img, pos, float(entry["sort_y"])))
    return tuple(props)
