"""Monte Lua: galeria da mina, lago subterrâneo e Salão da Lua.

Coordenadas em casas do Vale. O gerador do terreno e o jogo leem os mesmos traçados.
As Clefairy só aparecem à noite, dançam em roda e somem quando alguém chega correndo.
"""
from functools import lru_cache
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.net.wilds import dark

NAME = 'Monte Lua'
ENTRY = (75, -37.6)         # onde Kaio aparece ao entrar
FACE = 1.65                 # altura das paredes, em casas
FLOOR = [
    (1.25, (75, -41), (75, -36.4)),
    (3.0, (74.5, -41.3), (90, -41.6)),
    (1.35, (89.5, -43), (90, -47.5), (87.5, -50.5)),
    (3.9, (76, -54.5), (87, -54)),
    (1.3, (86, -57), (85, -61), (82, -64)),
    (4.3, (79, -69), (85, -69)),
    (1.25, (88, -69), (92.6, -69.4)),
    # Recantos que quebram o contorno dos salões.
    (1.7, (82, -38.7), (86, -38.2)), (1.3, (92.2, -42.4), (92.4, -42.6)), (1.5, (78.4, -44.2), (80, -44.5)),
    (1.5, (72, -42.6), (72.2, -43)), (2.1, (73.4, -53), (72.6, -55.6)), (1.6, (79.6, -58.1), (82.4, -58.4)),
    (1.8, (89.4, -55.7), (89.8, -55)), (1.3, (77.4, -50.6), (79, -50.5)), (1.9, (76, -71.2), (76.4, -70.6)),
    (1.7, (82, -72.6), (83, -72.8)), (1.8, (86.6, -66.4), (87, -66.7)), (1.4, (76.8, -65.7), (77.4, -65.5)),
]
# Trilha dos braseiros. Sobre ela nenhum selvagem ataca primeiro.
PATH = [(.72, (75, -36.4), (75, -40), (77, -41.3), (88.5, -41.6), (90, -47.5), (87.6, -50.5), (86.7, -53),
         (86.2, -57), (85, -61), (82.3, -64), (82.6, -65.8), (87, -66.8), (89.6, -69.1), (92.6, -69.4))]
LAKE = [(1.15, (77.6, -54.9), (79.3, -54)), (1.45, (79.6, -54.2), (81.4, -54.6)), (1., (76.6, -54.3), (78, -54.5)),
        (1.1, (81.5, -54.1), (82.5, -53.9))]
RAIL = (72.6, 92, -43.35)   # trilho: x inicial, x final, y
RING = V(80.4, -69.4)       # centro do luar e da roda
ROUND = 2.05                # raio da roda, em casas
DANCERS = 5
SHY = 45                    # segundos escondidas depois de um susto
HUNTS = dict(lua_galeria=(85.6, -39.4), lua_pedreira=(85, -43.6), lua_cogumelos=(78.6, -51.9),
             lua_revoada=(79.5, -57.6), lua_golbat=(84.6, -71.6), lua_roda=(80.4, -71.4))
SPECIAL = dict(
    lua_out=(75, -36.3, 'Voltar à Rota 3'),
    lua_bau=(73.4, -54.7, 'Abrir baú'),
    lua_pedra=(RING.x, RING.y, 'Pegar a Pedra da Lua'),
    lua_leste=(91.6, -69.2, 'Passagem para a Rota 4'),
)
FIRES = [(73.3, -37.9), (76.7, -39.0), (80.6, -44.1), (87.6, -40.4), (91.4, -45.2), (88.7, -47.6),
         (85.2, -51.4), (88.6, -55.6), (83.7, -60.4), (84.6, -64.6), (89.8, -67.9)]
SHROOMS = [(74.6, -57.2, 78), (83.9, -57.3, 70), (75.2, -51.5, 74), (83.3, -52.2, 58), (72.9, -56.6, 54), (76.6, -72, 62)]
CRYSTALS = [(72.2, -44, 82, 74), (92, -40.1, 136, 78), (90.2, -52.2, 82, 58), (76.1, -66.4, 136, 84), (86.7, -72.2, 82, 82),
            (75.8, -69.6, 82, 60), (78, -72.5, 136, 66)]
