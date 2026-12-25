"""Testes completos da Etapa 4: Acampamento Portátil, Cozinha de Campanha e Memória de Batalha."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]

import pygame as pg
from pygame import Vector2 as V

from vale import controls
from vale.game import Game, ensure_display
from vale.gameplay import camp as camp_mod, economy
from vale.gameplay.progress import Growth
from vale.ui import summary
from vale.world import vale


def _make_full_team_game(td: str) -> Game:
    ensure_display()
    pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
    pr.gain(24000)
    for sp, lv in (('charizard', 38), ('blastoise', 38), ('venusaur', 38), ('gengar', 30), ('eevee', 20)):
        pr.add_captured(sp, lv, location='Pallet')
    pr.pack[economy.BERRY_IDX] = 8
    pr.pack[economy.COIN_IDX] = 600
    pr.save()
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    g.step(1 / 30, V())
    return g


def test_camp_spawns_all_6_pokemon_and_heals():
    with TemporaryDirectory() as td:
        g = _make_full_team_game(td)
        assert not g.camp.active
        g.life = max(1, g.progress.max_hp - 40)
        hp_before = g.life

        # Abre Acampamento via tecla ';'
        g.keydown(pg.K_SEMICOLON)
        assert g.camp.active
        # 5 convidados + 1 parceiro principal = todos os 6 fora da Pokébola!
        assert len(g.camp.guests) == 5

        # Avança 1.5s: fogueira gera fagulhas, convidados passeiam e HP cura!
        for _ in range(45):
            g.step(1 / 30, V())
        assert g.life > hp_before

        # Carinho aumenta memória de vínculo
        assert g.camp.pet_team(g)
        assert g.camp.pets_given == 1
        assert g.progress.instance().memories.get('camp_meals', 0) >= 1

        # Renderiza fogueira + todos os 6 Pokémon + HUD sem erro
        g.draw(show_hud=True)

        # Recolhe acampamento
        g.keydown(pg.K_SEMICOLON)
        assert not g.camp.active
        assert len(g.camp.guests) == 0


def test_field_kitchen_recipes_and_real_buffs():
    with TemporaryDirectory() as td:
        g = _make_full_team_game(td)
        g.keydown(pg.K_SEMICOLON)
        g.camp.kitchen_open = True
        g.draw(show_hud=True)

        # Cozinha Receita 1 (Ensopado de Frutas: +25% XP, +15% velocidade) via tecla 1
        berries_before = g.progress.pack[economy.BERRY_IDX]
        g.keydown(pg.K_1)
        assert not g.camp.kitchen_open
        assert g.camp.meal is not None and g.camp.meal.recipe.id == 'berry_stew'
        assert g.progress.pack[economy.BERRY_IDX] == berries_before - 1
        assert g.camp.xp_mult(g.t) == 1.25
        assert g.camp.speed_mult(g.t) == 1.15
        assert g.pace() > 1.10

        # Cozinha Receita 5 (Banquete do Vale: cura 100% + dano + captura + XP)
        g.life = 10
        ok, _ = g.camp.cook(g, 'legend_feast')
        assert ok
        assert g.life == g.progress.max_hp
        assert g.camp.dmg_mult(g.t) == 1.10
        assert g.camp.catch_bonus(g.t) == 0.15


def test_battle_memory_traits_persistence_and_ficha():
    with TemporaryDirectory() as td:
        g = _make_full_team_game(td)
        inst = g.progress.instance()
        tempo_base = inst.tempo()

        # Desbloqueia Reflexo Relâmpago (2 esquivas perfeitas), Mestre Elemental (3 reações) e Vínculo do Vale (2 refeições)
        camp_mod.record_memory(g, 'perfect_dodges', 2)
        camp_mod.record_memory(g, 'reactions', 3)
        camp_mod.record_memory(g, 'camp_meals', 2)
        camp_mod.record_memory(g, 'boss_wins', 2)
        camp_mod.record_memory(g, 'close_calls', 3)

        traits = camp_mod.unlocked_traits(inst)
        assert len(traits) == 5
        assert inst.tempo() < tempo_base  # Reflexo Relâmpago reduz recarga em 8%!

        # Persistência no arquivo de save
        pr2 = Growth(Path(td) / 'save.json')
        inst2 = pr2.instance()
        assert len(camp_mod.unlocked_traits(inst2)) == 5

        # Ficha do Pokémon (`summary.py`) desenha os traços de Memória sem erro
        summary.show(g)
        g.draw(show_hud=True)
        assert 'camp' in controls.ACTIONS


if __name__ == '__main__':
    for fn in (
        test_camp_spawns_all_6_pokemon_and_heals,
        test_field_kitchen_recipes_and_real_buffs,
        test_battle_memory_traits_persistence_and_ficha,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL CAMP, KITCHEN & MEMORY TESTS PASSED!')
