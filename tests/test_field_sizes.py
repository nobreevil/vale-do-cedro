"""Verify all poses use the same scale and a stable baseline on the field."""

import _bootstrap
from vale.game import Motion, RIGS, get_catalog
from vale.engine.spritesheet import load_spritesheet


def height(sid):
    return Motion(RIGS[sid], 2).pose(0)[0].get_bounding_rect().height


kinds = set()
for sid, sp in get_catalog().species.items():
    kinds.add(sp["size_class"])
    meta, frames = load_spritesheet(sid)
    rig = RIGS[sid]
    assert meta["anchor"] == rig.anchor
    largest = 0
    for view, row in frames.items():
        feet = []
        for pose, im in row.items():
            bounds = im.get_bounding_rect()
            assert im.get_rect().inflate(-6, -6).contains(bounds), (sid, view, pose)
            feet.append(bounds.bottom)
            largest = max(largest, bounds.w, bounds.h)
        if rig.cardinal:
            assert abs(max(feet) - (rig.anchor - (9 if rig.hovering else 0))) <= 6, (
                sid,
                view,
            )
    assert abs(largest - sp["field"]["span"]) <= 10, (sid, largest)
assert kinds == {"pequeno", "médio", "grande", "gigante"}
for base, middle, final in (
    ("charmander", "charmeleon", "charizard"),
    ("squirtle", "wartortle", "blastoise"),
    ("bulbasaur", "ivysaur", "venusaur"),
):
    assert height(base) < height("trainer") < height(middle) < height(final)
# O usuário achou o Blastoise gigantesco. Só Onix e Gyarados passam de duas vezes a altura de Kaio.
hero = height("trainer")
giants = [sid for sid, sp in get_catalog().species.items() if sp["size_class"] == "gigante"]
assert sorted(giants) == ["gyarados", "onix"], giants
for sid in get_catalog().species:
    assert sid in giants or height(sid) <= 1.95 * hero, (sid, height(sid) / hero)
assert 1.2 * hero < height("blastoise") < 1.5 * hero, height("blastoise") / hero
assert height("blastoise") <= 1.1 * height("golduck")
for mega in get_catalog().megas:
    assert mega == "mega_gyarados" or height(mega) <= 2.2 * hero, (mega, height(mega) / hero)
