"""Centro-Sul & Planalto de Kanto: Celadon, Rota 7, Saffron, Rota 8, Lavender,
Rota 12 (Ponte do Silêncio), Zona do Safári, Fuchsia, Ilha Cinnabar e Planalto Índigo (Liga Pokémon).

Coordenadas em casas do Vale, da linha 144 em diante (blocos j = 14..19).
O gerador do terreno (`south_side` em tools/world/vale_land.py) e o jogo leem os mesmos traçados.
Liga-se ao Leste pela guarita de Saffron na Rota 5/6 (passagens em depths.py).
"""
from functools import lru_cache
import numpy as np

TOP = 144               # daqui para baixo é o Centro-Sul & Planalto de Kanto
WEST, EAST, BOTTOM = -16, 79, 239

# Pontes sobre a água (centro x, y e meias medidas rx, ry)
BRIDGES = (
    (70.0, 186.0, 1.35, 9.2),   # Rota 12 — Ponte do Silêncio (vertical, Lavender -> Fuchsia)
    (18.0, 214.0, 8.2, 1.35),   # Rota 19/20 — Ponte Marítima para a Ilha Cinnabar
)

# Ruas pavimentadas das cidades e do Planalto Índigo (raio, *pontos)
STREETS = [
    # Celadon (Cidade Jardim)
    (1.25, (-12, 158), (18, 158)), (1.15, (4, 153), (4, 168)), (2.8, (4, 158), (4, 158)),
    (1.05, (-11, 166), (16, 166)),
    # Saffron (Metrópole Psíquica)
    (1.30, (31, 158), (53, 158)), (1.30, (42, 150), (42, 169)), (3.0, (42, 158), (42, 158)),
    (1.10, (33, 167), (51, 167)),
    # Lavender (Cidade Mística)
    (1.15, (64, 158), (75, 158)), (1.10, (69.5, 153), (69.5, 168)), (2.4, (69.5, 158), (69.5, 158)),
    # Fuchsia (Cidade Ninja)
    (1.20, (28, 200), (54, 200)), (1.20, (41, 194), (41, 209)), (2.8, (41, 200), (41, 200)),
    (1.05, (30, 208), (52, 208)),
    # Ilha Cinnabar (Ilha Vulcânica)
    (1.15, (-10, 218), (11, 218)), (1.10, (1, 213), (1, 227)), (2.5, (1, 218), (1, 218)),
    # Planalto Índigo (Liga Pokémon)
    (1.30, (62, 224), (76, 224)), (1.25, (69, 216), (69, 232)), (3.1, (69, 224), (69, 224)),
]

# Trilhas de terra/pedra ligando todas as cidades e reservas
TRAILS = [
    # Rota 7 (Celadon <-> Saffron)
    (1.05, (18, 158), (24, 159), (31, 158)),
    # Rota 8 (Saffron <-> Lavender)
    (1.05, (53, 158), (58, 159), (64, 158)),
    # Saída Sul de Saffron -> Zona do Safári -> Fuchsia
    (1.05, (42, 169), (42, 177), (35, 181), (35, 188), (41, 194)),
    (0.85, (42, 177), (50, 181), (50, 189), (41, 194)),
    # Rota 12 (Lavender -> Ponte do Silêncio -> Fuchsia)
    (1.05, (69.5, 168), (70, 176), (70, 196), (64, 200), (54, 200)),
    # Rota 19/20 (Fuchsia -> Ponte Marítima -> Ilha Cinnabar)
    (1.05, (28, 208), (24, 214), (11, 218)),
    # Caminho da Vitória (Fuchsia -> Planalto Índigo)
    (1.05, (52, 208), (57, 212), (59, 220), (62, 224)),
]

# Lagos internos (Celadon, Zona do Safári)
LAKES = [
    (2.3, (4, 167.2), (7.2, 167.2)),
    (2.1, (42, 184.5), (44.5, 184.5)),
]

