"""Novo Vale. Cada célula mede 64 px. Origem no canto NO da planta do pack."""

from functools import lru_cache
from hashlib import sha256
from random import Random
from math import floor, sin
from collections import defaultdict
import pygame as pg
from pygame import Vector2 as V
from vale.world import pallet_life as life
from vale.world import areas, contact, depths, east_rooms, leste, moon, route3, sul, travelers, water
from vale.engine import alive, detail, nightlife
from vale.engine.stage import along, give, shrink, sketch
from vale.paths import ASSETS_DIR, MAPS_DIR, DATA_DIR

ROOT = MAPS_DIR / "vale"
ORIGIN = V(-16000, 5120)
SIZE = 64
WRECK = 201
QUARTZ = 218                       # cristais da gruta
MILL, BOAT = 266, 284
# Cidades modernas: desenhos em assets/maps/vale/viridian (tools/art/bake_viridian.py) até 258
# e em assets/maps/vale/cidades (tools/art/bake_cidades.py) de 260 em diante.
MODERN = (*range(230, 248), *range(250, 259), *range(260, 277), *range(280, 288), *range(290, 299),
          *range(300, 308), *range(310, 320), *range(320, 328), *range(330, 339))      # Cerulean e Vermilion: tools/art/bake_leste.py
FLOOR = (258, 298, 319, 338)                 # praças desenhadas: só chão
SHIFT = {235: .19, 233: .055, 260: .06, 266: .1, 270: .014, 271: .09, 275: .1, 276: .05,
         301: .007, 302: -.01, 306: -.029, 307: .117, 322: -.033, 326: .124}      # distância da porta até o meio do desenho, em larguras
CITY = pg.Rect(27, -32, 35, 30)    # Viridian e a mata que encosta nela, em casas
PALLET = pg.Rect(-40, -14, 68, 60)
PEWTER = pg.Rect(-14, -84, 41, 41)
CAMP = pg.Rect(39, -70, 13, 8)
# Peça antiga: (peças novas, largura em relação à antiga). As árvores têm copa alta e tronco à mostra.
URBAN = {88: ((236,), 1.05), 84: ((245,), 1.12), 87: ((240,), .62), 91: ((244,), 1.2), 86: ((241,), 1), 89: ((238,), 1)}
SWAP = {**URBAN, 76: ((256, 257), .85),
        72: ((250, 251, 253), .66), 74: ((250, 253, 251), .66), 149: ((251, 250), .68), 73: ((254, 252), .9), 75: ((254,), .9), 78: ((256,), .8)}
# Pallet tem pomar e palmeiras; Pewter, o outono da serra. O acampamento só troca a mobília.
ORCHARD = {**URBAN, 76: ((283, 256), .85), 72: ((250, 282, 251), .66), 74: ((282, 250, 282), .66), 149: ((251, 282), .68),
           73: ((251, 282), .95), 75: ((282,), .66), 78: ((283,), .8), 146: ((281,), .66)}
AUTUMN = {**URBAN, 76: ((293, 256), .85), 72: ((291, 292), .68), 74: ((291,), .66), 149: ((291, 292), .68), 73: ((254, 292, 254), .92), 75: ((291,), .66),
          78: ((293,), .8), 139: ((290,), .98)}
ZONES = ((CITY, SWAP), (PALLET, ORCHARD), (PEWTER, AUTUMN), (CAMP, URBAN))
THIN = (252, 292)                  # copas estreitas: metade da largura
STREET = {236: (17, 14), 237: (19, 14), 238: (60, 20), 239: (44, 17), 240: (44, 16), 241: (18, 12), 242: (50, 19), 243: (72, 20),
          244: (74, 22), 245: (84, 12), 246: (88, 22), 247: (22, 14),
          280: (124, 72), 285: (54, 20), 286: (78, 26), 287: (46, 22), 290: (92, 40), 294: (64, 26), 295: (66, 22), 296: (20, 12), 297: (124, 46)}     # largura e fundura que barram o passo
CLIFF = 200  # Library sprite. Its scale is a percentage of the atlas span.


def point(x, y):
    return ORIGIN + V(x, y) * SIZE


def cell(pos):
    x, y = (pos - ORIGIN) / SIZE
    return floor(x + 0.5), floor(y + 0.5)


def here(pos):
    return pos.x < -8000


# Porta, fachada, largura. As coordenadas indicam o pé da fachada.
BUILDINGS = {
    "home": (9, 13, 260, 290),
    "care": (16, 11, 92, 340),
    "shop": (22, 13, 94, 298),
    "lab": (21, 23, 261, 360),
    "herbs": (5, 21, 262, 310),
    "inn": (11, 23, 263, 288),
    "tailor": (-4, 12, 264, 306),
    "mill": (-11, 12, MILL, 262),
    "baker": (-4, 21, 265, 306),
    "school": (-11, 21, 268, 332),
    "archive": (-18, 12, 269, 306),
    "beacon": (-18, 26, 267, 208),
    "net": (-10, 28, 270, 296),
    "wharf": (-3, 28, 271, 296),
    "guild": (5, 30, 272, 340),
    "vr_guard": (39, -18, 230, 336),
    "vr_forge": (32, -18, 231, 344),
    "vr_dojo": (47, -18, 232, 330),
    "vr_bees": (54, -18, 233, 290),
    "vr_inn": (32, -9, 234, 272),
    "vr_care": (39, -9, 92, 342),
    "vr_shop": (47, -9, 94, 279),
    "vr_garden": (54, -9, 235, 334),
    "pw_museum": (12, -65, 273, 410),
    "pw_mason": (4, -65, 275, 330),
    "pw_care": (6, -56, 92, 318),
    "pw_shop": (18, -56, 94, 280),
    "gym": (20, -65, 274, 400),
    "r3_care": (43, -67, 92, 318),
    "r3_shop": (48, -67, 276, 262),
    **leste.BUILDINGS,
    **sul.BUILDINGS,
}
HUNTS = dict(
    campina=(14, 27),
    pomar=(18, 29),
    capim=(-17, 20),
    margem=(24, 30),
    cristais=(78, 10),
    galeria=(85, 15),
    r1_campo=(41, 7),
    r1_capim=(42, 22),
    r2_folhas=(39, -26),
    r2_moita=(48, -26),
    vf_casulo=(32, -33),
    vf_flores=(21, -33),
    vf_ninho=(30, -42),
    vf_colmeia=(19, -41),
    pw_pedra=(8, -48),
    pw_areia=(18, -49),
    **route3.HUNTS,
    **moon.HUNTS,
    **depths.HUNTS,
    **leste.HUNTS,
    **sul.HUNTS,
)
# Mobília da rua de Viridian: x, y (pé da peça), número, largura.
VIRIDIAN = [
    (43, -14.05, 258, 330),
    # Postes: dois na praça, os demais entre os prédios.
    (39.7, -14.4, 237, 84), (46.3, -14.4, 237, 84), (35.7, -14.3, 236, 46), (54.45, -14.3, 236, 46), (58.1, -16.95, 236, 46),
    (36.05, -7.35, 236, 46), (51.4, -7.35, 236, 46), (41.3, -21.3, 236, 46), (41.3, -4.5, 236, 46),
    # Praça: bancos, painel de avisos e balizas com Pokébola.
    (38.3, -14.45, 238, 88), (47.7, -14.45, 238, 88), (49.3, -14.4, 240, 56), (36.75, -14.4, 239, 52),
    (41.05, -14.75, 247, 30), (44.95, -14.75, 247, 30), (41.05, -17.45, 247, 30), (44.95, -17.45, 247, 30),
    (44.75, -20.9, 241, 62), (44.75, -4.6, 241, 62),
    # Em frente às lojas.
    (35.55, -17.85, 242, 56), (50.1, -8.75, 242, 56), (50.45, -17.75, 243, 88), (35.05, -8.75, 243, 88), (57, -17.75, 239, 52),
    (44.95, -8.1, 239, 52),
    (30, -14.3, 244, 82), (33, -14.3, 244, 82), (52, -14.3, 244, 82), (55.2, -14.3, 244, 82), (30.2, -4.35, 244, 82), (47.8, -4.35, 244, 82), (54, -4.35, 244, 82),
    # Canteiros com cerca viva e árvores de calçada.
    (31.5, -14.2, 246, 92), (34.4, -14.2, 246, 92), (50.6, -14.2, 246, 92), (53.6, -14.2, 246, 92),
    (36.4, -4.3, 246, 92), (39.6, -4.3, 246, 92), (49.6, -4.3, 246, 92), (52, -4.3, 246, 92),
    (35.7, -12.3, 253, 118), (51.9, -12.1, 253, 118), (29.3, -12.9, 250, 116), (57, -12.6, 251, 116),
    (35.75, -20.4, 251, 112), (50.7, -20.4, 250, 112), (28.6, -8.2, 253, 88), (57.9, -7, 253, 92), (50.55, -11.2, 255, 80),
    (40.9, -23.9, 252, 50), (45.1, -23.9, 252, 50),
]
# Quintais de Pallet e largo de Pewter, sem mata sorteada por cima da mobília.
VILLAGE, PLAZA = pg.Rect(-21, 10, 48, 21), pg.Rect(0, -67, 26, 15)
PALLET_STREET = [
    # Praça: chafariz, bancos, postes, painel e balizas na borda da pedra.
    (16, 15.72, 280, 132),
    (13.2, 13.75, 237, 84), (18.8, 13.75, 237, 84), (12.75, 17.75, 236, 46), (19.3, 17.75, 236, 46),
    (20.25, 14.35, 240, 56), (24.75, 14.3, 244, 82), (5.35, 14.2, 240, 56), (25.3, 14.3, 236, 46),
    (12.7, 11.35, 244, 82), (24.75, 13.15, 242, 56),
    # Rua principal a oeste.
    (-15.05, 14.55, 236, 46), (-7.5, 14.55, 236, 46), (0.1, 14.55, 236, 46), (4.4, 14.55, 236, 46),
    (-14, 14.5, 238, 88), (-6.4, 14.5, 238, 88), (1.3, 14.5, 238, 88), (2.6, 14.5, 239, 52),
    (-16.35, 14.4, 246, 92), (-12.75, 14.4, 244, 82), (-8.75, 14.4, 246, 92), (-5.2, 14.4, 244, 82), (-2.35, 14.4, 244, 82), (-1.1, 14.4, 246, 92),
    (-1.0, 12.25, 243, 88), (-14.5, 12.6, 282, 122), (-7.55, 12.6, 250, 116), (1.1, 12.7, 282, 122), (3.6, 12.6, 253, 118),
    # Segunda rua: escola, padaria e farmácia.
    (-7.45, 21.6, 236, 46), (0.02, 21.6, 236, 46), (-7.45, 19.3, 251, 112), (-0.55, 18.9, 282, 100),
    (-14.7, 19.2, 282, 118), (-6.75, 21.5, 239, 52), (14.0, 23.6, 236, 46), (24.6, 23.7, 236, 46), (24.2, 25.4, 241, 62),
    (17.55, 23.5, 244, 82), (18.6, 26.2, 238, 88),
    # Colmeias do pomar, com frutinhas em volta.
    (2.45, 25.12, 287, 60), (3.4, 24.9, 287, 60), (4.35, 25.2, 283, 72), (2.9, 25.95, 283, 66),
    # Orla: guarda-sóis, caixotes do porto e palmeiras.
    (-12.7, 28.4, 236, 46), (-6.5, 28.5, 236, 46), (0.3, 28.15, 286, 70), (8.3, 30.4, 236, 46), (-5.4, 28.2, 286, 78),
    (-8.4, 32.1, 285, 104), (-5.0, 32.35, 285, 104), (3.4, 32.75, 285, 104), (13.4, 32.2, 285, 104), (15.3, 32.0, 285, 104),
    (8.62, 35.7, 286, 54),
]
PEWTER_STREET = [
    (12, -58.75, 298, 340),
    # Museu: estátuas, vitrines e balizas de luz em volta da praça.
    (7.6, -60.6, 290, 100), (16.4, -60.6, 290, 100), (9.0, -64.25, 294, 66), (15.0, -64.25, 294, 66),
    (9.1, -62.05, 296, 30), (14.9, -62.05, 296, 30), (9.1, -59.0, 296, 30), (14.9, -59.0, 296, 30),
    (15.43, -57.75, 295, 66),
    (7.95, -65.3, 292, 74), (16.35, -65.3, 292, 74), (0.9, -64.6, 291, 122), (24.4, -64.5, 291, 122),
    (1.2, -61.2, 236, 46), (22.6, -61.2, 236, 46), (2.3, -61.2, 238, 88), (4.6, -61.2, 244, 82), (19.7, -61.2, 244, 82), (21.6, -61.2, 238, 88),
    (17.0, -64.35, 247, 30), (23.1, -64.35, 247, 30), (6.95, -64.4, 240, 56),
    # Rua de baixo: Centro, Mart e saída para a encosta.
    (9.9, -55.6, 236, 46), (14.1, -55.6, 236, 46), (2.8, -55.6, 291, 118), (21.3, -55.4, 291, 118),
    (8.95, -55.55, 239, 52), (15.0, -55.5, 242, 56), (3.6, -52.35, 246, 92), (21.6, -52.35, 246, 92), (10.05, -52.3, 241, 62),
]
CAMP_YARD = [(36.5, -65.45, 297, 150)]
# Lugares em volta do ponto da hunt, do mais perto ao mais longe, sem alinhar uns com os outros.
GROUP = sorted(((x + (y % 2) * .5, y) for x in range(-7, 8) for y in range(-6, 7) if 2 < x * x + 1.3 * y * y < 52),
               key=lambda q: (round((q[0] ** 2 + 1.3 * q[1] ** 2) / 7), (q[0] * 7 + q[1] * 13) % 5, q))
