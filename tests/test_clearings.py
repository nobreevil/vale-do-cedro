"""Check the live population, including actors outside the extra spawn list."""
from test_clinic import Game, RIGS, V, walk
from vale.world import east

g = Game(tactical=True)
g.audio = lambda _: None


def population():
    assert not g.herd.members
    actors = [(g.wild, g.foe, g.target_info()[0])]
    actors.extend((a, q, sp.species) for a, q, sp in g.spawns.visible(g))
    assert sorted(name for _, _, name in actors) == ["bulbasaur", "bulbasaur", "geodude"]
    for actor, q, name in actors:
        assert actor.rig is RIGS[name]
        assert east.inside(q) if name == "geodude" else q.x < east.SEAM
    rows = g.spawns.targets(g)
    assert len(rows) == 2 and all(not e["aggro"] and 5 <= e["level"] <= 10 for e in rows)


population()
g.pos = g.foe + V(-50, 0)
walk(g, 80)
assert not g.active
g.pos = V(635, 433)
g.spawns.cycle_target(g)
assert g.spawns.selected
population()
g.draw()
g.spawns.release(g)
g.hp = 0
g.primary_respawn_at = g.t + 0.1
walk(g, 10)
population()
assert g.ai.profile.notice == 0
assert not g.herd.challenge(g, V(470, 498))
