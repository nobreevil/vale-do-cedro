"""The same pose at the same floor point must match across towns."""

from unittest.mock import patch

from test_clinic import Game, V, p
from vale.world import pallet, shore


def check():
    g = Game()
    g.room_note = ""
    g.indoor = V(550, 448)
    bg = p.Surface((1100, 660))
    screen = bg.copy()
    with patch.object(pallet, "interior", return_value=bg), patch.object(pallet.indoors, "back"):
        for direction in (V(0, -1), V(1, 0), V(0, 1), V(-1, 0)):
            g.hero.look(direction)
            pose = g.hero.pose(g.clock)[0]
            reference = p.transform.scale_by(pose, 2)
            expected = bg.copy()
            expected.blit(pallet._room_shadow(), (508, 435))
            expected.blit(
                reference, (550 - reference.width // 2, 448 - 2 * g.hero.rig.anchor)
            )
            region = p.Rect(400, 200, 300, 310)
            for room in ("lab", "home", "herbs", *shore.PLACES, *pallet.TOWN_ROOMS):
                g.room = room
                pallet.room_draw(g, screen)
                assert p.image.tobytes(
                    screen.subsurface(region), "RGB"
                ) == p.image.tobytes(expected.subsurface(region), "RGB"), (
                    room,
                    direction,
                )


if __name__ == "__main__":
    check()
