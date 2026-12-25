"""Testes completos da Etapa 2: Modo Dupla + Ultimates Combinados (Duo Sync)."""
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
from vale.gameplay import duo as duo_mod, party
from vale.gameplay.dungeon import DimensionalRun, ZONES
from vale.gameplay.progress import Growth
from vale.world import vale


def _make_duo_game(td: str, starter: str = 'charmander', second: str = 'blastoise', third: str = 'pikachu') -> Game:
    ensure_display()
    pr = Growth.begin(Path(td) / 'save.json', starter)
    pr.gain(45000)  # Evolui charmander -> charizard
    pr.add_captured(second, 38, location='Pallet')
    if third:
        pr.add_captured(third, 28, location='Pallet')
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    g.step(1 / 30, V())
    return g


def test_duo_ultimate_table():
    u1 = duo_mod.resolve_ultimate('fire', 'water')
    assert u1.id == 'steam_cyclone' and u1.bonus == 'heal'

    u2 = duo_mod.resolve_ultimate('electric', 'water')
    assert u2.id == 'abyssal_storm' and u2.style == 'storm'

    u3 = duo_mod.resolve_ultimate('ghost', 'psychic')
    assert u3.id == 'dimensional_collapse' and u3.style == 'rift'

    u4 = duo_mod.resolve_ultimate('ice', 'electric')
    assert u4.id == 'magnetic_aurora' and u4.status == 'freeze'

    u5 = duo_mod.resolve_ultimate('dragon', 'fire')
    assert u5.id == 'ancestral_fury' and u5.style == 'meteor'

    u6 = duo_mod.resolve_ultimate('electric', 'electric')
    assert u6.id == 'pure_electric'

    u7 = duo_mod.resolve_ultimate('bug', 'normal')
    assert u7.id == 'dual_resonance'


def test_duo_summon_guards_and_swap_safety():
    with TemporaryDirectory() as td:
        # Com apenas 1 Pokémon, não pode invocar Dupla
        ensure_display()
        pr1 = Growth.begin(Path(td) / 'solo.json', 'pikachu')
        g1 = Game(pr1, tactical=True)
        g1.book_mode = True
        vale.start(g1)
        g1.duo.gauge = 100.0
        assert not g1.duo.summon(g1)

    with TemporaryDirectory() as td:
        g = _make_duo_game(td)
        # Sem 50% de Sincronia não invoca
        g.duo.gauge = 30.0
        assert not g.duo.summon(g)

        # Com >= 50% invoca o 2º Pokémon via tecla Caps
        g.duo.gauge = 85.0
        g.keydown(pg.K_CAPSLOCK)
        assert g.duo.active
        assert g.duo.partner_form == 'blastoise'
        assert g.duo.actor is not None
        first_uid = g.progress.key
        second_uid = g.duo.partner_key
        assert second_uid != first_uid

        # Trocar parceiro principal para o 2º inverte os papéis sem duplicar
        party.deploy(g, second_uid)
        assert g.progress.key == second_uid
        assert g.duo.active
        assert g.duo.partner_key == first_uid
        assert g.duo.partner_key != g.progress.key


def test_duo_flank_assist_and_synergy_primer():
    with TemporaryDirectory() as td:
        g = _make_duo_game(td)
        run = DimensionalRun(g, ZONES[0])
        g.dz = run
        run._spawn_room(g, 3)
        boss = run.boss_spawn
        boss.max_hp = boss.hp = 600
        boss.pos = g.pet + V(140, 0)
        g.spawns.focus(g, boss)
        g.hp = 600
        g.foe = boss.pos.copy()
        g.active = True

        g.duo.gauge = 100.0
        assert g.duo.summon(g)
        assert g.duo.partner_form == 'blastoise'

        # Simula 2 segundos de luta: Blastoise flanqueia, dispara assist e aplica primer de água!
        for _ in range(60):
            g.step(1 / 30, V())

        assert 'foe' in g.primers
        assert g.primers['foe'][0] == 'water'
        assert g.hp < 600  # Assistência causou dano real!


def test_duo_combined_ultimate_aoe_and_render():
    with TemporaryDirectory() as td:
        g = _make_duo_game(td)
        run = DimensionalRun(g, ZONES[0])
        g.dz = run
        run._spawn_room(g, 3)
        boss = run.boss_spawn
        boss.max_hp = boss.hp = 700
        boss.pos = g.pet + V(130, 0)
        g.spawns.focus(g, boss)
        g.hp = 700
        g.foe = boss.pos.copy()
        g.active = True
        g.life = max(1, g.progress.max_hp - 40)
        hp_before_heal = g.life

        g.duo.gauge = 100.0
        assert g.duo.trigger(g) == 'summoned'

        # Segunda ativação (clique no painel DUO SYNC) dispara o Ultimate Combinado!
        r = duo_mod.panel_rect(g)
        g.click(V(r.center), 1)
        assert g.duo.ult_fx is not None
        assert g.duo.ult_fx.spec.id == 'steam_cyclone'
        assert g.duo.ult_count == 1
        assert g.duo.gauge <= 56.0

        # Renderiza durante a fase de feixes convergentes
        g.draw(show_hud=True)

        # Avança até passar do instante de impacto (0.44s)
        for _ in range(20):
            g.step(1 / 30, V())

        assert g.duo.ult_fx is not None and g.duo.ult_fx.resolved
        assert g.duo.ult_fx.hits >= 1
        assert g.duo.ult_fx.total_dmg > 0
        assert g.hp < 700
        assert g.life > hp_before_heal  # Bônus de cura +12% HP do Ciclone de Vapor!

        # Renderiza durante a fase de explosão cinematográfica + banner
        g.draw(show_hud=True)

        # Drenagem total encerra o Modo Dupla graciosamente
        g.duo.gauge = 0.05
        g.step(1 / 30, V())
        assert not g.duo.active

        # Atalho 'duo' configurado corretamente
        assert 'duo' in controls.ACTIONS
        controls.load({})
        assert controls.keys['duo'] == pg.K_CAPSLOCK


if __name__ == '__main__':
    for fn in (
        test_duo_ultimate_table,
        test_duo_summon_guards_and_swap_safety,
        test_duo_flank_assist_and_synergy_primer,
        test_duo_combined_ultimate_aoe_and_render,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL DUO SYNC TESTS PASSED!')
