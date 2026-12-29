"""Leste de Kanto: Rota 4, Cerulean, rotas 24 e 25, rotas 5 e 6, Vermilion e o porto.

Coordenadas em casas do Vale, da linha 48 em diante. O gerador do terreno
(`east_side` em tools/world/vale_land.py) e o jogo leem os mesmos traçados. As duas
terras se ligam pelo Monte Lua e pela Caverna de Diglett (passagens em depths.py).
"""
from functools import lru_cache

import numpy as np

from vale.world import east_rooms

TOP = 48                # daqui para baixo é o leste
WEST, EAST, BOTTOM = -16, 79, 143
RIVER = 52              # meio do rio, em x
QUAY = (8.6, 44.4, 123.8, 127.7)       # cais de pedra: esquerda, direita, topo, beira
MOLHES = ((12.5, 131.9, 1.05, 4.9), (21.4, 136.3, 9.95, 1.05))      # píeres: centro e meias medidas
BRIDGE = (52, 58, 6.05, .86)           # Ponte Nugget: centro e meias medidas do tabuleiro
SHIP = (22.9, 135.2, 327, 1090)
DECK = 104 / 235        # altura do tabuleiro no desenho da ponte
BOATS = ((33.7, 82.6), (38.3, 81.3))   # pedalinhos Lapras

# Calçadas: raio e pontos, como em vale_land.PAVING.
STREETS = [
    (1.2, (10, 66), (46.2, 66)), (1.2, (26, 60), (26, 84)), (2.95, (26, 66), (26, 66)),
    (1.02, (10.4, 76), (39, 76)), (1.0, (46.1, 66), (46.1, 58)), (.95, (45.6, 58), (47, 58)),
    (.9, (30.6, 78.4), (30.6, 83.4)), (.9, (30.6, 76), (30.6, 79)),
    (1.2, (9, 115), (47.6, 115)), (1.25, (26, 107.6), (26, 126)), (3.0, (26, 119.8), (26, 119.8)),
]
TRAILS = [
    (.95, (-11, 63.2), (-11, 65), (-8.6, 67.6), (-3, 69), (2, 68.4), (6, 66.6), (10.4, 66)),
    (.7, (2, 68.4), (2.4, 64), (1.6, 61), (-1.6, 59.6)),
    (.9, (57, 58), (60, 58.6), (64, 60.4), (68, 61.6), (72, 61.4)),
    (.7, (71.4, 61.6), (71.4, 60)),
    (.7, (64, 60.4), (64.6, 64), (66, 67)),
    (1.0, (26, 84), (25.4, 88), (22.4, 92), (24, 95.4), (27.4, 97.6), (28.6, 101), (26.4, 104.6), (26, 108)),
    (.85, (25, 96), (31, 95.6), (46, 96)),
    (.7, (15, 77), (15, 80.6), (18, 82)),
]
LAKES = [(2.5, (34.6, 82), (38, 81.8)), (1.7, (18.6, 104.4), (19.8, 104))]
LEDGE = ((-6.5, 62.6), (-3, 62.2), (0, 62.5), (3, 62.1), (6, 62.4), (9.4, 62.1))
CLIMB = 2.05
MOUTH = (-11, 62.4)                    # boca leste do Monte Lua
BURROW = (47, 113.2)                   # Caverna de Diglett em Vermilion
OPEN = [(-14, 62, 24, 15), (-6, 57, 16, 6), (9, 54, 38, 33), (43, 56, 34, 5), (57, 54, 21, 21),
        (15, 85, 23, 24), (7, 107, 42, 22), (11, 126, 21, 12)]

