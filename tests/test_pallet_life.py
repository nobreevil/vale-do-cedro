"""Pallet em funcionamento com a câmera parada e durante a interação."""

import _bootstrap
from vale.game import Game, Growth, ensure_display, p, V, get_stage
from vale.world import vale, pallet, pallet_life as life

ensure_display()
g = Game(Growth.begin(None, "pikachu"), tactical=True)
g.audio = lambda *a: None
vale.start(g)
g.hidden = True


def wait(n):
    for _ in range(n):
        g.step(1 / 30, V())


def frame():
    g.draw()
    return p.image.tobytes(get_stage().still(), "RGB")


vale.arrive(g, vale.point(15.9, 12.55))
assert g.field.free(g.pos)
wait(125)
assert g.chat_left > 0
assert [g.residents[k][0].facing for k in ("guide", "courier")] == [4, 0]
before = frame()
assert frame() == before
g.paused = True
remaining = g.chat_left
wait(20)
assert g.chat_left == remaining
g.paused = False
wait(85)
assert 0 < g.chat_left < life.TALK / 2 and frame() != before
kid, pos = g.residents["courier"]
vale.arrive(g, pos + V(0, 66))
wait(5)
assert g.chat_left == 0 and not kid.walking and pallet.near(g) == "courier"
g.keydown(p.K_RETURN)
assert g.note == vale.DIALOG["courier"]
vale.arrive(g, vale.point(13, 12.5))
wait(20)
assert kid.walking
tree = vale.sprite(72, 144)
for bend in (-5, 5):
    tilted = life.bent(tree, bend)
    assert p.image.tobytes(
        tilted.subsurface((6, tree.height - 12, 144, 12)), "RGBA"
    ) == p.image.tobytes(tree.subsurface((0, tree.height - 12, 144, 12)), "RGBA")
vale.arrive(g, vale.point(8, 31))
assert g.field.free(g.pos)
wait(120)
assert 1 < life.fishing(g) < 2
actor, pos = g.residents["angler"]
assert vale.world().material(pos + V(166, 9)) == 3
assert actor.facing == 0
g.draw()
vale.arrive(g, pos - V(60, 0))
wait(4)
assert life.fishing(g) is None and actor.facing == 4
vale.arrive(g, vale.point(8, 31))
wait(160)
assert actor.walking
vale.arrive(g, vale.point(22, 13.65))
g.keydown(p.K_RETURN)
assert g.room == "vr_shop"
wait(30)
assert g.shop_welcome == 0
for _ in range(22):
    g.step(1 / 30, V(0, -1))
wait(24)
assert g.shop_welcome > 0.52
g.draw()
g.keydown(p.K_RETURN)
assert g.shop
