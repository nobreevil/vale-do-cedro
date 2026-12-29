"""Mapa da região: lugares, Pokémon de cada área e destino marcado com seta."""
from heapq import heappop, heappush
from dataclasses import dataclass
from functools import lru_cache
from math import sin
import pygame as pg
from pygame import Vector2 as V
from vale.paths import ASSETS_DIR
from vale.world import areas, depths, leste, sul, vale
from vale.ui.design import (GOLD, INK, JADE, MUTED, PAPER, RED, SOFT, badge, button, card, fit, heading, hot, label,
                            portrait, rule, shade, sheet, tab, width)

IMAGE = ASSETS_DIR / 'ui' / 'regiao.png'
BOUNDS = (-24, -72, 87, 111)    # célula inicial, colunas e linhas
CELL = 5
MAP = pg.Rect(134, 53, BOUNDS[2] * CELL, BOUNDS[3] * CELL)


@dataclass(frozen=True)
class Side:
    """Cada região de Kanto tem a própria folha no mapa."""
    name: str
    image: object
    bounds: tuple
    cell: float

    @property
    def rect(self):
        r = pg.Rect(0, 0, self.bounds[2] * self.cell, self.bounds[3] * self.cell)
        r.center = MAP.center
        return r


SIDES = (
    Side('Oeste', IMAGE, BOUNDS, CELL),
    Side('Leste', IMAGE.with_name('regiao-leste.png'), (leste.WEST, leste.TOP, 96, 96), 4.5),
    Side('Sul', IMAGE.with_name('regiao-sul.png'), (sul.WEST, sul.TOP, 96, 96), 4.5),
)
TABS = (pg.Rect(778, 90, 60, 28), pg.Rect(842, 90, 60, 28), pg.Rect(906, 90, 60, 28))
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
    ('Rota 4', (-3, 69.5), ('spot', (-3, 69)), ('r4_areia', 'r4_capim', 'r4_mirante')),
    ('Cerulean', (26, 65), ('door', 'ce_care'), ()),
    ('Rota 24', (60, 56.4), ('spot', (61, 58.8)), ('r24_juncos',)),
    ('Rota 25', (69, 67), ('spot', (68, 61.6)), ('r25_enseada', 'r25_praia')),
    ('Casa do Bill', (70, 60), ('door', 'bill'), ()),
    ('Rota 5', (25, 89), ('spot', (25, 88.5)), ('r5_prado', 'r5_flores', 'r5_abra')),
    ('Rota 6', (26, 102), ('spot', (28.4, 100)), ('r6_riacho', 'r6_brejo', 'r6_poca')),
    ('Vermilion', (24, 115), ('door', 've_care'), ()),
    ('Caverna de Diglett', (45, 111), ('floor', 'toca'), tuple(depths.TOCA.hunts)),
    ('Porto de Vermilion', (24, 127), ('spot', (26, 125.6)), ()),
    # Sul & Planalto de Kanto (3ª folha)
    ('Celadon', (4, 158), ('door', 'cl_care'), ()),
    ('Rota 7', (24.5, 158), ('spot', (24.5, 158.5)), ('r7_capim', 'r7_bosque')),
    ('Saffron', (42, 158), ('door', 'sf_care'), ()),
    ('Rota 8', (58.5, 158), ('spot', (58.5, 158.5)), ('r8_ruinas', 'r8_grama')),
    ('Lavender', (69.5, 158), ('door', 'lv_care'), ('lav_torre', 'lav_cripta', 'lav_espectro', 'lav_tumulo')),
    ('Rota 12', (70, 186), ('spot', (70, 186)), ('r12_ponte', 'r12_costa')),
    ('Zona do Safári', (42, 182), ('spot', (42, 181)), ('saf_norte', 'saf_leste', 'saf_lago')),
    ('Fuchsia', (41, 200), ('door', 'fu_care'), ()),
    ('Rota 19', (19, 214), ('spot', (19, 214)), ('cn_mar',)),
    ('Ilha Cinnabar', (1, 218), ('door', 'cn_care'), ('cn_vulcao', 'cn_caldeira', 'cn_brasa', 'cn_magma')),
    ('Caminho da Vitória', (58, 218), ('spot', (58, 218)), ('vr_passagem',)),
    ('Planalto Índigo', (69, 224), ('door', 'in_care'), ('vr_dragoes',)),
]


def side(i):
    y = PLACES[i][1][1]
    return SIDES[2] if y >= sul.TOP else SIDES[1] if y >= leste.TOP else SIDES[0]


def members(half):
    return [i for i in range(len(PLACES)) if side(i) is half]


def row(i):
    """Linha do lugar na lista da metade a que ele pertence."""
    return line(members(side(i)).index(i))