HUNTS = dict(
    r4_areia=(-7, 73), r4_capim=(3, 73.4), r4_mirante=(5, 60),
    r24_juncos=(61, 69), r25_enseada=(67.6, 71), r25_praia=(74, 69.8),
    r5_prado=(18.6, 89), r5_flores=(33, 90), r5_abra=(18, 97.2),
    r6_riacho=(21.6, 99.6), r6_brejo=(33.4, 103), r6_poca=(22.6, 104.6),
)
# x, y do pé da porta, desenho, largura
BUILDINGS = {
    "ce_aqua": (14, 64, 305, 320),
    "ce_care": (19.9, 64, 92, 330),
    "ce_shop": (31.8, 64, 94, 280),
    "ce_bike": (36.8, 64, 301, 292),
    "ce_water": (42.1, 64, 306, 350),
    "ce_gym": (26, 59.8, 300, 400),
    "ce_house": (14, 74, 303, 282),
    "ce_flora": (19.6, 74, 302, 300),
    "ce_flats": (32, 74, 304, 280),
    "bill": (71.4, 60, 307, 420),
    "ve_fans": (13.4, 113, 321, 288),
    "ve_hotel": (19.2, 113, 324, 282),
    "ve_care": (31.7, 113, 92, 330),
    "ve_shop": (37.2, 113, 94, 280),
    "ve_diglett": (42.4, 113, 326, 296),
    "ve_ferry": (12.6, 122.8, 325, 330),
    "ve_fish": (18.6, 122.8, 322, 300),
    "ve_sailor": (32.2, 122.8, 323, 284),
    "ve_gym": (38.7, 122.8, 320, 410),
}
# Pessoas: posto e texto do Enter. A ronda está em ROUNDS.
SPECIAL = dict(
    ce_out=(112, 74.8, "Voltar a Cerulean"),
    ve_out=(112, 106.8, "Voltar a Vermilion"),
    misty=(112, 57.4, "Falar com Misty"),
    surge=(112, 89.4, "Falar com Lt. Surge"),
    marta=(15.4, 65.8, "Jardineira de Cerulean"),
    zeca=(20.2, 65.8, "Entregador de Cerulean"),
    bento=(16.4, 115.7, "Marinheiro de Vermilion"),
    rosa=(21.2, 115.7, "Moradora de Vermilion"),
    helio=(86, -71.6, "Falar com Hélio"),
    guarda=(35.4, 95.2, "Falar com a guarda"),
    bruna=(59.4, 56.2, "Duelar com Bruna"),
    caue=(66.2, 57.0, "Duelar com Cauê"),
    gil=(70.4, 63.6, "Duelar com Gil"),
    **east_rooms.SPECIAL,
)
ROUNDS = dict(
    misty=((113.6, 57.4), 1.3), surge=((110.4, 89.4), 1.3),
    marta=((17.0, 65.8), 1.4), zeca=((18.5, 65.8), 1.4), bento=((18.0, 115.7), 1.5), rosa=((19.5, 115.7), 1.5),
    helio=((84.4, -71.6), 1.8), guarda=((35.4, 96.7), 2.4),
    bruna=((60.8, 56.2), 1.6), caue=((67.6, 57.0), 1.4), gil=((71.8, 63.6), 1.7),
)
DIALOG = dict(
    marta="Os salgueiros gostam da água do lago. As válvulas da rua ajudam a manter tudo verde.",
    zeca="A ponte a leste leva à Rota 24. O Bill mora no fim do cabo.",
    bento="O S.S. Anne está atracado no píer grande. Sem convite, ninguém sobe.",
    rosa="A caverna a leste da cidade sai na Rota 2. Economiza um dia inteiro de estrada!",
    guarda="A passagem para Saffron foi liberada! Entre pelo portão ao lado para explorar o Sul de Kanto.",
)
GATES = dict(ce_gym=((112, 72.8), "cerulean"), ce_out=("ce_gym", None), ve_gym=((112, 104.8), "vermilion"), ve_out=("ve_gym", None))
HALLS = dict(leader="pewter", misty="cerulean", surge="vermilion")
CITIES = [("Cerulean", "ce_care", "ce_shop"), ("Vermilion", "ve_care", "ve_shop")]
TITLES = dict(
    ce_care="Centro Pokémon de Cerulean", ce_shop="Poké Mart de Cerulean", ce_gym="Ginásio de Cerulean",
    ve_care="Centro Pokémon de Vermilion", ve_shop="Poké Mart de Vermilion", ve_gym="Ginásio de Vermilion",
    **{k: q[0] for k, q in east_rooms.ROOMS.items()},
)


