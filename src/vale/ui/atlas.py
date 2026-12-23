"""Mapa da região: lugares, Pokémon de cada área e destino marcado com seta."""
from heapq import heappop, heappush
from functools import lru_cache
from math import sin
import pygame as pg
from pygame import Vector2 as V
from vale.paths import ASSETS_DIR
from vale.world import areas, depths, vale
from vale.ui.design import (GOLD, INK, JADE, MUTED, PAPER, RED, SOFT, badge, button, card, fit, heading, hot, label,
                            portrait, rule, shade, sheet, width)

IMAGE = ASSETS_DIR / 'ui' / 'regiao.png'
BOUNDS = (-24, -72, 87, 111)    # célula inicial, colunas e linhas
CELL = 5
MAP = pg.Rect(134, 53, BOUNDS[2] * CELL, BOUNDS[3] * CELL)
MARK = pg.Rect(596, 562, 216, 46)
CLOSE = pg.Rect(826, 562, 140, 46)
# nome, posição do rótulo, destino, pontos de encontro
PLACES = [
    ('Pewter', (12, -60), ('door', 'pw_care'), ()),
    ('Rota 3', (32, -54), ('spot', (40, -55.5)), ('r3_ninho', 'r3_fenda', 'r3_mirante')),
    ('Acampamento do Sopé', (45, -66), ('door', 'r3_care'), ()),
    ('Monte Lua', (57, -70.6), ('spot', (54, -65.8)),
     ('lua_galeria', 'lua_pedreira', 'lua_cogumelos', 'lua_revoada', 'lua_golbat', 'lua_roda')),
    *((f.name, (57, -70.6), ('floor', f.key), tuple(f.hunts)) for f in depths.FLOORS.values()),
    ('Encostas da Rota 2', (13, -48), ('spot', (13, -47)), ('pw_pedra', 'pw_areia')),
    ('Floresta de Viridian', (26, -37), ('spot', (30, -36)), ('vf_casulo', 'vf_flores', 'vf_ninho', 'vf_colmeia')),
    ('Rota 2', (43, -26), ('spot', (43, -25)), ('r2_folhas', 'r2_moita')),
    ('Viridian', (43, -13), ('door', 'vr_care'), ()),
    ('Rota 1', (46, 15), ('spot', (45, 16)), ('r1_campo', 'r1_capim', 'bosque_do_salto')),
    ('Gruta dos Cristais', (56, 7), ('spot', (57, 10)), ('cristais', 'galeria')),
    ('Pallet', (15, 17), ('door', 'care'), ('campina', 'pomar', 'capim', 'margem')),
    ('Costa de Pallet', (4, 33), ('spot', (9, 32)), ()),
]


def row(i):
    return pg.Rect(596, 130 + 18 * i, 370, 18)


def screen(pos):
    """Posição do mundo no mapa. Gruta e ginásio aparecem na entrada."""
    inner = vale.area(pos)
    if inner:
        pos = vale.point(*inner.entry)
    u = (pos - vale.ORIGIN) / vale.SIZE
    return V(MAP.x + (u.x + .5 - BOUNDS[0]) * CELL, MAP.y + (u.y + .5 - BOUNDS[1]) * CELL)


def target(i, pos=None):
    kind, at = PLACES[i][2]
    if kind == 'floor':
        return depths.toward(at, pos)
    return vale.door(at) if kind == 'door' else vale.point(*at)


def current(g):
    name = vale.region(g.pos)
    name = {'Ginásio de Pewter': 'Pewter'}.get(name, name)
    return next((i for i, q in enumerate(PLACES) if q[0] == name), 0)


def show(g):
    g.bag = g.hidden = False
    g.atlas = current(g)
    g.audio('open')


def close(g):
    g.atlas = None
    g.audio('dismiss')


def mark(g):
    name = PLACES[g.atlas][0]
    if g.trip and g.trip.name == name:
        g.trip = None
        g.audio('dismiss')
        return
    g.trip = Route(name, target(g.atlas, g.pos))
    close(g)
    g.audio('accept')
    from vale.gameplay import tutorial
    g.msg(f'Destino: {name}   •   ' + ('A seta aparece depois das aulas' if tutorial.active(g) else 'Siga a seta dourada'))