# Retângulos abertos da superfície (x, y, w, h) — todo o restante é mata/rocha
OPEN = [
    (-14, 147, 92, 28),     # Faixa Norte: Celadon + Rota 7 + Saffron + Rota 8 + Lavender
    (25, 174, 52, 42),      # Centro/Leste: Zona do Safári + Fuchsia + Rota 12
    (-14, 203, 45, 34),     # Sudoeste: Rota 19/20 + Ilha Cinnabar
    (52, 206, 26, 31),      # Sudeste: Caminho da Vitória + Planalto Índigo
]

# Pontos de caça selvagem (mesmos IDs usados em data/maps.json["sul"])
HUNTS = dict(
    r7_capim=(24.5, 153.5),
    r7_bosque=(24.5, 164.5),
    r8_ruinas=(58.5, 153.5),
    r8_grama=(58.5, 164.5),
    lav_torre=(74.0, 168.0),
    lav_cripta=(65.0, 149.5),
    lav_espectro=(73.5, 149.5),
    lav_tumulo=(64.5, 169.5),
    r12_ponte=(61.5, 183.0),
    r12_costa=(62.0, 195.0),
    saf_norte=(32.5, 182.0),
    saf_leste=(51.5, 183.0),
    saf_lago=(42.0, 188.5),
    cn_mar=(25.5, 205.5),
    cn_vulcao=(-3.0, 230.0),
    cn_caldeira=(-8.5, 209.0),
    cn_brasa=(7.0, 209.5),
    cn_magma=(2.5, 230.5),
    vr_passagem=(56.5, 216.0),
    vr_dragoes=(58.5, 229.0),
)

# Prédios (x, y da porta, sprite_id moderno já existente, largura)
BUILDINGS = {
    # Celadon
    "cl_gym": (-5.0, 155.0, 235, 360),      # Ginásio Jardim de Celadon (Erika)
    "cl_care": (2.0, 155.0, 92, 330),       # Centro Pokémon de Celadon
    "cl_shop": (11.0, 155.0, 94, 290),      # Mega Mart de Celadon
    "cl_hotel": (-10.0, 164.0, 263, 300),
    "cl_tea": (13.0, 164.0, 302, 300),
    # Saffron
    "sf_care": (35.5, 155.0, 92, 330),      # Centro Pokémon de Saffron
    "sf_gym": (42.0, 154.0, 300, 390),      # Ginásio Psíquico de Saffron (Sabrina)
    "sf_shop": (48.5, 155.0, 94, 285),      # Poké Mart de Saffron
    "sf_dojo": (35.0, 165.0, 232, 320),
    "sf_silph": (42.0, 165.0, 273, 410),    # Edifício Silph Co.
    "sf_lab": (49.5, 165.0, 306, 330),
    # Lavender
    "lv_care": (66.0, 155.0, 92, 325),      # Centro Pokémon de Lavender
    "lv_tower": (72.5, 155.0, 269, 340),    # Torre Pokémon
    "lv_shop": (66.0, 164.0, 94, 280),      # Poké Mart de Lavender
    "lv_house": (73.0, 164.0, 262, 295),
    # Fuchsia
    "fu_care": (34.5, 197.0, 92, 330),      # Centro Pokémon de Fuchsia
    "fu_gym": (41.0, 196.5, 274, 390),      # Ginásio Ninja de Fuchsia (Koga)
    "fu_shop": (47.5, 197.0, 94, 285),      # Poké Mart de Fuchsia
    "fu_ward": (33.5, 206.0, 231, 320),
    "fu_dojo": (48.5, 206.0, 230, 320),
    # Ilha Cinnabar
    "cn_gym": (-6.5, 215.0, 320, 390),      # Ginásio Vulcânico de Cinnabar (Blaine)
    "cn_care": (0.5, 215.0, 92, 330),       # Centro Pokémon de Cinnabar
    "cn_shop": (7.5, 215.0, 94, 285),       # Poké Mart de Cinnabar
    "cn_lab": (-7.0, 224.0, 261, 340),      # Laboratório de Fósseis
    "cn_mansion": (5.0, 224.0, 324, 310),   # Mansão Pokémon
    # Planalto Índigo (Liga Pokémon)
    "in_gym": (69.0, 217.0, 273, 430),      # Salão da Liga Pokémon (Campeão Lance)
    "in_care": (64.0, 222.0, 92, 330),      # Centro Pokémon da Liga
    "in_shop": (74.0, 222.0, 94, 285),      # Loja da Liga Pokémon
}

