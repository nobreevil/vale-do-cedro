"""Check contextual HUD & audio mixing in the real pygame mixer."""
import _bootstrap
from arena import arena
from vale.game import Game, V, p, mix_forest
from vale.ui import interface as ux
from vale.gameplay.combat import sound

g = arena(tactical=True)
mix_forest(14)
assert p.mixer.Channel(3).get_sound() == sound("cedros")
# Os painéis ficam à vista fora da luta, e passar o mouse não lança golpe.
assert ux.battle_rows(g)
g.cursor = V(ux.move_rect(0, ux.places(g)).center)
for _ in range(9):
    g.step(1 / 30, V())
    g.draw()
assert g.hit < 0
g.cursor = V()
events = []
g.audio = events.append
for key in (p.K_TAB, p.K_RIGHT, p.K_ESCAPE, p.K_i, p.K_ESCAPE, p.K_t):
    g.keydown(key)
assert events == ["dex", "page", "dismiss", "bag", "dismiss", "lock"]
assert g.target_locked
for cue in events:
    assert sound(cue).get_length() > .05
g.settings.set("music", 0)
mix_forest(14)
assert p.mixer.Channel(3).get_volume() == 0
