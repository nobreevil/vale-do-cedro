"""Os quatro andares além do Monte Lua: duas galerias fundas, a Fornalha e o cume.

Coordenadas em casas do Vale. O gerador do terreno (`terrace` em tools/world/vale_land.py)
e o jogo leem os mesmos traçados. Para um andar novo, acrescente um Floor em FLOORS, a
área em areas.py e os encontros em data/maps.json.
"""
from dataclasses import dataclass, field
from functools import lru_cache
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

DEEP = 1.65             # altura das paredes e dos barrancos, em casas


@dataclass(frozen=True)
class Floor:
    key: str
    name: str
    level: tuple            # menor e maior nível dos selvagens
    mood: str               # mina, gelo, cume ou fogo
    entry: tuple            # onde Kaio aparece ao chegar pelo começo do andar
    floor: tuple            # traços com raio, como em moon.FLOOR
    path: tuple
    pool: tuple             # água ou lava
    hunts: dict
    links: dict             # chave: (x, y, texto, destino, desenho)
    fires: tuple = ()
    crystals: tuple = ()    # x, y, largura
    rocks: tuple = ()       # x, y, índice, largura, base sólida
    spikes: tuple = ()      # x, y, altura
    chest: tuple = ()       # x, y
    prize: tuple = ()       # ((item, quantidade), ...) e moedas no fim


