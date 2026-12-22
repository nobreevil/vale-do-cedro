"""Conversas, ofícios e balcões de Viridian e Pewter."""

import _bootstrap
from vale.game import Game, Growth, V, ensure_display, get_stage, p
from vale.world import vale, pallet, pallet_life as life

ensure_display()
g = Game(Growth.begin(None, "pikachu"), tactical=True)
g.audio = lambda *args: None
vale.start(g)
g.hidden = True


def wait(n):
    for _ in range(n):
        g.step(1 / 30, V())


for city, center, shop in [
    ("Viridian", (43, -15.6), "vr_shop"),
    ("Pewter", (12, -60.5), "pw_shop"),
]:
    plaza = vale.point(*center)
    vale.arrive(g, plaza)
    wait(94)
    pair = life.PAIRS[city]
    assert g.chat_city == city and g.chat_pair == pair and g.chat_left > 0
    assert [g.residents[k][0].facing for k in pair] == [0, 4]
    g.paused = True
    remaining = g.chat_left
    wait(15)
    assert g.chat_left == remaining
    g.paused = False
    wait(222)
    assert not g.chat_left
    assert all(life.working(g, k) is not None for k in pair)
    g.draw()
    before = p.image.tobytes(get_stage().still(), "RGB")
    g.draw()
    assert before == p.image.tobytes(get_stage().still(), "RGB")
    for key in pair:
        actor, pos = g.residents[key]
        assert g.field.free(pos)
        vale.arrive(g, pos + V(0, 63))
        wait(3)
        assert life.working(g, key) is None
        assert pallet.near(g) == key
        g.keydown(p.K_RETURN)
        assert g.note == vale.DIALOG[key]
        vale.arrive(g, plaza)
        wait(3)
        assert life.working(g, key) is not None
    wait(200)
    assert g.chat_city == city and g.chat_left > 0 and g.chat_count == 1
    vale.arrive(g, g.residents[pair[0]][1] + V(0, 62))
    wait(2)
    assert not g.chat_left
    vale.arrive(g, vale.door(shop))
    g.keydown(p.K_RETURN)
    assert g.room == shop and g.shop_welcome == 0
    for _ in range(28):
        g.step(1 / 30, V(0, -1))
    wait(20)
    assert g.shop_welcome > 0.52
    g.draw()
    g.keydown(p.K_RETURN)
    assert g.shop
    g.keydown(p.K_ESCAPE)
    g.keydown(p.K_ESCAPE)
    assert not g.room and not g.shop
    print(city, "OK")

for key, steps, heading in [("miner", 12, 0), ("gardener", 1, 4)]:
    actor = g.residents[key][0]
    actor.facing = heading
    actor.walking = False
    for i in range(1, steps + 1):
        surface = actor.pose(0, work=i)[0]
        assert surface.get_rect().inflate(-2, -2).contains(surface.get_bounding_rect())
        assert len(p.mask.from_surface(surface, 80).connected_components(10)) == 1