def region(x, y):
    if y >= 107:
        return "Porto de Vermilion" if y >= 124 else "Vermilion"
    if y >= 96:
        return "Rota 6"
    if y >= 85:
        return "Rota 5"
    if x >= 66:
        return "Rota 25"
    if x >= 47:
        return "Rota 24"
    return "Cerulean" if x >= 9 else "Rota 4"


def lip(x):
    return np.interp(x, [q[0] for q in LEDGE], [q[1] for q in LEDGE])


def stands(x, y):
    """Tabuleiro (material 4) sem o guarda-corpo, em casas."""
    cx, cy, rx, ry = BRIDGE
    if y < 70:
        return abs(y - cy) <= ry - .16
    return any(abs(x - u) <= a - .16 and abs(y - v) <= b - .16 for u, v, a, b in MOLHES) or 125 < y < 128
# Ginásios: salão (x0, y0, x1, y1), piscinas e centro da arena.
POOL_HALL = (102.5, 54.5, 121.5, 75.5)
POOLS = ((103.2, 58.2, 107.2, 72), (116.8, 58.2, 120.8, 72))
MISTY = (112, 65.4)
POWER_HALL = (102.5, 86.5, 121.5, 107.5)
SURGE = (112, 97.4)
STRIP = 1.35            # largura de cada faixa de cobre, em casas

