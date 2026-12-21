"""Unit tests for Shiny visual/stats system, Kanto-wide evolutions, and rare elemental stone drops."""
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from arena import arena
from vale.catalog import get_catalog
from vale.engine import shiny as shiny_fx
from vale.game import *
from vale.gameplay import contracts, evolution, party
from vale.gameplay.pokemon import PokemonInstance, roll_wild_traits
from vale.ui import interface as ux


def test_evolution_catalog_integrity():
    species = set(get_catalog().species)
    assert len(evolution.STONE_IDS) == 9
    for src, rule in evolution.LEVEL_EVOS.items():
        assert src in species and rule['to'] in species and 1 < int(rule['level']) <= 60
    for src, mapping in evolution.STONE_EVOS.items():
        assert src in species
        for st, dst in mapping.items():
            assert st in evolution.STONES and dst in species

    # Final evolutions vs non-final evolutions
    for non_final in ('bulbasaur', 'ivysaur', 'charmander', 'charmeleon', 'squirtle', 'wartortle', 'pikachu', 'eevee', 'geodude', 'graveler', 'haunter', 'kadabra', 'machoke'):
        assert not evolution.is_final_evolution(non_final), non_final
    for final in ('venusaur', 'charizard', 'blastoise', 'raichu', 'golem', 'gengar', 'alakazam', 'machamp', 'dragonite', 'gyarados', 'stantler', 'vaporeon', 'jolteon', 'flareon'):
        assert evolution.is_final_evolution(final), final


def test_stone_drop_rarity_and_element():
    rng = Random(42)
    # Non-final Pokémon NEVER drop evolution stones
    for sp in ('bulbasaur', 'squirtle', 'wartortle', 'geodude', 'pikachu', 'charmander'):
        for _ in range(200):
            assert evolution.roll_stone_drop(sp, shiny=True, rng=rng) is None

    # Final evolutions drop rare elemental stones (~4% normal, ~12% shiny)
    assert evolution.stone_for_species('charizard', Random(1)) in ('fire_stone', 'moon_stone')
    assert evolution.stone_for_species('blastoise') == 'water_stone'
    assert evolution.stone_for_species('raichu') == 'thunder_stone'
    assert evolution.stone_for_species('golem') == 'rock_stone'
    assert evolution.stone_for_species('alakazam') == 'psychic_stone'
    assert evolution.stone_for_species('gengar') == 'darkness_stone'
    assert evolution.stone_for_species('machamp') == 'punch_stone'
    assert evolution.stone_for_species('stantler') == 'moon_stone'

    hits = sum(1 for _ in range(1000) if evolution.roll_stone_drop('blastoise', shiny=False, rng=Random(_)) == 'water_stone')
    assert 15 <= hits <= 80, f'Expected ~4% drop rate, got {hits}/1000'
    shiny_hits = sum(1 for _ in range(1000) if evolution.roll_stone_drop('blastoise', shiny=True, rng=Random(_)) == 'water_stone')
    assert shiny_hits > hits


def test_shiny_visual_and_stat_bonus():
    # Guaranteed 15..31 IVs on Shiny wild spawn
    traits = roll_wild_traits(Random(7), (10, 10), shiny_chance=1.0)
    assert traits['shiny'] is True
    assert all(15 <= v <= 31 for v in traits['ivs'].values())

    # +10% stat bonus on Shiny PokemonInstance
    normal = PokemonInstance('n', 'charizard', 0, {k: 20 for k in ('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed')}, 'Dócil', False)
    sh = PokemonInstance('s', 'charizard', 0, {k: 20 for k in ('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed')}, 'Dócil', True)
    sn = normal.stat_block(36, 'charizard')
    ss = sh.stat_block(36, 'charizard')
    for k in sn:
        assert ss[k] > sn[k]

    # Visual recolor produces a distinct surface and caches cleanly
    p_norm = party.portrait('charizard', 'circle', 48, False)
    p_sh = party.portrait('charizard', 'circle', 48, True)
    assert p.image.tobytes(p_norm, 'RGBA') != p.image.tobytes(p_sh, 'RGBA')


def test_level_and_stone_evolutions_with_persistence():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)

        # 1) Level-up evolution for Charmander -> Charmeleon (Nv. 16) preserving Shiny!
        uid, _ = g.progress.add_captured('charmander', 15, shiny=True)
        g.progress.key = uid
        g.progress.refresh()
        assert g.progress.form == 'charmander' and g.progress.instance().shiny is True
        g.earn(g.progress.need + 10)
        assert g.progress.level >= 16 and g.progress.form == 'charmeleon'
        assert g.evolving is True and g.growing is not None
        for _ in range(160):
            g.step(1 / 30, V())
        assert g.progress.instance().shiny is True

        # 2) Stone evolution for Eevee -> Jolteon via Mochila -> Pedras tab
        uid_e, _ = g.progress.add_captured('eevee', 12, shiny=False)
        g.progress.key = uid_e
        g.progress.refresh()
        g.progress.add_stone('thunder_stone', 1)
        assert g.progress.stone_count('thunder_stone') == 1

        g.keydown(p.K_i)
        assert g.bag
        tabs = dict(ux.bag_tab_rects())
        g.click(V(tabs[1].center), 1)
        assert g.bag_tab == 1
        g.draw()
        stone_rects = dict(ux.bag_stone_rects())
        g.click(V(stone_rects['thunder_stone'].center), 1)
        assert g.progress.form == 'jolteon'
        assert g.progress.stone_count('thunder_stone') == 0
        assert g.evolving is True

        # 3) Persistence across reload
        reloaded = Growth(path)
        assert reloaded.instance(uid).evolved_form == 'charmeleon'
        assert reloaded.instance(uid).shiny is True
        assert reloaded.instance(uid_e).evolved_form == 'jolteon'
        assert reloaded.stone_count('thunder_stone') == 0


if __name__ == '__main__':
    test_evolution_catalog_integrity()
    test_stone_drop_rarity_and_element()
    test_shiny_visual_and_stat_bonus()
    test_level_and_stone_evolutions_with_persistence()
    print('Shiny, Evolucao Kanto e Pedras Elementais OK')
