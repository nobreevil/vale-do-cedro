"""Unit tests for the 5 PokeXGames HM / field interaction spritesheets."""
import _bootstrap  # noqa: F401
import pygame as p
from pygame import Vector2 as V
from vale.engine import hm_fx


def test_hm_assets_and_helpers():
    assert hm_fx.HM_IDS == ('cut', 'rock_smash', 'dig', 'flash_light', 'headbutt')
    surf = p.Surface((220, 220), p.SRCALPHA)
    for key in hm_fx.HM_IDS:
        fr = hm_fx.frames(key)
        assert len(fr) == 4
        for im in fr:
            assert im.get_size() == (64, 64)
            assert im.get_bounding_rect().width > 0
        assert hm_fx.draw(surf, key, V(110, 140), 0, 128) is True
        assert hm_fx.draw(surf, key, V(110, 140), 3, 128) is True

    assert hm_fx.frame_index(0.0) == 0
    assert hm_fx.frame_index(0.35) == 1
    assert hm_fx.frame_index(0.65) == 2
    assert hm_fx.frame_index(0.95) == 3

    # Action aliases
    assert hm_fx.scaled_frame('Cut', 0, 128).get_size() == (128, 128)
    assert hm_fx.scaled_frame('Break', 3, 128).get_size() == (128, 128)
    assert hm_fx.scaled_frame('Flash', 2, 160).get_size() == (160, 160)


if __name__ == '__main__':
    test_hm_assets_and_helpers()
    print('HM Campo OK (5 animacoes 4-frame + aliases Cut/Break/Flash)')