# Pedras, carrinhos e ruínas: x, y, índice, largura, base sólida
DECOR = [
    (77.4, -43.22, 219, 80, 30), (91.1, -43.22, 219, 80, 30),
    (72.3, -40.2, 132, 74, 30), (73, -42.3, 218, 50, 18), (71.9, -52.6, 218, 58, 22),
    (89.8, -56.9, 132, 72, 30), (78.7, -65.5, 151, 92, 26), (88.6, -72, 151, 84, 24),
    (93.1, -68.6, 81, 120, 40), (92.7, -69.5, 80, 92, 34), (93.2, -70.3, 81, 104, 40),
]
BEAMS = [(75, -38.6, 176), (89.9, -45.3, 184), (85.2, -60.2, 176)]     # escoras: centro, pé, vão em pixels
SPIKES = [(73.6, -44.2, 40), (82.7, -44.2, 34), (92.5, -43.5, 46), (81.6, -37.8, 36), (89.4, -39.4, 44), (71.4, -55.4, 44),
          (82.6, -59, 40), (90.6, -56.4, 42), (76.9, -50.5, 32), (81.4, -56.9, 30), (74.6, -70.6, 48), (83.2, -73.4, 44),
          (88.1, -66.2, 34), (76, -65, 38), (79.8, -72.7, 32)]


def noon(hour):
    """Quanto é dia lá fora: 1 ao meio-dia, 0 à noite."""
    from vale.gameplay.combat import fade
    return fade(hour, 5.2, 6.6) * (1 - fade(hour, 18, 19.4))


# ----- arte própria ---------------------------------------------------------
@lru_cache(8)
def timber(span):
    """Escora de galeria: dois esteios e a viga, com as emendas de ferro."""
    s = pg.Surface((span + 34, 132), pg.SRCALPHA)
    w = s.width

    def wood(x, y, a, b, flat):
        pg.draw.rect(s, '#2a1a18', (x, y, a, b))
        pg.draw.rect(s, '#6b432c', (x + 2, y + 2, a - 4, b - 4))
        pg.draw.rect(s, '#96643d', (x + 2, y + 2, a - 4, 4) if flat else (x + 2, y + 2, 4, b - 4))
        for k in range(9, (a if flat else b) - 6, 13):
            q = (x + k, y + 9 + k % 5) if flat else (x + 8 + k % 4, y + k)
            pg.draw.line(s, '#4b2d22', q, (q[0] + 6, q[1]) if flat else (q[0], q[1] + 6))

    for x in (6, w - 24):
        wood(x, 14, 18, 114, False)
        pg.draw.rect(s, '#241a1d', (x - 3, 120, 24, 10), border_radius=3)
        pg.draw.rect(s, '#5d5053', (x - 1, 121, 20, 4), border_radius=2)
    wood(0, 4, w, 22, True)
    for x in (9, w - 21):
        pg.draw.rect(s, '#22242c', (x, 2, 12, 26))
        pg.draw.rect(s, '#727785', (x + 2, 4, 3, 22))
        for y in (8, 20):
            pg.draw.circle(s, '#b7bdc6', (x + 7, y), 2)
    return s


@lru_cache(12)
def spike(h):
    """Estalagmite: pontas de rocha largas na base, com luz à esquerda e camadas irregulares."""
    s = pg.Surface((round(h * 1.5) + 8, h + 10), pg.SRCALPHA)
    base = h + 5
    for x, w, top in ((h * 1.12, h * .5, h * .5), (h * .3, h * .46, h * .62), (h * .7, h * .84, 1)):
        for y in range(round(top), base + 3):
            k = max(0, (y - top) / (base - top))
            half = w / 2 * (.07 + .93 * k ** 1.55) + .9 * sin(y * .9 + x)
            mid = x + 1.6 * sin(y * .23 + x)
            band = 9 * sin(y * .62 + x * .4) + 5 * sin(y * 1.9)
            if y > base:
                half -= (y - base) * 2.6
            for px in range(round(mid - half), round(mid + half) + 1):
                u = (px - mid) / max(1, half)
                if not 0 <= px < s.width or y >= s.height:
                    continue
                if abs(u) > .86 or y == round(top):
                    c = (37, 30, 36)
                else:
                    v = 112 - 46 * u + band + 8 * sin(px * 2.3 + y * .7) - 16 * k
                    v += 26 if u < -.62 else 0
                    c = [max(0, min(255, round(v * m))) for m in (1, .92, .93)]
                s.set_at((px, y), c)
    return s