# ----- mobília das ruas -----------------------------------------------------
CERULEAN = [
    (26, 67.85, 319, 350),
    # Largo do ginásio: chafarizes, balizas de luz e bancos.
    (23.72, 63.0, 310, 134), (28.28, 63.0, 310, 134),
    (24.35, 60.6, 316, 58), (27.65, 60.6, 316, 58), (24.55, 64.4, 317, 28), (27.45, 64.4, 317, 28),
    (22.85, 64.75, 317, 28), (29.15, 64.75, 317, 28), (22.85, 67.75, 317, 28), (29.15, 67.75, 317, 28),
    (21.65, 67.75, 238, 88), (30.4, 67.75, 238, 88),
    # Rua principal.
    (10.2, 64.55, 236, 46), (16.95, 64.5, 237, 84), (34.35, 64.65, 314, 104), (39.3, 64.5, 237, 84), (45.2, 64.45, 236, 46),
    (29.3, 63.95, 240, 56), (11.7, 64.5, 316, 58), (16.25, 64.55, 316, 58), (33.3, 64.45, 242, 56), (18.05, 64.55, 239, 52),
    (11.4, 67.7, 246, 92), (13.0, 67.7, 246, 92), (14.7, 67.7, 238, 88), (16.4, 67.7, 244, 82), (18.1, 67.7, 246, 92), (19.9, 67.7, 244, 82),
    (34.9, 67.7, 246, 92), (36.6, 67.7, 238, 88), (38.4, 67.7, 246, 92), (40.2, 67.7, 244, 82), (42.0, 67.7, 246, 92), (43.7, 67.7, 236, 46), (9.6, 67.65, 236, 46),
    (10.6, 71.2, 312, 128), (17.0, 70.3, 311, 150), (23.3, 71.9, 312, 128), (28.7, 71.6, 311, 156), (35.9, 71.0, 312, 132), (39.4, 71.9, 311, 156), (43.0, 71.2, 312, 128),
    (22.6, 73.3, 313, 84), (24.1, 73.6, 313, 78), (28.3, 73.7, 313, 84), (37.4, 73.6, 313, 80),
    # Segunda rua e o jardim.
    (10.6, 74.7, 236, 46), (16.75, 74.7, 237, 84), (23.6, 74.75, 236, 46), (29.1, 74.7, 236, 46), (35.0, 74.75, 237, 84), (39.6, 74.75, 236, 46),
    (11.4, 74.65, 313, 70), (17.4, 74.95, 243, 88), (36.4, 74.7, 238, 88), (38.2, 74.7, 244, 82), (34.4, 74.65, 239, 52),
    (12.2, 77.6, 246, 92), (17.0, 77.6, 238, 88), (19.0, 77.6, 246, 92), (21.0, 77.6, 246, 92), (22.7, 77.55, 236, 46), (33.4, 77.6, 246, 92), (35.4, 77.6, 238, 88), (37.4, 77.6, 246, 92),
    (12.4, 80.4, 312, 132), (21.6, 80.1, 312, 128), (14.0, 84.4, 312, 134), (22.4, 84.6, 311, 154), (11.0, 83.2, 311, 150),
    (18.4, 81.0, 238, 88), (16.6, 83.3, 313, 84), (19.8, 83.4, 313, 78), (20.0, 81.1, 316, 58),
    # Lago dos pedalinhos.
    (32.3, 79.1, 317, 28), (29.4, 79.6, 238, 88), (29.4, 82.8, 238, 88), (29.35, 81.2, 236, 46), (41.9, 79.4, 311, 160), (42.6, 84.4, 311, 154), (31.4, 86.0, 311, 156),
    (37.0, 85.6, 313, 80), (38.6, 85.7, 313, 84), (35.2, 85.8, 77, 50), (40.6, 78.3, 312, 128),
    # Cabeceira da ponte.
    (44.65, 57.0, 317, 28), (44.65, 59.35, 317, 28), (44.9, 61.6, 236, 46), (43.9, 60.5, 311, 150),
]
VERMILION = [
    (26, 122.15, 338, 350),
    (22.85, 118.2, 237, 84), (29.15, 118.2, 237, 84), (22.85, 121.9, 237, 84), (29.15, 121.9, 237, 84),
    (22.4, 119.9, 238, 88), (29.6, 119.9, 238, 88),
    # Rua de cima.
    (9.4, 113.55, 236, 46), (16.3, 113.5, 237, 84), (22.4, 113.6, 236, 46), (28.4, 113.6, 236, 46), (34.65, 113.5, 239, 52), (40.1, 113.5, 237, 84), (45.6, 116.7, 236, 46),
    (24.1, 113.55, 246, 92), (27.9, 111.7, 332, 128), (23.4, 111.4, 332, 132), (15.6, 113.6, 316, 58), (11.2, 113.55, 316, 58), (38.95, 113.45, 242, 56), (21.5, 113.55, 316, 58),
    (10.2, 116.75, 246, 92), (12.0, 116.75, 244, 82), (13.7, 116.75, 246, 92), (15.5, 116.75, 238, 88), (17.4, 116.75, 246, 92), (19.2, 116.75, 244, 82), (21.0, 116.75, 246, 92),
    (30.9, 116.75, 246, 92), (32.7, 116.75, 238, 88), (34.4, 116.75, 239, 52), (42.9, 116.75, 246, 92), (44.4, 116.75, 244, 82),
    (22.45, 116.8, 240, 56),
    (9.2, 119.4, 331, 124), (15.75, 120.3, 331, 118), (21.6, 119.0, 331, 126), (30.1, 118.3, 331, 120), (34.9, 119.2, 331, 116), (43.6, 119.6, 331, 126), (45.4, 121.8, 332, 128),
    (43.0, 122.2, 333, 78), (44.1, 122.6, 333, 72), (22.2, 122.6, 333, 74), (9.4, 122.4, 333, 72), (35.1, 122.75, 336, 62),
    # Cais: âncora, guindastes, contêineres e postes de amarração.
    (23.35, 125.5, 335, 92), (21.7, 123.7, 236, 46), (28.7, 123.7, 236, 46), (34.6, 124.0, 236, 46), (16.0, 123.7, 239, 52),
    (35.4, 127.2, 330, 150), (29.3, 127.2, 330, 150), (41.4, 127.2, 334, 84), (42.8, 127.2, 334, 84), (43.6, 126.0, 334, 84), (32.1, 127.1, 286, 80), (33.2, 127.3, 286, 70),
    (20.6, 126.9, 286, 74), (10.2, 127.3, 337, 46), (15.6, 127.3, 337, 46), (18.4, 127.3, 337, 46), (22.0, 127.3, 337, 46), (26.0, 127.3, 337, 46), (38.4, 127.3, 337, 46),
    (13.35, 128.6, 337, 42), (13.35, 132.4, 337, 42), (12.0, 137.0, 337, 42), (18.0, 137.0, 337, 42), (22.0, 137.0, 337, 42), (28.0, 137.0, 337, 42), (30.9, 136.2, 337, 42),
    # Praias dos dois lados.
    (6.9, 126.4, 331, 124), (46.6, 125.2, 331, 122), (47.9, 123.4, 331, 116),
]
# Volumes que barram o passo: largura e fundura, como vale.STREET.
SOLID = {310: (124, 60), 314: (98, 20), 316: (34, 14), 317: (20, 12), 330: (118, 34), 334: (80, 46), 335: (84, 28), 336: (58, 24), 337: (30, 14)}


