"""Economia da jornada: bolsa inicial, compra só no balcão, contratos e fim da cura pelo R."""
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import _bootstrap  # noqa: F401
from vale.game import Game, V, p
from vale.gameplay import economy, party
from vale.gameplay.contracts import JOBS
from vale.gameplay.progress import Growth, STARTERS
from vale.world import pallet, vale


def play(progress):
    g = Game(progress, tactical=True)
    g.audio = lambda _: None
    vale.start(g)
    g.auto_attack = False
    return g


def run(g, seconds, d=V()):
    for _ in range(round(seconds * 30)):
        g.step(1 / 30, d)


if __name__ == '__main__':
    with TemporaryDirectory() as d:
        path = Path(d) / 'save.json'
        for starter in STARTERS:
            pr = Growth.begin(path, starter)
            assert pr.pack == [5, 2, 0, 2, 300, 0, 0, 0, 0] and pr.baits['special'] == 0
        assert Growth(path).pack == pr.pack
        # Quem já tinha um progresso mantém a própria bolsa.
        pr.pack[8] = 1
        pr.save()
        assert Growth(path).pack[8] == 1
        assert Growth().pack[8] == 1 and Growth().pack[0] == 9

        # O botão da mochila só indica o caminho, em qualquer região.
        g = play(Growth.begin(path, 'squirtle'))
        g.progress.add_captured('oddish', 5, rng=Random(1))
        for spot, city in (((16, 12.8), 'Pallet'), ((46, -7), 'Viridian'), ((81, 18), 'rua'), ((81.5, -20), 'rua')):
            g.pos = vale.point(*spot)
            g.find_shop()
            assert g.shop is None and city in g.note, (spot, g.note)
        # Nos três mercados a compra acontece no balcão.
        for city, _, key in vale.CITIES:
            vale.arrive(g, vale.door(key))
            assert pallet.interact(g)
            if key != 'r3_shop':        # a banca do acampamento atende ao ar livre
                assert g.room
                g.keydown(p.K_m)
                assert g.shop is None
                run(g, 1.6, V(0, -1))
                g.keydown(p.K_RETURN)
            assert g.shop, city
            economy.add_coins(g.progress, 100)
            before = economy.coins(g.progress)
            g.click(V(g.shop.action_rect(0).center), 1)
            assert economy.coins(g.progress) == before - 100
            g.draw()
            g.keydown(p.K_ESCAPE)
            if g.room:
                g.keydown(p.K_ESCAPE)
            assert not g.room and not g.shop
        # Bolsa e moedas vazias não deixam o jogador preso: contratos pagam.
        g.progress.pack = [0] * 9
        job = JOBS['campina']
        g.progress.journal.select('campina')
        g.progress.journal.record(job.target, job.goal)
        g.board, g.board_page = True, 1
        g.draw()
        g.keydown(p.K_1)
        assert economy.coins(g.progress) == job.reward
        run(g, 4)

        # Parceiro desmaiado: R não cura, P troca e o caminho ao Centro fica livre.
        for swap in (False, True):
            g = play(Growth(path))
            g.progress.add_captured('oddish', 5, rng=Random(1))
            sp = next(s for s in g.spawns.spawns if s.id == 'capim')
            sp.wait = 99
            g.pet = sp.pos + V(-90, 0)
            g.pos = g.pet + V(-60, 10)
            g.spawns.focus(g, sp)
            g.active, g.life, g.next = True, 0, 99
            here, team = g.pos.copy(), party.roster(g)
            g.keydown(p.K_r)
            assert g.life == 0 and g.pos == here
            g.draw()
            if swap:
                g.keydown(p.K_p)
                run(g, 1.5)
                assert g.life > 0 and party.stats(g, team[0])[1] == 0
            else:
                g.pos = vale.door('care')
                run(g, .5)
                assert not g.active and vale.near(g) == 'care'
                pallet.interact(g)
                run(g, 1.6, V(0, -1))
                g.keydown(p.K_RETURN)
                assert g.life == g.progress.max_hp
    print('Mercado OK')
