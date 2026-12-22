"""Prévia da limpeza visual: praça, serra, minimapa, pousada e interiores novos."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from treinadores_demo import team
from vale.game import p, V
from vale.paths import PREVIEWS_DIR
from vale.world import vale


def visit(g, x, y):
    vale.arrive(g, vale.point(x, y))
    g.hour = 11
    g.region_until = g.expire = 0


def enter(g, key):
    vale.arrive(g, vale.door(key))
    g.hour = 11
    g.keydown(p.K_RETURN)
    assert g.room == key, (key, g.room)
    g.region_until = g.expire = 0


def main():
    with Recorder(PREVIEWS_DIR / 'limpeza-visual.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        visit(g, 16, 18)
        rec.walk(g, 'Praça de Pallet calçada pedra por pedra. Minimapa com o cenário real.', (16, 17), (13.5, 16), (10, 16))
        visit(g, 8, 31)
        rec.run(g, 'Na costa, só plantas de praia. Sem pinheiros entre as palmeiras.', 4)
        g.hidden = True
        visit(g, 12, -46)
        rec.walk(g, 'Encosta da Rota 2 sem a mesma pedra repetida em fileira.', (12, -50))
        visit(g, 12, -70)
        rec.run(g, 'Atrás de Pewter, uma serra em degraus no lugar das pedras iguais.', 4)
        x, y, *_ = vale.BUILDINGS['vr_inn']
        visit(g, x, y + 1.6)
        rec.run(g, 'A taverna virou pousada, com placa nova.', 4)
        for key, text in (
            ('vr_shop', 'O Poké Mart ficou moderno também por dentro.'),
            ('vr_forge', 'A forja de espadas virou oficina de Pokébolas.'),
            ('tailor', 'Em Pallet, cada prédio ganhou sala própria: ateliê'),
            ('baker', 'Padaria'), ('school', 'Escola de treinadores'), ('archive', 'Arquivo'),
            ('beacon', 'Farol'), ('net', 'Casa do pescador'), ('guild', 'Casa das expedições'),
            ('inn', 'Pousada de Pallet'), ('vr_inn', 'Pousada de Viridian, agora diferente da de Pallet'),
        ):
            enter(g, key)
            rec.run(g, text, 1.2, V(0, -1))
            rec.run(g, text, 2)
            g.room = ''


if __name__ == '__main__':
    main()
