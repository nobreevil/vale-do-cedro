"""Stage 5 unit tests: settings persistence, title screen, options menu, battle list & scalable Pokedex."""
import tempfile
import _bootstrap  # noqa: F401
from vale.game import *
from vale.settings import Settings, VOLUME, DEFAULTS
from vale.ui.options import OptionsMenu, BACK
from vale.ui.title import TitleScreen, CONFIRM_OK, CONFIRM_NO
from vale.ui import interface as ux


def test_settings_persistence():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'configuracoes.json'
        s = Settings(path)
        assert s.music == DEFAULTS['music'] and s.sfx == DEFAULTS['sfx']
        s.set('music', 0.4)
        s.set('sfx', 1.8)  # clamped to 1.0
        s.toggle('show_fps')
        assert VOLUME['music'] == 0.4 and VOLUME['sfx'] == 1.0
        s2 = Settings(path)
        assert s2.music == 0.4 and s2.sfx == 1.0 and s2.show_fps is True

        # Corrupt JSON falls back cleanly to defaults
        path.write_text('{bad json', encoding='utf-8')
        s3 = Settings(path)
        assert s3.music == DEFAULTS['music']
        # Restore live defaults for subsequent tests
        VOLUME['music'] = DEFAULTS['music']
        VOLUME['sfx'] = DEFAULTS['sfx']


def test_options_menu():
    s = Settings(None)
    changed = []
    menu = OptionsMenu(s, on_change=lambda k: changed.append(k))
    # Row 0 is music slider
    menu.key(p.K_LEFT)
    assert s.music == round(DEFAULTS['music'] - 0.1, 2) and 'music' in changed
    # Click toggle for show_fps (row 5)
    r = menu.row_rect(5)
    menu.click(r.center)
    assert s.show_fps is True and 'show_fps' in changed
    # Back button closes menu
    menu.click(BACK.center)
    assert menu.closed


def test_title_screen():
    with tempfile.TemporaryDirectory() as d:
        save = Path(d) / 'progresso.json'
        # Without save file: no 'continue', 'new' starts immediately
        t = TitleScreen(save, Settings(None))
        assert t.items == ['new', 'online', 'options', 'quit']
        t.key(p.K_RETURN)
        assert t.picking and t.result is None
        t.key(p.K_RETURN)
        assert t.result == 'new'

        # With save file: 'continue' appears and 'new' asks confirmation
        gr = Growth(save)
        gr.save()
        t2 = TitleScreen(save, Settings(None))
        assert t2.items[0] == 'continue' and t2.summary is not None
        t2.key(p.K_DOWN)  # 'new'
        t2.key(p.K_RETURN)
        assert t2.confirm is True
        t2.click(CONFIRM_NO.center)
        assert t2.confirm is False
        t2.choose(t2.items.index('new'))
        t2.click(CONFIRM_OK.center)
        assert t2.picking and t2.result is None
        t2.key(p.K_RETURN)
        assert t2.result == 'new'

        # Options submenu opens and closes with Esc
        t3 = TitleScreen(save, Settings(None))
        t3.choose(t3.items.index('options'))
        assert t3.options is not None
        t3.key(p.K_ESCAPE)
        assert t3.options is None


def test_battle_list_and_lock():
    g = Game(tactical=True, settings=Settings(None))
    g.keydown(p.K_b)
    g.wait = 100
    g.herd.depart = 100
    # Add a second target only to this battle-list fixture.
    from vale.gameplay.spawns import WildSpawn
    from vale.world import east
    g.pos = V(1740, 440)
    extra=WildSpawn(dict(g.primary_spec,route=[(1900,410)]),48,g.roll)
    g.spawns.spawns.append(extra)
    g.pet = V(780, 460)
    g._cam_pos = g._cam_target()

    rows = ux.battle_rows(g)
    assert len(rows) >= 2
    # Pick a non-primary row (extra spawn) and click it in the Battle List
    target_rect, target_entry = next((r, e) for r, e in rows if e['kind'] == 'spawn')
    g.click(V(target_rect.center), 1)
    assert g.target_locked is True
    assert g.spawns.selected is target_entry['obj']
    g.draw()

    # Pressing T cycles cleanly and keeps target locked
    prev = g.spawns.selected
    g.keydown(p.K_t)
    assert g.target_locked is True
    assert g.spawns.selected is not prev

    # HUD rects cover party bar, battle list, hotbar and top target bar
    rects = ux.hud_rects(g)
    assert len(rects) == 4


def test_pause_options_and_pokedex():
    g = Game(tactical=True, settings=Settings(None))
    g.keydown(p.K_ESCAPE)
    assert g.paused
    # Click 'O Configurações' right half of list
    from vale.ui import hub
    g.click(V(hub.row([q[0] for q in hub.items(g)].index('options')).center), 1)
    assert g.options is not None
    g.draw()
    g.keydown(p.K_ESCAPE)
    assert g.options is None and g.paused
    g.keydown(p.K_ESCAPE)
    assert not g.paused

    # Open Pokédex and verify scalable owned counter + pagination helpers
    g.keydown(p.K_TAB)
    assert g.dex is not None
    assert ux.dex_page(g) == 0
    owned = ux.dex_owned(g)
    assert 'blastoise' in owned and 'squirtle' in owned
    g.draw()
    g.keydown(p.K_TAB)
    assert g.dex is None


if __name__ == '__main__':
    test_settings_persistence()
    test_options_menu()
    test_title_screen()
    test_battle_list_and_lock()
    test_pause_options_and_pokedex()
    print('Etapa 5 OK (settings, tela inicial, opcoes, battle list, target lock e pokedex)')