FUNDAS = Floor(
    'fundas', 'Galerias Fundas', (22, 34), 'mina', (101.2, -41.9),
    floor=(
        (1.5, (101, -43.6), (101, -41)), (3.2, (102.4, -39.4), (109.6, -38.8)), (1.45, (110.5, -39), (116, -40.4)),
        (3.4, (118.8, -40.2), (121.4, -38.2)), (1.45, (104, -36.5), (103.6, -32)), (3.6, (104.4, -28.8), (108.8, -27.6)),
        (1.45, (121, -35), (121, -31)), (3.3, (117, -28.4), (121.4, -28)), (1.4, (109, -27.6), (116, -28)),
        (1.45, (119.2, -25), (119.6, -21.5)), (2.6, (113.4, -21), (121, -20.8)), (1.4, (105, -25.4), (105.6, -21.6)),
        (1.7, (103.6, -20.6), (113, -21)),
        (1.5, (106.4, -42.4), (107.6, -42.2)), (1.4, (123.4, -41.4), (123.6, -41)), (1.4, (100.8, -30.4), (101, -30)), (1.5, (122.8, -25.8), (123, -26)),
    ),
    path=((.72, (101, -43.8), (101, -41.6), (103, -41.2), (109.6, -40.8), (116, -41), (120.4, -40.8), (122.6, -38), (121.2, -34.6),
           (121.2, -30.4), (119.4, -28), (119.4, -21.6), (122.2, -21)),),
    pool=(),
    hunts=dict(df_graveler=(105, -38), df_parasect=(105, -29), df_sandslash=(119.2, -38.6), df_machoke=(116.8, -28.2), df_onix=(114.6, -20.6)),
    links=dict(
        df_sobe=(101, -43.5, 'Subir ao Monte Lua', 'moon:lua_poco', 'sobe'),
        df_desce=(122.4, -21.2, 'Descer ao Lago Cristalino', 'lago:lg_sobe', 'desce'),
        df_buraco=(104, -20.2, 'Pular no buraco', 'lago:lg_queda', 'buraco'),
        df_lift=(105, -41.75, 'Elevador: voltar à entrada', 'lift', 'elevador'),
    ),
    fires=((102.9, -40.0), (108.4, -42.1), (114.4, -39.7), (124.2, -38.4), (122.7, -30.4), (117.7, -25.8), (120.9, -23), (102.6, -33.8), (106.3, -23.4)),
    crystals=((111.4, -36.6, 70), (123.6, -29.6, 84), (102.0, -27.2, 82), (110.6, -30.2, 60), (108.2, -19.6, 64), (118.0, -37.0, 56)),
    rocks=((100.2, -37.9, 132, 72, 30), (123.8, -37.0, 132, 70, 30), (111.4, -26.3, 151, 86, 24), (107.4, -31, 219, 80, 30), (110.4, -19.5, 219, 80, 30)),
    spikes=((104.8, -36.2, 40), (117.0, -42.4, 34), (107.6, -25, 42), (122.4, -29.2, 40), (115.6, -26.0, 34), (111.4, -22.4, 36), (102.6, -20.8, 44), (121.8, -18.7, 30)),
    chest=(100.6, -29.6), prize=((5, 4), (1, 4), 900),
)
LAGO = Floor(
    'lago', 'Lago Cristalino', (38, 50), 'gelo', (121.4, -10.4),
    floor=(
        (1.5, (121.5, -12), (121.2, -9.6)), (2.9, (113.4, -8.6), (121, -8.2)), (1.6, (108.6, -8), (111.6, -8.2)),
        (3.2, (102.2, -7.6), (106.2, -7.4)), (5.3, (107, 3), (117, 2.8)), (1.45, (103.4, -5), (104, 0)),
        (1.6, (119, -6), (118.6, 0)), (1.45, (106, 7), (104.4, 11)), (2.7, (103.2, 11.8), (109.6, 12)),
        (1.45, (118.2, 7), (120.2, 10.6)), (1.5, (110, 12.2), (119, 12.4)), (2.1, (120.4, 12), (122.4, 11.8)),
        (1.6, (101.4, -10.4), (101.8, -10)), (1.5, (123.4, -6.2), (123.6, -6)), (1.6, (101.4, 3.8), (101.6, 4.6)), (1.5, (122.4, 2.4), (122.6, 3)),
    ),
    path=((.72, (121.5, -12.4), (121.4, -10), (121.6, -7), (119, -5.6), (119, -1), (121, 2.8), (119.4, 7), (120.4, 10.6), (122.6, 12)),),
    pool=((2.1, (109, 3.2), (115, 2.8)), (1.2, (112, 4.4), (113.6, 4.6)), (1., (108, 2.4), (109, 2))),
    hunts=dict(lg_golduck=(105, 5.6), lg_dewgong=(114.4, -7.8), lg_cloyster=(114, 6.3), lg_starmie=(104, -7.2), lg_lapras=(107.4, 11.8)),
    links=dict(
        lg_sobe=(121.5, -12, 'Subir às Galerias Fundas', 'fundas:df_desce', 'sobe'),
        lg_desce=(122.8, 12, 'Descer à Fornalha', 'forno:fo_sobe', 'desce'),
        lg_lift=(118.9, -10.6, 'Elevador: voltar à entrada', 'lift', 'elevador'),
    ),
    fires=(),
    crystals=((117.4, -10.8, 96), (111.4, -10.0, 78), (123.3, -8.2, 82), (99.6, -7.4, 88), (105.2, -10.2, 74), (103, -2.6, 66), (123.0, -5.0, 60),
              (106.4, -1.4, 72), (113.2, -1.6, 86), (122.6, 3.8, 78), (117.0, 7.7, 64), (109.4, 8, 80), (101.4, 13.0, 74), (111.2, 13.7, 66), (118.6, 13.6, 74), (123.6, 13.0, 70)),
    rocks=((108.2, -5.6, 132, 66, 28), (101.2, 2.7, 151, 84, 24)),
    spikes=((116.4, -6, 44), (103.4, -4.6, 40), (111.8, -2.2, 36), (101.8, 6.0, 40), (106.8, 9.4, 38), (114.4, 13.6, 40), (110.2, -6.8, 32)),
    chest=(100.9, 12), prize=((6, 4), (2, 3), 2400),
)
FORNO = Floor(
    'forno', 'Fornalha', (78, 100), 'fogo', (100.8, 22),
    floor=(
        (1.5, (100.5, 20.4), (101, 23)), (3.3, (102.8, 25.6), (107, 25.4)), (1.5, (109, 25), (113.4, 24.6)),
        (3.4, (116.6, 24.8), (121.4, 25.4)), (1.45, (103.6, 28.4), (103.8, 32)), (1.45, (120, 28.4), (119.6, 32)),
        (4.6, (106, 36), (118, 36)), (1.5, (112, 40.4), (112, 42)), (2.3, (107.6, 43), (116.4, 43)),
        (1.6, (123.4, 22.4), (123.6, 22.8)), (1.5, (100.8, 37.6), (101, 38.4)), (1.6, (122.8, 34.4), (123, 35)),
    ),
    path=((.72, (100.5, 20), (101, 23), (104, 23.2), (108.6, 24.4), (113.6, 24.2), (116.4, 26.6), (119.8, 28), (119.8, 32.2), (117.2, 33.2), (113.2, 34.4),
           (113, 38), (112, 40.6), (112, 42.8)),),
    pool=((1.25, (107.6, 36.8), (110.4, 36.2)), (1.05, (116.4, 38), (118.2, 37.6)), (.95, (119.6, 23.2), (121.6, 23.4)), (.8, (101.6, 27.4), (103, 27.6)),
          (.7, (107.6, 44.4), (109, 44.4)), (.7, (115.2, 44.4), (116.4, 44.4))),
    hunts=dict(fo_magmar=(105.4, 26.2), fo_rapidash=(118.2, 25.6), fo_golem=(105.4, 34.6), fo_rhydon=(119.2, 35.35), fo_arcanine=(112, 43)),
    links=dict(
        fo_sobe=(100.5, 20.2, 'Subir ao Lago Cristalino', 'lago:lg_desce', 'sobe'),
        fo_lift=(103.3, 22.3, 'Elevador: voltar à entrada', 'lift', 'elevador'),
    ),
    fires=((107.1, 22.7), (111.4, 25.4), (116.0, 27.8), (121.5, 28.4), (110.6, 40.8), (113.8, 40.8)),
    crystals=(),
    rocks=((100.2, 24.2, 132, 70, 30), (123.8, 26.4, 132, 74, 30), (101.0, 36.4, 151, 88, 24), (111.6, 32.4, 132, 60, 26)),
    spikes=((108.6, 27.6, 44), (112.6, 25.6, 40), (102.8, 31.0, 42), (122.2, 33.2, 38), (104.2, 40, 46), (120.4, 39.2, 44), (105.8, 32, 34), (116.4, 32, 36), (106.4, 41.8, 40), (117.8, 41.8, 42)),
    chest=(118, 43), prize=((6, 10), (2, 6), 9000),
)
CUME = Floor(
    'cume', 'Cume do Monte Lua', (54, 72), 'cume', (101.2, -53.2),
    floor=(
        (1.6, (100.6, -52.2), (101, -54.4)), (3.2, (102.8, -57), (107, -57)), (1.5, (109.6, -57.4), (113.6, -57)),
        (3.6, (117.4, -57.4), (121.6, -57.8)), (1.5, (104, -60), (104.6, -64)), (3.4, (103.8, -67.4), (107.4, -67.4)),
        (1.5, (119.6, -61), (119, -65)), (3.6, (115.6, -68.8), (120.8, -68.4)), (1.5, (110, -67.8), (113, -68.4)),
        (2.5, (109.8, -74), (114.6, -74)), (1.5, (113.2, -71.4), (113, -73)),
        (1.6, (123.4, -60.4), (123.6, -60)), (1.5, (101.2, -70), (101.4, -70.2)), (1.5, (121.8, -71.6), (122, -71.4)),
    ),
    path=((.72, (100.6, -51.6), (101, -54.4), (104, -55.2), (109.4, -56.4), (113.6, -56.4), (117, -55.4), (120.2, -56.6), (119.8, -61), (119.2, -65),
           (116.6, -66.4), (113, -68.2), (113.2, -72), (112, -73)),),
    pool=((1.05, (104.4, -68.6), (106.4, -68.4)),),
    hunts=dict(cm_fearow=(105, -57.8), cm_machamp=(118.4, -58.8), cm_kangaskhan=(106.4, -65.9), cm_alakazam=(118, -69.6), cm_dragonite=(110.4, -74)),
    links=dict(
        cm_desce=(100.6, -51.6, 'Descer ao Monte Lua', 'moon:lua_cume', 'desce'),
        cm_lift=(100.7, -56.7, 'Elevador: voltar à entrada', 'lift', 'elevador'),
    ),
    fires=(),
    crystals=((122.6, -66.6, 72), (108.2, -75.0, 80), (115.4, -75.4, 84)),
    rocks=((110.0, -58.6, 80, 78, 28), (100.6, -58.4, 132, 74, 30), (123.8, -57.4, 151, 86, 24), (102.2, -65.0, 81, 84, 26), (110, -66, 81, 78, 26),
           (122.0, -61.0, 81, 88, 28), (108.4, -59.4, 79, 46, 0), (116.2, -71.6, 80, 70, 26), (123, -69.6, 81, 80, 26), (101.4, -59.4, 81, 76, 26), (114.9, -58.9, 79, 44, 0)),
    spikes=(),
    chest=(115.8, -74.2), prize=((6, 6), (1, 8), 5000),
)
# Caverna de Diglett: atalho de nível baixo entre a Rota 2 e Vermilion, fora da contagem dos andares.
TOCA = Floor(
    'toca', 'Caverna de Diglett', (15, 22), 'mina', (100.6, 122),
    floor=(
        (1.5, (100.4, 119.6), (100.6, 122)), (3.1, (102.6, 124.4), (106.4, 125)), (1.45, (108, 126.4), (110, 129)),
        (3.7, (110.6, 131.2), (115, 131.6)), (1.45, (115, 128), (116.4, 124.6)), (3., (116.4, 122.4), (120, 122.2)),
        (1.45, (121.4, 124.6), (122.4, 128)), (1.6, (122.6, 128.4), (123, 130.4)),
        (1.5, (105.2, 131.6), (107.4, 131.4)), (1.4, (109, 135.4), (110, 135.6)), (1.4, (113.4, 121.4), (114.4, 121.6)), (1.5, (102, 128), (102.4, 128.6)),
    ),
    path=((.72, (100.4, 119.2), (100.6, 122), (103.4, 122.9), (107.4, 124.8), (109, 128), (112, 128.9), (115, 128.6), (116.2, 124.8),
           (118.6, 124.2), (121.4, 124.4), (122.4, 128), (122.8, 130)),),
    pool=(),
    hunts=dict(tc_diglett=(104, 126), tc_salao=(112.6, 132.6), tc_dugtrio=(118.2, 121.3)),
    links=dict(
        tc_oeste=(100.4, 119.4, 'Sair para a Rota 2', 'oeste:toca_oeste', 'sobe'),
        tc_leste=(122.9, 128.4, 'Sair para Vermilion', 'leste:toca_leste', 'sobe'),
    ),
    fires=((102.3, 121.7), (109.6, 125.9), (110.3, 127.9), (117.6, 125.9), (124.1, 127.6), (112.6, 135.0)),
    crystals=((100.6, 125.8, 66), (116.6, 134.0, 74), (120.6, 119.8, 66)),
    rocks=((99.9, 123.8, 132, 66, 28), (113.2, 134.9, 219, 80, 30), (118.4, 131.2, 132, 70, 28)),
    spikes=((106.4, 122.6, 34), (108.4, 133.4, 40), (103.6, 130, 34), (115.4, 120.4, 36), (114, 125.4, 34)),
    chest=(105, 131.4), prize=((1, 4), (5, 2), 500),
)
FLOORS = {f.key: f for f in (FUNDAS, LAGO, CUME, FORNO)}
ALL = FLOORS | {'toca': TOCA}
HUNTS = {k: q for f in ALL.values() for k, q in f.hunts.items()}
# Passagens dentro do próprio Monte Lua.
GATES = dict(
    lua_poco=(73.8, -41, 'Descer às Galerias Fundas', 'fundas:df_sobe', 'desce'),
    lua_cume=(79.7, -72.2, 'Subir ao cume', 'cume:cm_desce', 'sobe'),
    lua_lift=(82, -42.35, 'Elevador da mina', 'lift', 'elevador'),
    # Bocas na rocha: a passagem entre o oeste e o leste de Kanto.
    lua_leste=(91.6, -69.2, 'Sair para a Rota 4', 'leste:r4_lua', 'boca'),
    r4_lua=(-11, 63, 'Entrar no Monte Lua', 'moon:lua_leste', 'boca'),
    toca_oeste=(50.6, -29.4, 'Entrar na Caverna de Diglett', 'toca:tc_oeste', 'boca'),
    toca_leste=(47, 113.8, 'Entrar na Caverna de Diglett', 'toca:tc_leste', 'boca'),
)
LANDING = dict(lg_queda=(100.6, 4), lua_leste=(90.2, -69.1))        # chegadas sem escada
ORDER = ('forno', 'cume', 'lago', 'fundas')     # do mais difícil ao mais fácil, para o elevador
CHESTS = {f.key + '_bau': f for f in ALL.values()}
LINKS = GATES | {k: q for f in ALL.values() for k, q in f.links.items()}
SPECIAL = {k: q[:3] for k, q in LINKS.items()} | {k: (*f.chest, 'Abrir baú') for k, f in CHESTS.items()}
MARGIN = 4              # diferença de nível em que o jogo pede confirmação
NOTICE = 5.             # segundos para confirmar