# Salões internos dos 5 novos ginásios/Liga (x0, y0, x1, y1 em casas — colunas 97..127)
ERIKA_HALL = (102.5, 146.5, 121.5, 162.5)
ERIKA_CENTER = (112.0, 154.5)

SABRINA_HALL = (102.5, 165.5, 121.5, 181.5)
SABRINA_CENTER = (112.0, 173.5)

KOGA_HALL = (102.5, 184.5, 121.5, 200.5)
KOGA_CENTER = (112.0, 192.5)

BLAINE_HALL = (102.5, 203.5, 121.5, 219.5)
BLAINE_CENTER = (112.0, 211.5)

LANCE_HALL = (102.5, 222.5, 121.5, 238.5)
LANCE_CENTER = (112.0, 230.5)

# Portais / NPCs / Líderes (chave -> (x, y, rótulo))
SPECIAL = dict(
    # Portão Saffron <-> Rota 5/6 (em leste.py fica em (36.5, 96.0))
    sf_gate_east=(36.5, 96.0, "Entrar em Saffron (Sul de Kanto)"),
    sf_gate_south=(38.8, 156.8, "Voltar à Rota 5 / Cerulean"),
    # Saídas dos 5 salões
    cl_out=(112.0, 161.6, "Voltar a Celadon"),
    sf_out=(112.0, 180.6, "Voltar a Saffron"),
    fu_out=(112.0, 199.6, "Voltar a Fuchsia"),
    cn_out=(112.0, 218.6, "Voltar à Ilha Cinnabar"),
    in_out=(112.0, 237.6, "Voltar ao Planalto Índigo"),
    # 5 Líderes / Campeão
    erika=(112.0, 148.8, "Falar com Erika"),
    sabrina=(112.0, 167.8, "Falar com Sabrina"),
    koga=(112.0, 186.8, "Falar com Koga"),
    blaine=(112.0, 205.8, "Falar com Blaine"),
    lance=(112.0, 224.8, "Desafiar o Campeão Lance"),
    # Moradores das novas cidades
    florista=(4.0, 159.2, "Florista de Celadon"),
    executivo=(42.0, 160.2, "Engenheiro da Silph Co."),
    medium=(69.5, 159.2, "Médium de Lavender"),
    guardiao=(41.0, 201.0, "Guardião do Safári"),
    vulcan=(1.0, 219.5, "Pesquisador de Cinnabar"),
    juiz=(69.0, 225.2, "Comissário da Liga"),
)

ROUNDS = dict(
    erika=((113.4, 148.8), 1.2),
    sabrina=((110.6, 167.8), 1.2),
    koga=((113.4, 186.8), 1.2),
    blaine=((110.6, 205.8), 1.2),
    lance=((113.4, 224.8), 1.2),
    florista=((5.6, 159.2), 1.6),
    executivo=((43.6, 160.2), 1.6),
    medium=((71.0, 159.2), 1.6),
    guardiao=((42.8, 201.0), 1.8),
    vulcan=((2.6, 219.5), 1.6),
    juiz=((70.6, 225.2), 1.6),
)

DIALOG = dict(
    florista="Celadon vive entre flores e jardins. Erika espera treinadores prontos para encarar a força da natureza!",
    executivo="A Silph Co. abriu as estradas para toda Kanto. A oeste fica Celadon; a leste, Lavender e a Torre Pokémon.",
    medium="Na Torre Pokémon descansam espíritos antigos. Gastly, Haunter, Gengar e Marowak rondam a névoa de Lavender!",
    guardiao="A Zona do Safári ao norte reúne Pokémon raríssimos: Scyther, Pinsir, Kangaskhan, Tauros e até Dratini!",
    vulcan="O vulcão de Cinnabar incendeia a ilha! Magmar, Charmeleon, Ninetales e Rapidash dominam as encostas enquanto Blaine espera no Ginásio!",
    juiz="Bem-vindo ao Planalto Índigo! Apenas os mais fortes encaram o Campeão Lance no Salão da Liga Pokémon.",
)

