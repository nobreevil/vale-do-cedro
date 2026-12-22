"""Prévia da lista de amigos e da conversa privada. Dois jogos num servidor temporário."""
from pathlib import Path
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
from vale.ui import people
from vale.world import vale

LOOKS = ((1, 2) + (0,) * 8, (6, 2) + (0,) * 8)


def main():
    host = Host('127.0.0.1', 0, World(seed=11, hour=14))
    host.server.world.turn = 1e9
    with Pair(PREVIEWS_DIR / 'amigos.mp4', (1100, 1396)) as rec:

        def enter(i, new=True):
            link = Link('127.0.0.1', host.port, NAMES[i], LOOKS[i], 'senha de teste', new)
            while link.status != 'on':
                time.sleep(.02)
            save = Growth(data=link.progress, sink=link.save) if link.progress else Growth.begin(None, ('charmander', 'squirtle')[i], link.save)
            save.lesson = None
            while new and link.kept < 1:
                time.sleep(.02)
            g = rec.game(save)
            g.effects, g.auto_attack = True, False
            Online(link, NAMES[i], LOOKS[i]).start(g)
            return g

        games = [enter(0), enter(1)]
        nina, beto = games

        def need(test, seconds, text):
            for _ in range(round(seconds * FPS)):
                rec.both(text, games, 1 / FPS)
                if test():
                    return
            raise RuntimeError(text)

        def put(g, at):
            vale.arrive(g, at)
            g.veil = 0

        def write(who, words, text):
            g = games[who]
            for i in range(0, len(words), 2):
                g.type(words[i:i + 2])
                rec.both(text, games, 1 / FPS)
            rec.both(text, games, .5)
            g.press(p.K_RETURN)

        for g, x in ((nina, -60), (beto, 60)):
            put(g, vale.door('care') + V(x, 110))
        text = 'R abre os jogadores, e F pede amizade'
        rec.both(text, games, 1.4)
        people.show(nina, beto.net.id)
        rec.both(text, games, 1.8)
        nina.keydown(p.K_f)
        need(lambda: beto.net.ties.hails, 3, text)
        nina.keydown(p.K_ESCAPE)
        text = 'O pedido aparece no alto da tela'
        rec.both(text, games, 2)
        beto.keydown(p.K_r)
        rec.both(text, games, 1.5)
        beto.keydown(p.K_RETURN)
        need(lambda: nina.net.ties.friends, 3, text)
        rec.both(text, games, 1.6)

        text = 'Mesmo longe, a lista mostra onde o amigo está'
        put(beto, vale.door(vale.CITIES[1][1]) + V(0, 110))
        need(lambda: nina.net.ties.friends['Beto'].place != 'Pallet', 8, text)
        people.show(nina)
        people.turn(nina, 1)
        rec.both(text, games, 3)
        text = 'C manda uma mensagem que só o amigo lê'
        nina.keydown(p.K_c)
        rec.both(text, games, .4)
        write(0, 'Vem treinar comigo?', text)
        rec.both(text, games, 2.6)
        text = 'Para responder: O abre a conversa e Tab escolhe o amigo'
        beto.keydown(p.K_o)
        rec.both(text, games, 1.2)
        beto.press(p.K_TAB)
        rec.both(text, games, 1.2)
        write(1, 'Me chama pro grupo!', text)
        rec.both(text, games, 2.4)
        text = 'Dá para chamar para o grupo de qualquer lugar'
        people.show(nina)
        people.turn(nina, 1)
        rec.both(text, games, 1)
        nina.keydown(p.K_RETURN)
        need(lambda: beto.net.ties.asks, 3, text)
        nina.keydown(p.K_ESCAPE)
        rec.both(text, games, 1)
        beto.keydown(p.K_r)
        rec.both(text, games, 1)
        beto.keydown(p.K_RETURN)
        need(lambda: nina.net.ties.mates, 3, text)
        rec.both(text, games, 2.4)

        text = 'O amigo continua na lista quando sai do jogo'
        people.show(nina)
        people.turn(nina, 1)
        rec.both(text, games, .8)
        beto.net.close()
        need(lambda: not nina.net.ties.friends['Beto'].uid, 5, text)
        rec.both(text, games, 2.6)
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
