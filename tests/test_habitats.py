"""Check live habitats, the map ledger, optional hunts and the first type matchups."""

from test_clinic import Game, Growth, V, walk, p, Path
from vale.game import walkable
from vale.gameplay import fishing, field, boss
from vale.ui.jobs import PAGES, tab, row
from vale.gameplay.contracts import JOBS
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "atlas"))
from habitats import build, BASE, STARTERS

assert build() == (BASE / "habitats.md").read_text()
assert sorted(k for page in PAGES for k in page) == sorted(JOBS)
for starter in STARTERS:
    g = Game(Growth.begin(None, starter), tactical=True)
    g.audio = lambda _: None
    assert not g.spawns.targets(g) and not boss.track_alpha(g)
    for sp in g.spawns.spawns:
        assert sp.species not in STARTERS 
        # Só as áreas laterais têm espécies com iniciativa.
        assert sp.aggro == (sp.id in ("galeria", "cristais", "vf_colmeia", "pw_pedra", "pw_areia"))
        for a, b in zip(sp.route, sp.route[1:] + sp.route[:1]):
            assert all(walkable(a.lerp(b, i / 100)) for i in range(101)), sp.id
    g.keydown(p.K_l)
    g.click(V(tab(1).center), 1)
    g.click(V(row(0).center), 1)
    assert g.progress.journal.active == "campina"
    g.keydown(p.K_l)
    g.keydown(p.K_RIGHT)
    g.keydown(p.K_1)
    assert g.progress.journal.active == "margem"
    assert not g.progress.delivered

for spot in fishing.RIVER:
    rng = Random(6)
    for level in (1, 15):
        species = {
            fishing.pick_catch(rng, level, "simple", spot)[0] for _ in range(800)
        }
        assert species == (
            {"poliwag", "magikarp", "goldeen"} if level == 1 else fishing.RIVER[spot]
        )

for pos, name in [
    ((515, 731), "snorlax"),
    ((2880, -130), "onix"),
    (field.BANKS[0][0], "gyarados"),
]:
    g.pos = V(pos)
    sp = boss.track_alpha(g)
    assert sp.species == name and (
        field.water(sp.home) if name == "gyarados" else walkable(sp.home)
    )
    g.spawns.release(g, True)
    assert sp not in g.spawns.spawns