GATES = dict(
    cl_gym=((112.0, 159.6), "celadon"), cl_out=("cl_gym", None),
    sf_gym=((112.0, 178.6), "saffron"), sf_out=("sf_gym", None),
    fu_gym=((112.0, 197.6), "fuchsia"), fu_out=("fu_gym", None),
    cn_gym=((112.0, 216.6), "cinnabar"), cn_out=("cn_gym", None),
    in_gym=((112.0, 235.6), "indigo"), in_out=("in_gym", None),
    sf_gate_east=((38.8, 158.0), None),
    sf_gate_south=((35.0, 96.0), None),
)

HALLS = dict(
    erika="celadon",
    sabrina="saffron",
    koga="fuchsia",
    blaine="cinnabar",
    lance="indigo",
)

CITIES = [
    ("Celadon", "cl_care", "cl_shop"),
    ("Saffron", "sf_care", "sf_shop"),
    ("Lavender", "lv_care", "lv_shop"),
    ("Fuchsia", "fu_care", "fu_shop"),
    ("Ilha Cinnabar", "cn_care", "cn_shop"),
    ("Planalto Índigo", "in_care", "in_shop"),
]

TITLES = dict(
    cl_care="Centro Pokémon de Celadon", cl_shop="Mega Mart de Celadon", cl_gym="Ginásio de Celadon",
    sf_care="Centro Pokémon de Saffron", sf_shop="Poké Mart de Saffron", sf_gym="Ginásio de Saffron",
    lv_care="Centro Pokémon de Lavender", lv_shop="Poké Mart de Lavender", lv_tower="Torre Pokémon",
    fu_care="Centro Pokémon de Fuchsia", fu_shop="Poké Mart de Fuchsia", fu_gym="Ginásio de Fuchsia",
    cn_care="Centro Pokémon de Cinnabar", cn_shop="Poké Mart de Cinnabar", cn_gym="Ginásio de Cinnabar",
    in_care="Centro Pokémon da Liga", in_shop="Loja da Liga Pokémon", in_gym="Liga Pokémon — Planalto Índigo",
)


def region(x, y):
    if y < 174:
        if x < 20:
            return "Celadon"
        if x < 30:
            return "Rota 7"
        if x < 54:
            return "Saffron"
        if x < 63:
            return "Rota 8"
        return "Lavender"
    if y < 192 and x < 62:
        return "Zona do Safári"
    if x >= 62 and y < 206:
        return "Rota 12"
    if x < 24:
        return "Ilha Cinnabar" if x < 14 and y >= 208 else "Rota 19"
    if x >= 55 and y >= 206:
        return "Planalto Índigo" if y >= 216 and x >= 61 else "Caminho da Vitória"
    return "Fuchsia"


def stands(x, y):
    """Tabuleiros das pontes da Rota 12 (vertical) e Rota 19/20 (horizontal) — guarda-corpo só nas laterais."""
    for cx, cy, rx, ry in BRIDGES:
        if rx > ry and abs(x - cx) <= rx + .2 and abs(y - cy) <= ry - .14:
            return True
        if ry > rx and abs(y - cy) <= ry + .2 and abs(x - cx) <= rx - .14:
            return True
    return False