@lru_cache(2)
def chest(opened):
    s = pg.Surface((62, 56), pg.SRCALPHA)
    pg.draw.rect(s, '#21131a', (4, 24, 54, 31), border_radius=4)
    pg.draw.rect(s, '#7a3f22', (6, 26, 50, 26), border_radius=3)
    pg.draw.rect(s, '#a35a2c', (6, 26, 50, 9))
    for x in (11, 45):
        pg.draw.rect(s, '#8a8f9c', (x, 26, 6, 26))
        pg.draw.rect(s, '#d4d9e0', (x, 26, 2, 26))
    if opened:
        pg.draw.rect(s, '#21131a', (4, 2, 54, 22), border_radius=6)
        pg.draw.rect(s, '#572b1e', (7, 5, 48, 17), border_radius=4)
        pg.draw.rect(s, '#170d13', (8, 23, 46, 7))
    else:
        pg.draw.rect(s, '#21131a', (3, 9, 56, 19), border_radius=8)
        pg.draw.rect(s, '#94502a', (5, 11, 52, 14), border_radius=6)
        pg.draw.rect(s, '#c77e41', (8, 12, 46, 4), border_radius=2)
        for x in (11, 45):
            pg.draw.rect(s, '#a7acb8', (x, 11, 6, 15))
    pg.draw.rect(s, '#21131a', (25, 23, 12, 13), border_radius=3)
    pg.draw.rect(s, '#f0bd54', (27, 25, 8, 9), border_radius=2)
    pg.draw.rect(s, '#5a3416', (30, 28, 2, 4))
    return s


@lru_cache(2)
def altar(full):
    """Bloco de pedra gasto no centro da roda, com a Pedra da Lua em cima."""
    s = pg.Surface((74, 66), pg.SRCALPHA)
    pg.draw.ellipse(s, '#262633', (2, 32, 70, 32))
    pg.draw.ellipse(s, '#5b5f78', (4, 32, 66, 27))
    pg.draw.ellipse(s, '#7f86a3', (8, 28, 58, 23))
    pg.draw.ellipse(s, '#a3abc6', (12, 29, 50, 17))
    pg.draw.ellipse(s, '#6d7390', (22, 33, 30, 9), 2)
    if full:
        for color, pts in [('#1d2038', [(37, 2), (50, 14), (47, 33), (37, 40), (26, 33), (24, 14)]),
                           ('#7f8ec9', [(37, 5), (47, 15), (45, 31), (37, 37), (28, 31), (27, 15)]),
                           ('#b9c8f4', [(37, 5), (47, 15), (37, 20), (27, 15)]),
                           ('#eef4ff', [(37, 6), (37, 18), (29, 14)])]:
            pg.draw.polygon(s, color, pts)
        pg.draw.circle(s, '#5d6bab', (40, 27), 3)
        pg.draw.circle(s, '#5d6bab', (33, 25), 2)
    return s


# ----- cena -----------------------------------------------------------------
def fixed():
    """Peças imóveis para Valley.add: x, y, índice, largura, sólido."""
    out = list(DECOR)
    out += [(x, y, 134, 40, 16) for x, y in FIRES]
    out += [(x, y, 150, w, round(w * .3)) for x, y, w in SHROOMS]
    out += [(x, y, i, w, round(w * .32)) for x, y, i, w in CRYSTALS]
    return out


def solids(world):
    from vale.world.vale import point
    for x, y, span in BEAMS:
        for d in (-1, 1):
            world.block_base(point(x, y) + V(d * (span / 2 + 2), 0), 22, 14)
    for x, y, h in SPIKES:
        world.block_base(point(x, y), round(h * .8), 14)
    world.block_base(point(*SPECIAL['lua_bau'][:2]), 50, 24)
    world.block_base(point(*RING), 60, 24)


