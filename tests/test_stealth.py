"""Testes completos da Etapa 3: Caçada Tática, Furtividade, Iscas, Armadilhas e Rastreamento."""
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
from vale.gameplay import capture, economy, stealth as stealth_mod
from vale.gameplay.progress import Growth
from vale.gameplay.spawns import WildSpawn
from vale.world import vale


def _make_game(td: str) -> Game:
    ensure_display()
    pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
    pr.pack[economy.BERRY_IDX] = 5
    pr.pack[economy.POKEBALL_IDX] = 10
    pr.save()
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    g.step(1 / 30, V())
    return g


def _spawn_wild(g: Game, species: str, offset: V, shiny: bool = False) -> WildSpawn:
    pos = g.pos + offset
    ws = WildSpawn({'id': f'test_{species}_{id(offset)}', 'species': species, 'level_range': [12, 12], 'aggro': False, 'route': [[pos.x, pos.y]]}, 37, g.roll)
    ws.pos = pos.copy()
    ws.shiny = shiny
    g.spawns.spawns.append(ws)
    return ws


def test_crouch_noise_and_skittish_flee():
    with TemporaryDirectory() as td:
        g = _make_game(td)
        assert not g.stealth.crouching
        assert g.pace() == 1

        # Agachar via Ctrl dir. reduz velocidade e ruído
        g.keydown(pg.K_RCTRL)
        assert g.stealth.crouching
        assert g.pace() < 0.7
        assert g.stealth.noise_radius(g) <= stealth_mod.NOISE_CROUCH

        # Sair da furtividade e correr perto de um Eevee arisco dispara alerta (!) e fuga
        g.keydown(pg.K_RCTRL)
        assert not g.stealth.crouching
        eevee = _spawn_wild(g, 'eevee', V(90, 20))
        eevee_start = eevee.pos.copy()
        g.sprint = True
        for _ in range(42):
            g.step(1 / 30, V(1, 0))
        assert g.stealth.alerts.get(id(eevee), 0.0) >= 1.0 or g.t < g.stealth.flee_until.get(id(eevee), 0.0)
        assert eevee.pos.distance_to(eevee_start) > 15.0


def test_lure_electric_net_and_sleep_bomb():
    with TemporaryDirectory() as td:
        g = _make_game(td)
        # 1. Isca de Fruta atrai e distrai selvagem próximo
        pika = _spawn_wild(g, 'pikachu', V(130, 0))
        lure_pos = g.pos + V(70, 0)
        berries_before = g.progress.pack[economy.BERRY_IDX]
        assert g.stealth.use_tool(g, 'berry', lure_pos)
        assert g.progress.pack[economy.BERRY_IDX] == berries_before - 1
        for _ in range(40):
            g.step(1 / 30, V())
        assert pika.pos.distance_to(lure_pos) < 55.0

        # 2. Rede Elétrica prende selvagem ao encostar
        vulpix = _spawn_wild(g, 'vulpix', V(0, 75))
        nets_before = g.stealth.tool_count(g, 'net')
        assert g.stealth.use_tool(g, 'net', vulpix.pos.copy())
        assert g.stealth.tool_count(g, 'net') == nets_before - 1
        g.step(1 / 30, V())
        assert g.t < g.stealth.trapped_until.get(id(vulpix), 0.0)

        # 3. Bomba Sonífera adormece selvagens na área
        abra = _spawn_wild(g, 'abra', V(-65, 0))
        smokes_before = g.stealth.tool_count(g, 'smoke')
        assert g.stealth.use_tool(g, 'smoke', abra.pos.copy())
        assert g.stealth.tool_count(g, 'smoke') == smokes_before - 1
        assert g.t < g.stealth.slept_until.get(id(abra), 0.0)

        # Persistência de traps no save
        pr2 = Growth(Path(td) / 'save.json')
        assert pr2.traps['net'] == nets_before - 1
        assert pr2.traps['smoke'] == smokes_before - 1


def test_backstrike_capture_and_footprint_tracking():
    with TemporaryDirectory() as td:
        g = _make_game(td)
        # Rastreamento cria trilha luminosa até presa especial
        g.keydown(pg.K_SLASH)
        assert g.stealth.trail is not None
        assert len(g.stealth.trail.points) >= 5

        # Captura Furtiva (Back-Strike) direto em selvagem vivo sem nocautear!
        eevee = _spawn_wild(g, 'eevee', V(95, 0))
        eevee.actor.facing = 1  # Olhando para leste -> Kaio está nas costas (oeste)!
        g.keydown(pg.K_RCTRL)
        assert g.stealth.crouching

        # Bônus real de catch_chance
        base_c = capture.catch_chance('pokeball', 100.0)
        boosted_c = capture.catch_chance('pokeball', 100.0, bonus=stealth_mod.BACKSTRIKE_BONUS)
        assert boosted_c > base_c + 0.30

        # Pressiona E: lança Pokébola direto no Eevee vivo!
        g.keydown(pg.K_e)
        assert g.attempt is not None
        assert g.stealth.backstrikes == 1

        # Desenho completo do mundo + HUD sem erro
        g.draw(show_hud=True)

        # Controles registrados corretamente
        for act in ('stealth', 'lure', 'track'):
            assert act in controls.ACTIONS


if __name__ == '__main__':
    for fn in (
        test_crouch_noise_and_skittish_flee,
        test_lure_electric_net_and_sleep_bomb,
        test_backstrike_capture_and_footprint_tracking,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL STEALTH & HUNTING TESTS PASSED!')
