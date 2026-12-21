"""Test the continuous path and the interior view independently of the walk demo."""

import sys
from test_clinic import p, V, Path, walkable, Game
from vale.world import east, shore
from vale.gameplay.field import NODES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/world"))
from valley import footpaths
from counters import person, CLOTH


def check_woodland():
    from vale.game import get_floor
    from valley import plantings, plant_art

    floor = p.Surface((3310, 1024))
    floor.blit(get_floor(), (0, 0))
    floor.blit(east.ground("queda"), east.ORIGIN)
    route = p.mask.from_threshold(floor, "white", (1, 1, 1, 255))
    crowns = p.mask.Mask(floor.get_size())
    ferns = p.mask.Mask(floor.get_size())
    for x, y, w, kind in plantings():
        sprite = p.transform.scale_by(plant_art(kind, x, w), 2)
        origin = (2 * (x - w // 2), 2 * y + 1 - sprite.height)
        mask = p.mask.from_surface(sprite)
        if kind == "fern":
            ferns.draw(mask, origin)
        else:
            assert not route.overlap(mask, origin), (kind, x, y)
            # Keep the upper two thirds clear of ground-level props.
            mask.erase(
                p.mask.Mask((sprite.width, sprite.height), fill=True),
                (0, sprite.height * 2 // 3),
            )
            crowns.draw(mask, origin)
    assert not ferns.overlap(crowns, (0, 0)), ferns.overlap(crowns, (0, 0))


def check():
    check_woodland()
    west, loop, bank = footpaths()
    assert loop[0] == loop[-1] and loop[0] in west
    assert west[0][0] == 686 and max(abs(west[-1][1] - 476), abs(bank[0][1] - 476)) <= 1
    assert V(bank[-1]).distance_to(east.DOOR) < 12
    for path in (west, loop, bank):
        for a, b in zip(path, path[1:]):
            for j in range(101):
                point = V(a).lerp(b, j / 100)
                assert walkable(point), point
                assert all(
                    point.distance_to(pos) > 32 for _, pos in NODES.values()
                ), point
    g = Game()
    cave = g.stream.interior("cave")
    out = p.Surface((1100, 660))
    out.fill("pink")
    east.reveal(out, cave, (0, 0), 1, True)
    assert p.image.tobytes(cave, "RGB") == p.image.tobytes(out, "RGB")
    for key in CLOTH:
        mask = p.mask.from_surface(person(key))
        assert len(mask.connected_components()) == 1, key
    rotor = p.mask.from_surface(shore.rotor())
    assert rotor.get_at((180, 180))
    assert rotor.connected_component((180, 180)).count() > 0.98 * rotor.count()


if __name__ == "__main__":
    check()