def mouth(x, y):
    """Boca de gruta na rocha, com pedras afastadas da passagem."""
    from vale.world import route3
    u, v = route3.MOUTH
    rocks = [q for q in route3.DECOR if abs(q[0] - u) < 3.7 and -4 < q[1] - v < 1 and q[2] in (200, -200, 81, -81, 130, 80, -80)]
    # Em Vermilion o Centro da Caverna fica logo a oeste: ali não cabe a pedra solta desse lado.
    return [(q[0] - u + x, q[1] - v + y, *q[2:]) for q in rocks if not (x == BURROW[0] and abs(q[2]) == 81 and q[0] < u)]


ROUTES = [
    *mouth(*MOUTH), *mouth(BURROW[0], BURROW[1]),
    # Rota 4
    (-9.4, 66.2, 86, 60, 18, 17), (8.9, 64.75, 236, 46), (8.7, 67.6, 236, 46), (3.9, 66.3, 81, 88, 28), (-5.4, 66.6, 80, 84, 28), (-4.8, 71.2, 81, 96, 30), (6.6, 70.2, 80, 88, 28),
    (-12.2, 71.6, 73, 120, 26, 34), (-1.8, 64.6, 73, 124, 26, 34), (5.6, 64.4, 254, 104, 24, 30), (8.2, 71.9, 254, 110, 24, 30), (6.8, 59.9, 238, 88, 20, 60), (4.2, 58.6, 73, 118, 26, 34),
    # Rotas 24 e 25
    (62.4, 60.9, 86, 60, 18, 17), (58.6, 61.4, 312, 128, 22, 30), (76.4, 66.4, 312, 128, 22, 30), (62.6, 65.2, 311, 156, 22, 30),
    (75.4, 61.6, 317, 28, 12, 20), (69.0, 60.35, 317, 28, 12, 20), (69.2, 62.9, 246, 92, 22, 88), (74.6, 62.9, 246, 92, 22, 88), (76.6, 58.9, 331, 118, 22, 30),
    # Rotas 5 e 6
    (27.6, 86.0, 236, 46), (24.4, 86.2, 246, 92, 22, 88), (28.6, 91.8, 311, 150, 22, 30), (21.2, 94.8, 253, 124, 22, 30), (29.8, 93.9, 86, 60, 18, 17), (30.4, 99.6, 250, 124, 22, 30), (24.0, 99.4, 251, 120, 22, 30),
    (24.2, 107.0, 236, 46), (28.2, 107.2, 332, 128, 22, 30), (23.0, 105.9, 332, 124, 22, 30),
    (35.6, 94.2, 236, 46), (35.6, 97.9, 236, 46), (36.7, 94.3, 246, 92, 22, 88), (36.7, 97.9, 246, 92, 22, 88), (36.9, 95.6, 245, 90, 14, 84), (36.9, 96.5, 245, 90, 14, 84),
]


