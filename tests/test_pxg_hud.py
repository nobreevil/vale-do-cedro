"""Unit tests for the PokeXGames gunmetal/gold/cyan UI kit (src/vale/ui/pxg_hud.py)."""
import _bootstrap  # noqa: F401
import pygame as p
from vale.ui import pxg_hud


def test_pxg_hud_kit():
    for key in pxg_hud.ACTION_KEYS:
        ic = pxg_hud.action_icon(key, 32)
        ic_dim = pxg_hud.action_icon(key, 32, dimmed=True)
        assert ic is not None and ic.get_size() == (32, 32)
        assert ic_dim is not None and ic_dim.get_size() == (32, 32)
    assert pxg_hud.action_icon('Cut') is None

    for name in pxg_hud.FRAME_NAMES:
        fr = pxg_hud.frame(name)
        assert fr.get_width() > 200 and fr.get_height() > 60

    surf = p.Surface((360, 120), p.SRCALPHA)
    for idx, kind in enumerate(('hp', 'danger', 'mana', 'xp')):
        pxg_hud.bar(surf, 10, 10 + idx * 24, 300, 14, 0.65, kind)
        pxg_hud.bar(surf, 10, 10 + idx * 24, 120, 10, 0.0, kind)
    assert surf.get_bounding_rect().width > 200


if __name__ == '__main__':
    test_pxg_hud_kit()
    print('PXG UI HUD kit OK (4 icones, 4 barras 3-slice, 3 molduras)')
