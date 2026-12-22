"""Exercise the imported assets and the same entry points used by the PC game."""

import _bootstrap
from arena import arena
from vale.game import Growth, V, p, BOOKS
from vale.engine.kanto import icon, strip
from vale.engine.spritesheet import load_spritesheet
from vale.ui import interface as ux

species = list(ux.DEX)[:151]
moves = set()
count = 0
for number, sid in enumerate(species, 1):
    assert ux.DEX[sid][0] == number
    meta, views = load_spritesheet(sid)
    assert tuple(views) == ("south", "north", "west", "east")
    for row in views.values():
        assert len(row) == 3
        assert all(im.get_bounding_rect().width > 0 for im in row.values())
    for skill in BOOKS[sid]:
        count += 1
        moves.add(skill.move)
assert count == 745 and len(moves) == 67 and len({m.vfx for m in moves}) == 66
for move in moves:
    for n in (26, 42):
        assert icon(move.vfx, n).get_size() == (n, n)
    for im in strip(move.vfx, move.large):
        assert im.get_bounding_rect().width > 0


def match(sid):
    profile = Growth()
    profile.key, _ = profile.add_captured(
        sid, {"squirtle": 15, "wartortle": 35}.get(sid, 50)
    )
    profile.refresh()
    assert profile.form == sid, (sid, profile.form)
    g = arena(profile, tactical=True)
    g.wait = g.herd.depart = 100
    g.foe = V(949, 479)
    g.auto_attack = False
    return g


g = match("pikachu")
g.keydown(p.K_TAB)
for number in ("001", "025", "150", "151", "234"):
    for n in number:
        g.keydown(ord(n))
    assert ux.DEX[tuple(ux.DEX)[g.dex]][0] == int(number)
    g.draw()
g.keydown(p.K_RIGHT)
g.click(V(ux.dex_skill(0).center), 1)
assert g.dex_preview[0] == BOOKS["bulbasaur"][0].move
g.step(0.3, V())
g.draw()
assert g.t == 0
g.keydown(p.K_TAB)
g.cast(2)
for _ in range(22):
    g.step(1 / 30, V())
assert g.hp == 100 and g.statuses.has("foe", "paralysis", g.t)
g = match("ditto")
g.default_attack()
for _ in range(22):
    g.step(1 / 30, V())
assert g.book == BOOKS[g.target_info()[0]] and g.hp == 100
g = match("geodude")
g.cast(1)
for _ in range(22):
    g.step(1 / 30, V())
assert g.guard_until > g.t and g.hp == 100

# Resolve one real cast of every distinct pack move with a valid partner.
seen = set()
for sid in species:
    for slot, skill in enumerate(BOOKS[sid]):
        if skill.move in seen:
            continue
        g = match(sid)
        g.cast(slot)
        assert g.move == skill.move and g.active, (sid, slot, g.note)
        for tick in range(round(30 * skill.move.impact) + 6):
            g.step(1 / 30, V())
            if tick % 6 == 0:
                g.draw()
        assert not g.status_due and not g.pending, (sid, slot)
        seen.add(skill.move)
assert seen == moves