def decor():
    out = []
    for q in (*CERULEAN, *VERMILION, *ROUTES):
        x, y, i, w = q[:4]
        if len(q) > 4:
            out.append(q)
        elif i in SOLID:
            a, b = SOLID[i]
            out.append((*q, b, a))
        else:
            out.append(q)
    return out


ARENAS = ((57, 56, 64, 58), (63, 56, 71, 60), (67, 64, 75, 67))        # duelos depois da ponte: só flor e capim
CROWNS = (311, 312, 331, 332)


def tree(x, y, r):
    """Árvore da região: desenho e largura."""
    if y >= 106:
        kinds = (331, 332, 332, 250) if y > 118 else (332, 251, 332, 253)
    elif y >= 85:
        kinds = (250, 251, 253, 254, 332) if y >= 96 else (250, 251, 253, 254, 311)
    elif x >= 47:
        kinds = (250, 311, 253, 312, 251)
    elif x >= 9:
        kinds = (311, 312, 250, 312, 251)
    else:
        kinds = (254, 254, 251, 253)
    i = r.choice(kinds)
    return i, r.randint(104, 136) if i != 311 else r.randint(134, 160)


def filler(i, j):
    """Mata fechada fora das rotas, sempre a mesma em cada casa."""
    from random import Random
    r = Random(i * 7919 + j * 104729)
    if 46 <= i <= 58 and 58 <= j <= 63:         # a mata não cobre a Ponte Nugget
        return 77, 44, 0, 0
    k, w = tree(i, j, r)
    return k, round(w * 1.12), r.uniform(-20, 20), r.uniform(-22, 22)


def wilds(world, reserved, special, hunts, busy):
    """Vegetação das rotas e jardins das cidades."""
    from random import Random
    from vale.world.vale import point
    for x, y in sorted(world.tiles):
        if y < TOP or x > EAST:
            continue
        r = Random(911 * 65536 + (x + 32) * 256 + y)
        if world.material(point(x, y)) != 0 or world.walled(x, y) or world.block.get((x, y)):
            continue
        if any(abs(x - u) < 3 and v - 2 < y < v + 1.6 for u, v, *_ in reserved) or any(abs(x - u) < 1.95 and abs(y - v) < 1.65 for u, v, _ in special):
            continue
        clear = any(abs(x - u) < 2.6 and abs(y - v) < 2.4 for u, v in hunts) or any(a <= x <= c and b <= y <= d for a, b, c, d in ARENAS)
        town = 9 <= x <= 46 and 54 <= y <= 86 or y >= 107
        rocky = x < 7 and y < 84
        near = any(world.material(point(x + u, y + v)) in (1, 2, 4) for u in (-.7, 0, .7) for v in (-.6, .6, 1))
        shore = any(world.material(point(x + u, y + v)) == 3 for u in (-1, 0, 1) for v in (-1, 0, 1))
        edge = any((x + i, y + j) not in world.tiles for i, j in ((0, 1), (0, -1), (-1, 0), (1, 0)))
        lot = r.random()
        if clear or near or shore:
            if lot < .34:
                world.add(x + r.uniform(-.35, .35), y + r.uniform(-.25, .3), 79 if rocky and lot < .22 else 77, r.randrange(26, 52))
        elif edge and (x + 2 * y) % 5 < 3 or not town and lot < .1:
            i, w = tree(x, y, r)
            world.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .2), i, w, 22, 30)
        elif lot < .3:
            kind = (80, 79, 79, 77) if rocky else (77, 77, 77, 313) if y < 96 else (77, 77, 333, 256)
            i = r.choice(kind)
            world.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .3), i, r.randrange(54, 76) if i in (313, 333, 256) else r.randrange(34, 58))


