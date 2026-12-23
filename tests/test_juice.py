"""Unit tests for Item 3: Universal Combat Juice (hit-flash, dash afterimages, elemental bursts & ground decals)."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.engine import juice
from vale.game import Game, ensure_display
from vale.gameplay.progress import Growth
from vale.world import vale

ensure_display()


def test_hit_flash_and_decal_mapping():
    src = p.Surface((32, 32), p.SRCALPHA)
    p.draw.circle(src, (60, 120, 200, 255), (16, 16), 10)
    flashed = juice.hit_flash(src, 1.0)
    assert flashed is not src
    assert flashed.get_at((16, 16)).r > src.get_at((16, 16)).r
    assert flashed.get_at((0, 0)).a == 0
    assert juice.hit_flash(src, 0.0) is src

    assert juice.decal_kind('fire') == 'scorch'
    assert juice.decal_kind('ice') == 'frost'
    assert juice.decal_kind('ground') == 'crater'
    assert juice.decal_kind('electric') == 'shock'
    assert juice.decal_kind('poison') == 'toxic'
    assert juice.decal_kind('water') == 'splash'
    assert juice.decal_kind('psychic') == 'arcane'


def test_juice_lifecycle_and_render():
    with TemporaryDirectory() as d:
        pr = Growth.begin(Path(d) / 'j.json', 'squirtle')
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)

        for idx, elem in enumerate(('fire', 'ice', 'ground', 'electric', 'poison', 'water', 'psychic')):
            juice.on_cast(g, g.pet, elem)
            juice.on_impact(g, g.foe + V(idx * 18, 0), elem, power=34, crit=(idx % 2 == 0), strong=True)
        assert len(g.juice_decals) == 7
        assert len(g.juice_bursts) == 14

        # Spawn dash afterimages & trigger hit-flash on both partner and foe
        dummy = p.Surface((48, 48), p.SRCALPHA)
        p.draw.circle(dummy, (120, 200, 255, 255), (24, 24), 16)
        juice.spawn_afterimage(g, dummy, g.pet, 40, 'water', g.t)
        assert len(g.juice_ghosts) == 1
        g.pet_struck = g.t
        g.foe_struck = g.t
        g.draw()

        # Advance time past TTL -> bursts, ghosts, and decals clean up automatically
        g.t += 6.0
        g.draw()
        assert not g.juice_bursts
        assert not g.juice_ghosts
        assert not g.juice_decals


if __name__ == '__main__':
    test_hit_flash_and_decal_mapping()
    test_juice_lifecycle_and_render()
    print('Item 3 (Juice de Combate: Hit-Flash, Afterimages, Bursts e Marcas no Chão) OK')