def decor():
    """Mobília urbana das 6 novas cidades: praças, postes, bancos, jardins e totens."""
    out = [
        # Praças desenhadas (FLOOR)
        (4.0, 159.8, 258, 330),      # Celadon
        (42.0, 159.8, 319, 360),     # Saffron
        (69.5, 159.6, 298, 300),     # Lavender
        (41.0, 201.8, 258, 330),     # Fuchsia
        (1.0, 219.8, 338, 320),      # Ilha Cinnabar
        (69.0, 225.8, 298, 360),     # Planalto Índigo
        # Celadon: postes, bancos, canteiros floridos
        (-1.5, 156.4, 237, 84), (9.5, 156.4, 237, 84), (-8.5, 156.4, 236, 46), (16.5, 156.4, 236, 46),
        (-3.5, 160.2, 238, 88), (11.5, 160.2, 238, 88), (-7.0, 160.2, 246, 92), (14.5, 160.2, 246, 92),
        (1.5, 163.5, 313, 84), (9.5, 163.5, 313, 84), (-3.5, 164.0, 282, 122), (8.5, 164.2, 311, 150),
        # Saffron: postes modernos, balizas luminosas, bancos
        (37.5, 156.4, 237, 84), (46.5, 156.4, 237, 84), (32.5, 156.4, 236, 46), (51.5, 156.4, 236, 46),
        (39.0, 155.4, 317, 28), (45.0, 155.4, 317, 28), (39.0, 162.4, 317, 28), (45.0, 162.4, 317, 28),
        (35.0, 160.8, 238, 88), (49.0, 160.8, 238, 88), (40.0, 150.2, 247, 30), (44.0, 150.2, 247, 30),
        # Lavender: arcos de ruínas/cripta (151), muros antigos (132), cristais espectrais (218), balizas fantasmagóricas (317) e estátuas (290)
        (65.0, 156.6, 317, 30), (74.0, 156.6, 317, 30),
        (67.2, 161.2, 151, 82), (72.2, 161.2, 151, 82), (69.5, 155.5, 290, 88),
        (67.8, 156.2, 317, 28), (71.2, 156.2, 317, 28), (67.8, 162.8, 317, 28), (71.2, 162.8, 317, 28),
        (63.8, 165.8, 132, 68), (75.2, 165.2, 132, 68), (75.2, 159.5, 218, 66), (63.8, 159.5, 218, 66),
        (64.0, 152.2, 73, 128), (75.5, 152.2, 73, 128), (75.0, 161.5, 218, 60),
        # Fuchsia & entrada do Safári
        (37.0, 198.4, 237, 84), (45.0, 198.4, 237, 84), (30.5, 198.4, 236, 46), (51.5, 198.4, 236, 46),
        (35.5, 203.0, 238, 88), (46.5, 203.0, 238, 88), (38.0, 193.0, 247, 30), (44.0, 193.0, 247, 30),
        # Cinnabar: braseiros de fogo animados (134/140), pedras vulcânicas (81/132) e estátuas de basalto (290)
        (-3.5, 216.6, 134, 66), (5.5, 216.6, 134, 66), (-9.2, 216.6, 140, 62), (10.2, 216.6, 140, 62),
        (-2.2, 220.6, 140, 60), (4.2, 220.6, 140, 60), (-7.8, 219.5, 134, 62), (9.6, 219.5, 134, 62),
        (-10.5, 222.5, 290, 96), (10.5, 222.5, 290, 96), (-4.0, 227.0, 134, 64), (6.0, 227.5, 134, 64),
        (-5.5, 213.8, 132, 68), (3.8, 213.8, 132, 68), (-10.8, 229.8, 81, 78), (8.8, 229.8, 81, 78),
        # Planalto Índigo: estátuas da Liga, balizas douradas e postes
        (65.0, 219.5, 290, 100), (73.0, 219.5, 290, 100), (66.0, 223.0, 296, 30), (72.0, 223.0, 296, 30),
        (66.0, 228.0, 296, 30), (72.0, 228.0, 296, 30), (63.0, 226.0, 237, 84), (75.0, 226.0, 237, 84),
        # Portão na Rota 5/6 avisando a passagem para Saffron
        (35.8, 94.8, 247, 30), (37.2, 94.8, 247, 30),
    ]
    return out