def structures(g, s, cam):
    """Ponte Nugget e navio: desenhos grandes, com o que fica à frente de quem passa em separado."""
    from pygame import Vector2 as V
    from vale.world.vale import SIZE, point, sprite
    view = s.get_rect()
    cx, cy = BRIDGE[:2]
    span = sprite(318, 768)
    top = point(cx, cy) - cam - V(span.width / 2, span.height * DECK)
    if view.colliderect((*top, *span.get_size())):
        rail = round(span.height * 160 / 235)
        s.blit(span, top, (0, 0, span.width, rail))
        g.vale_props.append((span.subsurface((0, rail, span.width, span.height - rail)), top + V(0, rail), top.y + rail + 14))
    east_rooms.paint(g, s, cam)
    x, y, i, w = SHIP
    ship = sprite(i, w)
    from math import sin
    at = point(x, y) - cam + V(0, 1.6 * sin(g.t * .9))
    rect = ship.get_rect(midbottom=at)
    if rect.colliderect(view):
        g.vale_props.append((ship, V(rect.topleft), at.y - 6))
        from vale.engine import nightlife
        nightlife.register(g, i, w, rect, at)


# ----- salões dos ginásios --------------------------------------------------
@lru_cache(4)
def panel(kind):
    """Trecho de parede de um salão, com 128 × 172: painel claro de Cerulean ou aço de Vermilion."""
    import pygame as pg
    from math import sin
    from vale.engine.stage import sketch

    def aqua(s):
        s.fill((214, 236, 242))
        for y in range(8, 172, 28):
            pg.draw.line(s, (190, 218, 228), (0, y), (128, y))
        pg.draw.rect(s, (44, 126, 170), (0, 0, 128, 14))
        pg.draw.rect(s, (120, 206, 232), (0, 14, 128, 4))
        # Janela de aquário com a linha da água.
        pg.draw.rect(s, (32, 78, 112), (12, 34, 104, 78), border_radius=12)
        pg.draw.rect(s, (64, 160, 204), (17, 39, 94, 68), border_radius=9)
        pg.draw.rect(s, (110, 206, 232), (17, 39, 94, 16), border_radius=9)
        pg.draw.lines(s, (232, 250, 255), False, [(18 + i, 54 + 3 * sin(i * .16)) for i in range(0, 93, 4)], 2)
        for x, y, r in ((36, 84, 4), (44, 72, 3), (82, 90, 5), (92, 76, 3), (62, 66, 2)):
            pg.draw.circle(s, (190, 236, 248), (x, y), r, 1)
        for x in (28, 52, 78, 100):
            pg.draw.lines(s, (44, 132, 116), False, [(x + 4 * sin(k * .8 + x), 106 - k * 5) for k in range(6)], 3)
        pg.draw.line(s, (226, 246, 252), (24, 46), (24, 92), 2)
        pg.draw.rect(s, (52, 142, 184), (0, 128, 128, 30))
        pg.draw.lines(s, (232, 250, 255), False, [(i, 143 + 6 * sin(i * pi_ / 32)) for i in range(0, 132, 4)], 4)
        pg.draw.rect(s, (28, 84, 118), (0, 158, 128, 14))

    def steel(s):
        s.fill((82, 90, 106))
        for x in (0, 64):
            pg.draw.rect(s, (96, 105, 122), (x + 3, 22, 58, 100))
            pg.draw.line(s, (132, 142, 160), (x + 3, 22), (x + 61, 22), 2)
            pg.draw.line(s, (50, 56, 70), (x + 62, 22), (x + 62, 122), 3)
            for q in ((x + 9, 29), (x + 55, 29), (x + 9, 115), (x + 55, 115)):
                pg.draw.circle(s, (156, 164, 178), q, 2)
        pg.draw.rect(s, (52, 58, 72), (0, 0, 128, 20))
        for x in range(-20, 140, 24):
            pg.draw.polygon(s, (240, 190, 52), [(x, 18), (x + 12, 18), (x + 24, 6), (x + 12, 6)])
        # Quadro de força e cabos de cobre.
        pg.draw.rect(s, (38, 42, 54), (24, 42, 46, 60), border_radius=5)
        pg.draw.polygon(s, (255, 214, 70), [(50, 48), (36, 74), (47, 74), (42, 96), (60, 66), (49, 66)])
        for i, y in enumerate((52, 64, 76)):
            pg.draw.lines(s, (196, 118, 64), False, [(70, y), (86, y), (94 + i * 6, y + 10), (94 + i * 6, 126)], 4)
            pg.draw.line(s, (240, 172, 110), (70, y - 1), (86, y - 1), 1)
        pg.draw.rect(s, (54, 60, 74), (0, 126, 128, 46))
        for y, c in ((130, (196, 118, 64)), (142, (150, 88, 52)), (154, (196, 118, 64))):
            pg.draw.rect(s, c, (0, y, 128, 6))
            pg.draw.line(s, (240, 176, 116), (0, y + 1), (128, y + 1))
        pg.draw.rect(s, (34, 38, 48), (0, 164, 128, 8))
    return sketch((128, 172), aqua if kind == "aqua" else steel)


