"""Bounded terrain streaming. Positions are in world pixels, including Y < 0."""

from functools import lru_cache
import json
import zlib
import pygame as pg
from vale.paths import MAPS_DIR
from vale.catalog import get_catalog

ROOT = MAPS_DIR / "sectors"
INDEX = json.loads((ROOT / "index.json").read_text())
SIZE = INDEX["size"]
LAYERS = INDEX["layers"]
FLOORS = {"herbs":1,"home":1, "lab":1,"surface": 0, "cave": -1, "clinic": 1}
from vale.world import east_rooms, shore, viridian, pewter, woodlands
FLOORS.update(dict.fromkeys(viridian.DOORS,1))
FLOORS.update(dict.fromkeys(pewter.ROOMS,1))
FLOORS.update(dict.fromkeys(shore.PLACES,1))
FLOORS.update(dict.fromkeys(east_rooms.ROOMS,1))
FLOORS.update(dict.fromkeys(east_rooms.SHARED,1))


def read(block):
    offset, length = block
    with (ROOT / "terrain.bin").open("rb") as f:
        f.seek(offset)
        return zlib.decompress(f.read(length))


@lru_cache(48)
def collision(layer, i, j, kind):
    cell = LAYERS[layer]["cells"].get(f"{i},{j}", {})
    if kind in cell:
        rect, block = cell[kind]
        return pg.Rect(rect), read(block)


def passable(layer, kind, q):
    ox, oy = LAYERS[layer]["origin"]
    x, y = int(q.x - ox), int(q.y - oy)
    data = collision(layer, x // SIZE, y // SIZE, kind)
    if not data:
        return False
    r, bits = data
    if not r.collidepoint(x, y):
        return False
    u = x - r.x
    return bool(bits[(y - r.y) * ((r.w + 7) // 8) + u // 8] & (1 << (u % 8)))


def cells(layer, rect):
    data = LAYERS[layer]
    ox, oy = data["origin"]
    r = rect.move(-ox, -oy).clip(pg.Rect((0, 0), data["extent"]))
    if not r:
        return
    for i in range(r.left // SIZE, (r.right - 1) // SIZE + 1):
        for j in range(r.top // SIZE, (r.bottom - 1) // SIZE + 1):
            if f"{i},{j}" in data["cells"]:
                yield layer, i, j


def bounds(key):
    layer, i, j = key
    data = LAYERS[layer]
    x, y = data["origin"]
    return pg.Rect(x + i * SIZE, y + j * SIZE, SIZE, SIZE).clip(
        pg.Rect((x, y), data["extent"])
    )


class Stream:
    """One visual cache per viewport. Only visible cells are mandatory."""

    def __init__(self):
        self.tiles = {}
        self.loads = self.evictions = self.peak = 0

    def load(self, key):
        if key not in self.tiles:
            name, i, j = key
            cell = LAYERS[name]["cells"][f"{i},{j}"]
            raw = read(cell["rgb"])
            self.tiles[key] = pg.image.frombytes(raw, bounds(key).size, "RGB").convert()
            self.loads += 1
            self.peak = max(self.peak, len(self.tiles))
        return self.tiles[key]

    def begin(self, view, near_cave, near_clinic):
        # Prefetch at most one extra sector per frame. A teleport still draws in full.
        keep = set(cells("surface", view.inflate(320, 320)))
        for name, near in [("cave", near_cave), ("clinic", near_clinic)]:
            if near:
                keep.update(
                    cells(name, pg.Rect(LAYERS[name]["origin"], LAYERS[name]["extent"]))
                )
        for key in self.tiles.keys() - keep:
            del self.tiles[key]
            self.evictions += 1
        missing = keep - self.tiles.keys()
        if missing:
            self.load(
                min(
                    missing,
                    key=lambda k: pg.Vector2(bounds(k).center).distance_squared_to(
                        view.center
                    ),
                )
            )

    def paint(self, s, layer, origin):
        view = s.get_rect(topleft=origin)
        for key in cells(layer, view):
            r = bounds(key)
            s.blit(self.load(key), (r.left - view.left, r.top - view.top))

    def interior(self, name):
        data = LAYERS[name]
        s = pg.Surface(data["extent"])
        self.paint(s, name, data["origin"])
        return s


@lru_cache(1)
def lamp_grid():
    grid = {}
    for x,y in (*shore.LIGHTS, *woodlands.LAMPS, *pewter.LAMPS):
        pt=(x,y-64)
        grid.setdefault((pt[0]//SIZE,pt[1]//SIZE),[]).append(("pallet_west",pt,x))
    for zone, m in get_catalog().maps.items():
        ox, oy = m.get("offset", (0, 0))
        for x, y in m.get("lamps", []):
            pt = (ox + x, oy + y)
            grid.setdefault((pt[0] // SIZE, pt[1] // SIZE), []).append((zone, pt, x))
    return grid


def nearby_lamps(view):
    r = view.inflate(500, 500)
    grid = lamp_grid()
    for i in range(r.left // SIZE, r.right // SIZE + 1):
        for j in range(r.top // SIZE, r.bottom // SIZE + 1):
            for lamp in grid.get((i, j), ()):
                if r.collidepoint(lamp[1]):
                    yield lamp


def layer_at(g):
    from vale.world.east import inside

    if g.room:return g.room
    return "clinic" if g.area else "cave" if inside(g.pos) else "surface"


def interests(layer, pos, radius=1):
    """Logical subscriptions use world coordinates, independent of the camera."""
    ox, oy = LAYERS[layer]["origin"] if layer in LAYERS else (0,0)
    return _neighborhood(
        layer, int((pos.x - ox) // SIZE), int((pos.y - oy) // SIZE), radius
    )


@lru_cache(128)
def _neighborhood(layer, i, j, radius):
    return frozenset(
        (layer, x, y)
        for x in range(i - radius, i + radius + 1)
        for y in range(j - radius, j + radius + 1)
    )


class Observers:
    """Transport-independent per-player deltas and isolated floor subscriptions."""

    def __init__(self):
        self.views = {}
        self.members = {}

    def move(self, uid, layer, pos, radius=1):
        old = self.views.get(uid, frozenset())
        new = interests(layer, pos, radius) if layer else frozenset()
        if old is new:
            return frozenset(), frozenset()
        for key in old - new:
            self.members[key].remove(uid)
            if not self.members[key]:
                del self.members[key]
        for key in new - old:
            self.members.setdefault(key, set()).add(uid)
        if new:
            self.views[uid] = new
        else:
            self.views.pop(uid, None)
        return new - old, old - new

    def snapshot(self, g):
        layer = layer_at(g)
        position=g.indoor if g.room else g.pos
        self.move("local", layer, position, 2)
        return dict(
            layer=layer,
            floor=FLOORS[layer],
            elevation=round(g.field.elevation, 2),
            x=round(position.x, 2),
            y=round(position.y, 2),
            cleared=sorted(g.progress.cleared),
            chest=g.progress.crystal_loot,
        )