def tree(x, y, r):
    """Árvore por bioma do Sul de Kanto."""
    if y >= 204 and x < 14:
        kinds = (75, 291, 75, 291)              # Ilha Cinnabar: folhagem flamejante vulcânica
    elif y >= 204 and x < 24:
        kinds = (331, 332, 281, 331)            # Rota 19: palmeiras costeiras
    elif y >= 206 and x >= 54:
        kinds = (291, 292, 254, 291)            # Planalto Índigo: pinheiros/serra
    elif x >= 62 and y < 176:
        kinds = (73, 254, 73, 73)               # Lavender: pinheiros escuros e sombrios
    elif 26 <= x <= 56 and 174 <= y <= 192:
        kinds = (250, 282, 311, 253, 251)       # Zona do Safári: mata exuberante
    else:
        kinds = (250, 251, 253, 312, 282)       # Celadon / Saffron / Fuchsia
    i = r.choice(kinds)
    return i, r.randint(104, 134) if i != 311 else r.randint(132, 156)


def filler(i, j):
    from random import Random
    r = Random(i * 9283 + j * 109391)
    k, w = tree(i, j, r)
    return k, round(w * 1.12), r.uniform(-18, 18), r.uniform(-20, 20)


def wilds(world, reserved, special, hunts):
    """Vegetação natural das rotas, Zona do Safári, Cinnabar e Planalto Índigo."""
    from random import Random
    from vale.world.vale import point
    for x, y in sorted(world.tiles):
        if y < TOP or x > EAST:
            continue
        r = Random(1307 * 65536 + (x + 32) * 256 + y)
        if world.material(point(x, y)) != 0 or world.walled(x, y) or world.block.get((x, y)):
            continue
        if any(abs(x - u) < 3 and v - 2 < y < v + 1.6 for u, v, *_ in reserved) or any(abs(x - u) < 1.95 and abs(y - v) < 1.65 for u, v, _ in special):
            continue
        clear = any(abs(x - u) < 2.6 and abs(y - v) < 2.4 for u, v in hunts)
        town = (
            (-12 <= x <= 18 and 150 <= y <= 170)
            or (30 <= x <= 54 and 150 <= y <= 170)
            or (63 <= x <= 76 and 150 <= y <= 170)
            or (26 <= x <= 55 and 194 <= y <= 211)
            or (-11 <= x <= 12 and 211 <= y <= 228)
            or (61 <= x <= 76 and 214 <= y <= 233)
        )
        near = any(world.material(point(x + u, y + v)) in (1, 2, 4) for u in (-.7, 0, .7) for v in (-.6, .6, 1))
        shore = any(world.material(point(x + u, y + v)) == 3 for u in (-1, 0, 1) for v in (-1, 0, 1))
        edge = any((x + i, y + j) not in world.tiles for i, j in ((0, 1), (0, -1), (-1, 0), (1, 0)))
        lot = r.random()
        cinnabar = x < 14 and y >= 206
        volcanic = cinnabar or (x >= 54 and y >= 210)
        haunted = x >= 62 and y < 176
        if clear or near or shore:
            if cinnabar or haunted:
                if lot < .16:
                    world.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .25), 218 if haunted and lot < .07 else 80, r.randrange(36, 52))
            elif lot < .32:
                world.add(x + r.uniform(-.35, .35), y + r.uniform(-.25, .3), 79 if volcanic and lot < .24 else 77, r.randrange(26, 50))
        elif edge and (x + 2 * y) % 5 < 3 or not town and lot < .09:
            i, w = tree(x, y, r)
            world.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .2), i, w, 22, 30)
        elif lot < .26:
            if cinnabar:
                kind = (80, 81, 80)
            elif haunted:
                kind = (80, 81, 218)
            else:
                kind = (80, 79, 79) if volcanic else (77, 77, 313, 256)
            i = r.choice(kind)
            world.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .3), i, r.randrange(50, 72) if i in (313, 256, 81, 218) else r.randrange(36, 56))


# ----- salões temáticos dos 5 novos ginásios / Liga Pokémon -----------------

