"""Mapa da região: lugares, Pokémon de cada área e destino marcado com seta."""
from collections import deque
from functools import lru_cache
from math import sin
import pygame as pg
from pygame import Vector2 as V
from vale.paths import ASSETS_DIR
from vale.world import vale
from vale.ui.design import (BASE, EDGE, GOLD, INK, JADE, MUTED, PAPER, RED, SLATE, badge, card, chip, face, fit,
                            heading, label, shade, sheet)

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
    ('Acampamento do Sopé', (47, -68), ('door', 'r3_care'), ()),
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
    return pg.Rect(596, 140 + 26 * i, 370, 24)


def screen(pos):
    """Posição do mundo no mapa. Gruta e ginásio aparecem na entrada."""
    inner = vale.area(pos)
    if inner:
        pos = vale.point(*inner.entry)
    u = (pos - vale.ORIGIN) / vale.SIZE
    return V(MAP.x + (u.x + .5 - BOUNDS[0]) * CELL, MAP.y + (u.y + .5 - BOUNDS[1]) * CELL)


def target(i):
    kind, at = PLACES[i][2]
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
    g.trip = Route(name, target(g.atlas))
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
        near = min(range(len(PLACES)), key=lambda i: screen(vale.point(*PLACES[i][1])).distance_to(q))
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
    pg.draw.rect(s, '#' + EDGE, MAP.inflate(4, 4), 2, border_radius=4)
    s.set_clip(MAP)
    if g.trip:
        path = g.trip.trail(g.pos)
        for q in path[::2]:
            pg.draw.circle(s, '#' + GOLD, screen(q), 2)
    for _, care, shop in vale.CITIES:
        badge(s, *map(round, screen(vale.door(care)) - V(0, 5)), 6)
        pg.draw.circle(s, '#101d33', screen(vale.door(shop)) - V(0, 5), 6)
        pg.draw.circle(s, '#4aa8ff', screen(vale.door(shop)) - V(0, 5), 4)
    s.set_clip(None)
    for i, (name, at, _, _) in enumerate(PLACES):
        q = screen(vale.point(*at))
        half = face(13).size(name)[0] / 2 + 10
        q.x = max(MAP.left + half, min(MAP.right - half, q.x))
        chip(s, *map(round, q), name, GOLD if i == g.atlas else PAPER)
    if g.trip:
        q = screen(g.trip.goal)
        pg.draw.polygon(s, '#' + INK, [q + V(0, 3), q + V(-9, -15), q + V(9, -15)])
        pg.draw.polygon(s, '#' + GOLD, [q, q + V(-6, -13), q + V(6, -13)])
    me = screen(g.pos)
    pg.draw.circle(s, '#' + INK, me, 9)
    pg.draw.circle(s, '#' + RED, me, 7 + sin(g.menu_age * 5))
    pg.draw.circle(s, '#' + PAPER, me, 3)

    heading(s, 596, 40, 'Mapa do Vale', 'map-pin')
    badge(s, 604, 113, 6)
    label(s, 616, 113, 'Centro', 14, MUTED, 'midleft')
    pg.draw.circle(s, '#4aa8ff', (690, 113), 5)
    label(s, 702, 113, 'Mart', 14, MUTED, 'midleft')
    pg.draw.circle(s, '#' + RED, (762, 113), 5)
    label(s, 774, 113, 'Você', 14, MUTED, 'midleft')
    here = current(g)
    for i, (name, *_) in enumerate(PLACES):
        r = row(i)
        on = i == g.atlas
        card(s, *r, SLATE if on or r.collidepoint(g.cursor) else BASE, 8, 255, GOLD if on else None)
        label(s, r.x + 14, r.centery, name, 16, GOLD if on else PAPER, 'midleft', on)
        note = 'Você está aqui' if i == here else 'Destino' if g.trip and g.trip.name == name else ''
        label(s, r.right - 12, r.centery, note, 13, JADE, 'midright')
    y = row(len(PLACES)).y + 8
    i = g.atlas
    found = dwellers(g, i)
    label(s, 596, y + 6, 'Pokémon selvagens' if found else 'Área segura', 15, JADE, 'midleft', True)
    if not found:
        kind = PLACES[i][2]
        text = 'Centro Pokémon, Poké Mart e moradores.' if kind[0] == 'door' else 'Píer e pesca com K perto da água.'
        label(s, 596, y + 34, text, 15, PAPER, 'midleft')
    from vale.gameplay import party
    from vale.gameplay.progress import LINES
    owned = {q.compute(LINES)[3] for q in g.progress.instances.values()}
    for n, (species, (low, high)) in enumerate(list(found.items())[:4]):
        x = 596 + 188 * (n % 2)
        top = y + 21 + 47 * (n // 2)
        card(s, x, top, 182, 42, BASE, 9)
        im = pg.transform.smoothscale(party.portrait(species, 'circle', 48, False), (34, 34))
        s.blit(im, (x + 5, top + 4))
        name = species.capitalize()
        label(s, x + 46, top + 13, name, fit(name, 104, 15), PAPER, 'midleft', True)
        label(s, x + 46, top + 30, f'Nv. {low} a {high}', 13, MUTED, 'midleft')
        if species in owned:
            badge(s, x + 166, top + 13, 6)
    marked = g.trip and g.trip.name == PLACES[i][0]
    for r, text, main in ((MARK, 'Enter    ' + ('Remover destino' if marked else 'Marcar destino'), True),
                          (CLOSE, 'Esc    Voltar', False)):
        hover = r.collidepoint(g.cursor)
        card(s, *r, ('fff09e' if hover else GOLD) if main else (EDGE if hover else SLATE), 12)
        label(s, *r.center, text, 16, INK if main else PAPER, title=True)


class Route:
    """Destino marcado e a distância de cada célula até ele pelo caminho livre."""

    def __init__(self, name, goal):
        self.name, self.goal = name, V(goal)
        free = vale.world().free
        self.steps = {(0, 0): 0}
        queue = deque(self.steps)
        while queue:
            at = queue.popleft()
            q = self.spot(at)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                to = at[0] + d[0], at[1] + d[1]
                if to in self.steps:
                    continue
                r = self.spot(to)
                if vale.area(r) or not all(free(q.lerp(r, i / 4)) for i in (1, 2, 3, 4)):
                    continue
                self.steps[to] = self.steps[at] + 1
                queue.append(to)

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
        if inner:
            pos = vale.point(*inner.entry)
        at = self.start(pos)
        path = []
        while at is not None:
            path.append(self.spot(at))
            left = self.steps[at]
            at = next((c for d in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if self.steps.get(c := (at[0] + d[0], at[1] + d[1]), left) < left), None)
        return path

    def ahead(self, pos):
        """Ponto mais adiante do caminho que Kaio alcança andando reto."""
        inner = vale.area(pos)
        if inner:
            return vale.point(*vale.SPECIAL[inner.leave][:2])
        if pos.distance_to(self.goal) < 330 and straight(pos, self.goal):
            return self.goal
        path = self.trail(pos)[:9]
        for q in reversed(path):
            if q.distance_to(pos) > 20 and straight(pos, q):
                return q
        return path[0] if path else self.goal


def straight(a, b):
    free = vale.world().free
    n = int(a.distance_to(b) / 14) + 1
    return all(free(a.lerp(b, i / n)) for i in range(1, n + 1))


def step(g):
    if g.trip and not g.room and g.pos.distance_to(g.trip.goal) < 100:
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
            pointer(g, s, way, 'Saída' if inside else f'{g.trip.steps.get(start, 0)} passos')
