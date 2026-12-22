"""Prévia do duelo entre jogadores e da convivência. Dois jogos num servidor temporário."""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS
from online_demo import NAMES, Pair
from vale.game import Growth, V, p
from vale.gameplay import party
from vale.gameplay.pokemon import xp_for_level
from vale.net.link import Link
from vale.net.online import Online
from vale.net.server import Host
from vale.net.world import World
from vale.paths import PREVIEWS_DIR
from vale.ui import hub, people
from vale.world import vale

LOOKS = ((1, 2) + (0,) * 8, (6, 2) + (0,) * 8)


def main():
    host = Host('127.0.0.1', 0, World(seed=11, hour=14), owner=NAMES[0])
    host.server.world.turn = 1e9
    with Pair(PREVIEWS_DIR / 'duelo-online.mp4', (1100, 1396)) as rec:

        def enter(i):
            link = Link('127.0.0.1', host.port, NAMES[i], LOOKS[i], 'senha de teste', True)
            while link.status != 'on':
                time.sleep(.02)
            save = Growth.begin(None, ('charmander', 'squirtle')[i], link.save)
            save.lesson = None
            save.add_captured(('pidgey', 'geodude')[i], 15)
            save.total[save.starter] = xp_for_level(16, 5)
            save.refresh()
            save.save()
            while link.kept < 1:
                time.sleep(.02)
            g = rec.game(save)
            g.effects, g.auto_attack = True, False
            Online(link, NAMES[i], LOOKS[i]).start(g)
            return g

        games = [enter(0), enter(1)]
        nina, beto = games

        def show(text, seconds):
            rec.both(text, games, seconds)

        def need(test, seconds, text):
            for _ in range(round(seconds * FPS)):
                rec.both(text, games, 1 / FPS)
                if test():
                    return
            raise RuntimeError(text)

        for g, x in ((nina, -110), (beto, 110)):
            vale.arrive(g, vale.door(vale.CITIES[1][1]) + V(x, 110))
            g.veil = 0
        text = 'R abre os jogadores, e D desafia para um duelo'
        show(text, 1.6)
        people.show(nina, beto.net.id)
        show(text, 2)
        nina.keydown(p.K_d)
        nina.keydown(p.K_ESCAPE)
        need(lambda: people.visible(beto), 3, text)
        show('O outro jogador escolhe se aceita', 1.6)
        beto.keydown(p.K_r)
        show('O outro jogador escolhe se aceita', 1.4)
        beto.keydown(p.K_RETURN)
        text = 'Os dois entram de vida cheia e com níveis equilibrados'
        need(lambda: nina.versus and beto.versus, 3, text)
        need(lambda: all(g.versus.phase == 'fight' for g in games), 6, text)

        def turn(g):
            if not g.versus or g.swapping:
                return
            if not g.life:
                if g.t - down.setdefault((g, g.progress.key), g.t) > 1.2:
                    k = next((u for u in g.progress.party_uids if u in g.versus.tops and g.reserve.get(u, (1,))[0] > 0), None)
                    if k and k != g.progress.key:
                        party.choose(g, k)
                return
            if g.t - g.hit > g.move.duration + .35:
                ready = [i for i, s in enumerate(g.book) if g.progress.level >= s.level and s.move.power > 0 and not g.ready_in(s)]
                if ready:
                    g.cast(ready[-1])

        down, dodged, began = {}, -9, time.monotonic()
        while nina.versus and time.monotonic() - began < 75:
            age = time.monotonic() - began
            text = ('Cada golpe avisa onde vai cair, e o servidor decide o que acerta' if age < 8 else
                    'Espaço esquiva do golpe do outro jogador' if age < 20 else
                    'Quem cai dá lugar ao próximo da equipe')
            for g in games:
                turn(g)
            if 8 < age < 20 and beto.telegraphs and age - dodged > 3 and beto.life:
                if nina.t - nina.hit > .62:
                    beto.keydown(p.K_SPACE)
                    dodged = age
            show(text, 1 / FPS)
        show('Ninguém perde nada: a equipe volta como estava', 4)

        text = 'B abre bloquear, silenciar e denunciar'
        people.show(nina, beto.net.id)
        show(text, 1)
        nina.keydown(p.K_b)
        show(text, 3)
        nina.keydown(p.K_3)
        text = 'A denúncia vai para quem cuida do servidor'
        show(text, 2.4)
        nina.keydown(p.K_ESCAPE)
        nina.keydown(p.K_ESCAPE)
        text = 'A senha é trocada dentro do jogo, pelo menu'
        beto.keydown(p.K_ESCAPE)
        beto.pause_row = [q[0] for q in hub.items(beto)].index('secret')
        show(text, 1.4)
        hub.choose(beto, beto.pause_row)
        for word in ('senha de teste', 'araucaria azul', 'araucaria azul'):
            for c in word:
                beto.type(c)
                show(text, 1 / FPS)
            show(text, .3)
            beto.press(p.K_RETURN)
        need(lambda: beto.net.secret.done, 5, text)
        show(text, 1.6)
        beto.press(p.K_ESCAPE)
        text = 'Quem cuida do servidor tem comandos na conversa'
        nina.keydown(p.K_o)
        show(text, .5)
        for c in '/avisar Torneio na praça hoje às 20h!':
            nina.type(c)
            show(text, 1 / FPS)
        show(text, .6)
        nina.press(p.K_RETURN)
        show(text, 3.6)
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
