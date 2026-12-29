"""Vento, pássaros, borboletas e neblina da manhã nas áreas abertas do Vale.

O vento é uma função do relógio da simulação e da posição: a rajada atravessa a tela
e passa pelas copas, pelo capim e pelas folhas soltas ao mesmo tempo. Os pássaros têm
estado próprio em `Flocks`, avançado uma vez por passo. Nada aqui usa `g.roll`.
"""
from collections import OrderedDict
from functools import lru_cache
from itertools import groupby
from math import cos, floor, pi, sin
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.engine.stage import along, shrink, sketch
from vale.gameplay.combat import fade

GRID = 448              # um bando possível por quadro deste tamanho
SCARE = 104             # quem chega a esta distância espanta o bando
CLEAR = 210             # e ele só pousa de novo com ninguém nesta distância
AWAY, FLIGHT, LAND = 21., 4.6, 2.4
COAST = ('Costa de Pallet', 'Porto de Vermilion')
CITIES = ('Pallet', 'Viridian', 'Pewter', 'Cerulean', 'Vermilion', 'Acampamento do Sopé')


def outdoors(g):
    from vale.world import vale
    return vale.here(g.pos) and not g.room and not vale.area(g.pos)


# ----- vento -------------------------------------------------------------------
def gust(t, x=0):
    """Força da rajada, de 0 a 1, no instante e na coluna do mundo."""
    wave = max(0, sin(t * .56 - x / 760)) ** 3
    return wave * (.72 + .28 * sin(t * .17 + 1))


def wind(g, x):
    return min(1, gust(g.t, x) + .55 * g.weather.storm)


_bent = OrderedDict()
KEEP, NEW = 260, 2      # copas guardadas e copas novas por instante
_spent = [None, 0]


def swing(g, tree, bend, make, new=NEW):
    """A copa inclinada. Na mata, onde há muitas árvores, usa a inclinação pronta mais próxima e faz poucas novas por quadro."""
    if not bend:
        return tree
    if _spent[0] != g.t:
        _spent[:] = [g.t, 0]
    key = tree, bend
    if key not in _bent and _spent[1] >= new:
        near = [n / 2 for n in range(-12, 13) if (tree, n / 2) in _bent]
        if not near:
            return tree
        key = tree, min(near, key=lambda n: abs(n - bend))
    if key not in _bent:
        _spent[1] += 1
        _bent[key] = make(tree, bend)
        if len(_bent) > KEEP:
            _bent.popitem(False)
    _bent.move_to_end(key)
    return _bent[key]


@lru_cache(700)
def lean(art, push, reach):
    """Planta baixa inclinada, com a base presa ao chão. `push` vem em oitavos."""
    w, h = art.get_size()

    def change(im, k):
        out = p.Surface((round((w + 2 * reach) * k), round(h * k)), p.SRCALPHA)
        for x, group in groupby(range(im.height), lambda y: round((reach + max(-reach, min(reach, push * (1 - y / im.height)))) * k)):
            rows = list(group)
            out.blit(im, (x, rows[0]), (0, rows[0], im.width, len(rows)))
        return out

    return along(change(art, 1), art, change)


@lru_cache(1500)
def leaf(color, turn, level=5):
    """Folha solta em uma de 24 posições do giro, mais ou menos visível (0 a 5)."""
    a = turn * pi / 12
    flat = .35 + .65 * abs(cos(a * 1.5))

    def paint(s):
        mid, tip = V(7, 7), V(5.2, 0).rotate(turn * 15)
        side = V(-tip.y, tip.x) * .42 * flat
        shade = tuple(round(v * .62) for v in p.Color(color)[:3])
        body = [mid - tip, mid - tip * .3 + side, mid + tip * .45 + side * .8, mid + tip, mid + tip * .45 - side * .8, mid - tip * .3 - side]
        p.draw.polygon(s, shade, [q + V(0, .9) for q in body])
        p.draw.polygon(s, color, body)
        p.draw.line(s, tuple(min(255, v + 46) for v in p.Color(color)[:3]), mid - tip * .8, mid + tip * .7, 1)

    out = sketch((14, 14), paint)
    out.set_alpha(51 * level)
    return out


