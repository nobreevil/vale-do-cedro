"""Prévia das missões com história: pistas, escolhas, um Pokémon que segue Kaio e o que muda depois."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder, p
from treinadores_demo import team
from vale.game import V
from vale.gameplay import stories
from vale.paths import PREVIEWS_DIR
from vale.ui import goals
from vale.world import vale


def place(rec, g, at, hour=11., caption=''):
    """Corta para outro ponto do mapa."""
    vale.arrive(g, vale.point(*at))
    g.hour, g.friend, g.region_until = hour, None, 0
    g.message = ''
    g.veil = .4
    for _ in range(20):
        g.step(1 / FPS, V())


def talk(rec, g, caption, picks=(), read=2.7):
    """Enter, lê cada fala e escolhe."""
    g.keydown(p.K_RETURN)
    assert g.tale, caption
    picks = list(picks)
    while g.tale:
        t = g.tale
        rec.run(g, caption, 3.2 if t.prize else read + (.8 if t.deciding else 0))
        g.keydown(p.K_1 + (picks.pop(0) if picks else 0) if t.deciding else p.K_RETURN)
    rec.run(g, caption, .8)


def meet(rec, g, caption, who):
    """Anda até o morador, que também faz a própria ronda."""
    for _ in range(FPS * 12):
        way = g.residents[who][1] - g.pos
        if way.length() < 72:
            break
        rec.run(g, caption, 1 / FPS, way.normalize())
    assert vale.near(g) == who, (who, vale.near(g))


def upto(g, key, n, *flags):
    q = stories.BY_KEY[key]
    g.progress.cleared |= {stories.mark(q, i) for i in range(n)} | {stories.mark(q, f) for f in flags}
    return q


def main():
    with Recorder(PREVIEWS_DIR / 'historias.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 18, 'pikachu', 'pidgeotto'))
        g.progress.lesson = None
        g.progress.pack[stories.BERRY] = 5
        a = 'O balão dourado mostra quem tem uma história para contar'
        place(rec, g, (44.6, -10.2))
        rec.run(g, a, 1)
        meet(rec, g, a, 'scout')
        talk(rec, g, a)
        a = 'Procure as pistas: a seta leva até o lugar'
        place(rec, g, (43.5, -24.6))
        rec.walk(g, a, (43.4, -26.6))
        talk(rec, g, a)
        a = 'O Caterpie está com medo: você escolhe como chegar perto'
        upto(g, 'caterpie', 3)
        g.trip = None
        place(rec, g, (24.6, -36.4))
        rec.walk(g, a, (24, -37.6))
        talk(rec, g, a, (0,))
        a = 'Ele passa a seguir os passos do Kaio'
        rec.walk(g, a, (24.6, -36.2), (28.5, -36.1))
        place(rec, g, (43.8, -17.6))
        meet(rec, g, a, 'scout')
        talk(rec, g, 'De volta para casa, com prêmio')
        rec.run(g, 'Depois da história, o Caterpie fica morando ali', 3)

        upto(g, 'encomenda', 1)
        place(rec, g, (37.4, -14.4))
        meet(rec, g, 'Outras histórias pedem uma decisão', 'gardener')
        talk(rec, g, 'O que você responde muda as falas e o prêmio', (0,), 2.5)

        upto(g, 'cancao', 3)
        a = 'Algumas só acontecem à noite'
        place(rec, g, (34.6, 125.6), 21.)
        rec.walk(g, a, (33.9, 126.2), (33.8, 127.4), (33.3, 127.5))
        talk(rec, g, a, (1,), 3)
        g.message, g.trip = '', None
        rec.run(g, 'O Lapras do cais volta todas as noites', 3)

        a = 'Tudo fica anotado em Objetivos, na aba Histórias'
        goals.show(g)
        goals.turn(g, 1)
        rec.run(g, a, 2.4)
        for k in (p.K_DOWN, p.K_DOWN, p.K_DOWN):
            g.keydown(k)
            rec.run(g, a, 1.1)


if __name__ == '__main__':
    main()
