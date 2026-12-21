"""Exercise disk-backed terrain, seam masks, subscriptions and save restoration."""

from test_clinic import Game, Growth, V, p, TemporaryDirectory, Path, walk
from vale.game import walkable, source_walkable, get_terrain
from vale.world import sectors as sc, east, village
from vale.world.village_art import scenery, OFFSET
from random import Random
from unittest.mock import patch

g = Game()
stream = g.stream
assert not stream.tiles
with patch.object(p.image, "load", wraps=p.image.load) as loader:
    g.draw()
    for call in loader.call_args_list:
        assert Path(str(call.args[0])).name not in {
            m.get("image") for m in east.MAPS.values()
        }
assert not east.landscape.cache_info().currsize and not scenery.cache_info().currsize

# Compare native pixels against the pre-streaming composite at every sector seam.
surface = p.Surface(sc.LAYERS["surface"]["extent"])
surface.fill((17, 16, 22))
shift = -V(sc.LAYERS["surface"]["origin"])
surface.blit(get_terrain(), shift)
surface.blit(scenery(False), OFFSET + shift)
surface.blit(east.landscape("queda"), east.ORIGIN + shift)
surface.blit(east.ridge(), east.ORIGIN + shift + V(1440, 0))
for name, reference in [
    ("surface", surface),
    ("cave", east.landscape("gruta")),
    ("clinic", scenery(True).subsurface((0, 27, 1100, 660))),
]:
    layer = sc.LAYERS[name]
    for key in sc.cells(name, p.Rect(layer["origin"], layer["extent"])):
        r = sc.bounds(key).move(-V(layer["origin"]))
        tile=stream.load(key)
        if name=="surface":
            # The western ward blends into Pallet over 224 px. Compare the
            # remainder against the exact original plaza and waterfall pixels.
            r=r.clip(p.Rect(shift.x+224,0,3310-224,1947))
            if not r:continue
            offset=r.topleft-V(sc.bounds(key).topleft)-shift
            tile=tile.subsurface(p.Rect(offset,r.size))
        assert p.image.tobytes(tile,"RGB")==p.image.tobytes(reference.subsurface(r),"RGB"),key

stream = sc.Stream()
screen = p.Surface((1100, 660))
for x in list(range(0, 2200, 20)) + list(range(2200, -1, -20)):
    cam = V(x, 0)
    stream.begin(screen.get_rect(topleft=cam), False, False)
    stream.paint(screen, "surface", cam)
    assert len(stream.tiles) <= 30
    if x == 0:
        assert not any(key[1] > 4 + int(shift.x)//sc.SIZE for key in stream.tiles)
assert stream.evictions > 0 and stream.loads > stream.peak
rng = Random(14)
for _ in range(30000):
    q = V(rng.uniform(0, 3309), rng.uniform(-923, 1023))
    assert walkable(q) == source_walkable(q), q
for i in range(11):
    for j in range(7):
        for delta in (-1, 0, 1):
            q = V(i * sc.SIZE + delta, j * sc.SIZE - 923 + delta)
            assert walkable(q) == source_walkable(q)
assert sc.collision.cache_info().currsize <= 48
obs = sc.Observers()
q = V(2750, 150)
first, _ = obs.move("a", "surface", q)
assert obs.move("a", "surface", q) == (set(), set())
obs.move("b", "cave", q)
assert not first.intersection(obs.views["b"])
added, removed = obs.move("a", "surface", q + V(sc.SIZE, 0))
assert len(added) == len(removed) == 3
obs.move("a", None, None)
assert all("a" not in members for members in obs.members.values())
with TemporaryDirectory() as folder, patch(
    "vale.gameplay.spawns.time", return_value=1000
) as clock:
    path = Path(folder) / "save.json"
    g = Game(Growth.begin(path, "pikachu"))
    rock = g.spawns.spawns[0]
    g.spawns.focus(g, rock)
    g.spawns.release(g, True)
    g.spawns.defer_primary(g)
    g.progress.cleared.add("pedra")
    g.progress.save()
    clock.return_value += 7
    g = Game(Growth(path))
    assert g.primary_respawn_at == 11 and g.hp == 0
    assert not g.spawns.spawns[0].alive and g.spawns.spawns[0].respawn_at == 17
    assert "pedra" in g.progress.cleared
    clock.return_value += 20
    g = Game(Growth(path))
    assert g.hp and g.spawns.spawns[0].alive and not g.progress.respawns
print("stream", stream.peak, stream.loads, stream.evictions)
