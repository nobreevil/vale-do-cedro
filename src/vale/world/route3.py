"""Rota 3: três patamares de rocha entre Pewter e o sopé do Monte Lua.

Coordenadas em casas do Vale. O gerador do terreno e o jogo leem os mesmos traçados.
"""
NAME = 'Rota 3'
CAMP = 'Acampamento do Sopé'
MOUTH = (54, -66.7)         # entrada do Monte Lua
RISE = 1.1                  # altura do paredão, em casas
STEP = .95                  # meia largura de cada subida

TRAILS = [
    (.95, (21, -63), (25, -62.6), (28, -61), (30, -57.6), (34, -55.7), (40, -55.5), (45, -55.9), (47, -57),
     (47, -60), (44.5, -61.4), (39, -61.5), (36.4, -61.7), (36, -63), (36, -65.4), (38.5, -66.2), (43, -65.7),
     (48, -65.5), (54, -65.6)),
    (.8, (54, -65.6), (54, -66.8)),
    (.6, (39, -61.5), (42, -60.4)),
]
YARD = [(1.05, (42, -65.7), (49.6, -65.5)), (.8, (43, -67.4), (43, -65.7))]
# Borda de cima de cada paredão, de oeste a leste, e a casa em que a trilha sobe.
LEDGES = [
    (((28.6, -63.7), (30.4, -62.4), (33, -60.2), (37, -59), (42, -58.7), (50, -59), (55, -58.5), (59, -58.9)), 47),
    (((26, -64.6), (30, -64.4), (34, -64.7), (38, -64.1), (45, -64), (52, -64.2), (59, -63.9)), 36),
]
OPEN = [(27, -64, 31, 12), (29, -70, 29, 6)]    # caixas abertas: x, y, largura, altura
HUNTS = dict(r3_ninho=(31.6, -67), r3_fenda=(53, -55.6), r3_mirante=(53.6, -61))

DECOR = [
    # Acampamento
    (43.0, -63.95, 89, 74, 16, 60), (50.1, -66.7, 88, 41, 12, 18),
    (49.7, -67.6, 145, 62, 24), (40.2, -66.8, 87, 84, 24), (40.3, -68.7, 73, 150, 29, 37),
    (48.9, -64.25, 134, 40, 20, 26),
    # Placas e mirantes
    (28.4, -62.9, 86, 60, 18, 17), (45.4, -56.95, 86, 60, 18, 17), (42.4, -59.7, 89, 80, 16, 60),
    (40.9, -59.8, 88, 41, 12, 18),
    # Boca do Monte Lua, fechada por um desmoronamento
    (53.4, -70.2, 200, 203, 200, 397), (50.9, -68.6, -200, 138, 130, 292), (56.7, -68.2, 200, 164, 150, 324),
    (51.8, -67.5, 81, 155, 61), (56.2, -67.5, -81, 152, 74), (54, -67, 130, 225, 121),
    (53.2, -66.85, 80, 92, 34), (54.75, -66.8, -81, 96, 40), (54.05, -66.62, -80, 66, 24),
    (57.4, -66.2, 73, 151, 29, 37), (50.5, -67.2, 73, 128, 26, 34), (56.2, -66.3, 80, 90, 34),
    # Pinheiros e flores que marcam as subidas e as clareiras
    (45.3, -59.35, 73, 132, 28, 34), (48.9, -59.4, 73, 118, 26, 32), (34.1, -65.1, 73, 128, 26, 34),
    (38.2, -64.75, 73, 112, 24, 30), (32.8, -58.2, 75, 168, 30, 40), (43.6, -57.0, 74, 158, 28, 38),
    (37.6, -56.95, 73, 140, 28, 36), (51.0, -60.2, 75, 160, 30, 40), (56.4, -61.8, 149, 176, 32, 42),
]


def lip(line, x):
    """Altura da borda na coluna x. Aceita vetores do numpy."""
    import numpy as np
    return np.interp(x, [q[0] for q in line], [q[1] for q in line])


def region(x, y):
    return CAMP if x >= 39 and y <= -64 else NAME


def wild(edge, r):
    """Vegetação e rochas soltas: índice na biblioteca e largura."""
    if edge:
        i = r.choice([81, 80, 73, 73, 75])
        return i, r.randint(84, 132) if i in (73, 80, 81) else r.randint(136, 176)
    return r.choice([76, 77, 77, 79, 79, 80]), r.randrange(34, 64)
