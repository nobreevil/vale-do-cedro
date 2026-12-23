"""Pallet, Pewter e acampamento modernos: recorta os desenhos do usuário para `assets/maps/vale/cidades`.

Uso: python tools/art/bake_cidades.py PASTA_COM_OS_13_DESENHOS
Mesmo recorte de Viridian (bake_viridian.py). As folhas trazem dois prédios lado
a lado ou oito peças em duas linhas. A turbina sai em duas partes, torre e pás,
para o jogo girar as pás do próprio desenho. Não edite os PNG à mão.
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
    'casa_laboratorio': (2, 1, [(260, 290), (261, 360)]),
    'farmacia_pousada': (2, 1, [(262, 310), (263, 288)]),
    'atelie_padaria': (2, 1, [(264, 306), (265, 306)]),
    'energia_farol': (2, 1, [(266, 262), (267, 208)]),
    'escola_arquivo': (2, 1, [(268, 332), (269, 306)]),
    'pesca_armazem': (2, 1, [(270, 296), (271, 296)]),
    'expedicoes': (1, 1, [(272, 340)]),
    'museu': (1, 1, [(273, 410)]),
    'ginasio': (1, 1, [(274, 400)]),
    'mineracao_barraca': (2, 1, [(275, 330), (276, 262)]),
    'pallet_pecas': (4, 2, [(280, 132), (281, 128), (282, 124), (283, 74), (284, 160), (285, 104), (286, 84), (287, 62)]),
    'pewter_pecas': (4, 2, [(290, 104), (291, 124), (292, 74), (293, 74), (294, 68), (295, 74), (296, 30), (297, 150)]),
    'praca_pewter': (1, 1, [(298, 340)]),
}


# Turbina, em pontos do desenho pronto: contorno de cada pá, centro e raio do cubo, e a caixa atrás dele.
BLADES = [[(92, 0), (112, 0), (188, 197), (209, 264), (184, 273), (171, 243), (142, 208), (90, 20)],
          [(235, 282), (258, 288), (310, 279), (506, 331), (524, 345), (520, 357), (400, 346), (320, 328), (260, 310), (229, 311)],
          [(176, 302), (199, 324), (180, 346), (165, 392), (0, 548), (0, 505), (95, 390), (130, 354)]]
HUB, REACH = (206.5, 295), 320


def split_rotor():
    """Torre sem pás, pás soltas em volta do centro e o cubo que fica por cima."""
    from PIL import ImageDraw
    a = np.asarray(Image.open(OUT / '266.png')).copy()
    h, w = a.shape[:2]
    im = Image.new('L', (w, h))
    for q in BLADES:
        ImageDraw.Draw(im).polygon(q, fill=255)
    blade = np.asarray(im) > 0
    y, x = np.mgrid[:h, :w]
    r = np.hypot(x - HUB[0], y - HUB[1])
    hub = r < 34
    box = (x > 168) & (x < 249) & (y > 239) & (y < 332)      # caixa do gerador, atrás das pás
    tower = a.copy()
    hole = blade | hub
    wide = nd.binary_dilation(hole, iterations=4)
    tower[wide & ~box & (y < 560) & ((x < 187) | (x > 249) | (y < 239))] = 0
    k = nd.distance_transform_edt(wide | (a[..., 3] < 200), return_distances=False, return_indices=True)
    fill = np.stack([nd.gaussian_filter(a[k[0], k[1]][..., c].astype(float), 3) for c in range(3)], -1)
    # A caixa é simétrica: o que a pá escondia de um lado vem do outro.
    twin = np.clip(2 * 208 - x, 0, w - 1)
    other, clear = a[y, twin], ~wide[y, twin]
    gap = nd.binary_dilation(hole, iterations=2) & box
    tower[gap & clear] = other[gap & clear]
    rest = gap & ~clear
    tower[rest] = np.dstack([fill, np.full((h, w), 255.)])[rest].astype(np.uint8)
    Image.fromarray(tower).save(OUT / '266-torre.png', optimize=True)
    pas = np.zeros((2 * REACH, 2 * REACH, 4), np.uint8)
    part = a.copy()
    part[~blade] = 0
    x0, y0 = REACH - round(HUB[0]), REACH - round(HUB[1])
    pas[y0:y0 + 560, x0:x0 + w] = part[:560]
    Image.fromarray(pas).save(OUT / '266-pas.png', optimize=True)
    part = a.copy()
    part[..., 3] = (part[..., 3] * np.clip(33.5 - r, 0, 1)).astype(np.uint8)
    c = round(HUB[0]), round(HUB[1])
    Image.fromarray(part[c[1] - 40:c[1] + 40, c[0] - 40:c[0] + 40]).save(OUT / '266-cubo.png', optimize=True)


def main(folder):
    base.OUT = OUT
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (cols, rows, items) in SHEETS.items():
        clean, alpha = base.cutout(np.asarray(Image.open(folder / f'{name}.png').convert('RGB')))
        if name == 'pallet_pecas':      # o para-brisa da lancha refletiu o fundo da folha
            r, g, b = np.moveaxis(clean[1000:, :620], -1, 0)
            tint = (np.minimum(r, b) > g + 8) & (b > 90) & (b > r)
            clean[1000:, :620][tint] = np.stack([g * .9, g * 1.04, np.minimum(255, g * 1.14)], -1)[tint]
        if cols * rows == 1:
            base.save(clean, alpha, *items[0])
            continue
        marks, n = nd.label(nd.binary_dilation(alpha > .2, iterations=6))
        middle = nd.center_of_mass(marks > 0, marks, range(1, n + 1))
        h, w = alpha.shape
        for k, (index, width) in enumerate(items):
            mine = [i + 1 for i, (y, x) in enumerate(middle) if int(x * cols / w) == k % cols and int(y * rows / h) == k // cols]
            base.save(clean, alpha * np.isin(marks, mine), index, width)
    split_rotor()


if __name__ == '__main__':
    main(Path(sys.argv[1]))