_HALL_THEME = {
    'celadon':  (ERIKA_HALL,   (34, 78, 46),  (86, 162, 92),  (210, 246, 198), (58, 128, 70)),
    'saffron':  (SABRINA_HALL, (42, 26, 68),  (118, 76, 184), (236, 194, 255), (84, 52, 138)),
    'fuchsia':  (KOGA_HALL,    (34, 24, 46),  (84, 58, 108),  (186, 232, 128), (60, 42, 82)),
    'cinnabar': (BLAINE_HALL,  (68, 22, 18),  (166, 60, 34),  (255, 206, 98),  (124, 42, 26)),
    'indigo':   (LANCE_HALL,   (32, 36, 54),  (92, 102, 138), (246, 208, 92),  (58, 66, 98)),
}


@lru_cache(10)
def _panel(key):
    import pygame as pg
    from vale.engine.stage import sketch
    _, dark, body, accent, mid = _HALL_THEME[key]

    def draw(s):
        s.fill(dark)
        pg.draw.rect(s, mid, (4, 18, 120, 136))
        pg.draw.rect(s, body, (8, 24, 112, 112), border_radius=8)
        pg.draw.rect(s, accent, (0, 0, 128, 10))
        pg.draw.rect(s, accent, (8, 24, 112, 112), 2, border_radius=8)
        pg.draw.circle(s, accent, (64, 80), 22, 2)
        pg.draw.rect(s, dark, (0, 156, 128, 16))
        pg.draw.line(s, accent, (0, 156), (128, 156), 2)
    return sketch((128, 172), draw)


@lru_cache(16)
def _edge(key, w, h):
    import pygame as pg
    from vale.engine.stage import sketch
    _, dark, body, accent, _ = _HALL_THEME[key]

    def draw(s):
        s.fill(dark)
        pg.draw.rect(s, body, (4, 4, w - 8, h - 8))
        pg.draw.rect(s, accent, (4, 4, w - 8, 4) if w > h else (4, 4, 4, h - 8))
    return sketch((w, h), draw)


@lru_cache(10)
def _stand(key):
    import pygame as pg
    from vale.engine.stage import sketch
    from vale.ui.gym import medal
    _, dark, body, accent, mid = _HALL_THEME[key]

    def draw(s):
        for i, inset in enumerate((0, 10)):
            y = 14 - 14 * i
            pg.draw.rect(s, dark, (inset, y, 340 - 2 * inset, 150), border_radius=16)
            pg.draw.rect(s, body, (inset + 3, y + 3, 334 - 2 * inset, 134), border_radius=14)
            pg.draw.rect(s, accent, (inset + 3, y + 3, 334 - 2 * inset, 134), 3, border_radius=14)
        pg.draw.rect(s, mid, (26, 14, 288, 108), border_radius=10)
        s.blit(medal(key, 84), (128, 26))
    return sketch((340, 172), draw)


def hall(g, s, cam, inner):
    from vale.world import areas
    from vale.world.vale import point
    key = next((k for k, a in areas.GYMS.items() if a is inner and k in _HALL_THEME), None)
    if key is None:
        return
    (x0, y0, x1, y1) = _HALL_THEME[key][0]
    a, b = point(x0, y0) - cam, point(x1, y1) - cam
    w = round(b.x - a.x)
    im = _panel(key)
    for i in range(0, w, 128):
        s.blit(im, (a.x + i, a.y - 150), (0, 0, min(128, w - i), 172))
    side = _edge(key, 22, round(b.y - a.y) + 150)
    for x in (a.x - 22, b.x):
        s.blit(side, (x, a.y - 150))
    cx = point(112, 0).x - cam.x
    foot = _edge(key, round(cx - 70 - a.x) + 22, 40)
    for x in (a.x - 22, cx + 70):
        s.blit(foot, (x, b.y - 18))
    s.blit(_edge(key, 140, 26), (cx - 70, b.y - 14))
    top = point(112, y0 + 2.3) - cam
    s.blit(_stand(key), (top.x - 170, top.y - 70))
