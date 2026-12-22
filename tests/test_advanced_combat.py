"""Unit tests for Etapa 3: Freeze/Stun combat lock, Status Capture Bonus, Catch Chain, Fishing, and Alpha Bosses."""
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from vale.gameplay import boss, capture, contracts, economy, field, fishing, tactics
from vale.world import east


def test_freeze_stun_and_status_capture_bonus():
    assert tactics.move_status_chance('Ice Beam')[0] == 'freeze'
    assert tactics.move_status_chance('Headbutt')[0] == 'stun'
    assert tactics.move_status_chance('Skull Bash')[0] == 'stun'
    assert tactics.status_capture_bonus('sleep') == 0.15
    assert tactics.status_capture_bonus('freeze') == 0.15
    assert tactics.status_capture_bonus('burn') == 0.08
    assert abs(capture.catch_chance('pokeball', 20, status='sleep') - 0.80) < 1e-9
    assert abs(capture.catch_chance('pokeball', 20, berry=True, status='freeze') - 0.98) < 1e-9

    with TemporaryDirectory() as d:
        g = arena(Growth(Path(d) / 'save.json'), tactical=True)
        g.active = True
        g.counter = True
        g.pulse = g.t - PSY.impact
        g.statuses.apply('foe', 'freeze', g.t, 4.0)
        hp_before = g.life
        g.step(1 / 30, V())
        assert g.life == hp_before
        assert not g.counter

        # Stun also cancels counterattacks without damage
        g.counter = True
        g.pulse = g.t - PSY.impact
        g.statuses.apply('foe', 'stun', g.t, 4.0)
        g.step(1 / 30, V())
        assert g.life == hp_before
        assert not g.counter


def test_catch_chain_bonuses_and_reset():
    assert capture.chain_bonuses(0) == {'xp_mult': 1.0, 'shiny_mult': 1.0, 'stone_bonus': 0.0}
    b3 = capture.chain_bonuses(3)
    assert abs(b3['xp_mult'] - 1.30) < 1e-9
    assert abs(b3['shiny_mult'] - 1.30) < 1e-9
    assert abs(b3['stone_bonus'] - 0.03) < 1e-9
    b20 = capture.chain_bonuses(20)
    assert b20['xp_mult'] == 1.50
    assert b20['shiny_mult'] == 2.0
    assert b20['stone_bonus'] == 0.08

    with TemporaryDirectory() as d:
        g = arena(Growth(Path(d) / 'save.json'), tactical=True)
        g.progress.select_ball('masterball')
        g.hp = 0
        g.down()
        for _ in range(20):
            g.step(1 / 30, V())
        g.action(p.K_e)
        while g.bodies:
            g.step(1 / 30, V())
        assert g.catch_chain == 1
        g.draw()  # render Chain x1 chip cleanly

        # Failed capture resets chain
        g.caught = False
        g.hp = 10
        g.attempt = Attempt(False, ball='pokeball')
        while g.attempt:
            g.step(1 / 30, V())
        assert g.catch_chain == 0


def test_fishing_system_at_cachoeira():
    with TemporaryDirectory() as d:
        g = arena(Growth(Path(d) / 'save.json'), tactical=True)
        # Dry trail far from Cachoeira rejects casting
        g.pos = V(620, 460)
        assert fishing.nearest_water(g.pos) is None
        assert g.fishing.toggle(g) is False

        # Move to Salto / Cachoeira bank (from field.BANKS)
        bank = field.BANKS[0][0]
        g.pos = V(bank)
        g.pet = V(bank) + V(-36, 12)
        assert fishing.nearest_water(g.pos) is not None
        assert g.fishing.toggle(g) is True
        assert g.fishing.phase == 'waiting'

        # Advance to bite phase and reel inside sweet spot
        g.t = g.fishing.bite_at + 0.05
        g.fishing.step(g, g.t)
        assert g.fishing.phase == 'bite'
        g.draw()  # renders rod, bobber, ripples, and timing bar
        # Move time into exact center of sweet spot (sin(elapsed*4.8 - pi/2) == 0 -> elapsed = pi/(2*4.8))
        g.t = g.fishing.bite_started + (3.14159265 / (2 * 4.8))
        assert g.fishing.in_sweet_spot(g.t)
        xp_before = g.progress.xp
        assert g.fishing.reel(g) is True
        assert g.spawns.selected is not None
        assert getattr(g.spawns.selected, 'fished', False) is True
        assert g.target_locked is True
        assert g.progress.xp == xp_before + 12

        # Walking cancels active waiting line
        g.fishing.toggle(g)
        assert g.fishing.active
        g.step(1 / 30, V(1, 0))
        assert not g.fishing.active


