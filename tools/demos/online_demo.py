"""Prévia do mundo online: dois jogos ligados a um servidor de verdade, um em cima do outro."""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from treinadores_demo import team
from vale.engine import music
from vale.engine.lighting import mix_forest
from vale.game import V, p
from vale.net.online import Online
from vale.net.server import Host
from vale.paths import PREVIEWS_DIR
from vale.settings import Settings
from vale.ui import atlas, design
from vale.ui.title import TitleScreen
from vale.world import vale

NAMES = ('Nina', 'Beto')


class Pair(Recorder):
    """Tela de cada jogador no mesmo quadro, com o tempo do servidor respeitado."""
    last = 0.

    def frame_of(self, caption, screens, g=None):
        self.frame.fill('#141518')
        for i, im in enumerate(screens):
            self.frame.blit(im, (0, 60 + 676 * i))
            design.chip(self.frame, 795, 80 + 676 * i, 'Tela de ' + NAMES[i], design.GOLD)
        design.label(self.frame, 550, 29, caption, 25, design.PAPER, title=True)
        self.pipe.stdin.write(p.image.tobytes(self.frame, 'RGB'))
        deck = music.deck
        if g:
            deck.watch(g, 1 / FPS)
        mix_forest(12, dt=1 / FPS)
        self.levels.append((deck.on or 'cidade', deck.held, deck.gain[music.PLACE], deck.brawl or 'batalha', deck.gain[music.FIGHT], deck.duck))
        self.count += 1
        time.sleep(max(0, self.last + 1 / FPS - time.monotonic()))
        self.last = time.monotonic()

    def both(self, caption, games, seconds, *ways, sprint=False):
        """Anda cada jogador pelos seus pontos, em casas do mapa."""
        ways = [[vale.point(*q) for q in way] for way in ways] + [[]] * 2
        trips = {}
        for _ in range(round(seconds * FPS)):
            shots = []
            for g, way in zip(games, ways):
                d = V()
                if way:
                    q = way[0]
                    if g.pos.distance_to(q) < 9:
                        way.pop(0)
                    else:
                        d = (q - g.pos).normalize()
                g.sprint = sprint
                g.step(1 / FPS, d)
                g.draw()
                shots.append(g.ui.copy())
            self.frame_of(caption, shots, games[0])

    def write(self, caption, games, who, text):
        g = games[who]
        g.keydown(p.K_o)
        self.both(caption, games, .1)
        for i in range(0, len(text), 2):
            g.type(text[i:i + 2])
            self.both(caption, games, 1 / FPS)
        self.both(caption, games, .3)
        g.press(p.K_RETURN)


def main():
    host = Host('127.0.0.1', 0)
    with Pair(PREVIEWS_DIR / 'mundo-online.mp4', (1100, 1396)) as rec:
        saves = [team(rec.tmp / 'a.json', 'squirtle', 14, 'pikachu'), team(rec.tmp / 'b.json', 'charmander', 12, 'bulbasaur')]
        for q in saves:
            q.save()
        # Entrada pelas telas do jogo.
        doors = []
        for i in range(2):
            t = TitleScreen(rec.tmp / f'{"ab"[i]}.json', Settings(None), audio=rec.audio)
            t.choose(t.items.index('online'))
            t.gate.port, t.gate.password = host.port, 'pinheiro'
            doors.append(t)
        ui = p.Surface((1100, 660))
        for n in range(round(6.4 * FPS)):
            shots = []
            for i, t in enumerate(doors):
                k = n - 14 - 8 * i
                if k >= 0 and k % 6 == 0 and k // 6 < 4:
                    t.type(NAMES[i][k // 6])
                if n == 66 + 24 * i:
                    t.gate.look = (1, 2) + (0,) * 8
                if i and n == 108:
                    t.gate.look = (6, 2) + (0,) * 8
                if n == 150 + 12 * i:
                    t.gate.join()
                if t.picking:
                    t.key(p.K_RETURN)
                if t.result is None:
                    t.step(1 / FPS)
                t.draw(ui)
                shots.append(ui.copy())
            rec.frame_of('Jogar online: nome, aparência e servidor', shots)
        games = []
        for t, save, at in zip(doors, saves, ((11.5, 15.8), (19.6, 15.8))):
            assert t.result == 'online'
            save.lesson = None
            g = rec.game(save)
            Online(t.gate.link, t.gate.name, t.gate.look).start(g)
            vale.arrive(g, vale.point(*at))
            games.append(g)
        nina, beto = games
        for g in games:
            g.effects = True
        rec.both('Dois jogos, o mesmo mundo', games, 3.4, [(13.7, 16.4)], [(16, 16.4)])
        rec.write('Conversa com a tecla O', games, 0, 'Oi! Vamos para a Rota 1?')
        rec.both('Conversa com a tecla O', games, 1.6)
        rec.write('Conversa com a tecla O', games, 1, 'Bora! Só vou passar no Centro')
        rec.both('Conversa com a tecla O', games, 2.6)
        nina.keydown(p.K_ESCAPE)
        rec.both('O menu não para mais o mundo: o Beto continua andando', games, 4.6, [], [(12.4, 16.5), (16.5, 16.5)])
        nina.keydown(p.K_ESCAPE)
        nina.keydown(p.K_TAB)
        rec.both('O mesmo vale para Pokédex, mapa e mochila', games, 2.6, [], [(13.4, 16.3)])
        nina.keydown(p.K_ESCAPE)
        from limpeza_demo import enter
        for g, x in ((nina, 470), (beto, 640)):
            vale.arrive(g, vale.door('care'))
            enter(g, 'vr_care')
            g.indoor = V(x, 590)
        for n in range(round(3.4 * FPS)):
            shots = []
            for g, goal in ((nina, V(490, 470)), (beto, V(610, 500))):
                d = goal - g.indoor
                g.step(1 / FPS, d.normalize() if d.length() > 6 else V())
                g.draw()
                shots.append(g.ui.copy())
            rec.frame_of('Dentro do Centro os dois se encontram', shots, nina)
        for g in games:
            g.room = None
        vale.arrive(nina, vale.point(21.5, 15.4))
        vale.arrive(beto, vale.point(19.5, 15.9))
        rec.both('Correndo juntos para a ponte', games, 5, [(33, 15.3)], [(31.4, 15.8)], sprint=True)
        host.server.world.sky, host.server.world.clock = 'Chuva', 99
        host.server.world.turn = host.server.world.t + 90
        rec.both('A chuva e a hora vêm do servidor, iguais para todos', games, 6.4, [(38, 15.3)], [(36.5, 15.8)])
        host.server.world.hour, host.server.world.clock = 20.5, 99
        rec.both('Anoitece para todos ao mesmo tempo', games, 3.4, [(40, 15.3)], [(38.4, 15.8)])
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
