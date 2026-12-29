"""Interiores desenhados no mesmo mundo, longe da superfície.

Região, colisão, minimapa, luz, chuva, música e passos consultam esta tabela.
Para um interior novo, acrescente uma linha em AREAS.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Area:
    name: str
    bounds: tuple       # primeira e última casa: x0, y0, x1, y1
    city: str           # cidade cujo Centro atende quem está aqui
    leave: str          # saída em vale.SPECIAL
    entry: tuple        # casa da entrada na superfície
    view: tuple         # limites da câmera: esquerda, topo, direita, base
    theme: str          # música em engine/music.py
    floor: str          # piso para poeira e passos
    cave: bool = False  # subterrâneo
    key: str = ''       # andar em depths.py
    sky: bool = False   # a céu aberto: hora, chuva e luz da superfície

    def holds(self, c):
        x0, y0, x1, y1 = self.bounds
        return x0 <= c[0] <= x1 and y0 <= c[1] <= y1


GYM = Area('Ginásio de Pewter', (68, -34, 96, -1), 'Pewter', 'gym_out', (20, -64),
           (71, -32.5, 92, -6.4), 'ginasio', 'stone')
CAVE = Area('Gruta dos Cristais', (68, 0, 96, 47), 'Pallet', 'cave_out', (57, 10),
            (67, 1.5, 95, 23.7), 'gruta', 'dirt', True)
LUA = Area('Monte Lua', (68, -79, 95, -35), 'Acampamento do Sopé', 'lua_out', (54, -65.8),
           (67.4, -78.6, 95.4, -34.6), 'lua', 'dirt', True, 'lua')
# Andares além do Monte Lua, ver depths.py.
FUNDAS = Area('Galerias Fundas', (97, -48, 127, -17), 'Acampamento do Sopé', 'df_lift', (54, -65.8),
              (96.6, -47.4, 126.4, -16.6), 'gruta', 'dirt', True, 'fundas')
LAGO = Area('Lago Cristalino', (97, -16, 127, 15), 'Acampamento do Sopé', 'lg_lift', (54, -65.8),
            (96.6, -15.6, 126.4, 15.6), 'lago', 'stone', True, 'lago')
CUME = Area('Cume do Monte Lua', (97, -80, 127, -49), 'Acampamento do Sopé', 'cm_lift', (54, -65.8),
            (96.6, -78.6, 126.4, -48.6), 'cume', 'dirt', False, 'cume', True)
FORNO = Area('Fornalha', (97, 16, 127, 47), 'Acampamento do Sopé', 'fo_lift', (54, -65.8),
             (96.6, 17.6, 126.4, 46.8), 'fornalha', 'stone', True, 'forno')
# Leste de Kanto, ver leste.py.
MISTY = Area('Ginásio de Cerulean', (97, 49, 127, 80), 'Cerulean', 'ce_out', (26, 60.8),
             (101.2, 51.9, 122.8, 77.2), 'ginasio', 'stone')
SURGE = Area('Ginásio de Vermilion', (97, 81, 127, 112), 'Vermilion', 've_out', (38.7, 123.8),
             (101.2, 83.9, 122.8, 109.2), 'ginasio', 'stone')
TOCA = Area('Caverna de Diglett', (97, 114, 127, 143), 'Vermilion', 'tc_leste', (47, 114.9),
            (96.6, 113.6, 126.4, 143.4), 'gruta', 'dirt', True, 'toca')
# Centro-Sul & Planalto de Kanto, ver sul.py.
ERIKA = Area('Ginásio de Celadon', (97, 145, 127, 163), 'Celadon', 'cl_out', (-5.0, 156.0),
             (101.2, 144.8, 122.8, 163.2), 'ginasio', 'stone')
SABRINA = Area('Ginásio de Saffron', (97, 164, 127, 182), 'Saffron', 'sf_out', (42.0, 155.0),
               (101.2, 163.8, 122.8, 182.2), 'ginasio', 'stone')
KOGA = Area('Ginásio de Fuchsia', (97, 183, 127, 201), 'Fuchsia', 'fu_out', (41.0, 197.5),
            (101.2, 182.8, 122.8, 201.2), 'ginasio', 'stone')
BLAINE = Area('Ginásio de Cinnabar', (97, 202, 127, 220), 'Ilha Cinnabar', 'cn_out', (-6.5, 216.0),
              (101.2, 201.8, 122.8, 220.2), 'ginasio', 'stone')
LANCE = Area('Liga Pokémon — Planalto Índigo', (97, 221, 127, 239), 'Planalto Índigo', 'in_out', (69.0, 218.0),
             (101.2, 220.8, 122.8, 239.2), 'ginasio', 'stone')
GYMS = dict(pewter=GYM, cerulean=MISTY, vermilion=SURGE, celadon=ERIKA, saffron=SABRINA, fuchsia=KOGA, cinnabar=BLAINE, indigo=LANCE)
AREAS = (GYM, CAVE, LUA, FUNDAS, LAGO, CUME, FORNO, MISTY, SURGE, TOCA, ERIKA, SABRINA, KOGA, BLAINE, LANCE)


def at(c):
    """Interior que contém a casa, ou None na superfície."""
    if c[0] < 68:       # nenhum interior começa antes desta coluna
        return None
    return next((a for a in AREAS if a.holds(c)), None)