GREEN, FALL = ('#8fae3c', '#b7bb46', '#d9b24a'), ('#cf5426', '#f39b32', '#f3c22c')
GHOST_LEAF = ('#8a7aa8', '#a896c8', '#70608e')
LOOSE = [(r.random() * 1000, r.random() * 640, r.random(), r.randrange(3)) for r in [Random(31)] for _ in range(26)]


def loose(s, g, dim):
    """Folhas levadas pela rajada, à frente da cena."""
    from vale.world import vale
    reg = vale.region(g.pos)
    tones = GHOST_LEAF if reg == 'Lavender' else FALL if reg in ('Pewter', 'Encostas da Rota 2') else GREEN
    w, h = s.get_width() + 90, s.get_height() + 90
    calm = 1 - min(1, g.weather.rain * 1.6)
    if calm <= 0:
        return
    for x, y, z, tone in LOOSE:
        u = (x + g.t * (112 + 70 * z) - g.cam.x) % w - 45
        v = (y + g.t * (15 + 12 * z) + 17 * sin(g.t * 1.7 + z * 9) - g.cam.y) % h - 45
        k = min(1, 1.7 * gust(g.t, u + g.cam.x)) * calm * dim * min(1, (u + 45) / 60, (w - 45 - u) / 60)
        if k < .08:
            continue
        s.blit(leaf(tones[tone], int(g.t * (5 + 5 * z) + x) % 24, max(1, round(5 * k))), (u, v))


# ----- borboletas ----------------------------------------------------------------
WINGS = (('#fff6df', '#e8c98a'), ('#ffd84a', '#d98a22'), ('#8fc7ff', '#3f74c8'), ('#ffb0c4', '#d3607f'))


@lru_cache(40)
def flutter(tone, beat):
    light, dark = WINGS[tone]
    span = 1.2 + 4.6 * beat / 4

    def paint(s):
        for way in (-1, 1):
            p.draw.polygon(s, dark, [(8, 8), (8 + way * span, 3.2), (8 + way * (span + 1), 7), (8 + way * span * .8, 11.6)])
            p.draw.polygon(s, light, [(8, 7.6), (8 + way * span * .85, 4.2), (8 + way * span * .9, 6.6), (8 + way * span * .6, 9.8)])
        p.draw.line(s, '#33241d', (8, 5.6), (8, 10.4), 1)

    return sketch((16, 16), paint)


@lru_cache(256)
def meadow(i, j):
    """Ponto de voo da borboleta deste quadro de 256 px, sobre grama, ou None."""
    from vale.world import vale
    r = Random(i * 6151 + j * 13 + 5)
    if r.random() > .3:
        return None
    q = V((i + r.random()) * 256, (j + r.random()) * 256)
    world = vale.world()
    if vale.area(q) or not world.tiles.get(vale.cell(q)) or world.material(q):
        return None
    return q, r.random() * 30, r.randrange(len(WINGS))


