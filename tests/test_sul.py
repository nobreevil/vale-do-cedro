"""Testes completos do Centro-Sul & Planalto de Kanto (Celadon, Saffron, Lavender,
Rota 7/8/12/19, Zona do Safári, Fuchsia, Ilha Cinnabar, Planalto Índigo e os 5 novos Ginásios/Liga)."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]

import pygame as pg
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay import gym
from vale.gameplay.progress import Growth
from vale.ui import atlas
from vale.world import areas, depths, sul, vale


def test_sul_world_walkability_buildings_hunts_and_cities():
    w = vale.world()
    # Todas as portas dos novos prédios estão em terreno caminhável
    for key in sul.BUILDINGS:
        pt = vale.door(key)
        assert w.free(pt), f'Porta bloqueada em {key} ({pt})'
    # Todas as 14 novas áreas de caça existem no mundo
    for hid, (x, y) in sul.HUNTS.items():
        pt = vale.point(x, y)
        assert vale.region(pt) != 'Pallet', f'Região incorreta para hunt {hid}'
    # Cidades e Centros Pokémon do Sul registrados
    city_names = {c[0] for c in vale.CITIES}
    for expected in ('Celadon', 'Saffron', 'Lavender', 'Fuchsia', 'Ilha Cinnabar', 'Planalto Índigo'):
        assert expected in city_names, f'Cidade ausente: {expected}'


def test_sul_saffron_gate_and_atlas_three_tabs():
    with TemporaryDirectory() as td:
        ensure_display()
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.lesson = None
        g = Game(pr, tactical=True)
        g.book_mode = True
        g.audio = lambda *_: None
        vale.start(g)

        # Atlas agora tem 3 abas: Oeste, Leste e Sul
        assert [s.name for s in atlas.SIDES] == ['Oeste', 'Leste', 'Sul']
        sul_names = {q[0] for i, q in enumerate(atlas.PLACES) if atlas.side(i) is atlas.SIDES[2]}
        for place in ('Celadon', 'Saffron', 'Lavender', 'Zona do Safári', 'Fuchsia', 'Ilha Cinnabar', 'Planalto Índigo'):
            assert place in sul_names, f'Ausente no Atlas Sul: {place}'

        # Travessia Leste (Rota 5/6) <-> Sul (Saffron)
        vale.arrive(g, vale.point(36.5, 96.0))
        assert depths.zone(g.pos) == 'leste'
        assert vale.interact(g, 'sf_gate_east')
        assert depths.zone(g.pos) == 'sul'
        assert vale.region(g.pos) == 'Saffron'

        # Atlas desenha a 3ª folha (Sul) sem erros
        atlas.show(g)
        g.draw(show_hud=True)
        atlas.close(g)

        # Volta ao Leste pelo portão norte de Saffron
        assert vale.interact(g, 'sf_gate_south')
        assert depths.zone(g.pos) == 'leste'


def test_sul_five_new_gyms_and_indigo_league():
    with TemporaryDirectory() as td:
        ensure_display()
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.lesson = None
        pr.level = 60
        g = Game(pr, tactical=True)
        g.book_mode = True
        g.audio = lambda *_: None
        vale.start(g)

        for key, gate_key, leader_key in (
            ('celadon', 'cl_gym', 'erika'),
            ('saffron', 'sf_gym', 'sabrina'),
            ('fuchsia', 'fu_gym', 'koga'),
            ('cinnabar', 'cn_gym', 'blaine'),
            ('indigo', 'in_gym', 'lance'),
        ):
            assert key in areas.GYMS
            assert key in gym.GYMS
            assert key in gym.LEADERS
            assert vale.interact(g, gate_key)
            assert vale.area(g.pos) is areas.GYMS[key]
            g.draw(show_hud=True)
            assert vale.interact(g, leader_key)
            assert g.trial == 'offer' and g.hall == key
            gym.start(g, key)
            assert g.duel is not None and g.duel.key == key
            g.step(1 / 30, V())
            g.draw(show_hud=True)
            g.duel.win(g)
            assert key in g.progress.badges
            gym.leave(g)

        # Todas as 5 novas insígnias salvas (totalizando 8 ginásios + Liga no catálogo!)
        assert len(gym.GYMS) == 8
        assert len(g.progress.badges) == 5


if __name__ == '__main__':
    for fn in (
        test_sul_world_walkability_buildings_hunts_and_cities,
        test_sul_saffron_gate_and_atlas_three_tabs,
        test_sul_five_new_gyms_and_indigo_league,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL SOUTH KANTO MAP TESTS PASSED!')
