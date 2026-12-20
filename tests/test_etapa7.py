"""Check contextual HUD & audio mixing in the real pygame mixer."""
import _bootstrap
from arena import arena
from vale.game import Game, V, p, mix_forest
from vale.ui import interface as ux
from vale.gameplay.combat import sound

g = arena(tactical=True)
mix_forest(14)
assert p.mixer.Channel(3).get_sound() == sound("cedros")
assert not ux.expanded(g) and not ux.battle_rows(g)
g.cursor = V(300, 613)
for _ in range(9):
    g.step(1 / 30, V())
assert ux.expanded(g) and g.hit < 0
g.cursor = V()
for _ in range(18):
    g.step(1 / 30, V())
assert not ux.expanded(g)
events = []
g.audio = events.append
for key in (p.K_TAB, p.K_RIGHT, p.K_ESCAPE, p.K_i, p.K_ESCAPE, p.K_t):
    g.keydown(key)
assert events == ["dex", "page", "dismiss", "bag", "dismiss", "lock"]
assert ux.expanded(g)
for cue in events:
    assert sound(cue).get_length() > .05
g.settings.set("music", 0)
mix_forest(14)
assert p.mixer.Channel(3).get_volume() == 0
