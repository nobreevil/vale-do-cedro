"""Prévia da água nova e de quem passa atrás de árvores e telhados."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from treinadores_demo import team
from vale.game import V
from vale.gameplay.field import BANKS
from vale.paths import PREVIEWS_DIR
from vale.world import vale


def visit(g, x, y, hour, rain=0):
    g.field.mode = None
    vale.arrive(g, vale.point(x, y))
    g.hour = hour
    g.weather.transition('Chuva' if rain else 'Limpo', .1)
    g.region_until = g.expire = 0


def main():
    with Recorder(PREVIEWS_DIR / 'agua-e-transparencia.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        g.hidden = True
        for x, y, hour, rain, seconds, text in (
            (9, 34, 11, 0, 9, 'Ondas chegam na praia, molham a areia e recuam.'),
            (31.5, 16, 11, 0, 7, 'O raso mostra o fundo. Ponte e barco refletem na água.'),
        ):
            visit(g, x, y, hour, rain)
            rec.run(g, text, seconds)
        bank, wet = min(BANKS, key=lambda q: q[0].distance_to(vale.point(33, 22)))
        visit(g, 33, 22, 11)
        vale.arrive(g, bank)
        g.region_until = 0
        g.field.begin('Surf')
        assert g.field.casting == 'Surf' or g.field.mode == 'Surf', g.note
        rec.run(g, 'Surfando no rio, com reflexo embaixo.', 2)
        for d, seconds in ((V(-1, 0), 1), (V(0, 1), 2.4), (V(), 1.5)):
            rec.run(g, 'Surfando no rio, com reflexo embaixo.', seconds, d)
        visit(g, 31.5, 16, 15, 1)
        rec.run(g, 'Na chuva, os pingos abrem anéis.', 7)
        visit(g, 31.5, 16, 21.5)
        rec.run(g, 'À noite a água escurece com o cenário.', 6)
        visit(g, 84, -54, 11)
        rec.run(g, 'O lago do Monte Lua tem água própria, parada e fria.', 6)
        W = vale.world()
        x, y, i, w = vale.BUILDINGS['vr_care']
        top = y - vale.sprite(i, w).get_height() / 64 + .75
        row = next(top - k / 10 for k in range(12)
                   if all(W.free(vale.point(x + d / 4, top - k / 10)) for d in range(-13, 12)))
        visit(g, x - 3.1, row, 11)
        text = 'Atrás do telhado, o Centro continua inteiro e o Kaio aparece.'
        rec.walk(g, text, (x + 2.6, row), (x, row))
        rec.run(g, text, 3)


if __name__ == '__main__':
    main()
