"""Continuar de onde parou: posição, vida, horário, arquivos antigos e casos difíceis."""
import json
from types import SimpleNamespace
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale import game
from vale.game import Game, V, p
from vale.gameplay import gym, party, session
from vale.gameplay.progress import Growth
from vale.world import vale


def play(progress):
    g = Game(progress, tactical=True)
    g.audio = lambda _: None
    vale.start(g)
    session.restore(g)
    return g


def reopen(path):
    return play(Growth(path))


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        pr = Growth.begin(path, 'squirtle')
        assert not pr.session and not session.summary(pr)
        pr.add_captured('oddish', 9, rng=Random(1))
        g = play(pr)
        assert vale.region(g.pos) == 'Pallet' and g.hour == 11 and g.life == pr.max_hp
        start = g.pos.copy()
        other = next(k for k in party.roster(g) if k != pr.key)

        # Posição, direção, vida individual e horário voltam em cada região.
        for spot in ((16, 12.8), (50, 16), (81, 18), (81.5, -20), vale.CITIES[2]):
            g.pos = vale.door(spot[1]) if isinstance(spot[1], str) else vale.point(*spot)
            if not g.field.free(g.pos):
                g.pos = session.landing(g, g.pos)
            g.hour, g.life, g.hero.facing = 21.4, 11, 5
            g.reserve[other] = (0, 0)
            session.store(g)
            h = reopen(path)
            assert h.pos.distance_to(g.pos) < 1, spot
            assert vale.region(h.pos) == vale.region(g.pos) and h.hero.facing == 5
            assert abs(h.hour - 21.4) < .01 and h.life == 11 and h.reserve[other][0] == 0
            assert h.field.free(h.pet) and not h.active
            h.draw()
            assert vale.region(g.pos) in session.summary(Growth(path)) and '21h24' in session.summary(Growth(path))
        # Troca de parceiro depois de reabrir usa a vida guardada.
        h.reserve[other] = (7, 0)
        party.deploy(h, other)
        session.store(h)
        h = reopen(path)
        assert h.progress.key == other and h.life == 7 and h.reserve['squirtle'][0] == 11

        # Surf e voo guardam o último ponto em terra. Interiores guardam a porta.
        land = h.progress.session['pos']
        h.field.mode = 'Surf'
        h.pos += V(300, 0)
        session.store(h)
        assert h.progress.session['pos'] == land
        h.field.mode = None
        h.pos = V(land)
        h.room = 'care'
        session.store(h)
        assert reopen(path).room is None and h.progress.session['pos'] == land

        # Desafio interrompido: volta à arena, sem Pokémon do líder e com o dano sofrido.
        h.room = None
        gym.start(h)
        while not h.active:
            h.step(1 / 30, V())
        h.life = 3
        session.store(h)
        h = reopen(path)
        assert vale.region(h.pos) == 'Ginásio de Pewter' and h.duel is None and h.life == 3
        assert not any(getattr(s, 'trainer', None) for s in h.spawns.spawns)

        # Fechar durante a derrota total não prende o jogador sem energia.
        h.life = 0
        h.reserve = {k: (0, 0) for k in party.roster(h)}
        session.store(h)
        h = reopen(path)
        assert h.life == h.progress.max_hp and vale.region(h.pos) == 'Pewter'
        assert all(party.stats(h, k)[1] > 0 for k in party.roster(h))

        # Gravação automática: espera o intervalo e ignora quadros sem mudança.
        writes, save = [], h.progress.save
        h.progress.save = lambda: (writes.append(1), save())
        session.store(h)
        writes.clear()
        for _ in range(60):
            session.tick(h, .1)
        assert not writes
        h.life -= 1
        for _ in range(60):
            session.tick(h, .1)
        assert len(writes) == 1
        for _ in range(310):
            session.tick(h, .1)
        assert len(writes) == 2

        # Arquivo antigo começa em Pallet; dados inválidos não apagam o progresso.
        data = json.loads(path.read_text())
        for bad in (None, 5, {'pos': ['x', 1], 'hour': 99, 'team': {'squirtle': -4}, 'facing': 80},
                    {'pos': [float('nan'), 0], 'hour': None, 'team': []}, {'pos': [-900000, 5]}):
            data['session'] = bad
            path.write_text(json.dumps(data))
            h = reopen(path)
            assert not h.progress.error and h.pos == start and h.hour == 11 and h.life == h.progress.max_hp, bad
        del data['session']
        path.write_text(json.dumps(data))
        assert reopen(path).pos == start

        # O laço real grava ao pausar e ao fechar a janela.
        moments = []
        game.run_title = lambda *a: SimpleNamespace(summary='sim', result='continue', gate=None)
        real = session.store
        session.store = lambda g: (moments.append(g.paused), real(g))
        events = [[], [p.event.Event(p.KEYDOWN, key=p.K_ESCAPE)], [p.event.Event(p.QUIT)]]
        original, p.event.get = p.event.get, lambda *a: events.pop(0)
        settings_root, game.ROOT = game.ROOT, Path(d)
        try:
            game.main(path)
        except SystemExit:
            pass
        finally:
            p.event.get, session.store, game.ROOT = original, real, settings_root
        assert moments == [False, True, True] and Growth(path).session['pos']
    print('Sessão OK')
