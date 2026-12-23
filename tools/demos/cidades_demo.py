"""Prévia de Pallet, Pewter e do Acampamento do Sopé modernos: ruas, orla, interiores e noite.

Uso: python tools/demos/cidades_demo.py [parte de 0 a 3]    sem argumento grava tudo em previews/cidades-modernas.mp4
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from limpeza_demo import enter, visit
from treinadores_demo import team
from vale.game import V
from vale.paths import PREVIEWS_DIR


def pallet(rec, g):
    visit(g, 16, 12.6)
    rec.run(g, 'Pallet moderna: a praça com o chafariz', 1.4)
    visit(g, 10, 16)
    rec.walk(g, 'A rua principal, com as fachadas novas', (4, 16), (-3, 16), (-9.5, 16))
    visit(g, -8.6, 7.4)
    rec.run(g, 'Usina de vento: as pás giram', 2.4)
    visit(g, -3, 22.6)
    rec.walk(g, 'Segunda rua: padaria e farmácia', (2, 23), (6, 23))
    visit(g, -15, 22.4)
    rec.run(g, 'O farol e a escola', 2)
    visit(g, -4, 30.5)
    rec.walk(g, 'Orla: pesca, armazém, central de expedições e a lancha', (1.5, 31), (9.0, 31), (9.0, 34.4))
    rec.run(g, 'Orla: pesca, armazém, central de expedições e a lancha', 1.2)


def pewter(rec, g):
    visit(g, 12, -53)
    rec.walk(g, 'Pewter moderna: praça com anéis de luz', (12, -57), (12, -61))
    rec.run(g, 'Pewter moderna: praça com anéis de luz', 1)
    visit(g, 12, -64)
    rec.run(g, 'Museu de Ciências', 2)
    visit(g, 17.5, -63.2)
    rec.walk(g, 'Ginásio de Pewter', (20, -63.4))
    rec.run(g, 'Ginásio de Pewter', 1.2)
    visit(g, 4, -63.8)
    rec.run(g, 'Oficina de mineração', 1.8)
    visit(g, 47.4, -66)
    rec.run(g, 'Acampamento do Sopé: o trailer do mascate', 2)


def inside(rec, g):
    for key, text in (('home', 'Por dentro: casa do Kaio'), ('lab', 'Laboratório'), ('mill', 'Usina'), ('baker', 'Padaria'), ('tailor', 'Ateliê'),
                      ('net', 'Loja de pesca'), ('guild', 'Central de expedições'), ('herbs', 'Farmácia'), ('pw_museum', 'Museu'), ('pw_mason', 'Oficina de mineração')):
        enter(g, key)
        rec.run(g, text, 1.7, V(0, -1))
        g.room = None


def night(rec, g):
    for at, text, *path in (((16, 13), 'De noite em Pallet'), ((-3, 16), 'De noite em Pallet', (-9, 16)), ((-16, 21), 'O farol gira a luz sobre a vila'),
                            ((3, 22.8), 'De noite em Pallet'), ((12, -58), 'De noite em Pewter', (12, -61.4)), ((18.5, -63), 'De noite em Pewter'), ((47.4, -66), 'De noite no acampamento')):
        visit(g, *at)
        g.hour = 21
        rec.run(g, text, 2.6 if 'farol' in text else 1.2)
        if path:
            rec.walk(g, text, *path)


def main():
    part = int(sys.argv[1]) if sys.argv[1:] else None
    name = 'cidades-modernas.mp4' if part is None else f'cidades-{part}.mp4'
    with Recorder(PREVIEWS_DIR / name) as rec, tempfile.TemporaryDirectory():
        for i, scene in enumerate((pallet, pewter, inside, night)):
            if part in (None, i):
                g = rec.game(team(rec.tmp / f'{i}.json', 'squirtle', 16, 'pikachu'))
                g.hidden = True
                scene(rec, g)


if __name__ == '__main__':
    main()
