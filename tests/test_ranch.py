"""Testes completos da Etapa 5: Rancho Vivo / Base Secreta do Vale."""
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
from vale.gameplay import boost as boost_mod, economy, ranch as ranch_mod
from vale.gameplay.progress import Growth
from vale.world import vale


def _make_ranch_game(td: str) -> Game:
    ensure_display()
    pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
    # Enche a equipe (6) e manda extras para o PC Box para testar prioridade do PC Box!
    for sp, lv in (
        ('charizard', 38), ('blastoise', 38), ('venusaur', 38),
        ('gengar', 30), ('snorlax', 30),
        ('bulbasaur', 16), ('onix', 20), ('magnemite', 18), ('lapras', 25),
    ):
        pr.add_captured(sp, lv, location='Pallet')
    pr.pack[economy.COIN_IDX] = 2500
    pr.add_stone('thunder_stone', 2)
    pr.save()
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    g.step(1 / 30, V())
    return g


def test_ranch_assign_pc_box_priority_and_production():
    with TemporaryDirectory() as td:
        g = _make_ranch_game(td)
        assert not g.ranch.open

        # Abre Rancho via tecla `'`
        g.keydown(pg.K_QUOTE)
        assert g.ranch.open

        # Aloca Pokémon nas 4 estações (1–4): deve priorizar Pokémon do PC Box!
        for k in (pg.K_1, pg.K_2, pg.K_3, pg.K_4):
            g.keydown(k)

        st = ranch_mod.ensure_state(g.progress)
        assert len(st['residents']) == 4
        for sid, uid in st['residents'].items():
            assert uid not in g.progress.party_uids, f'Esperava prioridade ao PC Box em {sid}'

        # Compra todas as 4 decorações (5–8)
        for k in (pg.K_5, pg.K_6, pg.K_7, pg.K_8):
            g.keydown(k)
        assert len(st['decors']) == 4

        # Simula produção contínua (3 ciclos com Moinho +25% vel.)
        for _ in range(90):
            g.ranch.tick(g, 1.0)
        assert g.ranch.pending_total(g.progress) >= 10

        # Coleta tudo via Enter: ganha Frutas, Pedra Elemental forjada, Isca Especial/Suprema e Rede!
        berries_before = g.progress.pack[economy.BERRY_IDX]
        stones_before = sum(g.progress.stones.values())
        nets_before = g.progress.traps['net']
        sup_before = g.progress.baits['supreme']

        g.keydown(pg.K_RETURN)
        assert g.progress.pack[economy.BERRY_IDX] > berries_before
        assert sum(g.progress.stones.values()) > stones_before
        assert g.progress.traps['net'] > nets_before
        assert g.progress.baits['supreme'] > sup_before

        # Render completo da tela do Rancho sem erro
        g.draw(show_hud=True)

        # Fecha Rancho via Esc
        g.keydown(pg.K_ESCAPE)
        assert not g.ranch.open


def test_ranch_generator_boost_discount_and_persistence():
    with TemporaryDirectory() as td:
        g = _make_ranch_game(td)
        uid = g.progress.key
        _, _, normal_cost = boost_mod.next_cost(g.progress.form_of(uid), 0)

        # Aloca residente no Gerador -> desconto de 15% na Máquina de Boost!
        ok, _ = g.ranch.assign_next(g, 'generator')
        assert ok and ranch_mod.has_generator(g.progress)
        coins_before = economy.coins(g.progress)
        ok_b, _ = boost_mod.apply_boost(g.progress, uid)
        assert ok_b
        spent = coins_before - economy.coins(g.progress)
        assert spent == round(normal_cost * ranch_mod.BOOST_DISCOUNT)
        assert spent < normal_cost

        # Persistência no arquivo de save
        pr2 = Growth(Path(td) / 'save.json')
        assert ranch_mod.has_generator(pr2)
        assert 'ranch' in controls.ACTIONS


if __name__ == '__main__':
    for fn in (
        test_ranch_assign_pc_box_priority_and_production,
        test_ranch_generator_boost_discount_and_persistence,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL LIVING RANCH TESTS PASSED!')
