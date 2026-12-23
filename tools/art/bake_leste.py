"""Cerulean, Casa do Bill e Vermilion: recorta os desenhos do usuário para `assets/maps/vale/cidades`.

Uso: python tools/art/bake_leste.py PASTA_COM_OS_14_DESENHOS
Mesmo recorte de Viridian (bake_viridian.py). Cada folha traz um desenho, dois lado a
lado ou oito em duas linhas. Não edite os PNG à mão.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import bake_viridian as base

OUT = base.ROOT / 'assets/maps/vale/cidades'
# arquivo: (colunas, linhas, [(número, largura em unidades do jogo)])
SHEETS = {
    'ginasio_cerulean': (1, 1, [(300, 400)]),
    'bicicletas_flores': (2, 1, [(301, 292), (302, 300)]),
    'casas_cerulean': (2, 1, [(303, 282), (304, 280)]),
    'aquario_estacao': (2, 1, [(305, 320), (306, 350)]),
    'casa_bill': (1, 1, [(307, 420)]),
    'cerulean_pecas': (4, 2, [(310, 138), (311, 156), (312, 128), (313, 84), (314, 104), (315, 132), (316, 60), (317, 26)]),
    'ponte_praca_cerulean': (1, 2, [(318, 768), (319, 350)]),
    'ginasio_vermilion': (1, 1, [(320, 410)]),
    'clube_mercado': (2, 1, [(321, 288), (322, 300)]),
    'casas_vermilion': (2, 1, [(323, 284), (324, 282)]),
    'terminal_navio_diglett': (2, 1, [(325, 330), (326, 296)]),
    'navio': (1, 1, [(327, 1090)]),
    'vermilion_pecas': (4, 2, [(330, 150), (331, 130), (332, 128), (333, 78), (334, 84), (335, 92), (336, 64), (337, 46)]),
    'praca_vermilion': (1, 1, [(338, 350)]),
}


def spark(rgb, alpha):
    """O halo dos raios no alto das bobinas pegou o fundo da folha: volta ao amarelo da luz."""
    top = np.s_[:760]
    r, g, b = (rgb[top][..., i] for i in range(3))
    pink = (np.minimum(r, b) > g * .82) & (r > 150) & (r > b * .92) & (abs(r - g) + abs(g - b) > 26) & (b > 70) & (alpha[top] > 0)
    y, x = np.mgrid[:760, :rgb.shape[1]]
    pink &= (x < 400) | (x > 1640)
    pink &= y < 700
    rgb[top][pink] = np.stack([np.full(r.shape, 255.), 190 + g * .2, 70 + g * .3], -1)[pink]


def main(folder, only=()):
    base.OUT = OUT
    for name, (cols, rows, items) in SHEETS.items():
        if only and name not in only:
            continue
        clean, alpha = base.cutout(np.asarray(Image.open(folder / f'{name}.png').convert('RGB')))
        # O gerador deixou um fio claro na beira de algumas folhas.
        for edge in (np.s_[:8], np.s_[-8:], np.s_[:, :8], np.s_[:, -8:]):
            alpha[edge] = 0
        if name == 'ginasio_vermilion':
            spark(clean, alpha)
        if cols * rows == 1:
            base.save(clean, alpha, *items[0])
            continue
        marks, n = nd.label(nd.binary_dilation(alpha > .2, iterations=6))
        middle = nd.center_of_mass(marks > 0, marks, range(1, n + 1))
        h, w = alpha.shape
        for k, (index, width) in enumerate(items):
            mine = [i + 1 for i, (y, x) in enumerate(middle) if int(x * cols / w) == k % cols and int(y * rows / h) == k // cols]
            base.save(clean, alpha * np.isin(marks, mine), index, width)


if __name__ == '__main__':
    main(Path(sys.argv[1]), sys.argv[2:])