APART = 1.75            # distância mínima entre os pontos de dois selvagens, em células
CROWD = dict(arisco=8, territorial=6, agressivo=5)      # indivíduos por hunt, conforme o temperamento
FIRST = ('campina', 'pomar', 'capim')     # as primeiras hunts, em volta de Pallet, são menores
SPARSE = 3              # espécies raras, que demoram a voltar
# Terminais de rua, junto dos painéis 240: posição e página do mural da cidade.
TERMINALS = dict(pallet=(20.25, 15.05, 0), viridian=(49.3, -13.7, 3), pewter=(6.95, -63.7, 5), cerulean=(29.3, 64.5, 14), vermilion=(22.45, 117.3, 16))
SPECIAL = dict(
    gym_out=(81.5, -8, "Voltar a Pewter"),
    leader=(81.5, -26.35, "Falar com Brock"),
    guide=(12.8, 14.9, "Guia de Pallet"),
    ranger=(51, 15, "Treinador da rota"),
    scout=(44.25, -13.32, "Caçador de insetos"),
    gardener=(39.5, -13.32, "Jardineira de Viridian"),
    geologist=(9.8, -58, "Pesquisadora do museu"),
    miner=(14.65, -58, "Mineiro"),
    courier=(6.55, 14.9, "Aprendiz de Pallet"),
    angler=(9.53, 33, "Pescador"),
    vendor=(48.8, -66.3, "Comprar com o mascate"),
    climber=(52.4, -66.2, "Alpinista"),
    nico=(41, -54.1, "Duelar com Nico"),
    lara=(44.3, -62.5, "Duelar com Lara"),
    tadeu=(36.6, -68, "Duelar com Tadeu"),
    ivo=(78.6, -39.4, "Duelar com Ivo"),
    dalia=(90.2, -54, "Duelar com Dália"),
    moon=(*route3.MOUTH, "Entrar no Monte Lua"),
    **moon.SPECIAL,
    **depths.SPECIAL,
    cave_in=(57, 9, "Entrar na gruta"),
    cave_out=(81, 22, "Voltar à Rota 1"),
    chest=(81, 5, "Estojo da Lia"),
    **{f"terminal_{k}": (x, y, "Usar o terminal do Vale") for k, (x, y, _) in TERMINALS.items()},
    well=(16, 15, "Chafariz da praça"),
    hive=(2, 25, "Colmeias"),
    wreck=(-14, 33.78, "Barco encalhado"),
    harbor=(9, 35, "Píer dos pescadores"),
    **leste.SPECIAL,
    **sul.SPECIAL,
)
TITLES = dict(
    care="Centro Pokémon de Pallet", shop="Poké Mart de Pallet", gym="Ginásio de Pewter",
    r3_care="Centro Pokémon do sopé", r3_shop="Trailer do mascate",
    **leste.TITLES,
    **sul.TITLES,
)
CITIES = [
    ("Pallet", "care", "shop"),
    ("Viridian", "vr_care", "vr_shop"),
    ("Pewter", "pw_care", "pw_shop"),
    (route3.CAMP, "r3_care", "r3_shop"),
    *leste.CITIES,
    *sul.CITIES,
]


# Caixas abertas da superfície: x, y, largura, altura. Fora delas, ao norte, é maciço de rocha.
OPEN = [(-23, -6, 86, 44), (28, -24, 32, 23), (35, -31, 18, 7), (14, -45, 24, 18), (6, -52, 16, 10), (-1, -71, 28, 20),
        *route3.OPEN, *leste.OPEN, *sul.OPEN]


def door(key):
    return point(*BUILDINGS[key][:2]) + V(0, 39)


def area(pos):
    """Interior em que a posição está, ou None na superfície."""
    return areas.at(cell(pos))


def _band(y):
    return 2 if y >= sul.TOP - .5 else 1 if y >= leste.TOP - .5 else 0


def eastern(pos):
    """Terras além do Monte Lua (Leste ou Sul)."""
    inner = area(pos)
    y = (pos.y - ORIGIN.y) / SIZE if not inner else inner.entry[1]
    return y >= leste.TOP - .5


def towns(pos):
    """Cidades alcançáveis a pé da superfície em que a posição está."""
    inner = area(pos)
    y = (pos.y - ORIGIN.y) / SIZE if not inner else inner.entry[1]
    b = _band(y)
    return [c for c in CITIES if _band(BUILDINGS[c[1]][1]) == b]


def nearest(pos):
    inner = area(pos)
    if inner:
        return next(c for c in CITIES if c[0] == inner.city)
    return min(towns(pos), key=lambda c: pos.distance_squared_to(door(c[1])))


