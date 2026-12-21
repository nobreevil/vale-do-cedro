"""Population, starter exclusivity and progression after reloading a save."""

from test_clinic import Game, Growth, RIGS, V, walk, TemporaryDirectory, Path, p
from vale.world import east
from vale.ui.title import TitleScreen


def population(g):
    assert not g.herd.members
    actors = [(g.wild, g.foe, g.target_info()[0])]
    actors.extend((a, q, sp.species) for a, q, sp in g.spawns.visible(g))
    assert sorted(name for _, q, name in actors if q.x>=0) == ["caterpie", "geodude", "oddish", "pidgey", "rattata", "stantler", "zubat"]
    for actor, q, name in actors:
        assert actor.rig is RIGS[name]
        assert east.inside(q) == (q.x >= 0 and name in ("geodude","zubat"))


with TemporaryDirectory() as d:
    path = Path(d) / "save.json"
    assert set(TitleScreen.starters) == {
        "pikachu",
        "charmander",
        "squirtle",
        "bulbasaur",
    }
    for i, initial in enumerate(TitleScreen.starters):
        title = TitleScreen()
        title.key(p.K_RETURN)
        title.key(p.K_LEFT)
        assert title.starter == TitleScreen.starters[-1]
        title.key(p.K_RIGHT)
        title.key(p.K_1 + i)
        assert title.starter == initial
        title.key(p.K_d)
        title.click(title.pick_rect(i).center)
        title.click(title.pick_button.center)
        assert title.result == "new" and title.starter == initial
        g = Game(Growth.begin(path, title.starter), tactical=True)
        assert sum(move.level <= g.progress.level for move in g.book) == 3
        assert g.book[3].level == 10
        assert g.progress.form == initial and g.progress.level == 5
        assert g.progress.owned_uids() == [initial] and not g.spawns.targets(g)
        assert g.pos.y < 0
        g.life -= 25
        g.action(p.K_g)
        if initial == "bulbasaur":
            assert g.life > 46
        elif initial == "squirtle":
            assert g.support_ready == 45
        else:
            assert g.guard_until == 4
        population(g)
        g.pos = V(635, 433)
        g.action(p.K_t)
        assert g.spawns.selected.species == "pidgey" and g.target_locked
        g.spawns.release(g)
        g.pos = g.foe + V(-50, 0)
        walk(g, 80)
        assert not g.active and g.spawns.targets(g)[0]["species"] == "stantler"
        g.hp = 0
        g.primary_respawn_at = g.t + 0.1
        walk(g, 10)
        population(g)
        assert g.ai.profile.notice == 0 and not g.herd.challenge(g, V(470, 498))
        g.progress.add_captured("stantler", 6)
        loaded = Growth(path)
        assert loaded.starter == initial and loaded.party_uids == [initial, "stantler"]
        loaded.switch()
        assert loaded.level == 6
        original = path.read_bytes()
        t = TitleScreen(path)
        t.choose(1)
        t.key(p.K_RETURN)
        t.key(p.K_ESCAPE)
        assert not t.picking and not t.result and path.read_bytes() == original
