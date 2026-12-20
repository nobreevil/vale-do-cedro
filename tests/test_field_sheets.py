"""Whole action sheets, species permissions and in-game inspection."""

import _bootstrap
from test_field import profile, p, options
from vale.engine import field_sheets as fs
from vale.ui import interface as ux


def check():
    files = list(fs.ROOT.glob("*/*.png"))
    assert len(files) == 46
    frames = 0
    g = profile("arcanine", 35)
    for path in files:
        mode = path.parent.name.capitalize()
        sid = path.stem
        cells = fs.sheet(mode, sid)
        assert len(cells) == (4 if mode == "Teleport" else 12)
        assert all(c.get_masks()[3] and c.get_bounding_rect() for c in cells)
        frames += len(cells)
        if sid == "player":
            continue
        assert (mode in options(sid)) == (sid != "farfetchd")
        ux.dex_select(g, tuple(ux.DEX).index(sid))
        g.keydown(p.K_x)
        assert g.dex_field == mode and not g.field.menu
        for i in range(4):
            g.dex_time = i * 0.23
            g.keydown(p.K_UP)
            g.draw()
        g.keydown(p.K_x)
        assert g.dex_field is None
        if mode == "Teleport":
            for i in range(4):
                t = (i + 0.5) / 8
                assert fs.teleport(sid, t)[0] is fs.teleport(sid, 1 - t)[0]
            assert fs.teleport(sid, 0.5)[1].get_alpha() == 0
    assert frames == 472
    assert "Fly" in options("pidgeotto") and "Fly" not in options("pidgey")
    assert "Surf" in options("wartortle") and "Surf" not in options("squirtle")


if __name__ == "__main__":
    check()