def directions(g, shop=False):
    """Caminho até o Centro ou o Mart mais próximo."""
    kind = "Poké Mart" if shop else "Centro"
    if area(g.pos):
        return f"{kind} de {nearest(g.pos)[0]}   •   Volte primeiro para a rua"
    city, key = min(
        ((c[0], c[2 if shop else 1]) for c in towns(g.pos)),
        key=lambda c: g.pos.distance_squared_to(door(c[1])),
    )
    d = (door(key) - g.pos) / SIZE
    where = TITLES[key] if city == route3.CAMP else f"{kind} de {city}"
    return (
        f"{where}   •   {abs(round(d.x))} passos a {'leste' if d.x > 0 else 'oeste'}"
        f" e {abs(round(d.y))} ao {'sul' if d.y > 0 else 'norte'}"
    )


def region(pos):
    x, y = cell(pos)
    inner = areas.at((x, y))
    if inner:
        return inner.name
    if y >= sul.TOP:
        return sul.region(x, y)
    if y >= leste.TOP:
        return leste.region(x, y)
    if y < -51 and x >= 27:
        return route3.region(x, y)
    if y < -51:
        return "Pewter"
    if y < -44:
        return "Encostas da Rota 2"
    if y < -29:
        return "Floresta de Viridian"
    if y < -23:
        return "Rota 2"
    if y < -1 and x >= 28:
        return "Viridian"
    if x >= 37:
        return "Rota 1"
    if y >= 30:
        return "Costa de Pallet"
    return "Pallet"


def patrol_route(x, y):
    return [
        tuple(point(x + dx, y + dy))
        for dx, dy in [(0, 0), (1, 0), (1, 1), (-1, 1), (-1, 0)]
    ]


def pocket(start, reach=9):
    """Células ligadas a pé a `start`, sem ir mais longe que `reach`."""
    free, seen, queue = world().free, {start}, [start]
    while queue:
        x, y = queue.pop()
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = x + i, y + j
            if q not in seen and max(abs(q[0] - start[0]), abs(q[1] - start[1])) <= reach and all(
                free(point(x + i * f, y + j * f)) for f in (.25, .5, .75, 1)
            ):
                seen.add(q)
                queue.append(q)
    return seen


def companions(g, specs):
    """Mais indivíduos por ponto de encontro, para lutas contra grupos.

    Cada ponto é uma hunt cheia. Os extras ficam em volta do ponto original, em chão livre, longe da trilha.
    Um gerador à parte preserva os sorteios do jogo.
    """
    from random import Random
    from vale.gameplay.spawns import WildSpawn

    rng = Random()
    rng.setstate(g.roll.getstate())
    free, material = world().free, world().material
    homes = [cell(V(s["route"][0])) for s in specs]
    out = []
    for s in specs:
        if "when" in s:      # quem só aparece à noite tem grupo próprio
            continue
        x, y = HUNTS[s["id"]]
        want = SPARSE if s["respawn"] >= 40 else CROWD[s.get("temper", "arisco")] - 3 * (s["id"] in FIRST)
        made, linked = 0, pocket((round(x), round(y)))
        for dx, dy in GROUP:
            if made == want - 1:
                break
            at = x + dx, y + dy
            route = [V(q) for q in patrol_route(*at)]
            if (
                all(free(a.lerp(b, k / 4)) for a, b in zip(route, route[1:]) for k in range(5))
                and all(material(q) not in (1, 2) for q in route)
                and all(cell(q) in linked for q in route)
                and region(route[0]) == region(point(x, y))
                and min(V(at).distance_to(h) for h in homes) >= APART
            ):
                made += 1
                homes.append(at)
                spec = dict(s, id=f"{s['id']}#{made + 1}", route=route)
                out.append(WildSpawn(spec, 300 + len(out), rng))
    return out


def arrive(g, pos):
    g.footsteps = []
    g.target_locked = False
    if g.spawns.selected:
        g.spawns.release(g)
    from vale.gameplay import mob
    mob.scatter(g)
    g.pos = pos.copy()
    g.calm_until = g.t + 3
    g.pet = next(
        (
            g.pos + d
            for d in (V(52, 6), V(-52, 6), V(0, 48), V(0, -48))
            if g.field.free(g.pos + d)
        ),
        g.pos.copy(),
    )
    g.goal = None
    g._cam_pos = g._cam_target()
    g.world_state = g.observers.snapshot(g)


# Posto inicial, destino da ronda e tempo de observação nas paradas.
ROUNDS = {
    "guide": ((10.35, 14.9), 1.5),
    "scout": ((42.05, -13.32), 0.8),
    "miner": ((13, -58), 1.25),
    "geologist": ((11.5, -58), 1.25),
    "gardener": ((40.85, -13.32), 1.25),
    "courier": ((9, 14.9), 1.5),
    "angler": ((9.53, 34.44), 2.2),
    "leader": ((83.08, -26.35), 1.1),
    "vendor": ((50.08, -66.3), 1.4),
    "climber": ((51.1, -66.2), 1.2),
    "nico": ((42.7, -54.1), 1.4),
    "lara": ((45.9, -62.5), 1.8),
    "tadeu": ((38.2, -68), 2.),
    "ivo": ((80.2, -39.4), 1.6),
    "dalia": ((88.8, -54), 1.8),
    **leste.ROUNDS,
    **sul.ROUNDS,
}


def occupied(g, q):
    if hasattr(g, "guide_pos") and q.distance_to(g.guide_pos) < 30:
        return True
    return any(
        q.distance_to(pos) < 30 for _, pos in getattr(g, "residents", {}).values()
    )


def closest(g, pos):
    """Jogador mais perto. No mundo online o morador também atende os vizinhos."""
    people = [g.pos] + ([q.pos for q in g.net.visible()] if g.net else [])
    return min(people, key=pos.distance_squared_to)


def step_residents(g, dt):
    if getattr(g, "chat_left", 0) > 0 and region(g.pos) != g.chat_city:
        g.chat_left = 0
    if getattr(g, "chat_left", 0) > 0:
        g.chat_left = max(0, g.chat_left - dt)
        if any(closest(g, g.residents[k][1]).distance_to(g.residents[k][1]) < 102 for k in g.chat_pair):
            g.chat_left = 0
    for key, (actor, pos) in getattr(g, "residents", {}).items():
        focus = g.pos - pos
        if focus.length_squared() > 900**2:
            continue
        if g.duel and key == g.duel.cfg["who"]:
            actor.walking = False
            actor.look(V(0, 1) if g.duel.gym else g.pet - pos)
            continue
        destination, rest = ROUNDS[key]
        index, wait = g.rounds[key]
        actor.walking = False
        focus = closest(g, pos) - pos
        if focus.length() < 102:
            actor.look(focus)
        elif g.chat_left > 0 and key in g.chat_pair:
            actor.look(g.residents[life.PARTNER[key]][1] - pos)
        elif wait > 0:
            wait -= dt
            actor.look(life.rest_direction(key, index))
        else:
            targets = [SPECIAL[key][:2], destination]
            if key == "leader":
                targets.extend([(81.5, -26.35), (79.92, -26.35)])
            delta = point(*targets[index]) - pos
            if delta.length() < 1:
                wait = life.CAST if key == "angler" and index == 1 else rest
                if index == 0 and key in life.WORK:
                    wait = life.WORK[key]
                actor.look(life.rest_direction(key, 1 - index))
                if key in life.PARTNER and index == 1:
                    other = life.PARTNER[key]
                    if g.rounds[other][0] == 1:
                        # Aguardar o parceiro que parou para atender o jogador.
                        distance = g.residents[other][1].distance_to(
                            point(*ROUNDS[other][0])
                        )
                        wait = max(
                            rest, distance / g.residents[other][0].rig.speed + 0.4
                        )
                index = (index + 1) % len(targets)
            else:
                actor.move(pos, delta, dt, g.field.free, delta.length())
        g.rounds[key] = index, wait
        actor.react(dt, focus=focus)

    # Só conversam ao se encontrarem. A aproximação do jogador tem prioridade.
    if getattr(g, "residents", None) and g.chat_left == 0:
        city = region(g.pos)
        pair = life.PAIRS.get(city)
        if pair and all(
            g.rounds[k][0] == 0
            and g.rounds[k][1] > 0
            and g.residents[k][1].distance_to(g.pos) < 900
            and 102 <= g.residents[k][1].distance_to(closest(g, g.residents[k][1]))
            for k in pair
        ):
            g.chat_left = life.TALK
            g.chat_pair = pair
            g.chat_city = city
            g.encounters[city] += 1
            g.chat_count = g.encounters[city]
            for key in pair:
                g.rounds[key] = (0, 0)
    travelers.step(g, dt)
    if not hasattr(g, "route_guide") or g.pos.distance_to(g.guide_pos) > 950:
        return
    actor = g.route_guide
    focus = closest(g, g.guide_pos) - g.guide_pos
    actor.walking = False
    if focus.length() < 105:
        actor.look(focus)
    elif g.guide_wait > 0:
        g.guide_wait -= dt
        actor.look(V(0, -1 if g.guide_stop == 0 else 1))
    else:
        delta = point((50.7, 56.55)[g.guide_stop], 15.25) - g.guide_pos
        if delta.length() < 1:
            g.guide_stop ^= 1
            g.guide_wait = 1.3
        else:
            actor.move(g.guide_pos, delta, dt, g.field.free, delta.length())
    actor.react(dt, focus=focus)