def key(g, k):
    if k in (pg.K_ESCAPE, pg.K_m):
        close(g)
    elif k in (pg.K_UP, pg.K_w, pg.K_LEFT, pg.K_a):
        select(g, g.atlas - 1)
    elif k in (pg.K_DOWN, pg.K_s, pg.K_RIGHT, pg.K_d):
        select(g, g.atlas + 1)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        mark(g)


def select(g, i):
    g.atlas = i % len(PLACES)
    g.audio('tick')


def click(g, q):
    if CLOSE.collidepoint(q) or not pg.Rect(110, 20, 880, 620).collidepoint(q):
        return close(g)
    if MARK.collidepoint(q):
        return mark(g)
    for i in range(len(PLACES)):
        if row(i).collidepoint(q):
            return mark(g) if g.atlas == i else select(g, i)
    if MAP.collidepoint(q):
        near = min((i for i in range(len(PLACES)) if PLACES[i][2][0] != 'floor'), key=lambda i: screen(vale.point(*PLACES[i][1])).distance_to(q))
        select(g, near)


def dwellers(g, i):
    """Espécies que vivem no lugar, com a faixa de nível."""
    found = {}
    pool = [(q['id'], q['species'], q['level_range']) for q in (g.primary_spec,)] + [
            (q.id.split('#')[0], q.species, q.level_range) for q in g.spawns.spawns]
    for name, species, (low, high) in pool:
        if name in PLACES[i][3]:
            a, b = found.get(species, (low, high))
            found[species] = min(a, low), max(b, high)
    return found


@lru_cache(1)
def picture():
    return pg.image.load(IMAGE).convert()