def paint(g, s, cam):
    """Acrescenta as peças que mudam de estado à lista ordenada por profundidade."""
    from vale.world.vale import point
    flags = g.progress.cleared
    items = [(timber(span), point(x, y)) for x, y, span in BEAMS]
    items += [(spike(h), point(x, y)) for x, y, h in SPIKES]
    items += [(chest('lua_bau' in flags), point(*SPECIAL['lua_bau'][:2])), (altar('lua_pedra' not in flags), point(*RING))]
    for im, pos in items:
        rect = im.get_rect(midbottom=pos - cam + V(0, 5))
        if rect.colliderect(s.get_rect()):
            g.vale_props.append((im, V(rect.topleft), rect.bottom - 6))


def lights(scene, g):
    """Fogo, cogumelos, cristais e a abertura do teto, somados ao mapa de luz."""
    from vale.world.vale import point
    t = g.t
    screen = pg.Rect(-260, -260, 1620, 1180)

    def lamp(x, y, up, radius, color, k):
        q = point(x, y) - scene.cam - V(0, up)
        if screen.collidepoint(q):
            scene.add(q, radius, color, k, casts=False)

    for i, (x, y) in enumerate(FIRES):
        lamp(x, y, 24, 216, (214, 132, 58), .93 + .07 * sin(t * 7 + i * 2.3))
    for i, (x, y, w) in enumerate(SHROOMS):
        lamp(x, y, 26, 128, (44, 128, 134), .82 + .18 * sin(t * 1.1 + i))
    for i, (x, y, _, w) in enumerate(CRYSTALS):
        lamp(x, y, 26, 118, (44, 92, 158), .8 + .2 * sin(t * .8 + i * 1.7))
    lamp(79.7, -54.5, 0, 210, (18, 62, 78), 1)
    lamp(75, -36, 0, 170, (120, 122, 110), noon(g.hour))
    day = noon(g.hour)
    lamp(*RING, 0, 300, (150, 146, 112), day)
    lamp(*RING, 0, 330, (104, 128, 196), 1 - day)


def glow(s, scene, g):
    """Brilhos depois do escurecimento: chamas, facho do teto e poeira suspensa."""
    from vale.gameplay.combat import light
    from vale.world.vale import point
    t, view = g.t, s.get_rect().inflate(160, 160)
    for i, (x, y) in enumerate(FIRES):
        q = point(x, y) - g.cam - V(0, 40)
        if view.collidepoint(q):
            light(s, q, 34, (196, 104, 34), .5 + .08 * sin(t * 9 + i))
    for i, (x, y, w) in enumerate(SHROOMS):
        q = point(x, y) - g.cam
        if view.collidepoint(q):
            for j in range(4):
                k = (t * .16 + j * .27 + i * .13) % 1
                pt = q + V(w * .4 * sin(j * 2.4 + i + t * .3), -14 - 62 * k)
                light(s, pt, 11, (40, 132, 128), sin(pi * k) * .8)
    q = point(*RING) - g.cam
    if not view.inflate(500, 700).collidepoint(q):
        return
    day = noon(g.hour)
    k = .55 + .45 * abs(2 * day - 1)
    color = tuple(round(a + (b - a) * day) for a, b in zip((112, 142, 226), (236, 214, 150)))
    s.blit(shaft(color, round(8 * k)), q - V(210, 470))
    for j in range(26):
        u = (t * .035 + j * .618) % 1
        pt = q + V(118 * sin(j * 5.1) * (.6 + .4 * u) + 8 * sin(t * .7 + j), -330 * u + 20)
        glint = sin(pi * u) * (.5 + .5 * sin(t * 2 + j))
        if glint > .15:
            pg.draw.circle(s, tuple(min(255, c + 60) for c in color), pt, 1 + (glint > .75))


