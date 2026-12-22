"""Unit tests for the 5 selectable Pokeballs (Poke, Great, Ultra, Safari, Master)."""
import json
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from vale.gameplay.capture import BALL_IDS, catch_chance
from vale.ui import interface as ux


def test_rates_and_defaults():
    assert abs(catch_chance('pokeball', 20) - 0.65) < 1e-9
    assert catch_chance('greatball', 20) > catch_chance('pokeball', 20)
    assert catch_chance('ultraball', 20) > catch_chance('greatball', 20)
    assert catch_chance('safariball', 20) == catch_chance('greatball', 20)
    assert catch_chance('masterball', 100) == 1.0

    g = arena()
    assert g.progress.selected_ball == 'pokeball'
    assert len(g.progress.pack) == 48
    assert [g.progress.ball_count(b) for b in BALL_IDS] == [9, 4, 2, 2, 1]


def test_legacy_save_migration():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        # Old 5-item v2 save
        gr = Growth(path)
        gr.pack = [7, 2, 1, 5, 42]
        gr.vault = [1, 0, 0, 0, 0]
        gr.save()
        raw = json.loads(path.read_text(encoding='utf-8'))
        raw['pack'] = raw['pack'][:5]
        raw['vault'] = raw['vault'][:5]
        raw.pop('selected_ball', None)
        path.write_text(json.dumps(raw), encoding='utf-8')

        loaded = Growth(path)
        assert not loaded.error
        assert loaded.pack[:5] == [7, 2, 1, 5, 42]
        assert loaded.pack[5:9] == [4, 2, 2, 1] and not any(loaded.pack[9:])
        assert loaded.vault == [1] + [0] * 47
        assert loaded.selected_ball == 'pokeball'


def test_bag_click_q_cycle_and_masterball():
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(Growth(path), tactical=True)
        g.draw()

        # Cycle with Q through all 5 balls and back to pokeball
        seen = [g.progress.selected_ball]
        for _ in range(len(BALL_IDS)):
            g.keydown(p.K_q)
            seen.append(g.progress.selected_ball)
        assert seen == ['pokeball', 'greatball', 'ultraball', 'safariball', 'masterball', 'pokeball']

        # Open bag and click Master Ball tile
        g.keydown(p.K_i)
        assert g.bag
        g.draw()
        rects = dict(ux.bag_ball_rects())
        g.click(V(rects['masterball'].center), 1)
        assert g.progress.selected_ball == 'masterball'
        assert g.balls == 1

        # Persistence check
        reloaded = Growth(path)
        assert reloaded.selected_ball == 'masterball'

        # Com o alvo de pé a Pokébola não sai. No corpo, a Master Ball sempre captura.
        g.action(p.K_e)
        assert not g.bodies and g.progress.ball_count('masterball') == 1 and 'errot' in g.note
        g.hp = 0
        g.down()
        for _ in range(20):
            g.step(1 / 30, V())
        g.action(p.K_e)
        cast = g.bodies[0].throw
        assert cast.ball == 'masterball' and cast.won
        assert g.progress.ball_count('masterball') == 0

        # Next throw auto-falls back to first available ball (pokeball)
        owned = len(g.progress.instances)
        while g.bodies:
            g.step(1 / 30, V())
        assert len(g.progress.instances) == owned + 1
        assert g.progress.available_balls()[0] == 'pokeball'


if __name__ == '__main__':
    test_rates_and_defaults()
    test_legacy_save_migration()
    test_bag_click_q_cycle_and_masterball()
    print('Pokebolas (5 modelos) OK')
