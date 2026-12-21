"""Run the proposed progression outside the game, without touching player saves."""

import _bootstrap
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "atlas"))
from progressao import check, simulate, budget, C, xp_for_level

check()
assert sum(budget(i)[0] for i in range(9)) == xp_for_level(65) - xp_for_level(5)
for south in (False, True):
    steps = simulate("squirtle", south, True, True)
    assert [s[2] for s in steps[:5]] == [
        "squirtle",
        "wartortle",
        "wartortle",
        "wartortle",
        "blastoise",
    ]
    assert {s[0] for s in steps[:8]} == set(C["gyms"])
    assert steps[4][1] == 39 and steps[5][1] == 44

from progressao import independent, STARTERS

for starter in STARTERS:
    for style in ("hunt", "patrol", "mixed"):
        g = independent(starter, style)
        assert g.level == 65 and not g.delivered and g.journal.level == 64
        assert 46200 <= g.journal.xp < 46200 + 255
        assert bool(g.journal.finished) == (style != "hunt")
