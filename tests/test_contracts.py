"""Repeatable contracts work with no campaign progress or special partner."""

from test_clinic import Game, Growth, TemporaryDirectory, Path, p, V, walk
from vale.gameplay.contracts import Journal, victory, hunt_xp, worth
from vale.gameplay.pokemon import xp_for_level
from vale.ui.jobs import row
import json


def choose(g, i):
    while g.growing is not None:        # a subida de nível termina antes de abrir o mural
        g.step(1 / 30, V())
    g.keydown(p.K_l)
    assert g.board
    g.draw()
    g.click(V(row(i).center), 1)
    assert not g.board


for lv in range(1, 101):
    assert Journal(xp=xp_for_level(lv)).level == lv
    assert Journal(xp=xp_for_level(lv + 1) - 1).level == lv

with TemporaryDirectory() as tmp:
    path = Path(tmp) / "test.json"
    g = Game(Growth.begin(path, "squirtle"), tactical=True)
    choose(g, 0)
    victory(g, ("stantler", 5))
    choose(g, 1)
    victory(g, ("stantler", 7))
    g = Game(Growth(path), tactical=True)
    j = g.progress.journal
    assert j.counts["forest"] == 1 and not j.counts["quarry"] and j.xp == 72
    choose(g, 0)
    victory(g, ("stantler", 5), 2)
    assert j.counts["forest"] == 3
    g = Game(Growth(path), tactical=True)
    choose(g, 0)
    j = g.progress.journal
    assert j.finished == 1 and j.xp == 219 and not j.active
    choose(g, 0)
    assert j.xp == 219 and j.counts["forest"] == 0
    g.active = True
    g.keydown(p.K_l)
    assert not g.board
    raw = json.loads(path.read_text())
    del raw["journal"]
    path.write_text(json.dumps(raw))
    old = Growth(path)
    assert old.level == 6 and old.journal == Journal() and not old.error
    for starter in ("pikachu", "squirtle", "bulbasaur", "charmander"):
        g = Game(Growth.begin(path, starter), tactical=True)
        g.keydown(p.K_l)
        t = g.t
        walk(g, 5, V(0, 1))
        assert t == g.t
        g.keydown(p.K_3)
        for pos in [(693, 80), (2120, 472), (693, 80)]:
            g.pos = V(pos)
            walk(g, 2)
        assert g.progress.journal.counts["patrol"] == 3
        choose(g, 2)
        assert Growth(path).journal.xp == 110 and not g.progress.delivered
        assert g.progress.xp == 110 and g.progress.journal.level == 2

from test_field import profile

g = profile("alakazam")
assert g.field.error("Teleport")
g.progress.journal.xp = xp_for_level(5)
assert not g.field.error("Teleport")
g.progress.journal = Journal(finished=1)
assert not g.field.error("Teleport")
# Resolve a quarry knockout through the real attack handler, which restores
# the primary Stantler as soon as Geodude is released.
g = profile("blastoise", 40)
choose(g, 1)
rock = g.spawns.spawns[0]
g.pos = rock.pos + V(-48, 0)
g.pet = g.pos.copy()
g.spawns.focus(g, rock)
g.hp = rock.hp = 1
g.keydown(p.K_1)
for _ in range(48):
    walk(g, 1)
    if not rock.alive:
        break
assert not rock.alive and g.progress.journal.counts["quarry"] == 1
assert g.loot and g.loot[-1].pos.distance_to(rock.pos) < 5
assert g.progress.journal.xp == round(hunt_xp(rock.level) * worth(40, rock.level)) < hunt_xp(rock.level)
