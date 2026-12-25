"""Testes completos do Modo Synchro (Controle Direto do Pokémon)."""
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
from vale.gameplay import synchro as syn_mod
from vale.gameplay.dungeon import DimensionalRun, ZONES
from vale.gameplay.progress import Growth
from vale.ui import interface as ux
from vale.world import vale


def _make_game(td: str, starter: str = 'pikachu', xp: int = 18000) -> Game:
    ensure_display()
    pr = Growth.begin(Path(td) / 'save.json', starter)
    pr.gain(xp)
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    g.step(1 / 30, V())
    return g


def test_synchro_toggle_and_guards():
    with TemporaryDirectory() as td:
        g = _make_game(td, 'pikachu')
        assert not g.synchro.active

        # Atalho padrão Alt (K_LALT) entra e sai do Synchro
        g.keydown(pg.K_LALT)
        assert g.synchro.active
        g.keydown(pg.K_F11)
        assert not g.synchro.active

        # Clique no botão HUD ativa Synchro
        r = syn_mod.button_rect(ux.places(g))
        g.click(V(r.center), 1)
        assert g.synchro.active

        # Se o parceiro desmaiar, Synchro encerra automaticamente
        g.life = 0
        g.step(1 / 30, V())
        assert not g.synchro.active

        # Recusa entrar com parceiro desmaiado
        assert not g.synchro.toggle(g)
        assert not g.synchro.active


def test_synchro_direct_wasd_movement_and_kaio_guard():
    with TemporaryDirectory() as td:
        g = _make_game(td, 'pikachu')
        g.synchro.toggle(g)
        hero_start = g.pos.copy()
        pet_start = g.pet.copy()

        # Move o Pokémon diretamente com WASD (leste/sul)
        for _ in range(18):
            g.step(1 / 30, V(1, 0))

        pet_moved = g.pet.distance_to(pet_start)
        hero_moved = g.pos.distance_to(hero_start)
        assert pet_moved > 35.0, f'Esperava movimento do Pokémon, obteve {pet_moved:.1f}'
        assert hero_moved < 2.0, f'Kaio deveria permanecer em guarda, moveu {hero_moved:.1f}'

        # Câmera foca no Pokémon controlado
        cam_pet = g._cam_target()
        g.synchro.exit(g)
        cam_hero = g._cam_target()
        assert cam_pet.distance_to(cam_hero) > 10.0


def test_synchro_speed_scales_with_species():
    with TemporaryDirectory() as td1, TemporaryDirectory() as td2:
        g_fast = _make_game(td1, 'pikachu', xp=24000)
        g_tank = _make_game(td2, 'squirtle', xp=24000)
        assert g_fast.synchro.speed_mult(g_fast) > g_tank.synchro.speed_mult(g_tank)


def test_synchro_directional_dash_stamina_and_afterimages():
    with TemporaryDirectory() as td:
        g = _make_game(td, 'pikachu')
        g.synchro.toggle(g)
        g.synchro.stamina = syn_mod.MAX_STAMINA
        assert g.synchro.dashes_ready() == 3

        start = g.pet.copy()
        g.wish = V(1, 0)
        assert g.dodge()
        assert g.synchro.stamina == syn_mod.MAX_STAMINA - syn_mod.DASH_COST
        assert g.dodge_invuln > g.t

        # Avança durante o dash para percorrer distância e gerar afterimages
        for _ in range(8):
            g.step(1 / 30, V())

        assert g.pet.distance_to(start) > 45.0
        assert len(g.juice_ghosts) >= 1

        # Pode encadear 2º e 3º dash seguidos
        assert g.synchro.dash(g, V(0, 1))
        assert g.synchro.dash(g, V(-1, 0))
        assert g.synchro.stamina < syn_mod.DASH_COST
        assert not g.synchro.dash(g, V(1, 0))  # Sem stamina

        # Regenera stamina após pequeno atraso
        for _ in range(45):
            g.step(1 / 30, V())
        assert g.synchro.stamina >= syn_mod.DASH_COST


def test_synchro_perfect_dodge_restores_stamina_and_reduces_cd():
    with TemporaryDirectory() as td:
        g = _make_game(td, 'charmander', xp=45000)
        g.synchro.toggle(g)
        g.synchro.stamina = 60.0
        mv = g.book[0].move
        g.cooldowns[g.progress.key, mv] = g.t + 5.0

        # Executa dash para abrir janela de Esquiva Perfeita
        assert g.synchro.dash(g, V(1, 0))
        st_after_dash = g.synchro.stamina

        # Simula um ataque inimigo atingindo durante i-frames
        g.active = True
        g.counter = True
        g.foe_move = mv
        g.foe_strike()

        assert g.synchro.perfect_count == 1
        assert g.synchro.stamina > st_after_dash
        assert g.cooldowns[g.progress.key, mv] < g.t + 4.5

        # Também funciona com perigos telegrafados de Chefes Dimensionais!
        g.synchro.perfect_cd = 0.0
        g.synchro.perfect_until = g.t + 0.3
        g.dodge_invuln = g.t + 0.3
        run = DimensionalRun(g, ZONES[0])
        run._spawn_room(g, 3)
        run.hazards.clear()
        run._launch_phase_hazard(g, g.t)
        assert len(run.hazards) >= 1
        hz = run.hazards[0]
        hz.impact = g.t
        run.step(g, g.t)
        assert g.synchro.perfect_count == 2


def test_synchro_directional_aim_and_hud_render():
    with TemporaryDirectory() as td:
        g = _make_game(td, 'pikachu')
        g.synchro.toggle(g)

        # Coloca inimigo à direita do Pokémon e mira com cursor à direita
        g.foe = g.pet + V(150, 0)
        g.hp = 100
        g.caught = False
        g.cursor = g.spot(g.foe)
        aim = g.synchro.aim_dir(g)
        assert aim.x > 0.85

        # Disparo básico direcional acerta o alvo no cone
        assert g.synchro.fire_basic(g)
        assert len(g.auto_shots) >= 1
        assert g.auto_shots[-1].dmg > 0

        # Também trava automaticamente em WildSpawn real (ex.: Chefe Dimensional) dentro do cone
        run = DimensionalRun(g, ZONES[0])
        run._spawn_room(g, 3)
        boss = run.boss_spawn
        boss.pos = g.pet + V(140, 10)
        g.spawns.release(g, mark_defeated=False)
        g.cursor = g.spot(boss.pos)
        picked = g.synchro.pick_aimed_target(g)
        assert picked is boss and g.spawns.selected is boss

        # Desenho completo do mundo + HUD Synchro sem erro
        g.draw(show_hud=True)

        # Controle configurável existe e migra limpo
        assert 'synchro' in controls.ACTIONS
        controls.load({})
        assert controls.keys['synchro'] == pg.K_LALT


if __name__ == '__main__':
    for fn in (
        test_synchro_toggle_and_guards,
        test_synchro_direct_wasd_movement_and_kaio_guard,
        test_synchro_speed_scales_with_species,
        test_synchro_directional_dash_stamina_and_afterimages,
        test_synchro_perfect_dodge_restores_stamina_and_reduces_cd,
        test_synchro_directional_aim_and_hud_render,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL SYNCHRO TESTS PASSED!')