def start(g):
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion

    g.chat_left = 0
    g.chat_count = -1
    g.encounters = {name: -1 for name in life.PAIRS}
    g.chat_pair = ()
    g.chat_city = None

    g.residents = {
        key: (Motion(RIGS[key], seed=80 + i), point(*SPECIAL[key][:2]))
        for i, key in enumerate(ROUNDS)
    }
    g.rounds = {key: (1, 0) for key in ROUNDS}
    g.travelers = []
    g.route_guide = Motion(RIGS["route_guide"], seed=71)
    g.guide_pos = point(51, 15.25)
    g.guide_stop = 1
    g.guide_wait = 0
    from vale.gameplay.spawns import SpawnManager
    from vale.world import east

    specs = [
        dict(s, route=patrol_route(*HUNTS[s["id"]]))
        for k in ("trilha_cedro", "queda", "gruta", "woodlands", "rota3", "monte_lua", *depths.ALL, "leste", "sul")
        for s in east.MAPS[k]["extra_spawns"]
    ]
    g.spawns = SpawnManager([s for s in specs if "when" not in s], g.roll)
    g.spawns.spawns += companions(g, specs)
    for s in specs:
        if "when" in s:
            g.spawns.spawns += moon.ring(s, Random(s["id"]))
    g.route = [V(p) for p in patrol_route(53, 20)]
    g.initial_route = g.route.copy()
    g.foe = g.route[-1].copy()
    g.ai = g.primary_ai(g.foe)
    g.spawns.restore(g)
    arrive(g, point(16, 12.8))
    g.msg(
        "Pallet   •   Centro ao norte, laboratório ao sul e Rota 1 pela ponte a leste"
    )


def modern(i, w, x, y):
    """Troca a peça antiga pela da cidade nova, com variação fixa por lugar."""
    swap = next((swap for box, swap in ZONES if box.collidepoint(x, y)), {})
    if i not in swap:
        return i, w
    kinds, k = swap[i]
    i = kinds[int(abs(x * 7.3 + y * 3.7)) % len(kinds)]
    return i, round(w * k * (.5 if i in THIN else 1))


def door_shift(i):
    return SHIFT.get(i, 0)


def art(i, part=""):
    """Desenho original de uma peça moderna, no dobro do tamanho de jogo."""
    return pg.image.load(ROOT / ("viridian" if i < 260 else "cidades") / f"{i}{part}.png").convert_alpha()


@lru_cache(None)
def sprite(i, w):
    if i in MODERN:
        a = art(i)
        return shrink(a, (w, round(w * a.height / a.width)))
    if i == QUARTZ:
        def crystals(stone):
            base = sprite(80, w)
            stone.blit(base, (0, 0))
            for x, y, h in [(30, 18, 12), (34, 22, 8), (12, 23, 6)]:
                pg.draw.polygon(stone, "#294558", [(x - 4, y), (x - 2, y - h), (x + 1, y - h - 2), (x + 4, y - 2)])
                pg.draw.polygon(stone, "#77b8c8", [(x - 3, y - 1), (x, y - h), (x + 3, y - 3)])
                pg.draw.line(stone, "#d9ffff", (x - 2, y - 3), (x, y - h))

        return sketch(sprite(80, w).get_size(), crystals)
    if i == WRECK:
        from vale.world.library import sprite as old

        return old("wreck", w)
    if abs(i) == CLIFF:
        from vale.world.library import sprite as old

        return old("cliff", w, flip=i < 0)
    if i < 0:
        def turn(im, k):
            return pg.transform.flip(im, True, False)

        return along(turn(sprite(-i, w), 1), sprite(-i, w), turn)
    path = ROOT / f"{i}.png"
    a = pg.image.load(path).convert_alpha()
    size = (w, round(w * a.height / a.width))
    out, fine = pg.transform.scale(a, size), detail.atlas(path, a.get_size())
    if fine:
        fine = fine[0].convert_alpha()
        give(out, lambda k: pg.transform.smoothscale(fine, (round(size[0] * k), round(size[1] * k))))
    return out


@lru_cache(12)
def ground(i, j):
    file = ROOT / "ground" / f"{i}-{j}.png"
    if i < 0 or j < 0 or not file.exists():
        a = pg.Surface((1024, 1024))
        a.fill("#131019")
        return a
    # O nome da versão detalhada guarda o selo do desenho de origem.
    data = file.read_bytes()
    fine = detail.ROOT / "maps/vale/ground" / f"{i}-{j}-{sha256(data).hexdigest()[:8]}.webp"
    if fine.is_file():
        return pg.image.load(fine).convert()
    return pg.transform.scale_by(pg.image.load(file).convert(), 2)