@lru_cache(24)
def shaft(color, level):
    """Facho largo que desce da abertura e abre um pouco até o chão."""
    small = pg.Surface((105, 130), pg.SRCALPHA)
    for i, alpha in enumerate((17, 20, 24)):
        a, b = 26 - 5 * i, 40 - 7 * i
        pg.draw.polygon(small, (*color, 0), [(0, 0), (1, 0), (0, 1)])
        layer = pg.Surface(small.get_size(), pg.SRCALPHA)
        pg.draw.polygon(layer, (*color, alpha * level // 8), [(52 - a, 0), (52 + a, 0), (52 + b, 117), (52 - b, 117)])
        pg.draw.ellipse(layer, (*color, alpha * level // 8), (52 - b, 107, 2 * b, 20))
        small.blit(layer, (0, 0))
    for y in range(40):
        small.fill((255, 255, 255, round(255 * y / 40)), (0, y, 105, 1), special_flags=pg.BLEND_RGBA_MULT)
    return pg.transform.smoothscale(pg.transform.box_blur(small, 3), (420, 520))


# ----- a roda das Clefairy --------------------------------------------------
def ring(spec, rng):
    """Um indivíduo por lugar na roda. Todos começam escondidos."""
    from vale.gameplay.spawns import WildSpawn
    from vale.world.vale import point
    out = []
    for i in range(DANCERS):
        a = 2 * pi * i / DANCERS
        home = point(RING.x + ROUND * cos(a), RING.y + ROUND * .74 * sin(a))
        sp = WildSpawn(dict(spec, id=spec['id'] + (f'#{i + 1}' if i else ''), route=[tuple(home)]), 700 + i, rng)
        sp.dance = a
        sp.away, sp.alive = True, False
        out.append(sp)
    return out


def dancers(g):
    return [sp for sp in g.spawns.spawns if sp.dance is not None]


def step(g, dt):
    from vale.gameplay import mob
    from vale.world import areas
    from vale.world.vale import area, point
    group = dancers(g)
    if not group:
        return
    here = area(g.pos) is areas.LUA
    fight = g.active or mob.fighting(g)
    center = point(*RING)
    shared = g.net and g.net.hunt.ready
    awake = shared or dark(g.hour) and g.t >= getattr(g, 'moon_shy', 0)
    if awake and here and not fight and g.pace() > 1 and g.hero.walking and g.pos.distance_to(center) < 380 and any(q.alive for q in group):
        g.moon_shy = g.t + SHY
        if shared:
            g.net.hunt.scare()
        else:
            awake = False
        g.audio('dismiss')
        g.msg('As Clefairy se assustaram com a corrida   •   Volte andando')
    turn = g.t * .34
    for sp in group:
        busy = sp.engaged or sp is g.spawns.selected
        if busy and fight:
            continue
        if sp.alive and not awake:
            if sp is g.spawns.selected:
                g.spawns.release(g)
            sp.alive, sp.away = False, True
        elif sp.away and awake and not shared:
            sp.spawn(g.spawns.rng, g.t)
            sp.away = False
            sp.born = g.t
        if not sp.alive or sp.remote or not here or busy or fight:
            continue
        # Oito tempos girando, dois parados olhando para o centro.
        beat = g.t % 10
        a = sp.dance + turn
        goal = center + V(ROUND * 64 * cos(a), ROUND * 47 * sin(a))
        way = goal - sp.pos
        if beat < 8 and way.length() > 3 and sp.actor.move(sp.pos, way, dt, g.field.free, way.length()):
            continue
        sp.actor.walking = False
        if beat >= 8:
            sp.actor.look(center - sp.pos)


# ----- interações -----------------------------------------------------------
def gone(g, key):
    return key in ('lua_bau', 'lua_pedra') and key in g.progress.cleared


def interact(g, key):
    from vale.gameplay import economy
    pr = g.progress
    if key == 'lua_leste':
        g.msg('A saída para a Rota 4 ainda está sendo escorada pela turma de Pewter.')
        return
    if gone(g, key):
        return
    pr.cleared.add(key)
    if key == 'lua_bau':
        pr.pack[0] += 5
        pr.pack[1] += 3
        economy.add_coins(pr, 250)
        g.msg('Baú do lago   •   +5 Pokébolas   •   +3 Poções   •   +250 moedas')
    else:
        pr.add_stone('moon_stone')
        g.msg('Você encontrou a Pedra da Lua!   •   Ela faz evoluir Clefairy e Jigglypuff')
    pr.save()
    g.audio('won')
    g.loot_time = g.t
    if pr.error:
        g.msg('Item recebido, mas não foi possível salvar')
