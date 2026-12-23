"""Desafio de Brock: convite, ordem da equipe, investida, recompensa única e derrota."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale.game import Game, V, p
from vale.gameplay import career, economy, gym, instinct
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.ui import gym as gym_ui
from vale.world import vale


def levels(before, g):
    """Moedas que o treinador ganhou por subir de nível."""
    return sum(career.PURSE * n for n in range(before + 1, g.progress.journal.level + 1))


def arena(starter='squirtle', level=13, path=None, seed=1, extra=()):
    pr = Growth.begin(path, starter)
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    for species, lv in extra:
        pr.add_captured(species, lv, rng=Random(2))
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda _: None
    g.effects = False
    vale.start(g)
    g.roll = Random(seed)
    vale.arrive(g, vale.point(81.5, -24))
    return g


def wait(g, done, limit=20):
    for _ in range(limit * 30):
        if done():
            return
        g.step(1 / 30, V())
    raise AssertionError('tempo esgotado')


def talk(g):
    g.pos = g.residents['leader'][1] + V(-10, 70)
    assert vale.near(g) == 'leader'
    g.keydown(p.K_RETURN)
    assert g.trial == 'offer'
    g.draw()


def bot(g, rate, seed=3, limit=150):
    """Usa os golpes disponíveis e esquiva de parte dos avisos."""
    rng, seen, t0 = Random(seed), None, g.t
    while g.duel and g.t - t0 < limit:
        d = g.foe - g.pos if g.active and g.foe.distance_to(g.pet) > 240 else V()
        g.step(1 / 30, d)
        if g.whiteout_age is not None:
            return False
        if not g.life:
            g.keydown(p.K_p)
        if g.telegraphs and g.telegraphs[-1] is not seen and g.t > g.telegraphs[-1].impact - .3:
            seen = g.telegraphs[-1]
            if rng.random() < rate:
                g.dodge()
        if g.active and round(g.t * 30) % 10 == 0:
            ready = [i for i, s in enumerate(g.book) if s.move.power > 0 and s.level <= g.progress.level and g.ready_in(s) <= 0]
            if ready:
                g.cast(max(ready, key=lambda i: g._tactical_stats(True) and value(g, i)))
    return g.duel is None


def value(g, i):
    from vale.gameplay.tactics import type_multiplier
    move = g.book[i].move
    return move.power * type_multiplier(move.element, ('rock', 'ground'))


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = arena(path=path)
        talk(g)
        g.keydown(p.K_ESCAPE)
        assert g.trial is None and g.duel is None
        talk(g)
        g.click(V(gym_ui.ACCEPT.center), 1)
        wait(g, lambda: g.active)
        assert g.spawns.selected.species == 'geodude' and g.spawns.selected.trainer == 'Brock'
        # Não há captura, contrato, exploração nem saída durante a prova.
        balls = g.progress.ball_count()
        g.hp = 5
        g.keydown(p.K_e)
        assert not g.attempt and g.progress.ball_count() == balls
        g.keydown(p.K_x)
        g.keydown(p.K_l)
        g.keydown(p.K_m)
        g.keydown(p.K_r)
        assert not g.field.menu and not g.board and g.shop is None and g.duel and vale.near(g) is None
        g.auto_attack = False
        g.next = g.t + 99
        g.cast(0)
        wait(g, lambda: g.active and g.duel.index == 1)
        assert g.spawns.selected.species == 'onix' and not g.loot

        # Investida: a linha avisa, esquivar para o lado evita, e Onix fica exposto.
        wait(g, lambda: g.counter and g.foe_move is gym.CHARGE)
        lane, origin = g.duel.lane, g.foe.copy()
        assert g.foe_impact >= 1.2 and not lane.outside(g.pet)
        wait(g, lambda: g.t > lane.impact - .25)
        life = g.life
        assert g.dodge() and lane.outside(g.pet)
        wait(g, lambda: g.duel.exposed > g.t)
        assert g.life == life and g.foe.distance_to(origin) > 120
        limit = round(g.duel.foe.max_hp * gym.STURDY)
        assert instinct.soften(g, 999) == round(limit * 1.5) and instinct.soften(g, 10) == 15
        g.draw()
        # Parado na linha, recebe o golpe.
        g.life = g.progress.max_hp
        wait(g, lambda: g.counter and g.foe_move is gym.CHARGE, 40)
        life, lane = g.life, g.duel.lane
        wait(g, lambda: g.t > lane.impact + .1)
        assert g.life < life
        # Vitória: insígnia e prêmio uma única vez, gravados no progresso.
        coins, grown = economy.coins(g.progress), g.progress.journal.level
        g.hp = g.duel.foe.hp = 1
        g.life = g.progress.max_hp
        g.next = g.t + 99
        g.statuses.clear_all()
        while g.duel:
            g.step(1 / 30, V())
            g.cast(0)
        assert g.trial == 'badge' and economy.coins(g.progress) == coins + 600 + levels(grown, g)
        g.draw()
        xp = g.progress.instance().xp_total
        g.keydown(p.K_RETURN)
        assert g.trial is None and g.progress.instance().xp_total == xp + 250
        assert Growth(path).badges == ['pewter']
        wait(g, lambda: g.growing is None)
        assert not any(getattr(s, 'trainer', None) for s in g.spawns.spawns)
        coins, grown = economy.coins(g.progress), g.progress.journal.level
        g.life = g.progress.max_hp
        talk(g)
        g.keydown(p.K_1)
        for index in (0, 1):
            wait(g, lambda: g.active and g.duel.index == index)
            g.hp = 1
            g.next = g.t + 99
            while g.duel and g.duel.index == index and g.duel.phase == 'fight':
                g.step(1 / 30, V())
                g.cast(0)
        wait(g, lambda: g.trial)
        assert g.trial == 'again' and economy.coins(g.progress) == coins + levels(grown, g) and g.progress.badges == ['pewter']

        # Derrota: volta curado ao Centro de Pewter e pode tentar de novo.
        g = arena('charmander', 5)
        gym.start(g)
        wait(g, lambda: g.active)
        g.life = 1
        while g.duel:
            g.step(1 / 30, V())
        assert vale.region(g.pos) == 'Pewter' and g.life == g.progress.max_hp and not g.progress.badges
        assert not any(getattr(s, 'trainer', None) for s in g.spawns.spawns)
        # Um arquivo antigo, sem o campo, abre sem insígnias.
        import json
        data = json.loads(path.read_text())
        del data['badges']
        path.write_text(json.dumps(data))
        assert Growth(path).badges == []
        # Fugir pela arena não encerra nem trava a luta.
        g = arena('squirtle', 30)
        gym.start(g)
        wait(g, lambda: g.active)
        g.auto_attack = False
        for i in range(500):
            g.life = g.progress.max_hp
            g.step(1 / 30, V(0, 1) if i < 250 else V(1, 0))
        assert g.active and g.duel and vale.region(g.pos) == 'Ginásio de Pewter'
    print('Ginásio OK')