def draw(g, s):
    shade(s)
    sheet(s, 110, 20, 880, 620)
    s.blit(picture(), MAP)
    pg.draw.rect(s, '#0a0b0d', MAP.inflate(4, 4), 2)
    s.set_clip(MAP)
    if g.trip:
        for q in g.trip.trail(g.pos)[::2]:
            pg.draw.circle(s, '#' + INK, screen(q), 3)
            pg.draw.circle(s, '#' + GOLD, screen(q), 2)
    for _, care, shop in vale.CITIES:
        badge(s, *map(round, screen(vale.door(care)) - V(0, 5)), 6)
        pg.draw.circle(s, '#101d33', screen(vale.door(shop)) - V(0, 5), 6)
        pg.draw.circle(s, '#4aa8ff', screen(vale.door(shop)) - V(0, 5), 4)
    s.set_clip(None)
    for i, (name, at, way, _) in enumerate(PLACES):
        q = screen(vale.point(*at))
        on = i == g.atlas
        if way[0] == 'floor' or on is False and PLACES[g.atlas][1] == at:      # andares dividem o rótulo da montanha
            if not on:
                continue
        w = width(name, 14, True) + 14
        q.x = max(MAP.left + w / 2, min(MAP.right - w / 2, q.x))
        card(s, q.x - w / 2, q.y - 10, w, 20, GOLD if on else INK, 0, 255 if on else 190)
        label(s, q.x, q.y - 1, name, 14, INK if on else PAPER, title=True)
    if g.trip:
        q = screen(g.trip.goal)
        pg.draw.polygon(s, '#' + INK, [q + V(0, 3), q + V(-9, -15), q + V(9, -15)])
        pg.draw.polygon(s, '#' + GOLD, [q, q + V(-6, -13), q + V(6, -13)])
    if g.net:
        from vale.ui.realm import pin
        pin(g, s)
    for m in g.net.ties.mates.values() if g.net else ():
        if m.uid and m.pos and not m.room and vale.here(m.pos):
            q = screen(m.pos)
            pg.draw.circle(s, '#' + INK, q, 7)
            pg.draw.circle(s, '#' + JADE, q, 5)
            label(s, q.x, q.y + 14, m.name, 13, JADE, title=True)
    me = screen(g.pos)
    pg.draw.circle(s, '#' + INK, me, 9)
    pg.draw.circle(s, '#' + PAPER, me, 7 + sin(g.menu_age * 5))
    pg.draw.circle(s, '#' + RED, me, 4)

    heading(s, 596, 34, 'Mapa do Vale', 'map')
    badge(s, 604, 104, 6)
    label(s, 616, 104, 'Centro', 14, SOFT, 'midleft')
    pg.draw.circle(s, '#4aa8ff', (690, 104), 5)
    label(s, 702, 104, 'Mart', 14, SOFT, 'midleft')
    pg.draw.circle(s, '#' + PAPER, (762, 104), 6)
    pg.draw.circle(s, '#' + RED, (762, 104), 4)
    label(s, 774, 104, 'Você', 14, SOFT, 'midleft')
    rule(s, 588, 124, 390)
    here = current(g)
    for i, (name, *_) in enumerate(PLACES):
        r = row(i)
        on = i == g.atlas
        hot(s, r, on, r.collidepoint(g.cursor))
        label(s, r.x + 14, r.centery, name, 15, PAPER, 'midleft', on)
        note = 'Você está aqui' if i == here else 'Destino' if g.trip and g.trip.name == name else ''
        label(s, r.right - 12, r.centery, note, 14, JADE if i == here else GOLD, 'midright')
    y = row(len(PLACES)).y + 8
    rule(s, 588, y - 6, 390)
    i = g.atlas
    found = dwellers(g, i)
    label(s, 596, y + 8, 'Pokémon selvagens' if found else 'Área segura', 16, PAPER, 'midleft', True)
    if not found:
        text = 'Centro Pokémon, Poké Mart e moradores.' if PLACES[i][2][0] == 'door' else 'Píer e pesca com K perto da água.'
        label(s, 596, y + 34, text, 15, SOFT, 'midleft')
    from vale.gameplay.progress import LINES
    owned = {q.compute(LINES)[3] for q in g.progress.instances.values()}
    cols = 2 if len(found) < 5 else 3
    span = 376 // cols
    for n, (species, (low, high)) in enumerate(list(found.items())[:6]):
        x, top = 596 + span * (n % cols), y + 22 + 47 * (n // cols)
        s.blit(portrait(species, 42), (x, top))
        name = species.capitalize()
        label(s, x + 52, top + 12, name, fit(name, span - 60 - 22 * (cols < 3), 16), PAPER, 'midleft', True)
        label(s, x + 52, top + 31, f'Nv. {low} a {high}', 14, MUTED, 'midleft')
        if species in owned:
            badge(s, x + (168 if cols < 3 else 36), top + (13 if cols < 3 else 36), 6)
    marked = g.trip and g.trip.name == PLACES[i][0]
    button(s, g, *MARK, 'Enter    ' + ('Remover destino' if marked else 'Marcar destino'), True)
    button(s, g, *CLOSE, 'Esc    Voltar')


class Route:
    """Destino marcado e a distância de cada célula até ele pelo caminho livre."""

    def __init__(self, name, goal):
        self.name, self.goal = name, V(goal)
        self.inner = vale.area(self.goal)
        world = vale.world()
        free = world.free
        self.steps, self.back = {(0, 0): 0}, {}
        # Dentro da gruta a trilha iluminada custa menos, para a seta não levar aos selvagens.
        queue = [(0, 0, (0, 0))]
        while queue:
            cost, _, at = heappop(queue)
            if cost > self.steps[at]:
                continue
            q = self.spot(at)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                to = at[0] + d[0], at[1] + d[1]
                r = self.spot(to)
                if to in self.steps and (not self.inner or self.steps[to] <= cost + 1):
                    continue
                if vale.area(r) is not self.inner or not (straight(q, r, 6) if self.inner else all(free(q.lerp(r, i / 4)) for i in (1, 2, 3, 4))):
                    continue
                far = cost + (4 if self.inner and world.material(r) != 1 else 1)
                if far < self.steps.get(to, far + 1):
                    self.steps[to] = far
                    self.back[to] = at
                    heappush(queue, (far, len(self.steps), to))

    def spot(self, c):
        return self.goal + V(c) * 64

    def start(self, pos):
        """Célula do caminho mais próxima e alcançável em linha reta."""
        u = (pos - self.goal) / 64
        x, y = round(u.x), round(u.y)
        near = [c for i in (-1, 0, 1) for j in (-1, 0, 1) if (c := (x + i, y + j)) in self.steps]
        near.sort(key=lambda c: self.spot(c).distance_to(pos))
        return next((c for c in near if straight(pos, self.spot(c))), near[0] if near else None)

    def trail(self, pos):
        inner = vale.area(pos)
        if inner and not self.inner:
            pos = vale.point(*inner.entry)
        at = self.start(pos)
        path = []
        while at is not None:
            path.append(self.spot(at))
            at = self.back.get(at)
        return path

    def lit(self, a, b):
        """Na gruta, quem está na trilha não corta caminho por fora dela."""
        ground = vale.world().material
        return not self.inner or ground(a) != 1 or all(ground(a.lerp(b, k / 10)) == 1 for k in range(1, 11))

    def ahead(self, pos):
        """Ponto mais adiante do caminho que Kaio alcança andando reto."""
        inner = vale.area(pos)
        if inner is not self.inner:
            return way_out(inner).ahead(pos)
        if pos.distance_to(self.goal) < 330 and straight(pos, self.goal):
            return self.goal
        path = self.trail(pos)[:9]
        for q in reversed(path):
            if q.distance_to(pos) > 20 and straight(pos, q, 6 if self.inner else 0) and self.lit(pos, q):
                return q
        return next((q for q in path if q.distance_to(pos) > 1), self.goal)


@lru_cache(4)
def way_out(inner):
    """Caminho por dentro da gruta ou do ginásio até a saída."""
    return Route('Saída', vale.point(*vale.SPECIAL[inner.leave][:2]))


def straight(a, b, wide=0):
    free = vale.world().free
    n = int(a.distance_to(b) / (9 if wide else 14)) + 1
    # Na gruta alterna centro e lados, para uma ponta fina de rocha não passar entre as amostras.
    side = (b - a).normalize().rotate(90) * wide if a != b else V()
    return all(free(a.lerp(b, i / n) + side * ((0, 1, -1)[i % 3] if i < n else 0)) for i in range(1, n + 1))


def relay(g):
    """Destino em outro andar: a seta para na passagem e segue do outro lado (`follow`)."""
    i = next((i for i, q in enumerate(PLACES) if q[0] == g.trip.name), None)
    return i is not None and PLACES[i][2][0] == 'floor' and vale.region(g.pos) != g.trip.name


def follow(g):
    """Kaio mudou de andar: refaz o caminho até o destino marcado."""
    if not g.trip:
        return
    i = next((i for i, q in enumerate(PLACES) if q[0] == g.trip.name), None)
    if i is None or PLACES[i][2][0] != 'floor':
        return
    if vale.region(g.pos) == g.trip.name:
        g.msg(f'Você chegou   •   {g.trip.name}')
        g.trip = None
    else:
        g.trip = Route(g.trip.name, target(i, g.pos))


def step(g):
    if g.trip and not g.room and g.pos.distance_to(g.trip.goal) < 100:
        if relay(g):
            return
        g.msg(f'Você chegou   •   {g.trip.name}')
        g.audio('accept')
        g.trip = None


def field(g, s):
    """Seta dourada do destino, fora das lutas e das aulas."""
    from vale.gameplay import tutorial
    from vale.ui.tutorial import pointer
    if g.trip and vale.here(g.pos) and not g.active and not tutorial.active(g):
        inside = bool(vale.area(g.pos))
        way = g.trip.ahead(g.pos) - g.pos
        start = None if inside else g.trip.start(g.pos)
        if way.length() > 1:
            pointer(g, s, way, f'{g.trip.steps.get(start, 0)} passos' if not inside else g.trip.name if vale.area(g.pos) is g.trip.inner else 'Saída')