def bounds(f):
    """Faixa de terreno do andar, em casas."""
    from vale.world import areas
    x0, y0, x1, y1 = next(a for a in areas.AREAS if a.key == f.key).bounds
    return x0 - 1, y0, x1 + 1, y1 + 1


def here(pos):
    """Andar em que a posição está, ou None."""
    from vale.world import areas, vale
    if not vale.here(pos):
        return None
    a = areas.at(vale.cell(pos))
    return ALL.get(a.key) if a else None


def title(f):
    return f'Nível {f.level[0]} a {f.level[1]}'


# ----- passagens ------------------------------------------------------------
def landing(target):
    """Casa de chegada: um passo à frente da escada do outro lado."""
    place, key = target.split(':')
    if key in LANDING:
        return LANDING[key]
    x, y = LINKS[key][:2]
    return (x, y + 1.1) if LINKS[key][4] in ('sobe', 'boca') or key == 'lua_poco' else (x - 1.2, y) if key != 'cm_desce' else (x, y - 1.1)


def goal(g, key):
    """(casa de chegada, andar) da passagem, ou (None, None) se o elevador ainda não serve."""
    target = LINKS[key][3]
    if target != 'lift':
        return landing(target), ALL.get(target.split(':')[0])
    if key != 'lua_lift':
        return landing('moon:lua_lift'), None
    f = next((FLOORS[k] for k in ORDER if 'andar_' + k in g.progress.cleared), None)
    return (landing(f'{f.key}:' + next(k for k in f.links if k.endswith('_lift'))) if f else None), f


