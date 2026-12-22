"""Unit tests for Economy, Poké Mart, usable items (Poção/Éter/Fruta) and ground loot."""
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from vale.gameplay import contracts, economy
from vale.gameplay.capture import catch_chance
from vale.ui import interface as ux, shop as shop_ui
from vale.world import village


def test_berry_capture_boost_and_buy_sell_persistence():
    assert abs(catch_chance('pokeball', 20) - 0.65) < 1e-9
    assert abs(catch_chance('pokeball', 20, berry=True) - 0.85) < 1e-9
    assert catch_chance('ultraball', 10, berry=True) == 0.98
    assert catch_chance('masterball', 100, berry=True) == 1.0

    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        gr = Growth(path)
        gr.pack[economy.COIN_IDX] = 200
        gr.stones['water_stone'] = 1
        gr.save()

        ok, _ = economy.buy_item(gr, economy.ULTRABALL_IDX, 1)
        assert not ok  # needs 700

        ok, msg = economy.buy_item(gr, economy.POTION_IDX, 1)
        assert ok and 'Poção' in msg
        assert economy.coins(gr) == 50
        assert gr.pack[economy.POTION_IDX] == 4

        ok, _ = economy.sell_item(gr, economy.POTION_IDX, 1)
        assert ok
        assert economy.coins(gr) == 125
        assert gr.pack[economy.POTION_IDX] == 3

        ok, _ = economy.sell_stone(gr, 'water_stone', 1)
        assert ok
        assert economy.coins(gr) == 1625
        assert gr.stone_count('water_stone') == 0

        ok, _ = economy.sell_stone(gr, 'water_stone', 1)
        assert not ok

        reloaded = Growth(path)
        assert economy.coins(reloaded) == 1625
        assert reloaded.pack[economy.POTION_IDX] == 3
        assert reloaded.stone_count('water_stone') == 0


def test_usable_items_in_bag():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)
        g.draw()

        # Poção blocked at full HP
        g.life = g.progress.max_hp
        ok, _ = economy.use_item(g, economy.POTION_IDX)
        assert not ok

        # Open Mochila and click Poção row when hurt
        g.life = max(1, g.progress.max_hp - 80)
        before_pot = g.progress.pack[economy.POTION_IDX]
        g.keydown(p.K_i)
        assert g.bag
        item_rects = dict(ux.bag_item_rects())
        g.click(V(item_rects[economy.POTION_IDX].center), 1)
        assert g.progress.pack[economy.POTION_IDX] == before_pot - 1
        assert g.life > g.progress.max_hp - 80

        # Éter blocked when no cooldown is active
        ok, _ = economy.use_item(g, economy.ETHER_IDX)
        assert not ok

        # Set active cooldowns and click Éter
        g.cooldowns[(g.progress.key, 0)] = g.t + 12.0
        g.support_ready = g.t + 30.0
        g.dodge_ready = g.t + 2.5
        before_eth = g.progress.pack[economy.ETHER_IDX]
        g.click(V(item_rects[economy.ETHER_IDX].center), 1)
        assert g.progress.pack[economy.ETHER_IDX] == before_eth - 1
        assert g.cooldowns[(g.progress.key, 0)] == 0.0
        assert g.support_ready == 0.0
        assert g.dodge_ready == 0.0

        # Fruta enables berry_buff, heals lightly, and clears burn status
        g.life = max(1, g.progress.max_hp - 20)
        g.statuses.apply('pet', 'burn', g.t, 4.0)
        before_ber = g.progress.pack[economy.BERRY_IDX]
        g.click(V(item_rects[economy.BERRY_IDX].center), 1)
        assert g.berry_buff is True
        assert g.progress.pack[economy.BERRY_IDX] == before_ber - 1
        assert g.life == g.progress.max_hp
        assert not g.statuses.has('pet', 'burn', g.t)

        # Render HUD with berry_buff chip outside bag
        g.keydown(p.K_i)
        assert not g.bag
        g.draw()

        # Throwing a Pokéball consumes berry_buff
        g.hp = 0
        g.down()
        for _ in range(20):
            g.step(1 / 30, V())
        g.action(p.K_e)
        assert g.bodies[0].throw
        assert g.berry_buff is False


