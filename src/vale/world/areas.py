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

    def holds(self, c):
        x0, y0, x1, y1 = self.bounds
        return x0 <= c[0] <= x1 and y0 <= c[1] <= y1


GYM = Area('Ginásio de Pewter', (68, -34, 96, -1), 'Pewter', 'gym_out', (20, -64),
           (71, -32.5, 92, -6.4), 'ginasio', 'stone')
CAVE = Area('Gruta dos Cristais', (68, 0, 96, 47), 'Pallet', 'cave_out', (57, 10),
            (67, 1.5, 95, 23.7), 'gruta', 'dirt', True)
LUA = Area('Monte Lua', (68, -79, 95, -35), 'Acampamento do Sopé', 'lua_out', (54, -65.8),
           (67.4, -78.6, 95.4, -34.6), 'lua', 'dirt', True)
AREAS = (GYM, CAVE, LUA)


def at(c):
    """Interior que contém a casa, ou None na superfície."""
    if c[0] < 68:       # nenhum interior começa antes desta coluna
        return None
    return next((a for a in AREAS if a.holds(c)), None)