def toward(key, pos):
    """Próxima passagem no caminho até o andar `key`, saindo de `pos`."""
    from vale.world import vale
    goal = vale.point(*ALL[key].entry)
    return hop(pos, goal) or goal


def zone(pos):
    """Trecho contínuo do mapa: oeste, leste, sul, Monte Lua ou um andar. Ginásio e gruta contam na superfície."""
    from vale.world import areas, leste, sul, vale
    x, y = vale.cell(pos)
    a = areas.at((x, y))
    if a is areas.LUA:
        return 'moon'
    if a and a.key in ALL:
        return a.key
    yy = a.entry[1] if a else y
    if yy >= sul.TOP:
        return 'sul'
    return 'leste' if yy >= leste.TOP else 'oeste'


@lru_cache(1)
def doors():
    """(trecho, casa, trecho seguinte, chegada) de cada passagem."""
    from vale.world import areas, moon
    homes = {k: 'moon' if k.startswith('lua') else 'leste' if k in ('r4_lua', 'toca_leste') else 'oeste' for k in GATES}
    homes |= {k: f.key for f in ALL.values() for k in f.links}
    out = [
        ('oeste', areas.LUA.entry, 'moon', moon.ENTRY),
        ('moon', moon.SPECIAL['lua_out'][:2], 'oeste', areas.LUA.entry),
        ('leste', (36.5, 96.0), 'sul', (38.8, 158.0)),
        ('sul', (38.8, 156.8), 'leste', (35.0, 96.0)),
    ]
    for k, q in LINKS.items():
        if k != 'lua_lift':
            to = 'moon:lua_lift' if q[3] == 'lift' else q[3]
            out.append((homes[k], q[:2], to.split(':')[0], landing(to)))
    return out


