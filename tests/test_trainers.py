"""Treinadores da Rota 3 e do Monte Lua: convite, dois adversários, área, prêmio único, desistência e derrota."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale.game import Game, V, p
from vale.gameplay import career, duel, economy, mob
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.progress import Growth
from vale.gameplay.tactics import type_multiplier
from vale.catalog import get_catalog
from vale.ui import duel as talk
from vale.world import vale


def levels(before, g):
    """Moedas que o treinador ganhou por subir de nível."""
    return sum(career.PURSE * n for n in range(before + 1, g.progress.journal.level + 1))


def play(starter='squirtle', level=13, path=None, seed=1, extra=()):
    pr = Growth.begin(path, starter)
    pr.lesson = None
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    for species, lv in extra:
        pr.add_captured(species, lv, rng=Random(2))
    pr.refresh()
    g = Game(pr, tactical=True)
    g.audio = lambda _: None
    g.effects = False
    vale.start(g)
    g.life = pr.max_hp
    g.roll = Random(seed)
    return g


def wait(g, done, limit=20):
    for _ in range(limit * 30):
        if done():
            return
        g.step(1 / 30, V())
    raise AssertionError('tempo esgotado')


def meet(g, key):
    pos = g.residents[key][1]
    vale.arrive(g, next(pos + d for d in (V(0, 64), V(-62, 30), V(62, 30)) if g.field.free(pos + d)))
    assert vale.near(g) == key
    g.keydown(p.K_RETURN)
    assert g.trial == 'dare' and g.rival == key and not g.duel
    g.draw()


def ready(g):
    wait(g, lambda: g.duel.phase == 'fight')


def bot(g, rate, seed=3, limit=150):
    """Usa os golpes disponíveis e esquiva de parte dos avisos."""
    rng, seen, t0 = Random(seed), set(), g.t
    while g.duel and g.t - t0 < limit:
        d = g.foe - g.pos if g.active and g.foe.distance_to(g.pet) > 240 else V()
        g.step(1 / 30, d)
        if g.whiteout_age is not None:
            return False
        if not g.life:
            g.keydown(p.K_p)
        for tg in mob.warnings(g):
            if id(tg) not in seen and g.t > tg.impact - .3:
                seen.add(id(tg))
                if rng.random() < rate:
                    g.dodge()
        if g.active and round(g.t * 30) % 10 == 0:
            types = get_catalog().species[g.target_info()[0]]['types']
            can = [i for i, s in enumerate(g.book) if s.move.power > 0 and s.level <= g.progress.level and g.ready_in(s) <= 0]
            if can:
                g.cast(max(can, key=lambda i: g.book[i].move.power * type_multiplier(g.book[i].move.element, types)))
    return g.duel is None and g.trial is not None


def finish(g):
    """Encerra as ondas com um golpe em cada adversário."""
    while g.duel:
        for sp in g.duel.foes:
            sp.hp = min(sp.hp, 1)
        if g.active:
            g.hp = min(g.hp, 1)
        g.next = g.t + 99
        g.life = g.progress.max_hp
        g.step(1 / 30, V())
        g.cast(0)


if __name__ == '__main__':
    # Arena livre e adversários perto do lugar combinado.
    g = play()
    for key, cfg in duel.TRAINERS.items():
        for q in (cfg['kaio'], cfg['pet'], *cfg['foe'], vale.SPECIAL[key][:2], vale.ROUNDS[key][0]):
            assert g.field.free(vale.point(*q)), (key, q)
        a = vale.point(*cfg['pet'])
        for q in cfg['foe']:
            b = vale.point(*q)
            assert 120 < a.distance_to(b) < 300, (key, a.distance_to(b))
            assert all(g.field.free(a.lerp(b, k / 20)) for k in range(21)), key
        assert vale.region(vale.point(*vale.SPECIAL[key][:2])) in ('Rota 3', 'Acampamento do Sopé', 'Monte Lua', 'Rota 24', 'Rota 25')
        # A ronda fica fora do meio da estrada: passar reto é sempre possível.
        assert all(vale.world().material(vale.point(*q)) not in (1, 2) for q in (vale.SPECIAL[key][:2], vale.ROUNDS[key][0])), key

    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        g = play(path=path, level=16, extra=(('pikachu', 14),))
        # Recusar não custa nada.
        meet(g, 'lara')
        g.click(V(talk.LATER.center), 1)
        assert g.trial is None and g.duel is None
        meet(g, 'lara')
        g.click(V(talk.ACCEPT.center), 1)
        ready(g)
        g.draw()
        foes = g.duel.foes
        assert [sp.species for sp in foes] == ['pidgey', 'jigglypuff'] and all(sp.trainer == 'Lara' for sp in foes)
        assert g.spawns.selected is foes[0] and mob.fighting(g) == [foes[1]]
        # Só os dois da Lara podem ser alvos, e nenhum é capturável.
        assert {e['obj'] for e in g.spawns.targets(g, limit=99)} == set(foes)
        balls = g.progress.ball_count()
        g.keydown(p.K_e)
        for k in (p.K_x, p.K_l, p.K_m, p.K_k):
            g.keydown(k)
        assert not g.attempt and g.progress.ball_count() == balls and not g.board and g.atlas is None and vale.near(g) is None
        g.keydown(p.K_t)
        assert g.spawns.selected is foes[1] and mob.fighting(g) == [foes[0]] and g.active
        # Os dois atacam, sempre com o aviso mínimo.
        struck, t0 = set(), g.t
        g.auto_attack = False
        while len(struck) < 2 and g.t - t0 < 20:
            g.life = g.progress.max_hp
            g.step(1 / 30, V())
            for tg in mob.warnings(g):
                assert tg.impact - tg.start >= .849
            if g.counter:
                struck.add(g.spawns.selected)
            struck |= {sp for sp in mob.fighting(g) if sp.fight['counter']}
        assert len(struck) == 2
        # Um golpe em área alcança os dois e não toca nos selvagens da rota.
        g.statuses.clear_all()
        foes[0].pos.update(g.foe + V(40, 12))
        burst = next(s.move for s in g.book if mob.reach_of(s.move) and s.level <= g.progress.level)
        wild = next(sp for sp in g.spawns.spawns if sp.alive and sp not in foes)
        home = wild.pos.copy()
        wild.pos.update(g.foe + V(-30, 10))
        assert mob.victims(g, burst) == [foes[0]]
        wild.pos.update(home)
        # Derrubar um passa a mira para o outro, sem encerrar o duelo.
        g.hp = 1
        g.next = g.t + 99
        first = g.spawns.selected
        while first.alive:
            g.life = g.progress.max_hp
            foes[0].hp = max(foes[0].hp, 40)
            g.step(1 / 30, V())
            g.cast(0)
        assert g.duel and g.active and g.spawns.selected is foes[0] and g.duel.fallen == 1 and not g.loot
        g.draw()
        coins, grown = economy.coins(g.progress), g.progress.journal.level
        finish(g)
        assert g.trial == 'beaten' and economy.coins(g.progress) == coins + 240 + levels(grown, g)
        g.draw()
        xp = g.progress.instance().xp_total
        g.keydown(p.K_RETURN)
        assert g.trial is None and g.progress.instance().xp_total == xp + 90
        assert 'duel_lara' in Growth(path).cleared
        wait(g, lambda: g.growing is None)
        assert not any(getattr(s, 'trainer', None) for s in g.spawns.spawns) and vale.near(g) != 'gym'
        # Revanche rende só a experiência da luta.
        coins, grown = economy.coins(g.progress), g.progress.journal.level
        meet(g, 'lara')
        g.keydown(p.K_1)
        ready(g)
        finish(g)
        assert g.trial == 'rematch' and economy.coins(g.progress) == coins + levels(grown, g)
        g.draw()
        g.keydown(p.K_ESCAPE)
        assert g.trial is None and not g.duel

        # Afastar-se encerra o duelo, sem prêmio, e devolve o mapa ao normal.
        g = play(level=16)
        meet(g, 'nico')
        g.keydown(p.K_RETURN)
        ready(g)
        for _ in range(30 * 12):
            g.life = g.progress.max_hp
            g.step(1 / 30, V(-1, -.25))
            if not g.duel:
                break
        assert not g.duel and not g.active and not duel.beaten(g.progress, 'nico')
        assert not any(getattr(s, 'trainer', None) for s in g.spawns.spawns)

        # Derrota: Centro mais próximo, equipe curada, treinador disponível.
        g = play('charmander', 5)
        meet(g, 'tadeu')
        g.keydown(p.K_RETURN)
        ready(g)
        g.life = 1
        while g.duel:
            g.step(1 / 30, V())
        assert vale.region(g.pos) == 'Acampamento do Sopé' and g.life == g.progress.max_hp
        assert 'Tadeu' in g.note and not duel.beaten(g.progress, 'tadeu')
        # Sem energia não há duelo.
        meet(g, 'tadeu')
        g.life = 0
        g.keydown(p.K_RETURN)
        g.draw()
        assert not g.duel

        # Os quatro iniciais, com a equipe do capítulo, vencem todos.
        for starter in ('pikachu', 'charmander', 'squirtle', 'bulbasaur'):
            for key in duel.TRAINERS:
                wins = 0
                for seed in range(3):
                    far = key in duel.BRIDGE      # depois de Cerulean a equipe já passou do nível 20
                    team = (('oddish', 20), ('pidgeotto', 20)) if far else (('oddish', 13), ('pidgey', 13))
                    g = play(starter, 21 if far else 14, seed=seed, extra=team)
                    g.rival = key
                    duel.start(g)
                    wins += bot(g, .6, seed)
                print(starter, key, wins, round(g.t), round(g.life / g.progress.max_hp, 2))
                assert wins >= 2, (starter, key, wins)
    print('Treinadores OK')