@lru_cache(4)
def edge(kind, w, h):
    """Mureta das laterais e da frente do salão."""
    import pygame as pg
    from vale.engine.stage import sketch
    dark, body, pale = ((28, 84, 118), (86, 170, 204), (214, 238, 246)) if kind == "aqua" else ((34, 38, 48), (92, 100, 116), (240, 190, 52))

    def draw(s):
        s.fill(dark)
        pg.draw.rect(s, body, (4, 4, w - 8, h - 8))
        pg.draw.rect(s, pale, (4, 4, w - 8, 5) if w > h else (4, 4, 5, h - 8))
    return sketch((w, h), draw)


@lru_cache(4)
def stand(kind):
    """Tablado do líder, com a insígnia no piso."""
    import pygame as pg
    from vale.engine.stage import sketch
    from vale.ui.gym import medal
    tone = ((36, 104, 142), (120, 200, 226), (232, 248, 252), (70, 160, 200)) if kind == "aqua" else ((36, 40, 50), (108, 116, 132), (240, 190, 52), (70, 76, 90))

    def draw(s):
        for i, inset in enumerate((0, 10)):
            y = 14 - 14 * i
            pg.draw.rect(s, tone[0], (inset, y, 340 - 2 * inset, 150), border_radius=16)
            pg.draw.rect(s, tone[1], (inset + 3, y + 3, 334 - 2 * inset, 134), border_radius=14)
            pg.draw.rect(s, tone[2], (inset + 3, y + 3, 334 - 2 * inset, 134), 3, border_radius=14)
        pg.draw.rect(s, tone[3], (26, 14, 288, 108), border_radius=10)
        im = medal("cerulean" if kind == "aqua" else "vermilion", 84)
        s.blit(im, (128, 26))
        for i in range(3):
            pg.draw.rect(s, tone[0], (122 - 4 * i, 134 + 12 * i, 96 + 8 * i, 12))
            pg.draw.rect(s, tone[2], (122 - 4 * i, 134 + 12 * i, 96 + 8 * i, 3))
    return sketch((340, 172), draw)


pi_ = 3.14159265


def hall(g, s, cam, inner):
    from pygame import Vector2 as V
    from vale.world import areas
    from vale.world.vale import point
    aqua = inner is areas.MISTY
    kind = "aqua" if aqua else "steel"
    x0, y0, x1, y1 = POOL_HALL if aqua else POWER_HALL
    a, b = point(x0, y0) - cam, point(x1, y1) - cam
    w = round(b.x - a.x)
    im = panel(kind)
    for i in range(0, w, 128):
        s.blit(im, (a.x + i, a.y - 150), (0, 0, min(128, w - i), 172))
    side = edge(kind, 22, round(b.y - a.y) + 150)
    for x in (a.x - 22, b.x):
        s.blit(side, (x, a.y - 150))
    cx = point(112, 0).x - cam.x
    foot = edge(kind, round(cx - 70 - a.x) + 22, 40)
    for x in (a.x - 22, cx + 70):
        s.blit(foot, (x, b.y - 18))
    mat = edge(kind, 140, 26)
    s.blit(mat, (cx - 70, b.y - 14))
    top = point(112, 57.4 if aqua else 89.4) - cam
    s.blit(stand(kind), (top.x - 170, top.y - 70))