@lru_cache(1)
def rail():
    s = pg.Surface((592, 70), pg.SRCALPHA)
    for y in [20, 39]:
        for d, c in [(0, "#41251c"), (-3, "#8c4e28"), (-5, "#d09450")]:
            pg.draw.rect(s, c, (8, y + d, 576, 8 if not d else 5))
    for x in range(8, 585, 72):
        pg.draw.rect(s, "#3b2119", (x - 8, 8, 16, 53))
        pg.draw.rect(s, "#ae6c36", (x - 5, 8, 9, 51))
        pg.draw.rect(s, "#e6ae69", (x - 5, 8, 3, 51))
        for j in (18, 43):
            pg.draw.rect(s, "#503531", (x - 8, j, 16, 7))
            pg.draw.rect(s, "#a29777", (x - 6, j, 12, 2))
        for w, c in [(16, "#482417"), (13, "#e5b071"), (8, "#ba7136")]:
            pg.draw.ellipse(s, c, (x - w // 2, 7 - w // 3, w, w * 2 // 3))
    return s


def rails(s, props, pos, pier):
    if pier:
        for i in [0, 128]:
            for j in [-140, -42, 54, 144]:
                p = pos + V(i, j)
                pg.draw.rect(s, "#683a20", (p.x - 9, p.y - 26, 18, 36))
                pg.draw.ellipse(s, "#df9a58", (p.x - 9, p.y - 30, 18, 12))
        return
    s.blit(rail(), pos - V(8, 124))
    props.append((rail(), pos + V(-8, 10), pos.y + 70))


def camera(pos, w, h, lean=(0, 0)):
    """Keep the camera inside its own painted region, with room for combat shake.

    `lean` puxa o quadro para o lado da luta."""
    result = pos - V(w / 2, h * (.5 + 45 / 660)) + lean
    inner = area(pos)
    if not inner:
        # Look up towards the ridge as the path climbs north.
        x, y = (pos - ORIGIN) / SIZE
        result.y -= 145 * h / 660 * max(0, min(1, (14 - y) / 4, (y + 1) / 6, (x - 50) / 5))
        if y >= sul.TOP:
            result.x = max(point(sul.WEST + .5, 0).x, min(result.x, point(sul.EAST + .5, 0).x - w))
            result.y = max(point(0, sul.TOP + .5).y, min(result.y, point(0, sul.BOTTOM + .5).y - h))
        elif y >= leste.TOP:
            result.x = max(point(leste.WEST + .5, 0).x, min(result.x, point(leste.EAST + .5, 0).x - w))
            result.y = max(point(0, leste.TOP + .5).y, min(result.y, point(0, leste.BOTTOM + .5).y - h))
        else:
            result.x = max(point(-31, 0).x, min(result.x, point(63.9, 0).x - w))
            result.y = min(result.y, point(0, leste.TOP - .5).y - h)
    else:
        left, top, right, bottom = inner.view
        result.x = max(point(left, 0).x, min(result.x, point(right, 0).x - w))
        result.y = max(point(0, top).y, min(result.y, point(0, bottom).y - h))
    return result


@lru_cache(1)
def gym_panel():
    s = pg.Surface((64, 128))
    s.fill("#503631")
    for y in range(0, 128, 16):
        for x in range(-16 if y % 32 else 0, 64, 32):
            pg.draw.rect(s, "#806455", (x, y, 31, 15))
            pg.draw.line(s, "#a78464", (x, y), (x + 30, y))
    for y in (5, 102, 118):
        pg.draw.rect(s, "#462c28", (0, y, 64, 9))
        pg.draw.line(s, "#cb9552", (0, y), (64, y), 3)
    return s


@lru_cache(1)
def dais():
    # Escada frontal e passadeira compartilham o eixo e a largura do tapete da arena.
    s = pg.Surface((396, 220), pg.SRCALPHA)

    def slab(x, y, w, h):
        for inset, color in enumerate(("#34252a", "#583f37", "#e7b66b", "#92704c")):
            pg.draw.rect(
                s,
                color,
                (x + inset, y + inset, w - 2 * inset, h - 2 * inset),
                border_radius=5 - inset,
            )
        for row, j in enumerate(range(y + 4, y + h - 4, 16)):
            for k in range(x + 4, x + w - 4, 32):
                pg.draw.rect(
                    s,
                    ("#8d7c70", "#938377", "#84746b")[(row * 13 + k // 32) % 3],
                    (k, j, min(31, x + w - 4 - k), min(15, y + h - 4 - j)),
                )

    slab(0, 0, 396, 174)
    slab(8, 0, 380, 161)
    slab(16, 0, 364, 148)
    for width, col in [
        (204, "#432328"),
        (200, "#ebae55"),
        (194, "#772129"),
        (182, "#902e2d"),
    ]:
        pg.draw.rect(s, col, (198 - width // 2, 4, width, 142))
    crest = sprite(138, 134)
    s.blit(crest, crest.get_rect(center=(198, 75)))
    for j in range(5):
        y = 140 + j * 16
        x = 78 - j * 4
        for dy, h, c in [
            (0, 16, "#372426"),
            (1, 13, "#6a5750"),
            (1, 8, "#aa9781"),
            (1, 2, "#ead3a4"),
        ]:
            pg.draw.rect(s, c, (x, y + dy, 396 - 2 * x, h))
        for width, color in [
            (204, "#462326"),
            (200, "#dda74c"),
            (194, "#691c22"),
            (181, "#822229"),
        ]:
            pg.draw.rect(s, color, (198 - width // 2, y, width, 16))
        pg.draw.rect(s, "#a63833", (102, y, 192, 8))
        pg.draw.line(s, "#c96143", (102, y), (293, y))
        pg.draw.line(s, "#481620", (98, y + 15), (298, y + 15), 2)
    for x, i in [(58, -139), (338, 139)]:
        statue = sprite(i, 86)
        rect = statue.get_rect(midbottom=(x, 130))
        s.blit(pedestal(i, 86), rect.move(-6, 0))
        s.blit(statue, rect)
    return s


def gym_walls(s, cam):
    for x in range(72, 92):
        s.blit(gym_panel(), point(x, -32.5) - cam - V(32, 0))
        s.blit(gym_panel(), point(x, -7.5) - cam - V(32, 0))
        if x in (74, 78, 85, 89):
            banner = point(x, -32.25) - cam
            for scale, color in [(1, "#e6b35a"), (0.84, "#a03c2f")]:
                pg.draw.polygon(
                    s,
                    color,
                    [
                        banner + V(i * scale, j * scale)
                        for i, j in [
                            (-23, 0),
                            (23, 0),
                            (23, 77),
                            (0, 96),
                            (-23, 77),
                        ]
                    ],
                )
            pg.draw.circle(s, "#edb655", banner + V(0, 44), 11, 3)
    for y in range(-32, -7, 2):
        for x in (71, 72, 91, 92):
            s.blit(gym_panel(), point(x, y) - cam - V(32, 32))


# Layout coordinates are half the native resolution of the grotto painting.
# Anchor the stairs, north landing and south tunnel to the same world transform.
GROTTO_TOP = point(64.5, 1.0625)
GROTTO_SCALE = V(2.75, 2.875)


@lru_cache(1)
def grotto_floor():
    floor = pg.Surface((768, 512))
    pg.draw.polygon(
        floor,
        "white",
        [
            (363, 468),
            (362, 391),
            (341, 375),
            (288, 351),
            (248, 320),
            (246, 287),
            (121, 229),
            (150, 194),
            (199, 170),
            (226, 160),
            (301, 184),
            (354, 164),
            (365, 145),
            (365, 109),
            (319, 101),
            (347, 100),
            (427, 100),
            (451, 99),
            (407, 110),
            (407, 149),
            (429, 183),
            (523, 161),
            (590, 155),
            (646, 202),
            (647, 249),
            (600, 283),
            (577, 334),
            (626, 369),
            (604, 397),
            (481, 392),
            (434, 356),
            (407, 381),
            (405, 468),
        ],
    )
    for x, y, w, h in [
        (231, 227, 42, 21),
        (318, 266, 22, 9),
        (408, 280, 19, 10),
        (539, 252, 35, 18),
        (546, 359, 39, 17),
        (566, 188, 19, 9),
    ]:
        pg.draw.ellipse(floor, "black", (x - w, y - h, w * 2, h * 2))
    return pg.mask.from_threshold(floor, "white", (1, 1, 1, 255))


def grotto_free(pos):
    x, y = (pos - GROTTO_TOP).elementwise() / GROTTO_SCALE
    return (
        0 <= x < 768 and 0 <= y < 512 and bool(grotto_floor().get_at((int(x), int(y))))
    )


@lru_cache(1)
def grotto():
    image = pg.image.load(MAPS_DIR / "gruta.png").convert()
    return pg.transform.smoothscale(image, V(768, 512).elementwise() * GROTTO_SCALE)


def draw_grotto(g, s, cam):
    origin = GROTTO_TOP - cam
    s.blit(grotto(), origin)
    # Reflections stay within the pool, below the rope and west of the footpath.
    for i, (u, v) in enumerate(
        [(94, 296), (142, 325), (87, 375), (199, 351), (171, 406)]
    ):
        shine = sin(g.t * 2 + i * 2.4)
        if shine > 0:
            pt = origin + V(u, v).elementwise() * GROTTO_SCALE
            pt.x += 7 * shine
            pg.draw.line(s, "#97e7e1", pt, pt + V(12 * shine, 0), 2)
    # The lock catches the light only while the case is still inside.
    if not g.progress.crystal_loot:
        tip = origin + V(388, 69).elementwise() * GROTTO_SCALE
        size = round(7 * max(0, sin(3 * g.t)) ** 8)
        if size:
            pg.draw.line(s, "#fff3b0", tip - V(size, 0), tip + V(size, 0), 2)
            pg.draw.line(s, "#fffacd", tip - V(0, size), tip + V(0, size), 2)


class Valley:
    def __init__(self):
        self.tiles = {}
        self.props = defaultdict(list)
        self.block = defaultdict(list)
        self.rng = Random(704)
        self.mask = pg.image.load(ROOT / "ground" / "materials.png")
        self.thickets = {}
        self.layout()
        for c, t in self.tiles.items():
            if not areas.at(c) and t not in ("#", "H"):
                self.tiles[c] = ".:+~=^"[self.material(point(*c))]
        self.decorate()

    def box(self, x, y, w, h, t):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.tiles[i, j] = t

    def layout(self):
        # Bounds of the connected outdoor regions. Road and shore contours come from
        # the same baked material layer that painted the ground, not cell averages.
        for box in OPEN:
            self.box(*box, ".")
        for y, row in enumerate((DATA_DIR / "vale_pilot.txt").read_text().splitlines()):
            for x, t in enumerate(row):
                if t in "#H":
                    self.tiles[x, y] = t
        self.box(8, 4, 2, 1, "H")
        # Arena 20 × 24 da planta do ginásio, com entrada dupla ao sul.
        self.box(73, -30, 18, 22, "+")
        self.box(81, -8, 2, 1, "H")
        # Monte Lua: chão, trilha, água e rocha saem da máscara pintada.
        for inner in areas.AREAS:
            if not inner.key:
                continue
            x0, y0, x1, y1 = inner.bounds
            open_, wet = ("." if inner.sky else "c"), ("L" if inner is areas.FORNO else "~")
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.tiles[x, y] = {0: open_, 1: ":", 3: wet}.get(self.material(point(x, y)), "w" if inner.sky else "m")
        for inner in (areas.MISTY, areas.SURGE, areas.ERIKA, areas.SABRINA, areas.KOGA, areas.BLAINE, areas.LANCE):        # os salões vêm prontos do terreno
            x0, y0, x1, y1 = inner.bounds
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.tiles[x, y] = {2: "+", 3: "~"}.get(self.material(point(x, y)), "#")
        # Represent the same shoreline and ledges in the chart as in the scene.
        for j in range(3, 24):
            for i in range(69, 96):
                if grotto_free(point(i, j)):
                    self.tiles[i, j] = "c"

    def material(self, pos):
        x, y = (pos - ORIGIN) / 2
        u, v = 1024 + floor(x), 2560 + floor(y)
        w, h = self.mask.get_size()
        if not (0 <= u < w and 0 <= v < h):
            return 0
        return self.mask.get_at((u, v)).r

    def add(self, x, y, i, w, solid=0, base=None):
        i, w = modern(i, w, x, y)
        if 7 <= x <= 10 and 4 <= y <= 7:
            return
        pos = point(x, y)
        if i not in (BOAT, 315) and self.material(pos) == 3:
            return
        # Raiz não fica na água, e pedra ou tronco caído não fica em cima da trilha.
        if i in CROWNS and any(self.material(point(x + u, y + v)) == 3 for u in (-0.6, 0, 0.6) for v in (-0.3, 0.35)):
            return
        if i in (78, 80, 79) and w < 76 and any(self.material(point(x + u, y)) in (1, 2, 3) for u in (-0.4, 0, 0.4)):
            return
        self.props[cell(pos)].append((i, w, pos))
        if solid:
            self.block_base(pos, base or round(w * 0.81), solid)

    def block_base(self, pos, width, solid):
        rect = pg.Rect(0, 0, width, solid)
        rect.midbottom = pos + V(0, 5)
        for j in range(cell(V(rect.topleft))[1], cell(V(rect.bottomright))[1] + 1):
            for k in range(cell(V(rect.topleft))[0], cell(V(rect.bottomright))[0] + 1):
                self.block[k, j].append(rect)

    def free(self, pos):
        c = cell(pos)
        inner = areas.at(c)
        if inner is areas.CAVE:
            return grotto_free(pos)
        if self.tiles.get(c) in (None, "#"):
            return False
        kind = self.material(pos)
        if kind in (3, 5):
            return False
        # Impede caminhar sobre o guarda-corpo, inclusive perto dos acessos.
        if kind == 4:
            x, y = (pos - ORIGIN) / 64
            if y >= sul.TOP:
                if not sul.stands(x, y):
                    return False
            elif y > leste.TOP:
                if not leste.stands(x, y):
                    return False
            elif y < 20 and abs(y - 16) > 0.86:
                return False
            elif y > 30 and (abs(x - 9) > 0.86 or y > 36.32):
                return False
        return not any(r.collidepoint(pos) for r in self.block.get(c, ()))

    def decorate(self):
        self.block_base(point(81.5, -26.9), 390, 220)
        r = self.rng
        add = self.add
        for key, (x, y, i, w) in BUILDINGS.items():
            offset = door_shift(i)
            add(x + offset * w / SIZE, y, i, w, round(w * 0.63), round(w * 0.93))
        # Pallet: clear sightlines along both streets, planted yards behind the curbs.
        for a in [
            (*SPECIAL["wreck"][:2], WRECK, 78, 88),
            (25.72, 17.83, 86, 60, 18, 17),
            (39, 14.75, 86, 60, 20, 18),
            (22, -37, 151, 157, 46),
            (81.5, -16, 138, 435),
        ]:
            add(*a)
        for x in (26.77, 36.22):
            for y in (14.72, 17.37):
                add(x, y, 88, 41, 18, 18)
        for x in (76, 87):
            for y in (-24, -15):
                add(x, y, 140, 85, 34)
                add(x, y - 1.85, 134, 62)
        for x in (78, 84):
            add(x, -11, 139, 145, 55)
        # Fences use shared posts. Leave openings at the actual walking lines.
        for x, y, n in [
            (10.9, 14, 2),
            (23.63, 14.47, 3),
            (36.98, 14.57, 4),
            (36.85, 17.58, 3),
            (5, 18.35, 3),
            (10.1, 18.14, 4),
            (18.63, 18.23, 4),
        ]:
            for k in range(n):
                add(x + k * 0.83, y, 84, 63, 14, 56)
                if k % 2 == 0:
                    add(x + k * 0.83, y + 0.18, 77, 47)
        for x in (-19, -13, -6, 1, 6, 12, 17, 22):
            add(x, 32.5 + sin(x * 0.41), 146, r.randint(143, 196), 23, 30)
        add(6.52, 35.79, BOAT, 160)
        # A wooded shoulder on the west, a broken outcrop on the east.
        # The mine mouth opens onto the last two metres of the dirt path.
        for item in [
            (53.38, 3.8, 73, 164, 32, 44),
            (52.52, 4.8, 72, 185, 40, 55),
            (60.45, 3.62, 73, 151, 29, 37),
            (61.82, 4.59, 72, 217, 39, 49),
            (52.3, 7.8, 72, 203, 32, 49),
            (53.5, 6.7, 73, 152, 29, 39),
            (56.4, 5.8, CLIFF, 203, 425, 397),
            (53.8, 7.47, -CLIFF, 138, 265, 292),
            (59.65, 7.86, CLIFF, 164, 311, 324),
            (56.83, 8.33, -CLIFF, 200, 370, 421),
            (54.81, 8.53, 81, 155, 61),
            (59.15, 8.47, -81, 152, 74),
            (60.3, 7.8, 73, 166, 34, 45),
            (61.6, 8.3, 72, 191, 31, 46),
            (54.1, 8.32, 80, 156, 52),
            (57, 9, 130, 225, 121),
            (59.65, 8.87, -80, 133, 49),
            (60.56, 9.63, -81, 106, 51),
            (53.25, 9.38, 73, 147, 31, 36),
            (54.87, 9.4, -80, 95, 31),
            (55.3, 9.59, 79, 47),
            (58.96, 9.12, 79, 62),
            (59.42, 9.44, 78, 51),
            (61.73, 10.5, 73, 164, 28, 38),
        ]:
            add(*item)
        for x, y, i, w in [
            (6, -51.3, 80, 135),
            (7.6, -50.75, 81, 164),
            (9.3, -51.2, -80, 105),
            (10.5, -51, 81, 86),
            (15.7, -50.9, -81, 120),
            (17.25, -51.35, 80, 150),
            (18.9, -51.15, 81, 166),
            (20.3, -50.71, 80, 91),
        ]:
            add(x, y, i, w, 48)
        # Orchards, pockets of shade, flower beds and the edge of the woods.
        for x, y, which, w in [
            (12, 10.65, 72, 210),
            (19.95, 10.4, 74, 185),
            (25.35, 12.4, 72, 163),
            (5.37, 12.3, 72, 207),
            (3.4, 13, 74, 170),
            (12.35, 12.28, 73, 102),
            (19.05, 12.3, 73, 97),
            (7.32, 18.28, 74, 157),
            (12.55, 19.12, 72, 127),
            (19.1, 19.28, 74, 127),
            (23.77, 18.79, 72, 157),
            (26.2, 20.52, 73, 108),
            (37.5, 14, 72, 152),
            (39.28, 12.72, 73, 104),
            (37.5, 19.63, 74, 197),
            (40.3, 18.87, 72, 157),
            (46.6, 14.6, 72, 175),
            (46, 19, 74, 158),
            (17.84, 23.21, 72, 171),
            (24.45, 23, 73, 109),
            (12.72, 27.53, 74, 140),
            (16, 27.8, 74, 169),
            (19.95, 28, 74, 149),
            (22, 27.5, 74, 171),
            (29, -38, 149, 179),
            (28, -34, 73, 104),
            (27, -34, 149, 180),
            (24, -33, 73, 107),
            (23, -34, 72, 195),
            (33, -38, 149, 186),
            (25, -40, 72, 171),
            (31, -31, 149, 173),
        ]:
            add(x, y, which, w, 27, 37)
            add(x - 0.68, y + 0.12, 76, 63, 16, 43)
            add(x + 0.5, y + 0.14, 77, 49)
        for x, y, n in [
            (11.4, 13, 5),
            (23.9, 13.92, 6),
            (10.4, 18.04, 6),
            (16.95, 18.5, 5),
            (4.14, 12.9, 4),
            (9, 9, 9),
            (37.23, 13.6, 5),
        ]:
            for j in range(n):
                add(
                    x + j * 0.41,
                    y + r.uniform(-0.18, 0.18),
                    [76, 77, 77][j % 3],
                    r.randint(39, 57),
                )
        for x, y, i, w in (*VIRIDIAN, *PALLET_STREET, *PEWTER_STREET, *CAMP_YARD):
            add(x, y, i, w, *(STREET[i][::-1] if i in STREET else (22, 30) if i in CROWNS else ()))
        for item in route3.DECOR:
            add(*item)
        for item in moon.fixed():
            add(*item)
        moon.solids(self)
        for item in (*depths.fixed(), *leste.decor(), *sul.decor(), *leste.mouth(50.6, -30.0)):
            add(*item)
        for x, y in leste.BOATS:
            add(x, y, 315, 132)
        depths.solids(self)
        self.wilds()

    def walled(self, x, y):
        """Planta não nasce dentro da parede de um prédio."""
        for u, v, i, w in BUILDINGS.values():
            left = u + door_shift(i) * w / SIZE
            if abs(x - left) < w / 128 + 0.3 and v - w * 0.55 / SIZE < y < v + 0.2:
                return True

    def wilds(self):
        reserved = list(BUILDINGS.values())
        placed = []
        for x, y in sorted(self.tiles):
            if y >= leste.TOP:
                continue
            # Uma mudança de mobiliário não deve deslocar árvores de outra região.
            r = Random(704 * 65536 + (x + 32) * 256 + y + 80)
            if areas.at((x, y)) or (52 <= x <= 62 and 0 <= y <= 10):
                continue
            # Passagem entre a trilha e a clareira do ninho.
            if 29 <= x <= 31 and -39 <= y <= -37:
                continue
            t = self.material(point(x, y))
            if t != 0 or self.walled(x, y):
                continue
            if any(abs(x - u) < 3.2 and v - 3.2 < y < v + 1.2 for u, v, *_ in reserved):
                continue
            if any(
                abs(x - u) < 1.95 and abs(y - v) < 1.65 for u, v, _ in SPECIAL.values()
            ):
                continue
            if 5 < x < 26 and 9 <= y < 19 or 5 <= x <= 12 and y >= 31:
                continue
            if (
                24 <= x <= 39
                and 8 <= y <= 25
                and any(
                    self.material(point(x + u, y + v)) == 3
                    for u, v in [(0, 1), (0, -1), (1, 0), (-1, 0)]
                )
            ):
                continue
            if self.block.get((x, y)):
                continue
            if any(
                abs(x - u) < 2.45 and abs(y - v) < 2.2
                for u, v in [*HUNTS.values(), (53, 20)]
            ):
                rocky = y <= -44 and x < 27
                for _ in range(r.randrange(1, 4)):
                    u, v = r.uniform(-0.44, 0.44), r.uniform(-0.25, 0.43)
                    i, w = 79, r.randrange(20, 46)
                    # Na encosta, pedras esparsas e capim ralo em vez da mesma pedra em cada casa.
                    if rocky:
                        lot = r.random()
                        if lot > 0.42:
                            continue
                        i = 80 if lot < 0.1 else 77 if lot < 0.14 else 79
                    self.add(x + u, y + v, i, w)
                continue
            east = x >= 27 and y < -51
            forest = -45 < y < -26
            city = CITY.collidepoint(x, y) or PALLET.collidepoint(x, y) or PEWTER.collidepoint(x, y)
            if VILLAGE.collidepoint(x, y) or PLAZA.collidepoint(x, y):
                # Quintais e jardins: flor e arbusto esparsos, com as árvores nos lugares marcados.
                lot = r.random()
                if lot < .26:
                    self.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .2), 77 if lot < .2 else 76, r.randrange(37, 56) + 20 * (lot >= .2))
                continue
            if CITY.collidepoint(x, y) and not y < -26:
                # Gramado urbano: canteiros já têm lugar certo, aqui só flor e capim esparsos.
                if 29 <= x <= 58 and r.random() < .3:
                    self.add(x + r.uniform(-.3, .3), y + r.uniform(-.2, .2), 77, r.randrange(37, 56))
                    continue
                if 29 <= x <= 58:
                    continue
            edge = any(
                (x + i, y + j) not in self.tiles
                for i, j in [(0, 1), (0, -1), (-1, 0), (1, 0)]
            )
            if east:
                # Os pés dos paredões e as subidas ficam limpos.
                if any(self.material(point(x, y + v)) in (1, 2, 5) for v in (-1, 0.6, 1)):
                    continue
                if edge or r.random() < 0.24:
                    tall = edge or r.random() < 0.3
                    i, w = route3.wild(tall, r)
                    if tall:
                        self.add(x, y, i, w, 26, 43 if i != 81 else 70)
                    else:
                        self.add(x + r.uniform(-0.3, 0.3), y + r.uniform(-0.2, 0.3), i, w)
                continue
            if edge and PEWTER.collidepoint(x, y):
                # Borda da serra: copas separadas, sem uma coluna de árvores iguais.
                if (x + y * 2) % 3:
                    continue
                x += r.uniform(-.35, .35)
            if (edge or r.random() < (0.24 if city else 0.63 if forest else 0.175)) and not self.tiles.get((round(x), y)) == "#":
                i = r.choice(
                    [81, 80, 73, 75]
                    if y < -44
                    else [73, 149, 72] if forest else [72, 73, 74]
                )
                if y > 23 and i == 73:      # pinheiro não cresce ao lado das palmeiras
                    i = 74
                w = r.randint(78, 122) if i in (73, 80, 81) else r.randint(146, 211)
                if any(
                    self.material(point(x + u, y - v)) in (1, 2, 4)
                    for u in (-0.65, 0, 0.65)
                    for v in (1, 2, 3)
                ):
                    self.add(x, y, 77 if y > -44 else 80, 47)
                else:
                    self.add(x, y, i, w, 26, 43 if i != 81 else 70)
            elif r.random() < 0.35:
                i, w = r.choice([76, 77, 78, 79] if y > -44 else [80, 79, 77, 76]), r.randrange(37, 73)
                # Tronco e arbusto são peças marcantes: nunca dois iguais por perto.
                gap = {78: 7, 76: 3, 80: 2.5}.get(i)
                if gap and any(k == i and V(x - u, y - v).length() < gap for k, u, v in placed):
                    i = 77 if (x + y) % 2 else 79
                placed.append((i, x, y))
                self.add(x, y, i, w)
        leste.wilds(self, reserved, list(SPECIAL.values()), leste.HUNTS.values(), placed)
        sul.wilds(self, reserved, list(SPECIAL.values()), sul.HUNTS.values())

    def paint(self, g, s, cam):
        x, y = cell(cam)
        g.vale_props = []
        g.vale_lights = []
        inner = area(g.pos)
        if inner is areas.CAVE:
            draw_grotto(g, s, cam)
            return
        ox, oy = map(round, cam - ORIGIN)
        for i in range(ox // 1024, (ox + s.width) // 1024 + 1):
            for j in range(oy // 1024, (oy + s.height) // 1024 + 1):
                s.blit(ground(i + 2, j + 5), (i * 1024 - ox, j * 1024 - oy))
        g.pallet_fx = not inner and g.effects
        g.vale_dense = region(g.pos) == "Floresta de Viridian"
        water.draw(s, g, cam, bool(inner and inner.key))
        if inner is areas.LUA:
            moon.paint(g, s, cam)
        if inner and inner.key:
            depths.paint(g, s, cam)
        if inner is areas.GYM:
            gym_walls(s, cam)
            s.blit(dais(), point(81.5, -26.9) - cam - V(198, 220))
        if inner in (areas.MISTY, areas.SURGE):
            leste.hall(g, s, cam, inner)
        if inner in (areas.ERIKA, areas.SABRINA, areas.KOGA, areas.BLAINE, areas.LANCE):
            sul.hall(g, s, cam, inner)
        for j in range(y - 3, y + 15):
            for i in range(x - 1, x + 20):
                if (i, j) == (8, 6):
                    s.blit(
                        pg.transform.scale(sprite(64, 128), (128, 196)),
                        point(8, 6) - cam - V(32, 164),
                    )
                elif j == 6 and self.tiles.get((i, j)) == "#":
                    height = 192 if i < 18 else 64
                    s.blit(
                        pg.transform.scale(sprite(56, 112), (66, height)),
                        point(i, j) - cam - V(33, height - 32),
                    )
                elif j == -8 and self.tiles.get((i, j)) == "H":
                    s.blit(
                        pg.transform.scale(sprite(64, 64), (64, 64)),
                        point(i, j) - cam - V(32, 32),
                    )
        leste.structures(g, s, cam)
        for x1, y1, w, pi in [(27, 16, 576, False), (8, 34.25, 128, True)]:
            start = point(x1, y1) - cam
            if -w - 50 < start.x < 1160 and -173 < start.y < 850:
                rails(s, g.vale_props, start, pi)
        for j in range(y - 1, y + 19):
            for i in range(x - 4, x + 23):
                if (i, j) not in self.tiles and (i < 67 and j < 32 or i <= leste.EAST and j >= leste.TOP):
                    tree = self.thicket(i, j)
                    if tree:
                        self.place(g, s, tree[0], tree[1], tree[2] - cam)
                for idx, w, pos in self.props.get((i, j), ()):
                    self.place(g, s, idx, w, pos - cam)
        from vale.ui import tale
        tale.paint(g, cam, s.get_rect())
        if g.pallet_fx:
            alive.place(g, s)

    def thicket(self, i, j):
        """Árvore da mata fechada numa casa fora das rotas: (peça, largura, pé) ou None. Fica guardada."""
        if (i, j) in self.thickets:
            return self.thickets[i, j]
        kind, out = self.material(point(i, j)), None
        # Mata fechada ao sul. Na rocha, só alguns pinheiros esparsos.
        lone = kind == 5 and (i * 73 + j * 151) % 17 < 2
        if j >= sul.TOP and (kind == 0 or lone):
            idx, w, dx, dy = sul.filler(i, j)
            out = idx if kind == 0 else 254, w if kind == 0 else 96, point(i, j) + V(dx, dy)
        elif j >= leste.TOP and (kind == 0 or lone):
            if kind == 0 or i < 47:
                idx, w, dx, dy = leste.filler(i, j)
                out = idx if kind == 0 else 254, w if kind == 0 else 96, point(i, j) + V(dx, dy)
        elif kind == 0 or lone:
            idx = 73 if lone else [72, 73, 149, 73][(i * 7 + j * 3) % 4]
            idx, w = modern(idx, (84 if lone else 124) + int(32 * sin(i + j)), i, j)
            out = idx, w, point(i, j) + V(18 * sin(i * 7 + j), 24 * sin(j * 5 + i))
        self.thickets[i, j] = out
        return out

    def place(self, g, s, i, w, foot):
        if foot.x < -w or foot.x > s.width + w or foot.y < -40 or foot.y > s.height + 680:
            return
        if i == BOAT:
            mooring = foot + point(8, 35.09375) - point(6.52, 35.79)
            foot += V(2 * sin(g.t * 1.4), 2.5 * sin(g.t * 2.1))
            bow = foot + V(60, -66)            # argola da popa
            post = mooring - V(0, 15)
            for color, width in [("#563722", 4), ("#e9c684", 2)]:
                pg.draw.lines(
                    s, color, False, [bow, (bow + post) / 2 + V(0, 7), post], width
                )
            for dy in (-3, 0, 3):
                pg.draw.line(s, "#e9c684", post + V(-8, dy), post + V(8, dy + 1), 2)
        a = sprite(i, w)
        rect = a.get_rect(midbottom=foot)
        if not rect.colliderect(s.get_rect()):
            return
        if getattr(g, "pallet_fx", False):
            if i in life.FACADES:
                life.facade(g, rect, i)
            if i in life.TREES:
                a = life.foliage(g, a, i, foot)
                rect = a.get_rect(midbottom=foot)
            if i in life.CHIMNEYS:
                life.smoke(g, rect, i)
        nightlife.register(g, i, w, rect, foot)
        if i in nightlife.GRASS and w < 76 and g.effects:
            a, reach = nightlife.rustle(g, a, foot)
            rect = rect.move(-reach, 0)
        if i == MILL:
            a, blades, hub = turbine()
            nave = V(rect.topleft) + V(103.25, 147.5)
            blades = spin(round(g.t * 13) % 360)
            g.vale_props.append((blades, nave - V(blades.get_size()) / 2, foot.y - 4.9))
            g.vale_props.append((hub, nave - V(20, 20), foot.y - 4.8))
        if abs(i) == 139:
            s.blit(pedestal(i, w), rect.move(-6, 0))
        elif i not in (77, 79, 84, 138, *FLOOR):
            if i in CROWNS:
                shade = shadow(w)
                s.blit(shade, shade.get_rect(center=foot - V(0, w * 0.05)))
            elif i != BOAT:
                spot = sprite(i, w).get_rect(midbottom=foot)
                s.blit(grounded(i, w), (spot.x - contact.PAD, spot.y - contact.PAD))
        if i in BRAZIERS:
            a = brazier(i, w, contact.frame(g.t + foot.x % 7 if g.effects else 0))
        if i in (77, 79, 138, *FLOOR):
            s.blit(a, rect)
        else:
            g.vale_props.append((a, V(rect.topleft), foot.y - 5))

    @lru_cache(1)
    def chart(self):
        a = pg.Surface((154 * 12, 316 * 12))
        a.fill("#19392e")
        a.fill("#131019", ((67 + 25) * 12, 0, a.get_width(), a.get_height()))
        for (x, y), t in self.tiles.items():
            color = {
                "~": "#3784aa",
                "s": "#e2ba76",
                "+": "#b9ae95",
                ":": "#c4935b",
                "=": "#92532c",
                "r": "#927964",
                "f": "#255634",
                "c": "#584254",
                "m": "#231d2b",
                "L": "#e0702a",
                "w": "#c4d2de",
                "^": "#77684f",
            }.get(t, "#618c43")
            pg.draw.rect(a, color, ((x + 25) * 12, (y + 75) * 12, 12, 12))
        for x, y, i, w in BUILDINGS.values():
            pg.draw.rect(
                a,
                "#8d3934" if i == 92 else "#563e36",
                ((x + 23) * 12, (y + 72) * 12, 48, 36),
            )
        # Ao ar livre vale o desenho real, gerado por tools/art/bake_map.py.
        art = pg.image.load(ASSETS_DIR / "ui" / "radar.png")
        a.blit(art, (12, 36), (0, 0, 91 * 12, art.get_height()))
        east = ASSETS_DIR / "ui" / "radar-leste.png"
        a.blit(pg.image.load(east), ((leste.WEST + 25) * 12, (leste.TOP + 75) * 12))
        south = ASSETS_DIR / "ui" / "radar-sul.png"
        if south.exists():
            a.blit(pg.image.load(south), ((sul.WEST + 25) * 12, (sul.TOP + 75) * 12))
        return a


@lru_cache(1)
def turbine():
    """Torre, pás e cubo da turbina, recortados do mesmo desenho."""
    return tuple(shrink(im, (im.width // 2, im.height // 2)) for im in (art(MILL, "-torre"), art(MILL, "-pas"), art(MILL, "-cubo")))


@lru_cache(6)
def spin(angle):
    blades = turbine()[1]

    def turn(im, k):
        return pg.transform.rotozoom(im, -angle, 1)

    return along(turn(blades, 1), blades, turn)


@lru_cache(1)
def world():
    return Valley()


@lru_cache(8)
def pedestal(index, width):
    """Sombra de contato seguindo cada lado da base de pedra."""
    stone = sprite(index, width)
    depth = round(width * 0.39)
    base = stone.subsurface((0, stone.height - depth, width, depth))
    mask = pg.mask.from_surface(base, 95)
    shade = pg.Surface((width + 12, stone.height + 10), pg.SRCALPHA)
    for offset, strength in [(7, 25), (5, 42), (3, 76), (1, 105)]:
        layer = mask.to_surface(setcolor=(37, 24, 17, strength), unsetcolor=None)
        shade.blit(layer, (6 + offset // 2, stone.height - depth + offset))
    return shade


# A copa faz a sombra redonda. As demais peças usam a própria base.
CROWNS = {72, 73, 74, 75, 146, 149, 250, 251, 252, 253, 254, 255, 281, 282, 291, 292, *leste.CROWNS}
BRAZIERS = {134: (.1, 0, .8, .37), 140: (.1, 0, .8, .2)}


@lru_cache(None)
def grounded(i, w):
    return contact.footing(sprite(i, w))


@lru_cache(None)
def brazier(i, w, n):
    a = sprite(i, w)
    x, y, u, v = BRAZIERS[i]
    box = (round(x * a.width), round(y * a.height), round(u * a.width), round(v * a.height))
    return contact.sway(a, box, n / contact.FRAMES, max(1, w * .035))


@lru_cache(100)
def shadow(w):
    a = pg.Surface((w, int(w * 0.26)), pg.SRCALPHA)
    for j in range(8):
        area = a.get_rect().inflate(-w * j * 0.065, -a.height * j * 0.08)
        pg.draw.ellipse(a, (21, 20, 21, 8 + j * 9), area)
    return a


@lru_cache(1)
def reception():
    """O Centro Pokémon de todas as cidades do Vale. Quem atende é desenhado por `indoors`."""
    from vale.world.pallet import interior
    return interior("vr_care")


def near(g):
    if g.active or g.field.busy or g.attempt or g.duel:
        return None
    from vale.gameplay import stories
    if q := stories.at_spot(g):
        return "conto_" + q.key
    for k in BUILDINGS:
        if door(k).distance_to(g.pos) < 90:
            return k
    nearby = [
        (pos.distance_to(g.pos), k)
        for k, (_, pos) in getattr(g, "residents", {}).items()
        if pos.distance_to(g.pos) < 100
    ]
    if nearby:
        return min(nearby)[1]
    if who := travelers.near(g):
        return who
    for k, (x, y, _) in SPECIAL.items():
        if moon.gone(g, k) or depths.gone(g, k) or east_rooms.gone(g, k):
            continue
        target = (
            g.guide_pos if k == "ranger" and hasattr(g, "guide_pos") else point(x, y)
        )
        if k in getattr(g, "residents", {}):
            target = g.residents[k][1]
        if target.distance_to(g.pos) < 100:
            return k


def title(key, g=None):
    from vale.world.pallet import SITES

    if key.startswith("conto_"):
        from vale.gameplay import stories
        q = stories.BY_KEY[key[6:]]
        return stories.step_of(g, q).label if g else q.title
    if key in travelers.LINES:
        return f"Conversar com {travelers.LINES[key].split(':')[0]}"
    if key in SPECIAL:
        return SPECIAL[key][2]
    return TITLES[key] if key in TITLES else SITES[key][1]


def terminal(g, page):
    """Mercado, clãs e missões no mundo online. Sozinho, os contratos da cidade."""
    if g.net:
        from vale.ui import realm
        realm.show(g, realm.NAMES.index("Mercado"))
    else:
        g.bag, g.board, g.board_page = False, True, page
        g.audio("open")


def interact(g, key):
    from vale.gameplay import duel, stories

    if key.startswith("conto_"):
        stories.show(g, stories.BY_KEY[key[6:]])
    elif key in stories.CAST and stories.talk(g, key):
        pass
    elif key in ("cave_in", "cave_out"):
        g.fishing.cancel()
        arrive(g, point(81, 21) if key == "cave_in" else point(57, 10))
        g.msg(region(g.pos))
    elif key in ("moon", "lua_out"):
        g.fishing.cancel()
        arrive(g, point(*(moon.ENTRY if key == "moon" else areas.LUA.entry)))
        g.msg(region(g.pos))
        from vale.ui import atlas
        atlas.follow(g)
    elif key in depths.SPECIAL:
        depths.interact(g, key)
    elif key in moon.SPECIAL:
        moon.interact(g, key)
    elif key == "chest":
        from vale.world.east import interact

        interact(g)
    elif key in ("gym", "gym_out"):
        g.fishing.cancel()
        arrive(g, point(81, -10) if key == "gym" else door("gym"))
        g.msg(region(g.pos))
    elif key in ("r3_shop", "vendor"):
        g.open_shop()
    elif key.startswith("terminal_"):
        terminal(g, TERMINALS[key[9:]][2])
    elif key in leste.GATES or key in sul.GATES:
        g.fishing.cancel()
        at, inside = leste.GATES[key] if key in leste.GATES else sul.GATES[key]
        arrive(g, point(*at) if isinstance(at, tuple) else door(at))
        g.msg(region(g.pos))
    elif key == "helio":
        g.msg("Hélio: \"Pode levar um fóssil, mas só um! O museu de Pewter guarda para você.\"" if not east_rooms.gone(g, "fossil_kabuto") else
              "Hélio: \"O outro fóssil fica comigo. Um dia alguém vai acordar os dois.\"")
    elif key in east_rooms.SPECIAL:
        east_rooms.interact(g, key)
    elif key in leste.HALLS or key in sul.HALLS:
        g.hall = leste.HALLS[key] if key in leste.HALLS else sul.HALLS[key]
        g.trial = "offer"
        g.audio("open")
    elif key in duel.TRAINERS:
        duel.invite(g, key)
    elif key in travelers.LINES:
        g.msg(travelers.LINES[key])
    elif key in DIALOG:
        g.msg(DIALOG[key])
    elif key == "harbor":
        g.msg("Use K perto da água para pescar.")
    else:
        return False
    return True


DIALOG = {
    **leste.DIALOG,
    **sul.DIALOG,
    "courier": "Levo os recados da praça. O cais fica ao sul, depois da central de expedições.",
    "gardener": "As borboletas voltam quando as flores se abrem. Veja o canteiro!",
    "geologist": "Levo as amostras ao museu. A entrada fica ao norte da praça.",
    "guide": "A rua a leste cruza o lago. Para o cais, siga ao sul.",
    "ranger": "No fim desta estrada, vire ao norte para subir até a gruta.",
    "scout": "Procuro insetos na floresta ao norte. A trilha a oeste leva a Pewter.",
    "miner": "O museu fica ao norte. O ginásio está à direita dele.",
    "climber": "A turma de Pewter abriu o Monte Lua! Siga os braseiros. À noite, ande devagar no último salão.",
    "angler": "Use K perto da água. Com U você escolhe a isca.",
}