def test_fishing_levels_and_baits():
    # Beginners (Lv.1) can NEVER fish Gyarados, Lapras, Slowpoke, Shellder — even with Supreme bait!
    lv1_simple = {r[0] for r in fishing.unlocked_pool(1, 'simple')}
    assert lv1_simple == {'magikarp', 'poliwag', 'goldeen', 'tentacool'}
    lv1_supreme = {r[0] for r in fishing.unlocked_pool(1, 'supreme')}
    assert 'gyarados' not in lv1_supreme and 'lapras' not in lv1_supreme and 'slowpoke' not in lv1_supreme
    rng = Random(42)
    for _ in range(300):
        sp, _, _ = fishing.pick_catch(rng, fish_lv=1, bait_id='simple')
        assert sp in lv1_simple

    # Level 5 unlocks mid-tier; Level 12 + Supreme unlocks Gyarados & Lapras; Level 15 unlocks all even with Simple
    lv5 = {r[0] for r in fishing.unlocked_pool(5, 'simple')}
    assert {'krabby', 'horsea', 'staryu', 'psyduck'} <= lv5
    assert 'gyarados' not in lv5 and 'lapras' not in lv5
    lv12_sup = {r[0] for r in fishing.unlocked_pool(12, 'supreme')}
    assert 'gyarados' in lv12_sup and 'lapras' in lv12_sup
    lv15_sim = {r[0] for r in fishing.unlocked_pool(15, 'simple')}
    assert 'gyarados' in lv15_sim and 'lapras' in lv15_sim

    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)
        g.progress.pack[economy.COIN_IDX] = 600
        g.progress.save()
        assert g.progress.fishing_lv == 1
        assert g.progress.bait_count('special') == 2

        # Buy Special and Supreme baits at Poké Mart
        ok, _ = fishing.buy_bait(g.progress, 'special', 1)
        assert ok and g.progress.bait_count('special') == 3
        ok, _ = fishing.buy_bait(g.progress, 'supreme', 1)
        assert ok and g.progress.bait_count('supreme') == 1

        # At Lv.1, cycling with U skips Supreme (requires Lv.5) and toggles Simple <-> Special
        g.action(p.K_u)
        assert g.progress.selected_bait == 'special'
        g.action(p.K_u)
        assert g.progress.selected_bait == 'simple'

        # Level fishing from 1 -> 5 unlocks Krabby, Horsea, Staryu, Psyduck and unlocks Supreme bait
        gained, unlocks = fishing.add_fishing_xp(g.progress, 40 + 60 + 80 + 100)
        assert g.progress.fishing_lv == 5 and gained == 4
        assert 'Krabby' in unlocks and 'Staryu' in unlocks
        g.action(p.K_u)  # simple -> special
        g.action(p.K_u)  # special -> supreme
        assert g.progress.selected_bait == 'supreme'

        # Casting consumes 1 Supreme bait; reloading preserves fishing progress & baits
        g.pos = V(field.BANKS[0][0])
        assert g.fishing.toggle(g) is True
        assert g.progress.bait_count('supreme') == 0
        reloaded = Growth(path)
        assert reloaded.fishing_lv == 5
        assert reloaded.bait_count('special') == 3
        assert reloaded.bait_count('supreme') == 0


def test_alpha_boss_spawn_ui_and_rewards():
    assert boss.boss_stone_drop('water_stone', shiny=False, rng=Random(1)) in (None, 'water_stone')
    # Deterministic drop check with a fixed low-value seed
    found = any(boss.boss_stone_drop('fire_stone', shiny=True, rng=Random(i)) == 'fire_stone' for i in range(20))
    assert found

    with TemporaryDirectory() as d:
        g = arena(Growth(Path(d) / 'save.json'), tactical=True)
        g.pos = V(620, 460)
        g.pet = V(710, 470)
        sp = boss.spawn_alpha(g, species='gyarados', pos=V(800, 460))
        assert sp.is_boss is True
        assert sp.boss_stone == 'water_stone'
        assert g.spawns.selected is sp
        assert g.target_locked is True
        assert any(e.get('boss') for e in g.spawns.targets(g))
        g.draw()  # renders crown, crimson-gold aura, Alfa target bar & Battle List

        # Victory yields 2x XP and 3x loot + guaranteed Potion & Pokéball
        g.loot.clear()
        xp0 = g.progress.xp
        norm_xp = contracts.hunt_xp(sp.level)
        contracts.victory(g, (sp.species, sp.level, False, True, sp.boss_stone))
        assert g.progress.xp >= xp0 + round(norm_xp * 2) or g.progress.level > 1
        assert len(g.loot) == 1
        drop = g.loot[0]
        item_ids = [idx for idx, _ in drop.items]
        assert economy.POTION_IDX in item_ids
        assert economy.POKEBALL_IDX in item_ids


if __name__ == '__main__':
    test_freeze_stun_and_status_capture_bonus()
    test_catch_chain_bonuses_and_reset()
    test_fishing_system_at_cachoeira()
    test_fishing_levels_and_baits()
    test_alpha_boss_spawn_ui_and_rewards()
    print('Combate e Captura Avançados (Freeze/Stun, Chain, Pesca Nv./Iscas, Alfa) OK')