def hop(pos, goal):
    """Próxima passagem no caminho mais curto até `goal`, ou None se já está no mesmo trecho."""
    from heapq import heappop, heappush
    from math import hypot
    from vale.world import areas, vale
    end = zone(goal)
    here = 'oeste' if pos is None or not vale.here(pos) else zone(pos)
    if here == end:
        return None
    at = areas.LUA.entry if pos is None or not vale.here(pos) else (pos - vale.ORIGIN) / vale.SIZE
    last = (goal - vale.ORIGIN) / vale.SIZE
    queue, seen, n = [(0., 0, here, tuple(at), None)], set(), 0
    while queue:
        cost, _, where, spot, first = heappop(queue)
        if where == 'fim':
            return vale.point(*first)
        if where == end:
            n += 1
            heappush(queue, (cost + hypot(spot[0] - last[0], spot[1] - last[1]), n, 'fim', spot, first))
            continue
        if (where, spot) in seen:
            continue
        seen.add((where, spot))
        for home, door, to, lands in doors():
            if home == where:
                n += 1
                heappush(queue, (cost + 6 + hypot(spot[0] - door[0], spot[1] - door[1]), n, to, tuple(lands), first or tuple(door)))


def travel(g, key):
    from vale.gameplay import party
    from vale.world import vale
    at, f = goal(g, key)
    if at is None:
        g.msg('O elevador leva ao andar mais difícil que você já visitou   •   Desça primeiro pela escada')
        g.audio('dismiss')
        return
    best = max(party.stats(g, k)[0].level for k in party.roster(g))
    asked, until = getattr(g, 'dare', (None, -9))
    if f and best < f.level[0] - MARGIN and not (asked == key and g.t < until):
        g.dare = key, g.t + NOTICE
        g.msg(f'{f.name}   •   {title(f)}   •   Sua equipe está no {best}   •   Enter    Entrar mesmo assim')
        g.audio('lock')
        return
    g.dare = None, -9
    g.fishing.cancel()
    vale.arrive(g, vale.point(*at))
    g.veil = 1.
    if f:
        visit(g, f)
        g.msg(f'{f.name}   •   {title(f)}')
    else:
        g.msg(vale.region(g.pos))
    from vale.ui import atlas
    atlas.follow(g)
    g.audio('accept')