def butterflies(s, g, k):
    x, y = round(g.cam.x), round(g.cam.y)
    for i in range((x - 60) // 256, (x + s.get_width() + 60) // 256 + 1):
        for j in range((y - 60) // 256, (y + s.get_height() + 60) // 256 + 1):
            spot = meadow(i, j)
            if not spot:
                continue
            q, seed, tone = spot
            t = g.t + seed
            at = q - g.cam + V(46 * sin(t * .43) + 13 * sin(t * 1.31), 24 * sin(t * .61 + seed) + 6 * sin(t * 3.7) - 26)
            im = flutter(tone, round(4 * abs(sin(t * 9))))
            im.set_alpha(round(255 * k))
            s.blit(im, at - V(8, 8))
            im.set_alpha(None)


# ----- pássaros --------------------------------------------------------------------
# corpo, asa, peito, cabeça, bico
COATS = {'sparrow': ('#8a5f3c', '#5d3d28', '#dcc39a', '#74492c', '#e2a53e'),
         'blue': ('#4f7fae', '#2f5179', '#f0d9b4', '#3f6c9c', '#4a3a30'),
         'gull': ('#eef1f2', '#9fb0bc', '#ffffff', '#fafbfb', '#efa630')}
BIRD = (34, 30)
FEET = 25
POSES = ('stand', 'peck', 'up', 'mid', 'down')


@lru_cache(64)
def bird(coat, pose, left):
    """Pássaro pequeno visto de cima e de lado, pintado grande e reduzido."""
    body, wing, chest, head, beak = map(p.Color, COATS[coat])
    n = 12
    big = p.Surface((BIRD[0] * n, BIRD[1] * n), p.SRCALPHA)
    ink = p.Color(round(wing.r * .5), round(wing.g * .5), round(wing.b * .5))
    size = 1.22 if coat == 'gull' else 1

    def at(x, y):
        return (17 + x * size) * n, (FEET + y * size) * n

    def blob(color, x, y, w, h):
        a, b = at(x - w / 2, y - h / 2)
        p.draw.ellipse(big, color, (a, b, w * size * n, h * size * n))

    def shape(color, *pts):
        p.draw.polygon(big, color, [at(*q) for q in pts])

    flying = pose in ('up', 'mid', 'down')
    lift = -1.2 if flying else 0
    peck = pose == 'peck'
    if flying:          # asa de trás
        far = {'up': ((-1.5, -6), (3, -6), (2.5, -14), (-1, -16)), 'mid': ((-2, -6.5), (3, -6.5), (3.6, -10), (-1, -11)), 'down': ((-2, -5), (2, -5), (1, .5), (-1.4, 1))}[pose]
        shape(ink, *far)
    else:
        for x in (-.7, 1.1):
            p.draw.line(big, ink, at(x, -2.2), at(x + .2, 0), round(.75 * n))
            p.draw.line(big, ink, at(x - .4, 0), at(x + 1.2, 0), round(.65 * n))
    y = -5 + lift
    shape(ink, (-3.6, y - 1.5), (-9.4, y - (.2 if not peck else 3)), (-9.2, y + 1.6 - (3 if peck else 0)), (-3, y + 1.9))
    shape(wing, (-3.6, y - 1), (-8.8, y - (0 if not peck else 2.8)), (-8.7, y + 1.1 - (2.8 if peck else 0)), (-3, y + 1.3))
    blob(ink, 0, y, 9.4, 6.8)
    blob(body, 0, y - .1, 8.4, 5.8)
    blob(chest, 1.2, y + 1.1, 5.8, 3.4)
    hx, hy = (5.2, y + 2) if peck else (3.6, y - 3.4)
    shape(beak, (hx + 1.6, hy - .8), (hx + (3 if peck else 4.7), hy + (3.6 if peck else .5)), (hx + (1.2 if peck else 1.7), hy + 1.5))
    blob(ink, hx, hy, 5.6, 5.3)
    blob(head, hx, hy, 4.7, 4.4)
    blob(chest, hx + .7, hy + 1, 2.8, 1.8)
    blob('#17120f', hx + 1, hy - .5, 1.15, 1.25)
    if pose == 'up':
        shape(ink, (-3.4, y - 1), (2.8, y - 1.4), (.6, y - 9), (-5, y - 13.4), (-4.6, y - 7))
        shape(wing, (-2.7, y - 1.2), (2, y - 1.7), (0, y - 8), (-4.4, y - 12), (-3.9, y - 7))
        shape(body, (-1.8, y - 1.6), (1.6, y - 1.9), (0, y - 6), (-2.6, y - 7.4))
    elif pose == 'mid':
        shape(ink, (-3.4, y - 1.4), (2.8, y - 1.6), (0, y - 5.2), (-9.4, y - 6.4), (-6.4, y - 2.6))
        shape(wing, (-2.8, y - 1.6), (2, y - 1.9), (-.4, y - 4.5), (-8.2, y - 5.8), (-5.6, y - 2.9))
        shape(body, (-1.8, y - 1.8), (1.6, y - 2), (-.4, y - 3.8), (-3.8, y - 4))
    elif pose == 'down':
        shape(ink, (-3.4, y - 1.5), (2.8, y - 1.2), (.8, y + 4.2), (-4.4, y + 8), (-4.6, y + 3))
        shape(wing, (-2.8, y - 1.2), (2.1, y - .9), (.2, y + 3.6), (-3.8, y + 7), (-4, y + 2.9))
        shape(body, (-2, y - 1), (1.6, y - .8), (0, y + 2), (-2.6, y + 3))
    else:
        shape(ink, (2, y - 2), (-1.4, y - 2.3), (-6.9, y + .7), (-1.6, y + 2))
        shape(wing, (1.3, y - 1.6), (-1.4, y - 1.8), (-6, y + .5), (-1.6, y + 1.4))
    if left:
        big = p.transform.flip(big, True, False)
    return shrink(big, BIRD)


@lru_cache(12)
def blot(w):
    im = p.Surface((w + 4, w // 2 + 4), p.SRCALPHA)
    p.draw.ellipse(im, (14, 18, 9, 78), (2, 2, w, w // 2))
    return p.transform.box_blur(im, 1)


def clear(at):
    """Chão livre a céu aberto, sem copa ou parede tapando."""
    from vale.world import vale
    world, (x, y) = vale.world(), vale.cell(at)
    return (vale.here(at) and not vale.area(at) and world.tiles.get((x, y)) and world.material(at) in (0, 1, 2) and world.free(at)
            and not any(w > 90 and abs(pos.x - at.x) < w * .42 and 0 < pos.y - at.y < w * 1.1
                        for u in (-1, 0, 1) for v in range(4) for _, w, pos in world.props.get((x + u, y + v), ())))


@lru_cache(1024)
def home(i, j):
    """Bando que costuma ficar neste quadro: (centro, plumagem, lugares), ou None. Sempre em chão livre e aberto."""
    from vale.world import vale
    r = Random(i * 92821 + j * 31 + 7)
    luck = r.random()

    for _ in range(8):
        q = V((i + .12 + .76 * r.random()) * GRID, (j + .12 + .76 * r.random()) * GRID)
        if clear(q):
            break
    else:
        return None
    shore = vale.region(q) in COAST
    if luck > (.95 if shore else .72):
        return None
    coat = 'gull' if shore else 'blue' if r.random() < .3 else 'sparrow'
    out = []
    for _ in range(r.randint(3, 6)):
        spot = q + V(r.uniform(-52, 52), r.uniform(-28, 28))
        if clear(spot) and all(spot.distance_to(o[0]) > 15 for o in out):
            out.append((spot, r.randrange(9999)))
    return (q, coat, tuple(out)) if len(out) > 1 else None


@lru_cache(6000)
def mood(seed, n):
    """Sorteio fixo de um instante: desvio do lugar, lado e vontade de ciscar."""
    r = Random(seed * 131 + n // 2)
    return V(r.uniform(-11, 11), r.uniform(-6, 6)), r.random() < .5, Random(seed * 7 + n).random()


def moment(spot, seed, t):
    """No chão: posição, altura do pulinho, pose e lado, só pelo relógio."""
    slot = 1.15 + seed % 7 * .13
    n = floor(t / slot + seed)
    age = (t / slot + seed - n) * slot

    here, left, busy = mood(seed, n)
    a, b = spot + mood(seed, n - 1)[0], spot + here
    if a != b:
        left = b.x < a.x
    if a != b and age < .34:
        k = age / .34
        return a.lerp(b, k), 7 * sin(pi * k), 'stand', left
    pecking = busy < .6 and .4 < age < slot - .1 and sin(age * 17) > 0
    return b, 0, 'peck' if pecking else 'stand', left


class Flocks:
    """Os bandos por perto. Pousado: `gone` None. Espantado: hora da partida. Voltando: `back`."""

    def __init__(self):
        self.now = {}
        self.mist = 0.

    def walkers(self, g):
        yield g.pos
        yield g.pet
        if g.active:
            yield g.foe
        if g.net:
            for q in g.net.peers.values():
                yield q.pos

    def step(self, g, dt):
        from vale.world import vale
        if not outdoors(g):
            self.now.clear()
            self.mist = 0.
            return
        near = vale.region(g.pos)
        want = dawn(g.hour) * (1 - min(1, 1.5 * g.weather.rain)) * (.7 if near in CITIES else 1)
        self.mist += (want - self.mist) * min(1, dt * .8)
        fair = 6 < g.hour < 18.7 and g.weather.rain < .2
        i0, j0 = floor(g.pos.x / GRID), floor(g.pos.y / GRID)
        around = {(i, j) for i in range(i0 - 2, i0 + 3) for j in range(j0 - 2, j0 + 3)}
        for key in [k for k in self.now if k not in around]:
            del self.now[key]
        folk = None
        for key in around:
            flock = home(*key)
            if not flock:
                continue
            q = flock[0]
            state = self.now.get(key)
            if state is None:
                state = self.now[key] = dict(gone=None if fair else -99., back=None, way=V(1, -.4))
            if folk is None:
                folk = list(self.walkers(g))
            who = min(folk, key=lambda w: w.distance_squared_to(q))
            gap = who.distance_to(q)
            if state['gone'] is None:
                if state['back'] is not None and g.t - state['back'] > LAND + .6:
                    state['back'] = None
                if gap < SCARE or not fair:
                    away = q - who
                    flat = 1 if away.x >= 0 else -1
                    state.update(gone=g.t, back=None, way=V(flat, max(-.75, min(.35, away.y / max(30, abs(away.x)) - .3))).normalize())
                    if gap < 420:
                        g.audio('flap')
            elif fair and gap > CLEAR and g.t - state['gone'] > AWAY:
                state.update(gone=None, back=g.t)

    def birds(self, g):
        """(posição no chão, altura, plumagem, pose, lado, está voando) de cada pássaro que pode estar em cena."""
        t = g.t
        for key, state in self.now.items():
            flock = home(*key)
            if not flock or state['gone'] is not None and t - state['gone'] > FLIGHT + 1 or flock[0].distance_squared_to(g.pos) > 1300 ** 2:
                continue
            for n, (spot, seed) in enumerate(flock[2]):
                pos, hop, pose, left = moment(spot, seed, t)
                late = n * .085 + seed % 5 * .02
                if state['gone'] is not None:
                    age = t - state['gone'] - late
                    if age > FLIGHT:
                        continue
                    if age > 0:
                        way = state['way'].rotate(seed % 23 - 11)
                        run = 60 * age + 78 * age * age
                        yield pos + way * run, hop + 96 * (1 - (1 - min(1, age / 1.6)) ** 2) + 12 * age + 4 * sin(age * 5 + seed), flock[1], beat(t, seed), way.x < 0, True
                        continue
                elif state['back'] is not None:
                    k = 1 - (t - state['back'] - late) / LAND
                    if k > 1:
                        continue
                    if k > 0:
                        side = -1 if seed % 2 else 1
                        far = V(side * 560, -110) * k ** 1.5
                        yield pos + far, 120 * k * k * (3 - 2 * k), flock[1], beat(t, seed), side > 0, True
                        continue
                yield pos, hop, flock[1], pose, left, False


def beat(t, seed):
    return ('up', 'mid', 'down', 'mid')[int(t * 17 + seed) % 4]


def place(g, s):
    """Pássaros na lista de peças da cena, para passarem atrás e à frente das outras. As sombras vão no chão."""
    room = s.get_rect().inflate(60, 60)
    for pos, z, coat, pose, left, flying in g.flocks.birds(g):
        q = pos - g.cam
        if not room.collidepoint(q.x, q.y - z) and not room.collidepoint(q):
            continue
        shade = blot(max(5, round((13 if coat == 'gull' else 10) - z / 40)))
        s.blit(shade, shade.get_rect(center=q))
        # Alto no céu, passa por cima das copas.
        g.vale_props.append((bird(coat, pose, left), V(q.x - BIRD[0] / 2, q.y - z - FEET), q.y + (0 if z < 30 else 9999)))


# ----- manhã ------------------------------------------------------------------------
def dawn(hour):
    return fade(hour, 4.7, 5.9) * (1 - fade(hour, 7.4, 9.2))


@lru_cache(4)
def _biome_veil(size, rgba):
    im = p.Surface(size, p.SRCALPHA)
    im.fill(rgba)
    return im


@lru_cache(4)
def _heat_glow(w, h):
    im = p.Surface((w, h), p.SRCALPHA)
    band = h // 2
    for y in range(band):
        k = (y / band) ** 1.6
        im.fill((255, 84, 24, round(46 * k)), (0, h - band + y, w, 1))
    return im


@lru_cache(4)
def _ghost_fog(w, h):
    im = p.Surface((w, h), p.SRCALPHA)
    for y in range(h):
        k = sin(pi * y / max(1, h - 1)) ** 1.4
        im.fill((168, 148, 224, round(38 * k)), (0, y, w, 1))
    return im


_EMBERS = [(r.random() * 1100, r.random() * 660, 0.55 + r.random() * 0.9, r.random() * 6.28, r.randrange(3)) for r in [Random(97)] for _ in range(42)]
_WISPS = [(r.random() * 1100, r.random() * 580 + 40, 0.45 + r.random() * 0.8, r.random() * 6.28, r.randrange(2)) for r in [Random(131)] for _ in range(16)]


def biomes(s, scene, g):
    """Atmosfera viva exclusiva de Ilha Cinnabar (fogo/brasas) e Lavender (fantasmagórico/névoa/espíritos)."""
    from vale.world import vale
    reg = vale.region(g.pos)
    w, h = s.get_size()
    t = g.t

    if reg == 'Ilha Cinnabar':
        # Calor vulcânico suave subindo da base + brasas incandescentes vivas
        s.blit(_heat_glow(w, h), (0, 0))
        colors = ((255, 224, 110), (255, 134, 42), (242, 72, 34))
        for x0, y0, spd, ph, ci in _EMBERS:
            x = (x0 + sin(t * 1.4 + ph) * 28 + t * 18 * spd - g.cam.x * 0.35) % (w + 40) - 20
            y = (y0 - t * (48 + 38 * spd) - g.cam.y * 0.35) % (h + 40) - 20
            pulse = 0.55 + 0.45 * sin(t * 6.5 + ph * 3.0)
            rad = 2 if spd < 1.05 else 3
            col = colors[ci]
            gl = p.Surface((rad * 6, rad * 6), p.SRCALPHA)
            p.draw.circle(gl, (*col, round(72 * pulse)), (rad * 3, rad * 3), rad * 3)
            p.draw.circle(gl, (255, 244, 196, round(235 * pulse)), (rad * 3, rad * 3), max(1, rad - 1))
            s.blit(gl, (round(x - rad * 3), round(y - rad * 3)))
    elif reg == 'Lavender':
        # Véu crepuscular roxo-azulado suave + névoa baixa ondulante + fogos-fátuos espectrais
        s.blit(_biome_veil((w, h), (26, 16, 52, 66)), (0, 0))
        fog = _ghost_fog(w + 260, 150)
        ox1 = round((t * 18) % 260) - 260
        ox2 = round((-t * 13) % 260) - 260
        s.blit(fog, (ox1, h - 185 + round(10 * sin(t * 0.7))))
        s.blit(fog, (ox2, h - 310 + round(12 * cos(t * 0.55))))
        wisp_cols = ((110, 242, 255), (198, 126, 255))
        for x0, y0, spd, ph, ci in _WISPS:
            x = (x0 + sin(t * 0.9 * spd + ph) * 34 - g.cam.x * 0.45) % (w + 60) - 30
            y = (y0 + cos(t * 1.2 * spd + ph) * 20 - g.cam.y * 0.45) % (h + 40) - 20
            pulse = 0.5 + 0.5 * sin(t * 3.2 + ph * 2.0)
            col = wisp_cols[ci]
            r = 12 if ci == 0 else 14
            gl = p.Surface((r * 2, r * 2), p.SRCALPHA)
            p.draw.circle(gl, (*col, round(42 * pulse + 18)), (r, r), r)
            p.draw.circle(gl, (*col, round(105 * pulse + 40)), (r, r), r // 2)
            p.draw.circle(gl, (242, 248, 255, round(210 * pulse + 30)), (r, r), 3)
            s.blit(gl, (round(x - r), round(y - r)))


def air(s, scene, g):
    """O que voa entre a câmera e o chão, depois da luz."""
    if not outdoors(g):
        return
    from vale.world import vale
    reg = vale.region(g.pos)
    day = 1 - scene.night
    if reg != 'Ilha Cinnabar':
        loose(s, g, .25 + .75 * day)
    k = day * (1 - min(1, 2 * g.weather.rain)) * (1 - .6 * g.weather.fog)
    if k > .1 and reg not in ('Ilha Cinnabar', 'Lavender'):
        butterflies(s, g, k)
    biomes(s, scene, g)