def line(n):
    return pg.Rect(596, 130 + 18 * n, 370, 18)


def half(pos):
    """Folha do mapa em que a posição aparece."""
    z = depths.zone(pos)
    return SIDES[2] if z == 'sul' else SIDES[1] if z in ('leste', 'toca') else SIDES[0]


def screen(pos):
    """Posição do mundo no mapa. Gruta e ginásio aparecem na entrada."""
    sheet_ = half(pos)
    inner = vale.area(pos)
    if inner:
        pos = vale.point(*inner.entry)
    u = (pos - vale.ORIGIN) / vale.SIZE
    r, cell = sheet_.rect, sheet_.cell
    return V(r.x + (u.x + .5 - sheet_.bounds[0]) * cell, r.y + (u.y + .5 - sheet_.bounds[1]) * cell)


def final(i):
    """Ponto do lugar, esteja em que trecho estiver."""
    kind, at = PLACES[i][2]
    return vale.point(*depths.ALL[at].entry) if kind == 'floor' else vale.door(at) if kind == 'door' else vale.point(*at)


def target(i, pos=None):
    """Aonde a seta leva agora: o próprio lugar ou a próxima passagem."""
    goal = final(i)
    return goal if pos is None and PLACES[i][2][0] != 'floor' else depths.hop(pos, goal) or goal


def current(g):
    name = vale.region(g.pos)
    name = name.removeprefix('Ginásio de ')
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
    g.trip = trip(name, g.pos, final(g.atlas))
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
    elif k == pg.K_TAB:
        turn(g)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        mark(g)


def turn(g, half_=None):
    """Vira a folha entre Oeste, Leste e Sul."""
    half_ = half_ or SIDES[(SIDES.index(side(g.atlas)) + 1) % len(SIDES)]
    here_ = current(g)
    select(g, here_ if side(here_) is half_ else members(half_)[0])


def select(g, i):
    g.atlas = i % len(PLACES)
    g.audio('tick')


def click(g, q):
    if CLOSE.collidepoint(q) or not pg.Rect(110, 20, 880, 620).collidepoint(q):
        return close(g)
    if MARK.collidepoint(q):
        return mark(g)
    now = side(g.atlas)
    for r, half_ in zip(TABS, SIDES):
        if r.collidepoint(q) and half_ is not now:
            return turn(g, half_)
    for i in members(now):
        if row(i).collidepoint(q):
            return mark(g) if g.atlas == i else select(g, i)
    if now.rect.collidepoint(q):
        near = min((i for i in members(now) if PLACES[i][2][0] != 'floor' or PLACES[i][2][1] == 'toca'), key=lambda i: screen(vale.point(*PLACES[i][1])).distance_to(q))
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


@lru_cache(2)
def picture(path=IMAGE):
    return pg.image.load(path).convert()