def arrivals():
    """Casas em que uma passagem deixa o treinador, para o servidor conhecer."""
    lifts = [f'{f.key}:' + next(k for k in f.links if k.endswith('_lift')) for f in FLOORS.values()]
    return [landing(t) for t in dict.fromkeys([q[3] for q in LINKS.values() if q[3] != 'lift'] + lifts + ['moon:lua_lift'])]


def visit(g, f):
    mark = 'andar_' + f.key
    if mark not in g.progress.cleared:
        g.progress.cleared.add(mark)
        g.progress.save()


def gone(g, key):
    return key in CHESTS and key in g.progress.cleared


def interact(g, key):
    from vale.gameplay import economy
    if key in LINKS:
        return travel(g, key)
    if gone(g, key):
        return
    pr, f = g.progress, CHESTS[key]
    pr.cleared.add(key)
    *items, coins = f.prize
    for i, n in items:
        pr.pack[i] += n
    economy.add_coins(pr, coins)
    names = economy.get_catalog().item_names
    g.audio('won')
    g.loot_time = g.t
    g.msg(f'Baú   •   ' + '   •   '.join(f'+{n} {names[i]}' for i, n in items) + f'   •   +{coins} moedas')


# ----- arte própria ---------------------------------------------------------
ROCK = dict(mina=((66, 52, 48), (118, 96, 84), (176, 150, 124)), gelo=((44, 62, 92), (92, 128, 164), (176, 214, 232)),
            fogo=((44, 28, 30), (98, 62, 54), (170, 112, 82)), cume=((74, 74, 88), (134, 134, 146), (206, 208, 214)))


