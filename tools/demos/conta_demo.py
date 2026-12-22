"""Prévia da conta online: criar, jogar, sair e continuar em outro computador. Servidor e arquivos temporários."""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from vale.engine import music
from vale.gameplay import session
from vale.gameplay.progress import Growth
from vale.game import V, p
from vale.net.online import Online
from vale.net.server import Host
from vale.paths import PREVIEWS_DIR
from vale.settings import Settings
from vale.ui import design
from vale.ui.title import TitleScreen
from vale.world import vale

ASH = (1, 2) + (0,) * 8


class Film(Recorder):
    def screen(self, ui, caption, g=None):
        """Um quadro fora do jogo, no tempo real do servidor."""
        self.frame.fill('#141518')
        self.frame.blit(ui, (0, 60))
        design.label(self.frame, 550, 29, caption, 25, design.PAPER, title=True)
        self.pipe.stdin.write(p.image.tobytes(self.frame, 'RGB'))
        deck = music.deck
        if g:
            deck.watch(g, 1 / FPS)
        self.levels.append((deck.on or 'cidade', deck.held, deck.gain[music.PLACE], deck.brawl or 'batalha', deck.gain[music.FIGHT], deck.duck))
        self.count += 1
        time.sleep(1 / FPS)


def main():
    host = Host('127.0.0.1', 0)
    with Film(PREVIEWS_DIR / 'conta-online.mp4') as rec:
        ui = p.Surface((1100, 660))

        def title_for(pc):
            t = TitleScreen(rec.tmp / f'{pc}.json', Settings(rec.tmp / f'cfg-{pc}.json'), audio=rec.audio)
            t.choose(t.items.index('online'))
            t.gate.port, t.gate.folder, t.gate.look = host.port, None, ASH
            return t

        def hold(t, caption, seconds, stop=lambda: False):
            for _ in range(round(seconds * FPS)):
                t.step(1 / FPS)
                t.draw(ui)
                rec.screen(ui, caption)
                if stop():
                    return

        def write(t, caption, text):
            for c in text:
                t.type(c)
                hold(t, caption, .1)

        def play(t):
            link = t.gate.link
            progress = Growth(data=link.progress, sink=link.save) if link.progress else Growth.begin(None, t.starter, link.save)
            progress.lesson = None
            g = rec.game(progress)
            session.restore(g)
            Online(link, link.hello['name'], t.gate.look).start(g)
            g.effects, g.auto_attack = True, False
            return g

        def run(g, caption, seconds, way=()):
            way = [vale.point(*q) for q in way]
            for _ in range(round(seconds * FPS)):
                d = V()
                if way:
                    if g.pos.distance_to(way[0]) < 9:
                        way.pop(0)
                    else:
                        d = (way[0] - g.pos).normalize()
                g.step(1 / FPS, d)
                session.tick(g, 1 / FPS)
                g.draw()
                rec.screen(g.ui, caption, g)

        text = 'Conta nova: nome e senha'
        t = title_for('a')
        t.gate.new = True
        hold(t, text, .8)
        write(t, text, 'Nina')
        t.key(p.K_TAB)
        write(t, text, 'pinheiro')
        hold(t, text, 1)
        t.key(p.K_RETURN)
        hold(t, text, 4, lambda: t.picking)
        text = 'O personagem online começa do zero'
        hold(t, text, 1.2)
        t.select(2)
        hold(t, text, 1.6)
        t.key(p.K_RETURN)
        g = play(t)
        vale.arrive(g, vale.point(13, 16.4))
        run(g, 'Tudo fica guardado no servidor', 2.4, [(18, 16.4)])
        uid, _ = g.progress.add_captured('pidgey', 6)
        g.progress.instances[uid].nickname = 'Vento'
        g.progress.save()
        g.msg('Pidgey Nv. 6 entrou na equipe (F2)!')
        run(g, 'Tudo fica guardado no servidor', 3, [(19.6, 15.8)])
        g.keydown(p.K_ESCAPE)
        run(g, 'O menu mostra se já está guardado', 2.6)
        g.keydown(p.K_ESCAPE)
        session.store(g)
        g.net.close()
        ui.fill('#141518')
        design.label(ui, 550, 310, 'Nina sai e abre o jogo em outro computador', 34, design.PAPER, title=True)
        for _ in range(round(2.2 * FPS)):
            rec.screen(ui, '')

        t = title_for('b')
        t.gate.new = False
        text = 'Outro computador, mesma conta'
        hold(t, text, .5)
        write(t, text, 'Nina')
        t.key(p.K_TAB)
        write(t, text, 'errada')
        t.key(p.K_RETURN)
        hold(t, text, 3, lambda: bool(t.gate.error))
        hold(t, text, 1.3)
        for _ in range(6):
            t.key(p.K_BACKSPACE)
        write(t, text, 'pinheiro')
        t.key(p.K_RETURN)
        hold(t, text, 4, lambda: t.result)
        assert t.result == 'online', t.gate.error
        g = play(t)
        text = 'Mesmo lugar, mesma equipe'
        run(g, text, 3)
        g.keydown(p.K_ESCAPE)
        run(g, text, 3)
        g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
