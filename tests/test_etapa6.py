"""Regression checks for the redesigned PC controls and overlays."""

import _bootstrap
from arena import arena
from vale.game import Game, Growth, V, p, party, get_ui
from vale.settings import Settings
from vale.ui import interface as ux
from vale.ui.dex import CLOSE as DEX_CLOSE
from vale.ui.title import TitleScreen
from tempfile import TemporaryDirectory
from pathlib import Path


def run(root):
    save = root / "save.json"
    save.write_text("broken")
    cfg = Settings(root / "settings.json")
    g = arena(tactical=True, settings=cfg)
    t = TitleScreen(save, cfg)
    t.key(p.K_RETURN)
    assert t.confirm and not t.result
    t.draw(get_ui())
    t.key(p.K_ESCAPE)
    assert not t.confirm and save.read_text() == "broken"
    g.keydown(p.K_ESCAPE)
    g.keydown(p.K_o)
    m = g.options
    m.click(m.controls(0)["bar"].center)
    m.drag(1000)
    assert cfg.music == 1
    m.drag(630)
    assert cfg.music == 0.25
    m.click(m.row_rect(3).center)
    assert not cfg.auto_attack and not g.auto_attack
    g.draw()
    g.keydown(p.K_ESCAPE)
    g.keydown(p.K_ESCAPE)
    g.keydown(p.K_v)
    assert g.auto_attack and Settings(cfg.path).auto_attack
    assert not ux.battle_rows(g)
    g.keydown(p.K_b)
    initial = ux.battle_rows(g)
    g.keydown(p.K_b)
    assert initial and not ux.battle_rows(g)
    g.click(V(ux.battle_button(g).center), 1)
    assert ux.battle_rows(g)
    for k in ("stantler", "squirtle", "wartortle", "stantler"):
        g.progress.add_captured(k, 19)
    assert len(party.roster(g)) == 6
    for key, r in ux.team_rects(g):
        g.cursor = V(r.center)
        g.draw()
    g.click(g.cursor, 1)
    assert g.swapping == key
    for book in ux.BOOKS.values():
        for skill in book:
            assert ux.skill_art(skill.name, skill.move.element).get_size() == (42, 42)
    for success in (True, False):
        from vale.gameplay.capture import Attempt

        g = arena(tactical=True)
        g.attempt = Attempt(success)
        for age in (1, 2, 3, 4, 5):
            g.attempt.age = age
            g.draw()


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        run(Path(d))


def check_viewports():
    from vale.game import logical_pointer

    g = arena(tactical=True)
    for size in [(960, 540), (1100, 660), (1366, 768), (1920, 1080), (1280, 1024)]:
        p.display.set_mode(size)
        dst = g.draw()
        assert dst.width <= size[0] and dst.height <= size[1]

        def click(x, y):
            pos = round(dst.left + x * dst.w / 1100), round(dst.top + y * dst.h / 660)
            g.click(logical_pointer(pos, dst), 1)

        click(*ux.tray_rect('bag').center)
        assert g.bag
        click(*ux.BAG_CLOSE.center)
        assert not g.bag
        click(*ux.tray_rect('dex').center)
        assert g.dex is not None
        g.draw()
        click(*ux.dex_cell(3).center)
        assert g.dex == 3
        click(*DEX_CLOSE.center)
        assert g.dex is None


if __name__ == "__main__":
    check_viewports()
