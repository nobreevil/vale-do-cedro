"""Prévia do grupo e da troca entre jogadores. Dois jogos num servidor temporário."""
from pathlib import Path
from random import Random
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS
from online_demo import NAMES, Pair
from vale.game import Growth, V, p
from vale.net.link import Link
from vale.net.online import Online
from vale.net.server import Host
from vale.net.world import World
from vale.paths import PREVIEWS_DIR
from vale.ui import people, trade
from vale.world import vale

LOOKS = ((1, 2) + (0,) * 8, (6, 2) + (0,) * 8)
KIT = (('charmander', 'pidgey', 'Vento', True, 'water_stone'), ('squirtle', 'rattata', 'Dente', False, 'fire_stone'))


def main():
    host = Host('127.0.0.1', 0, World(seed=11, hour=13.5))
    world = host.server.world
    world.turn = 1e9
    with Pair(PREVIEWS_DIR / 'grupo-e-troca.mp4', (1100, 1396)) as rec:
        games = []
        for i, (starter, kind, nick, shiny, stone) in enumerate(KIT):
            link = Link('127.0.0.1', host.port, NAMES[i], LOOKS[i], 'senha de teste', True)
            while link.status != 'on':
                time.sleep(.02)
            save = Growth.begin(None, starter, link.save)
            save.lesson = None
            while link.kept < 1:        # o servidor confere o nascimento antes do resto
                time.sleep(.02)
            save.instances[save.key].xp_total = save.total[save.key] = 3400
            save.refresh()
            uid = save.add_captured(kind, 9, shiny=shiny)[0]
            save.rename(uid, nick)
            save.add_captured('caterpie' if i else 'weedle', 5)
            save.add_stone(stone, 2)
            save.pack[4] = 400
            save.save()
            g = rec.game(save)
            g.roll = Random(4 + i)
            g.effects, g.auto_attack = True, False
            Online(link, NAMES[i], LOOKS[i]).start(g)
            games.append(g)
        nina, beto = games

        def on(test, seconds, text):
            return next((True for _ in range(round(seconds * FPS)) if (rec.both(text, games, 1 / FPS), test())[1]), False)

        def need(test, seconds, text):
            if not on(test, seconds, text):
                raise RuntimeError(text)

        def mate(g, sp):
            return g.net.hunt.all[sp.net]

        def lock(g, sp):
            g.spawns.lock(g, next(e for e in g.spawns.targets(g, limit=99) if e['obj'] is mate(g, sp)))

        while not (nina.net.hunt.ready and beto.net.hunt.ready):
            for g in games:
                g.step(1 / FPS, V())
        for g, x in ((nina, -60), (beto, 60)):
            vale.arrive(g, vale.door('care') + V(x, 110))
            g.veil = 0
        text = 'Clique em alguém no mapa, ou aperte R, para chamar para o grupo'
        rec.both(text, games, 1.6)
        people.show(nina, beto.net.id)
        rec.both(text, games, 2)
        nina.keydown(p.K_RETURN)
        need(lambda: beto.net.ties.asks, 3, text)
        nina.keydown(p.K_ESCAPE)
        text = 'O convite aparece no alto da tela de quem recebe'
        rec.both(text, games, 2.4)
        beto.keydown(p.K_r)
        rec.both(text, games, 1.6)
        beto.keydown(p.K_RETURN)
        need(lambda: nina.net.ties.mates, 3, text)
        rec.both('O grupo fica na tela, com a vida de cada um', games, 3)
        text = 'Conversa só do grupo'
        nina.net.say('Vamos treinar na Rota 3?', True)
        rec.both(text, games, 2.6)
        beto.net.say('Bora!', True)
        rec.both(text, games, 2.4)

        sp = next(q for q in nina.net.hunt.all if q.id == 'campina')
        for g, off in ((nina, (-130, 40)), (beto, (150, 70))):
            at = min((sp.pos + V(off).rotate(a) for a in range(0, 360, 15) if g.field.free(sp.pos + V(off).rotate(a))),
                     key=lambda q: q.distance_to(sp.pos + V(off)))
            vale.arrive(g, at)
            g.calm_until, g.veil = g.t + 4, 0
        text = 'Só a Nina luta, e o Beto acompanha de perto'
        rec.both(text, games, 1.5)
        lock(nina, sp)
        for i in range(14):
            nina.cast(i % 2)
            if on(lambda: not sp.alive, 1.6, text):
                break
        rec.both('Os dois ganham experiência', games, 4)

        for g, x in ((nina, -60), (beto, 60)):
            vale.arrive(g, vale.door('care') + V(x, 110))
            g.veil = 0
        on(lambda: not (nina.active or beto.active or nina.growing is not None or beto.growing is not None), 8, 'Agora, uma troca')
        text = 'Pedido de troca'
        rec.both(text, games, 1)
        people.show(nina, beto.net.id)
        rec.both(text, games, .8)
        nina.keydown(p.K_t)
        need(lambda: beto.net.ties.asks, 3, text)
        nina.keydown(p.K_ESCAPE)
        rec.both(text, games, 1.2)
        beto.keydown(p.K_r)
        rec.both(text, games, 1)
        beto.keydown(p.K_RETURN)
        need(lambda: nina.net.ties.deal and beto.net.ties.deal, 3, text)
        text = 'Cada um monta sua oferta e vê a do outro na hora'
        rec.both(text, games, 1.6)
        nina.keydown(p.K_RETURN)
        rec.both(text, games, 2)
        beto.keydown(p.K_RETURN)
        rec.both(text, games, 1.6)
        text = 'Itens, pedras e moedas também entram'
        beto.keydown(p.K_TAB)
        rec.both(text, games, .8)
        for key, digits in (('fire_stone', '1'), ('4', '150')):
            beto.net.ties.deal.row = next(i for i, q in enumerate(trade.goods(beto)) if q[1] == key)
            for c in digits:
                beto.keydown(ord(c))
                rec.both(text, games, .45)
        beto.net.say('Fechado?', True)
        rec.both(text, games, 2.4)
        text = 'A troca só acontece quando os dois confirmam a mesma oferta'
        nina.keydown(p.K_c)
        rec.both(text, games, 2)
        beto.keydown(p.K_c)
        need(lambda: nina.net.ties.deal.done, 3, text)
        rec.both('Troca concluída e guardada no servidor', games, 4.5)
        for g in games:
            g.keydown(p.K_ESCAPE)
        rec.both('O novo Pokémon já está na equipe', games, 3)
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
