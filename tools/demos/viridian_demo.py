"""Prévia da Viridian moderna, a cidade de amostra: ruas, fachadas, interiores, noite e a caça ao lado.

Uso: python tools/demos/viridian_demo.py [parte de 0 a 2]    sem argumento grava tudo em previews/viridian-moderna.mp4
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from caca_demo import fight, hunt
from gravador import Recorder
from limpeza_demo import enter, visit
from treinadores_demo import team
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.world import vale


def streets(rec, g):
    g.hidden = True
    visit(g, 43, -2.6)
    rec.walk(g, 'Viridian moderna: calçada, placas, postes e cercas vivas', (43, -6), (43, -10.5))
    rec.walk(g, 'A praça com a Pokébola no centro da cidade', (43, -14), (43, -16))
    rec.run(g, 'A praça com a Pokébola no centro da cidade', 1.2)
    rec.walk(g, 'Posto da patrulha e Oficina de Pokébolas', (39, -16), (33.5, -16))
    rec.run(g, 'Posto da patrulha e Oficina de Pokébolas', 1.4)
    visit(g, 45, -16)
    rec.walk(g, 'Dojo da Folha e Casa do Mel', (48, -16), (53.6, -16))
    rec.run(g, 'Dojo da Folha e Casa do Mel', 1.4)
    visit(g, 53, -7)
    rec.run(g, 'Viveiro com a estufa', 2.2)
    visit(g, 33.5, -7.2)
    rec.run(g, 'Hotel de Viridian', 2.4)


def inside(rec, g):
    g.hidden = True
    for key, text in (('vr_guard', 'Por dentro: Posto da patrulha'), ('vr_forge', 'Oficina de Pokébolas'), ('vr_dojo', 'Dojo da Folha'),
                      ('vr_bees', 'Casa do Mel'), ('vr_inn', 'Hotel'), ('vr_garden', 'Viveiro')):
        enter(g, key)
        rec.run(g, text, .5)
        rec.run(g, text, 1.7, V(0, -1))
        g.room = None
    visit(g, 43, -14.6)
    g.hour = 21
    rec.run(g, 'De noite: postes, letreiros, painéis e janelas acesos', 1.5)
    rec.walk(g, 'De noite: postes, letreiros, painéis e janelas acesos', (47, -16), (52.5, -16))
    visit(g, 35.5, -7)
    g.hour = 21
    rec.run(g, 'De noite: postes, letreiros, painéis e janelas acesos', 2.4)


def forest(rec, tmp):
    g = hunt(rec, tmp, 'charmander', 14, 'r2_moita', off=(-60, 90))
    fight(rec, g, 'Na mata ao lado, árvores mais finas e espaçadas: o alvo fica à vista', 11, luck=[True, True, False, True])


def main():
    part = int(sys.argv[1]) if sys.argv[1:] else None
    name = 'viridian-moderna.mp4' if part is None else f'viridian-{part}.mp4'
    with Recorder(PREVIEWS_DIR / name) as rec, tempfile.TemporaryDirectory() as tmp:
        for i, scene in enumerate((streets, inside)):
            if part in (None, i):
                scene(rec, rec.game(team(rec.tmp / f'{i}.json', 'squirtle', 16, 'pikachu')))
        if part in (None, 2):
            forest(rec, tmp)


if __name__ == '__main__':
    main()