def draw(g, s):
    shade(s)
    sheet(s, 110, 20, 880, 620)
    now = side(g.atlas)
    area = now.rect
    shown = lambda pos: half(pos) is now
    s.blit(picture(now.image), area)
    pg.draw.rect(s, '#0a0b0d', area.inflate(4, 4), 2)
    s.set_clip(area)
    if g.trip and shown(g.pos):
        for q in g.trip.trail(g.pos)[::2]:
            pg.draw.circle(s, '#' + INK, screen(q), 3)
            pg.draw.circle(s, '#' + GOLD, screen(q), 2)
    for _, care, shop in vale.CITIES:
        if not shown(vale.door(care)):
            continue
        badge(s, *map(round, screen(vale.door(care)) - V(0, 5)), 6)
        pg.draw.circle(s, '#101d33', screen(vale.door(shop)) - V(0, 5), 6)
        pg.draw.circle(s, '#4aa8ff', screen(vale.door(shop)) - V(0, 5), 4)
    s.set_clip(None)
    for i, (name, at, way, _) in enumerate(PLACES):
        if side(i) is not now:
            continue
        q = screen(vale.point(*at))
        on = i == g.atlas
        if way[0] == 'floor' and way[1] != 'toca' or on is False and PLACES[g.atlas][1] == at:      # andares dividem o rótulo da montanha
            if not on:
                continue
        w = width(name, 14, True) + 14
        q.x = max(area.left + w / 2, min(area.right - w / 2, q.x))
        card(s, q.x - w / 2, q.y - 10, w, 20, GOLD if on else INK, 0, 255 if on else 190)
        label(s, q.x, q.y - 1, name, 14, INK if on else PAPER, title=True)
    if g.trip and shown(g.trip.goal):
        q = screen(g.trip.goal)
        pg.draw.polygon(s, '#' + INK, [q + V(0, 3), q + V(-9, -15), q + V(9, -15)])
        pg.draw.polygon(s, '#' + GOLD, [q, q + V(-6, -13), q + V(6, -13)])
    if g.net:
        from vale.ui.realm import pin
        pin(g, s, shown)
    for m in g.net.ties.mates.values() if g.net else ():
        if m.uid and m.pos and not m.room and vale.here(m.pos) and shown(m.pos):
            q = screen(m.pos)
            pg.draw.circle(s, '#' + INK, q, 7)
            pg.draw.circle(s, '#' + JADE, q, 5)
            label(s, q.x, q.y + 14, m.name, 13, JADE, title=True)
    if shown(g.pos):
        me = screen(g.pos)
        pg.draw.circle(s, '#' + INK, me, 9)
        pg.draw.circle(s, '#' + PAPER, me, 7 + sin(g.menu_age * 5))
        pg.draw.circle(s, '#' + RED, me, 4)

    heading(s, 596, 34, 'Mapa de Kanto', 'map')
    badge(s, 600, 104, 5)
    label(s, 610, 104, 'Centro', 13, SOFT, 'midleft')
    pg.draw.circle(s, '#4aa8ff', (664, 104), 5)
    label(s, 674, 104, 'Mart', 13, SOFT, 'midleft')
    pg.draw.circle(s, '#' + PAPER, (716, 104), 5)
    pg.draw.circle(s, '#' + RED, (716, 104), 3)
    label(s, 726, 104, 'Você', 13, SOFT, 'midleft')
    for r, half_ in zip(TABS, SIDES):
        tab(s, r, half_.name, half_ is now, r.collidepoint(g.cursor))
    rule(s, 588, 124, 390)
    here = current(g)
    from vale.gameplay import stories
    told = {q.city for q, _ in stories.current(g) if not stories.begun(g, q)}
    for i, (name, *_) in enumerate(PLACES):
        if side(i) is not now:
            continue
        r = row(i)
        on = i == g.atlas
        hot(s, r, on, r.collidepoint(g.cursor))
        label(s, r.x + 14, r.centery, name, 15, PAPER, 'midleft', on)
        note = 'Você está aqui' if i == here else 'Destino' if g.trip and g.trip.name == name else 'História' if name in told else ''
        label(s, r.right - 12, r.centery, note, 14, JADE if i == here else GOLD, 'midright')
    y = line(len(members(now))).y + 8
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

    def __init__(self, name, goal, end=None):
        self.name, self.goal = name, V(goal)
        self.end = V(end or goal)       # o lugar de verdade, quando `goal` é só a próxima passagem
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
            return way_out(inner).ahead(pos) if inner else self.goal
        if pos.distance_to(self.goal) < 330 and straight(pos, self.goal):
            return self.goal
        path = self.trail(pos)[:9]
        for q in reversed(path):
            if q.distance_to(pos) > 20 and straight(pos, q, 6 if self.inner else 0) and self.lit(pos, q):
                return q
        return next((q for q in path if q.distance_to(pos) > 1), self.goal)


@lru_cache(12)
def way_out(inner):
    """Caminho por dentro da gruta ou do ginásio até a saída."""
    return Route('Saída', vale.point(*vale.SPECIAL[inner.leave][:2]))


def straight(a, b, wide=0):
    free = vale.world().free
    n = int(a.distance_to(b) / (9 if wide else 14)) + 1
    # Na gruta alterna centro e lados, para uma ponta fina de rocha não passar entre as amostras.
    side = (b - a).normalize().rotate(90) * wide if a != b else V()
    return all(free(a.lerp(b, i / n) + side * ((0, 1, -1)[i % 3] if i < n else 0)) for i in range(1, n + 1))


def trip(name, pos, end):
    """Destino marcado a partir de onde Kaio está, em qualquer trecho do mapa."""
    return Route(name, depths.hop(pos, end) or end, end)


def relay(g):
    """Destino em outro trecho: a seta para na passagem e segue do outro lado (`follow`)."""
    return depths.zone(g.pos) != depths.zone(g.trip.end)


def follow(g):
    """Kaio mudou de trecho: refaz o caminho até o destino marcado."""
    if not g.trip:
        return
    if vale.region(g.pos) == g.trip.name:
        g.msg(f'Você chegou   •   {g.trip.name}')
        g.trip = None
    else:
        g.trip = trip(g.trip.name, g.pos, g.trip.end)


def step(g):
    # Desmaio ou viagem tiram Kaio da gruta sem passar pela porta: o caminho recomeça de onde ele está.
    if g.trip and g.trip.inner and vale.area(g.pos) is None:
        follow(g)
    if g.trip and not g.room and g.pos.distance_to(g.trip.goal) < 100:
        from vale.gameplay import stories
        if relay(g):
            return
        if g.trip.name not in {q.title for q in stories.STORIES}:     # na história, o sinal já mostra quem é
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
