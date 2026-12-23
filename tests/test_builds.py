"""Unit tests for Item 1: Boost Machine (+1..+50), Dual Held (X/Y), TMs/Move Tutor, and Species Abilities."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay import abilities, boost, economy, gear, rules, tms
from vale.gameplay.pokemon import PokemonInstance, default_ivs
from vale.gameplay.progress import Growth
from vale.net import ledger
from vale.ui import summary
from vale.ui.shop import PokeMart
from vale.world import vale

ensure_display()


def test_boost_machine_and_persistence():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        pr = Growth.begin(path, 'squirtle')
        sid, s_need, c_need = boost.next_cost('squirtle', 0)
        assert sid == 'water_stone' and s_need == 1 and c_need == 250

        # Fails without stone
        ok, _ = boost.apply_boost(pr, pr.key)
        assert not ok

        pr.add_stone('water_stone', 3)
        pr.pack[economy.COIN_IDX] = 2000
        hp0 = pr.max_hp
        tempo0 = pr.instance().tempo()
        atk0 = pr.instance().stat_block(pr.level, pr.form)['atk']

        ok, msg = boost.apply_boost(pr, pr.key)
        assert ok and '+1' in msg
        assert pr.instance().boost == 1
        assert pr.stone_count('water_stone') == 2
        assert economy.coins(pr) == 1750
        assert pr.max_hp > hp0
        assert pr.instance().tempo() < tempo0
        assert pr.instance().stat_block(pr.level, pr.form)['atk'] >= atk0

        # Boost works on Shiny too (Shinys don't evolve, so Boost is their progression!)
        uid_sh, _ = pr.add_captured('pikachu', 15, shiny=True)
        pr.add_stone('thunder_stone', 1)
        ok, _ = boost.apply_boost(pr, uid_sh)
        assert ok and pr.instance(uid_sh).boost == 1

        # Persistence & server ledger validation
        reloaded = Growth(path)
        assert reloaded.instance().boost == 1
        assert reloaded.instance(uid_sh).boost == 1
        assert not ledger.sound(reloaded.payload())
        bad = reloaded.payload()
        bad['instances'][0]['boost'] = 99
        assert ledger.sound(bad)


def test_dual_held_x_and_y():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        pr = Growth.begin(path, 'squirtle')
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        slots = gear.slots()
        pr.pack[slots['mystic_water']] = 1   # Slot X (power)
        pr.pack[slots['quick_claw']] = 1     # Slot Y (haste)
        pr.pack[slots['vital_belt']] = 1     # Slot Y (hp)
        pr.pack[slots['charcoal']] = 1       # Slot X (cannot go in Slot Y)
        pr.save()

        hp0 = pr.max_hp
        t0 = pr.instance().tempo()
        assert gear.equip_slot(pr, pr.key, 'mystic_water', 'x')[0]
        assert not gear.equip_slot(pr, pr.key, 'charcoal', 'y')[0]   # combat item rejected in Slot Y
        assert gear.equip_slot(pr, pr.key, 'quick_claw', 'y')[0]
        assert pr.instance().held == 'mystic_water'
        assert pr.instance().held_y == 'quick_claw'
        assert pr.instance().tempo() < t0
        assert gear.power(gear.both(pr.instance()), 'water', 'special') > 1.0

        # Swap Slot Y to Vital Belt returns Quick Claw and increases HP while keeping Mystic Water in Slot X
        assert summary.equip(g, pr.key, 'vital_belt', 'y')
        assert pr.pack[slots['quick_claw']] == 1
        assert pr.instance().held == 'mystic_water'
        assert pr.instance().held_y == 'vital_belt'
        assert pr.max_hp > hp0

        # Reload & server ledger purse counts both X and Y
        reloaded = Growth(path)
        assert reloaded.instance().held == 'mystic_water'
        assert reloaded.instance().held_y == 'vital_belt'
        assert not ledger.sound(reloaded.payload())
        fighter = rules.Fighter(reloaded.payload()['instances'][0])
        assert 'mystic_water' in fighter.held and 'vital_belt' in fighter.held


def test_tms_shop_teach_and_restore():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        pr = Growth.begin(path, 'squirtle')
        pr.pack[economy.COIN_IDX] = 3000
        pr.save()
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)

        # Buy TM13 Ice Beam via Poké Mart tab 3 (TMs)
        mart = PokeMart(g)
        mart.go(3)
        assert len(mart._entries()) == len(tms.TM_LIST)
        ice_vis = next(i for i, e in enumerate(mart._entries()) if e[1] == 'tm_ice_beam')
        mart.trade(ice_vis)
        assert pr.tm_count('tm_ice_beam') == 1
        mart.draw(g.ui, lambda *a: None, V())

        # Incompatible TM (Flamethrower on Squirtle) is rejected
        pr.add_tm('tm_flamethrower', 1)
        assert not tms.teach(pr, pr.key, 0, 'tm_flamethrower')[0]

        # Teach Ice Beam in slot 0 -> appears in Game.book and Fighter.knows()
        ok, msg = tms.teach(pr, pr.key, 0, 'tm_ice_beam')
        assert ok and 'Raio de Gelo' in msg
        assert pr.tm_count('tm_ice_beam') == 0
        assert g.book[0].name == 'Ice Beam'
        f = rules.Fighter(pr.payload()['instances'][0])
        assert f.knows('ice_beam') is not None

        # Persistence & restore slot
        reloaded = Growth(path)
        assert reloaded.instance().tms == {'0': 'ice_beam'}
        assert not ledger.sound(reloaded.payload())
        ok, _ = tms.restore_slot(pr, pr.key, 0)
        assert ok and not pr.instance().tms

        # Summary UI opens Boost, Slot Y, and TM picker cleanly
        pr.add_tm('tm_ice_beam', 1)
        summary.show(g)
        g.draw()
        g.keydown(p.K_u)
        g.draw()
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_t)
        g.draw()
        g.keydown(p.K_RETURN)
        assert pr.instance().tms == {'0': 'ice_beam'}
        g.keydown(p.K_ESCAPE)
        assert g.summary is None


def test_species_abilities():
    assert abilities.ability_of('blastoise').key == 'torrent'
    assert abilities.ability_of('gengar').key == 'levitate'
    assert abilities.ability_of('snorlax').key == 'thick_fat'
    assert abilities.ability_of('pikachu').key == 'static'
    assert abilities.contact_retaliation('pikachu')[0] == 'paralysis'

    st = default_ivs(15)
    atk_s = {'hp': 100, 'atk': 80, 'def': 80, 'sp_atk': 80, 'sp_def': 80, 'speed': 80}
    # Levitate grants Ground immunity to Gengar
    res_lev = rules.compute_damage(37, 'ground', 'physical', 'onix', 20, atk_s, 'gengar', atk_s, force_crit=False)
    assert res_lev.amount == 0 and res_lev.effectiveness == 0.0

    # Thick Fat reduces Fire damage on Snorlax compared to Rattata (both normal)
    r_snor = rules.compute_damage(34, 'fire', 'special', 'charizard', 20, atk_s, 'snorlax', atk_s, force_crit=False)
    r_rat = rules.compute_damage(34, 'fire', 'special', 'charizard', 20, atk_s, 'rattata', atk_s, force_crit=False)
    assert r_snor.amount < r_rat.amount

    # Guts boosts physical damage under status instead of penalizing Burn
    r_clean = rules.compute_damage(30, 'fighting', 'physical', 'machamp', 20, atk_s, 'rattata', atk_s, force_crit=False)
    r_guts = rules.compute_damage(30, 'fighting', 'physical', 'machamp', 20, atk_s, 'rattata', atk_s, attacker_burned=True, force_crit=False)
    assert r_guts.amount > r_clean.amount

    # Sniper deals 1.75x on crit vs 1.5x normal
    r_snip = rules.compute_damage(30, 'water', 'special', 'seadra', 20, atk_s, 'rattata', atk_s, force_crit=True)
    r_norm = rules.compute_damage(30, 'water', 'special', 'squirtle', 20, atk_s, 'rattata', atk_s, force_crit=True)
    assert r_snip.amount > r_norm.amount


if __name__ == '__main__':
    test_boost_machine_and_persistence()
    test_dual_held_x_and_y()
    test_tms_shop_teach_and_restore()
    test_species_abilities()
    print('Item 1 (Boost +1..+50, Dual Held X/Y, TMs e Passivas) OK')
