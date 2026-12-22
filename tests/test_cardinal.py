"""Exercise all supplied poses, attachment offsets and habitat constraints."""

from copy import deepcopy
from math import tau

from test_clinic import Game, V, Motion, RIGS, p, village, walk
from vale.catalog import get_catalog, validate_habitats
from vale.engine.spritesheet import load_spritesheet

for species in ("bulbasaur", "geodude"):
    meta, frames = load_spritesheet(species)
    assert meta["views"] == ["south", "north", "west", "east"]
    assert meta["columns"] == ["idle", "step_a", "step_b"]
    for direction, view in enumerate(
        ("east", "east", "south", "west", "west", "west", "north", "east")
    ):
        actor = Motion(RIGS[species], direction)
        for i, name in enumerate(("step_a", "idle", "step_b", "idle")):
            actor.walking = True
            actor.phase = (i + 0.1) * tau / 4
            surface, _ = actor.pose(0)
            if RIGS[species].hovering:
                # Quem flutua usa o mesmo quadro, só mais alto ou mais baixo.
                source = frames[view][name]
                a, b = (q.subsurface(q.get_bounding_rect()) for q in (surface, source))
                assert p.image.tobytes(a, "RGBA") == p.image.tobytes(b, "RGBA")
            else:
                assert surface is frames[view][name]
            assert (
                surface.get_rect().inflate(-6, -6).contains(surface.get_bounding_rect())
            )
            # No disconnected hands, feet or bulbs at native scale.
            assert len(p.mask.from_surface(surface, 110).connected_components(6)) == 1
        assert len({p.image.tobytes(im, "RGBA") for im in frames[view].values()}) == 3

g = Game()
from vale.world import east
g.pos = east.CAVE + V(550,485)
rock = next(sp for sp in g.spawns.spawns if sp.id == "cristais")
assert rock.species == "geodude"
start = rock.pos.copy()
walk(g, 55)
assert rock.pos != start
g.paused = True
still = rock.pos.copy()
walk(g, 10)
assert rock.pos == still
for bad in ({"species": "squirtle"}, {"route": [[0, 0]]}):
    cat = deepcopy(get_catalog())
    cat.maps["queda"]["primary"].update(bad)
    try:
        validate_habitats(cat)
    except ValueError:
        continue
    raise AssertionError(bad)