@lru_cache(None)
def stairs(kind, mood):
    """Escada que desce por uma abertura no chão, escada que sobe pela parede, buraco ou elevador."""
    from vale.engine.stage import sketch
    dark, mid, pale = ROCK[mood]

    def down(s):
        pg.draw.ellipse(s, dark, (0, 8, 112, 66))
        pg.draw.ellipse(s, mid, (3, 8, 106, 60))
        for i in range(13):
            a = 2 * pi * i / 13
            pg.draw.ellipse(s, pale if sin(a) < .2 else mid, (52 + 47 * cos(a) - 6, 37 + 25 * sin(a) - 4, 17, 10))
        pg.draw.ellipse(s, (12, 10, 16), (14, 17, 84, 42))
        for i in range(5):
            y, w = 52 - 7 * i, 48 - 3 * i
            c = [round(v * (.96 - .17 * i)) for v in pale]
            pg.draw.rect(s, [round(v * .45) for v in c], (56 - w // 2, y, w, 6))
            pg.draw.rect(s, c, (56 - w // 2, y, w, 3))
        for x in (24, 84):
            pg.draw.rect(s, (52, 32, 24), (x, 6, 6, 46))
            pg.draw.rect(s, (142, 92, 54), (x + 1, 6, 3, 44))
            pg.draw.circle(s, (206, 156, 92), (x + 3, 6), 4)

    def up(s):
        for i in range(8):
            y, w = 92 - 11 * i, 84 - 5 * i
            c = [round(v * (.98 - .075 * i)) for v in pale]
            pg.draw.rect(s, (22, 18, 24), (56 - w // 2 - 2, y - 2, w + 4, 15))
            pg.draw.rect(s, [round(v * .5) for v in c], (56 - w // 2, y + 4, w, 8))
            pg.draw.rect(s, c, (56 - w // 2, y, w, 5))
            for k in range(3):
                pg.draw.line(s, [round(v * .8) for v in c], (56 - w // 2 + 9 + k * (w - 18) // 2, y), (56 - w // 2 + 9 + k * (w - 18) // 2, y + 4))
        for x in (10, 98):
            pg.draw.line(s, (40, 26, 22), (x, 98), (56 + (x - 56) * .52, 10), 7)
            pg.draw.line(s, (150, 98, 58), (x, 96), (56 + (x - 56) * .52, 8), 3)

    def hole(s):
        rim = [(56 + (46 + 5 * sin(i * 2.3)) * cos(2 * pi * i / 18), 36 + (25 + 3 * sin(i * 1.7)) * sin(2 * pi * i / 18)) for i in range(18)]
        pg.draw.polygon(s, dark, [(x, y + 5) for x, y in rim])
        pg.draw.polygon(s, mid, rim)
        pg.draw.polygon(s, pale, rim, 2)
        core = [(56 + (x - 56) * .8, 38 + (y - 36) * .76) for x, y in rim]
        pg.draw.polygon(s, (30, 24, 32), core)
        pg.draw.polygon(s, (8, 7, 12), [(56 + (x - 56) * .84, 42 + (y - 38) * .72) for x, y in core])
        for x, y, r in ((12, 58, 6), (97, 54, 7), (88, 64, 4)):
            pg.draw.circle(s, dark, (x, y + 2), r)
            pg.draw.circle(s, mid, (x, y), r)
            pg.draw.circle(s, pale, (x - 1, y - 2), r // 3)

    def lift(s):
        frame, steel, glow = (34, 40, 52), (126, 138, 154), (96, 224, 232)
        pg.draw.rect(s, (18, 20, 28), (10, 4, 74, 104), border_radius=6)
        pg.draw.rect(s, frame, (12, 6, 70, 100), border_radius=5)
        pg.draw.rect(s, steel, (12, 6, 70, 6), border_radius=3)
        for x in (12, 76):
            pg.draw.rect(s, steel, (x, 8, 6, 96))
            pg.draw.rect(s, (204, 214, 224), (x + 1, 8, 2, 96))
        pg.draw.rect(s, (58, 66, 80), (20, 24, 54, 78))
        for x in range(23, 74, 8):
            pg.draw.line(s, (92, 104, 120), (x, 26), (x, 100), 2)
        pg.draw.rect(s, (20, 24, 32), (45, 24, 4, 78))
        pg.draw.rect(s, (14, 22, 30), (28, 12, 38, 10), border_radius=2)
        pg.draw.polygon(s, glow, [(36, 19), (41, 14), (46, 19)])
        pg.draw.polygon(s, glow, [(49, 14), (59, 14), (54, 19)])
        pg.draw.rect(s, (214, 60, 52), (77, 54, 5, 9))
        for x in range(14, 82, 12):
            pg.draw.polygon(s, (238, 190, 66), [(x, 108), (x + 6, 102), (x + 12, 102), (x + 6, 108)])

    draw, size = dict(desce=(down, (112, 78)), sobe=(up, (112, 108)), buraco=(hole, (112, 74)), elevador=(lift, (94, 112)))[kind]
    return sketch(size, draw)


LEVEL = ('desce', 'buraco')            # ficam no chão, atrás de quem pisa


# ----- cena -----------------------------------------------------------------
def fixed():
    out = []
    for f in ALL.values():
        out += [(x, y, 134, 40, 16) for x, y in f.fires]
        out += [(x, y, 218, w, round(w * .32)) for x, y, w in f.crystals]
        out += list(f.rocks)
    return out


def solids(world):
    from vale.world.vale import point
    for f in ALL.values():
        for x, y, h in f.spikes:
            world.block_base(point(x, y), round(h * .8), 14)
        world.block_base(point(*f.chest), 50, 24)
    for x, y, _, _, kind in LINKS.values():
        if kind == 'elevador':
            world.block_base(point(x, y), 84, 30)


@lru_cache(80)
def spike(h, mood):
    from vale.world import moon
    im = moon.spike(h).copy()
    tone = dict(mina=(255, 238, 220), gelo=(196, 226, 255), fogo=(214, 158, 148), cume=(255, 255, 255))[mood]
    im.fill(tone, special_flags=pg.BLEND_RGB_MULT)
    return im


def paint(g, s, cam):
    """Peças do andar na lista ordenada por profundidade."""
    from vale.world import areas, moon
    from vale.world.vale import area, cell, point
    inner = area(g.pos)
    f = ALL.get(inner.key) if inner else None
    links = f.links if f else GATES if inner is areas.LUA else {}
    view = s.get_rect()
    for x, y, _, _, kind in links.values():
        if kind == 'boca':
            continue
        im = stairs(kind, f.mood if f else 'mina')
        rect = im.get_rect(midbottom=point(x, y) - cam + V(0, 34 if kind in LEVEL else 12))
        if rect.colliderect(view):
            if kind in LEVEL:
                s.blit(im, rect)
            else:
                g.vale_props.append((im, V(rect.topleft), rect.bottom - (10 if kind == 'elevador' else 60)))
    if not f:
        return
    items = [(spike(h, f.mood), point(x, y)) for x, y, h in f.spikes]
    items.append((moon.chest(f.key + '_bau' in g.progress.cleared), point(*f.chest)))
    for im, pos in items:
        rect = im.get_rect(midbottom=pos - cam + V(0, 5))
        if rect.colliderect(view):
            g.vale_props.append((im, V(rect.topleft), rect.bottom - 6))


AIR = dict(mina=((104, 88, 104), (6, 4, 8)), gelo=((92, 116, 158), (4, 8, 16)), fogo=((128, 78, 76), (14, 4, 4)))


def lights(scene, g, f):
    from vale.world.vale import point
    t, sky = g.t, max(.12, scene.night)
    screen = pg.Rect(-260, -260, 1620, 1180)

    def lamp(x, y, up, radius, color, k):
        k *= sky
        q = point(x, y) - scene.cam - V(0, up)
        if screen.collidepoint(q):
            scene.add(q, radius, color, k, casts=False)

    for i, (x, y) in enumerate(f.fires):
        lamp(x, y, 24, 220, (214, 132, 58), .93 + .07 * sin(t * 7 + i * 2.3))
    tone = dict(mina=(112, 72, 158), gelo=(48, 118, 176), fogo=(190, 80, 40), cume=(60, 110, 170))[f.mood]
    for i, (x, y, w) in enumerate(f.crystals):
        lamp(x, y, 26, 100 + w, tone, .8 + .2 * sin(t * .8 + i * 1.7))
    glow = (226, 92, 26) if f.mood == 'fogo' else (18, 76, 104)
    for i, (r, *pts) in enumerate(f.pool):
        for x, y in pts:
            lamp(x, y, 0, round(120 + 90 * r), glow, .8 + .1 * sin(t * 1.4 + i * 2))
    for x, y, _, _, kind in f.links.values():
        if kind == 'elevador':
            lamp(x, y, 40, 130, (60, 140, 150), .9)
        elif kind == 'sobe':
            lamp(x, y, 50, 170, (150, 140, 116), .9)


def glow(s, g, f):
    """Chamas, faíscas da lava, poeira de gelo e nuvens que passam pelo cume."""
    from vale.gameplay.combat import light
    from vale.world.vale import point
    t, view = g.t, s.get_rect().inflate(160, 160)
    for i, (x, y) in enumerate(f.fires):
        q = point(x, y) - g.cam - V(0, 40)
        if view.collidepoint(q):
            light(s, q, 34, (196, 104, 34), .5 + .08 * sin(t * 9 + i))
    if not g.effects:
        return
    w, h = s.get_size()
    if f.mood == 'cume':
        mist(s, g)
    if f.mood in ('fogo', 'gelo'):
        rise = -46 if f.mood == 'fogo' else 11
        for i in range(34):
            seed = (i * 137.5) % 997
            x = (seed * 7.3 + 16 * sin(t * .8 + i) - g.cam.x * (1 + .1 * (i % 3))) % (w + 60) - 30
            y = (seed * 3.1 + rise * t * (1 + .3 * (i % 4)) - g.cam.y * (1 + .1 * (i % 3))) % (h + 60) - 30
            k = .5 + .5 * sin(t * (3 if rise < 0 else 1.6) + i * 2.1)
            if f.mood == 'fogo':
                pg.draw.circle(s, (255, round(120 + 90 * k), 48), (x, y), 1 + (i % 4 == 0))
            elif k > .35:
                pg.draw.circle(s, (round(150 + 90 * k), round(210 + 40 * k), 255), (x, y), 1 + (i % 5 == 0))


@lru_cache(3)
def cloud(n):
    a = pg.Surface((150, 60), pg.SRCALPHA)
    for i in range(14):
        x, r = 18 + (i * 47 + n * 31) % 114, 9 + (i * 5 + n * 3) % 9
        pg.draw.circle(a, (255, 255, 255, 60), (x, 32 + 7 * sin(i * 1.7 + n)), r)
    return pg.transform.smoothscale(pg.transform.box_blur(a, 5), (600, 240))


def mist(s, g):
    """Nuvens baixas que cruzam o cume, na mesma direção do vento."""
    if not g.effects:
        return
    w, h = s.get_size()
    day = max(.35, 1 - g.weather.rain * .5) * (1 if 6 < g.hour < 18.5 else .5)
    for i in range(3):
        im = cloud(i)
        x = (i * 640 + g.t * (15 + 5 * i) - g.cam.x * .9) % (w + 1100) - 650
        y = (i * 290 - g.cam.y * .9) % (h + 400) - 260
        im.set_alpha(round(120 * day))
        s.blit(im, (x, y))
