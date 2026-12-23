"""Unit tests for Item 2: Elemental Synergies & Dimensional Zones (3-room instanced raids with 3-phase bosses)."""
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
from vale.gameplay import dungeon, economy, synergy
from vale.gameplay.progress import Growth
from vale.ui import portal
from vale.world import vale

ensure_display()


def test_elemental_synergies():
    with TemporaryDirectory() as d:
        pr = Growth.begin(Path(d) / 's.json', 'squirtle')
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)

        # 1. Molhado (Água) + Elétrico -> Choque em Cadeia
        rx0 = synergy.evaluate(g, 'water', 30, target_key='foe', target_pos=g.foe)
        assert rx0 is None
        assert synergy.active_primer(g, 'foe', g.t) == 'water'
        rx1 = synergy.evaluate(g, 'electric', 40, target_key='foe', target_pos=g.foe)
        assert rx1 is not None and rx1.kind == 'chain' and rx1.bonus_dmg >= 14

        # 2. Congelado + Rocha -> Estilhaçar (+65% dano e limpa freeze)
        g.statuses.apply('foe', 'freeze', g.t, 4.0)
        rx2 = synergy.evaluate(g, 'rock', 40, target_key='foe', target_pos=g.foe)
        assert rx2 is not None and rx2.kind == 'shatter' and rx2.bonus_dmg == 26
        assert not g.statuses.has('foe', 'freeze', g.t)

        # 3. Veneno + Fogo -> Explosão Tóxica (+50% dano e aplica Burn)
        g.statuses.apply('foe', 'poison', g.t, 5.0)
        rx3 = synergy.evaluate(g, 'fire', 40, target_key='foe', target_pos=g.foe)
        assert rx3 is not None and rx3.kind == 'toxic' and rx3.bonus_dmg == 20
        assert g.statuses.has('foe', 'burn', g.t)

        # 4. Queimadura + Água -> Vaporizar
        rx4 = synergy.evaluate(g, 'water', 40, target_key='foe', target_pos=g.foe)
        assert rx4 is not None and rx4.kind == 'vapor' and rx4.bonus_dmg == 14

        # 5. Sono + Psíquico -> Sobrecarga
        g.statuses.apply('foe', 'sleep', g.t, 4.0)
        rx5 = synergy.evaluate(g, 'psychic', 40, target_key='foe', target_pos=g.foe)
        assert rx5 is not None and rx5.kind == 'overload' and rx5.bonus_dmg == 16

        # Render all queued reaction VFX cleanly
        g.draw()


def test_dimensional_zone_portal_phases_and_chest():
    with TemporaryDirectory() as d:
        pr = Growth.begin(Path(d) / 'dz.json', 'squirtle')
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)

        # Open Portal Dimensional via F10 and render
        g.keydown(p.K_F10)
        assert g.portal is not None
        g.draw()

        # Select Fenda Abissal (index 0) and enter
        g.keydown(p.K_RETURN)
        assert g.portal is None
        assert g.dz is not None
        assert g.dz.room == 1 and len(g.dz.active_spawns) == 2
        g.draw()

        # Clear Room 1 -> Room 2 spawns automatically
        for sp in list(g.dz.active_spawns):
            sp.alive = False
            sp.hp = 0
        g.step(1 / 30, V())
        assert g.dz.room == 2

        # Clear Room 2 -> Room 3 Boss spawns (Phase 1)
        for sp in list(g.dz.active_spawns):
            sp.alive = False
            sp.hp = 0
        g.step(1 / 30, V())
        assert g.dz.room == 3
        boss_sp = g.dz.boss_spawn
        assert boss_sp is not None and boss_sp.is_boss and g.dz.boss_phase == 1

        # Trigger Phase 1 Cone hazard & draw
        g.dz.next_hazard = g.t
        g.step(1 / 30, V())
        assert len(g.dz.hazards) == 1 and g.dz.hazards[0].shape == 'cone'
        g.draw()

        # Drop Boss HP to 60% -> Phase 2 spawns 2 adds + Ring hazard!
        g.hp = round(boss_sp.max_hp * 0.60)
        boss_sp.hp = g.hp
        g.step(1 / 30, V())
        assert g.dz.boss_phase == 2
        assert sum(1 for sp in g.dz.active_spawns if sp.alive and sp is not boss_sp) == 2
        g.dz.next_hazard = g.t
        g.step(1 / 30, V())
        assert any(hz.shape == 'ring' for hz in g.dz.hazards)
        g.draw()

        # Drop Boss HP to 25% -> Phase 3 Lane hazard + Vulnerable (+50% dmg) after hazard resolves!
        g.hp = round(boss_sp.max_hp * 0.25)
        boss_sp.hp = g.hp
        g.step(1 / 30, V())
        assert g.dz.boss_phase == 3
        g.dz.next_hazard = g.t
        g.step(1 / 30, V())
        lane_hz = next(hz for hz in g.dz.hazards if hz.shape == 'lane')
        g.draw()
        # Resolve lane hazard -> boss becomes vulnerable!
        g.t = lane_hz.impact + 0.02
        g.step(1 / 30, V())
        assert g.t < g.dz.vulnerable_until
        g.draw()

        # Defeat Boss & adds -> Dimensional Chest rewards coins + Water Stone + TM/Held!
        coins0 = economy.coins(pr)
        stones0 = pr.stone_count('water_stone')
        for sp in list(g.dz.active_spawns):
            sp.alive = False
            sp.hp = 0
        g.step(1 / 30, V())
        assert g.dz is None  # cleaned up after completion
        assert economy.coins(pr) >= coins0 + 900
        assert pr.stone_count('water_stone') == stones0 + 1


if __name__ == '__main__':
    test_elemental_synergies()
    test_dimensional_zone_portal_phases_and_chest()
    print('Item 2 (Sinergias Elementais + Zonas Dimensionais / Boss 3 Fases) OK')
