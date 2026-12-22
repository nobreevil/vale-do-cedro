"""Prévia do acabamento: fogo, móveis virados para a sala, sombras no chão e emendas do terreno."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from limpeza_demo import enter, visit
from treinadores_demo import team
from vale.paths import PREVIEWS_DIR


def main():
    with Recorder(PREVIEWS_DIR / 'acabamento.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 16, 'pikachu'))
        g.hidden = True
        for key, text, seconds in (
            ('vr_forge', 'Forno pintado, com fogo em movimento. Máquinas apoiadas no chão.', 5),
            ('tailor', 'Sofá virado para a sala, estantes na parede, tapete novo.', 4),
            ('inn', 'Pousada de Pallet, com lareira de pedra.', 4),
            ('vr_inn', 'Pousada de Viridian', 3), ('baker', 'Padaria', 3), ('archive', 'Arquivo', 2.5),
            ('school', 'Escola', 2.5), ('net', 'Casa do pescador', 2.5), ('vr_shop', 'Poké Mart', 3),
            ('home', 'O fogo da casa do Kaio também se mexe.', 3),
        ):
            enter(g, key)
            rec.run(g, text, seconds)
            g.room = ''
        for x, y, text in (
            (22.5, 15, 'Na rua: mural e jardineira saíram de dentro da parede do Mart.'),
            (46, -65.7, 'Rota 3: sombras coladas na base e paredão fechando o norte.'),
            (56.5, -64.5, 'A emenda reta entre grama e rocha sumiu.'),
            (34, -13, 'Viridian: sem trilha terminando nas costas dos prédios.'),
            (77.5, -41.5, 'Monte Lua: vagão novo, assentado no trilho.'),
        ):
            visit(g, x, y)
            rec.run(g, text, 4)


if __name__ == '__main__':
    main()