def test_loot_drop_pickup_and_ttl():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)
        norm_drop = economy.roll_loot(V(100, 100), 10, 0.0, shiny=False, rng=Random(7))
        shiny_drop = economy.roll_loot(V(100, 100), 10, 0.0, shiny=True, rng=Random(7))
        assert shiny_drop.coins == norm_drop.coins * economy.SHINY_COINS

        # Victory appends a loot drop
        g.loot.clear()
        contracts.victory(g, ('rattata', 8, False))
        assert len(g.loot) == 1
        drop = g.loot[0]
        assert drop.coins > 0

        # Click pickup
        before_coins = economy.coins(g.progress)
        g.draw()
        g.click(drop.pos - g.cam, 1)
        assert drop.collected
        assert economy.coins(g.progress) == before_coins + drop.coins

        # Auto-pickup when close to Kaio
        g.step(1 / 30, V())
        auto_drop = economy.LootDrop(pos=V(g.pos) + V(20, 0), born=g.t, coins=35, items=[(economy.BERRY_IDX, 1)])
        g.loot.append(auto_drop)
        c0 = economy.coins(g.progress)
        b0 = g.progress.pack[economy.BERRY_IDX]
        g.step(1 / 30, V())
        assert auto_drop.collected
        assert economy.coins(g.progress) == c0 + 35
        assert g.progress.pack[economy.BERRY_IDX] == b0 + 1

        # TTL expiration removes stale drops
        stale = economy.LootDrop(pos=V(g.pos) + V(500, 500), born=g.t - 60.0, coins=10)
        g.loot.append(stale)
        g.step(1 / 30, V())
        assert stale not in g.loot


def test_pokemart_modal_and_hall_counter():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)
        g.progress.pack[economy.COIN_IDX] = 500
        g.progress.stones['fire_stone'] = 1
        g.progress.save()

        # Open via Mochila "Loja (M)" button
        g.keydown(p.K_i)
        assert g.bag
        g.click(V(ux.bag_shop_rect().center), 1)
        assert g.shop is None and not g.bag and 'Mart' in g.note
        g.open_shop()
        g.draw()

        # Buy a Pokébola (row 0, 100 m)
        before_ball = g.progress.pack[economy.POKEBALL_IDX]
        g.click(V(g.shop.action_rect(0).center), 1)
        assert g.progress.pack[economy.POKEBALL_IDX] == before_ball + 1
        assert economy.coins(g.progress) == 400

        # Render page 2 of Comprar (baits) to verify icons & colors
        g.click(V(shop_ui.PAGE_NEXT.center), 1)
        assert g.shop.page == 1
        g.draw()

        # Switch to Vender tab, paginate to page 2 where Fire Stone sits, and sell it
        g.click(V(shop_ui.TAB_SELL.center), 1)
        assert g.shop.tab == 1
        g.draw()
        g.click(V(shop_ui.PAGE_NEXT.center), 1)
        assert g.shop.page == 1
        entries = g.shop._entries()[g.shop.page * shop_ui.ROWS_PER_PAGE :]
        stone_vis = next(i for i, e in enumerate(entries) if e[0] == 'stone' and e[1] == 'fire_stone')
        g.click(V(g.shop.action_rect(stone_vis).center), 1)
        assert economy.coins(g.progress) == 1900
        assert g.progress.stone_count('fire_stone') == 0

        # Close with M
        g.keydown(p.K_m)
        assert g.shop is None

        # Open via Centro Pokémon hall mart counter
        g.area = 'hall'
        g.menu = None
        g.local = V(380, 390)
        assert village.spot(g) == 'mart'
        g.draw()
        g.keydown(p.K_RETURN)
        assert g.shop is not None
        g.draw()
        g.keydown(p.K_ESCAPE)
        assert g.shop is None


if __name__ == '__main__':
    test_berry_capture_boost_and_buy_sell_persistence()
    test_usable_items_in_bag()
    test_loot_drop_pickup_and_ttl()
    test_pokemart_modal_and_hall_counter()
    print('Economia, Poké Mart, Itens Usáveis e Loot OK')
