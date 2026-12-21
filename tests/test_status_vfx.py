"""Unit tests for the 8 looping PokeXGames status & battle VFX spritesheets."""
import _bootstrap  # noqa: F401
import pygame as p
from pygame import Vector2 as V
from vale.engine import status_vfx
from vale.gameplay.tactics import STATUS_META


def test_all_vfx_loaded():
    assert len(status_vfx.VFX_IDS) == 8
    surf = p.Surface((200, 200), p.SRCALPHA)
    for kind in status_vfx.VFX_IDS:
        fr = status_vfx.frames(kind)
        assert len(fr) == 4
        for im in fr:
            assert im.get_size() == (64, 64)
        assert any(im.get_bounding_rect().width > 0 for im in fr)
        assert status_vfx.draw(surf, kind, V(100, 140), 76, 0.42) is True

    # Gameplay key alias 'paralysis' -> 'paralyze'
    assert status_vfx.draw(surf, 'paralysis', V(100, 140), 76, 0.25) is True
    assert all(k in STATUS_META for k in ('sleep', 'confusion', 'burn', 'paralysis', 'poison', 'freeze', 'stun', 'heal_buff'))


if __name__ == '__main__':
    test_all_vfx_loaded()
    print('Status VFX OK (8 efeitos em loop)')
