"""Cartão da captura especial e a cena do Shiny capturado."""
from math import cos, pi, sin, tau

import pygame as pg

from vale.catalog import get_catalog
from vale.engine.shiny import recolor_shiny
from vale.engine.stage import live, sketch
from vale.gameplay import prize
from vale.gameplay.combat import fade, unit
from vale.gameplay.pokemon import NATURES, STAT_KEYS
from vale.ui.design import GOLD, HAIR, INK, JADE, MUTED, PAPER, SOFT, C, button, card, cast, fit, hue, kind, label, mix, portrait, slant, stage
from vale.ui.evolve import CONFIRM, FEET, LEFT, TOP, art, aura, card_rect as level_rect, cover

SEE, GO = pg.Rect(612, 588, 190, 44), pg.Rect(818, 588, 190, 44)
SHINE, OPEN = 1.5, 2.9          # as cores aparecem, os botões aparecem
GLEAM = (255, 224, 120)


# ----- cartão no campo ---------------------------------------------------------------
def card_rect(g):
    q = prize.card(g)
    if not q or g.legacy or not g.tactical or g.versus or g.bag:
        return None
    from vale.ui import people
    top = level_rect(g)
    y = top.bottom + 6 if top else people.PROMPT.bottom + 8 if g.net and people.visible(g) else TOP
    return pg.Rect(LEFT, y, 226, 78)


_ready = {}


def card_draw(g, s):
    r = card_rect(g)
    if not r:
        return
    q = prize.card(g)
    age = g.t - q.born
    k = fade(age, 0, .22) * (1 - fade(age, prize.SHOW - .4, prize.SHOW))
    if (q.uid, q.born) not in _ready:
        _ready.clear()
        _ready[q.uid, q.born] = sketch(r.size, lambda v: paint(v, q, g))
    im = _ready[q.uid, q.born]
    if k < 1:
        im = live(im.copy())
        im.set_alpha(round(255 * k))
    s.blit(im, (r.x, r.y - round(14 * (1 - k))))


def paint(v, q, g):
    w, h = v.get_size()
    inst = g.progress.instances[q.uid]
    card(v, 0, 0, w, h, INK, 0, 226, HAIR)
    v.fill(C(GOLD if q.tier else JADE), (0, 0, w, 2))
    v.blit(portrait(q.species, 60, q.tier == 2), (8, 9))
    a = label(v, w - 10, 18, f'Nível {q.level}', 15, SOFT, 'midright')
    name = prize.title(g, q)
    label(v, 78, 18, name, fit(name, a.x - 84, 18), PAPER, 'midleft', True)
    text = prize.marks(q)
    label(v, 78, 39, text, fit(text, w - 88, 15), GOLD if q.tier else JADE, 'midleft', True)
    a = label(v, 78, 60, f'Potencial {inst.iv_pct}%', 13, SOFT, 'midleft')
    where = q.where.replace('Equipe, ', '')
    label(v, w - 10, 60, where, fit(where, w - 24 - a.right, 13), SOFT, 'midright')


# ----- cena do Shiny -----------------------------------------------------------------
class Trophy:
    def __init__(self, q):
        self.prize, self.age, self.done = q, 0., 0


def show(g, q):
    g.trophy = Trophy(q)
    g.prize = None


def step(g, dt):
    q = g.trophy
    q.age += dt
    if not q.done and q.age >= SHINE - .1:
        q.done = 1
        g.audio('won_shiny')


def key(g, k):
    q = g.trophy
    if q.age < .5:                  # quem estava jogando não pula sem querer
        return
    if q.age < OPEN:
        if k in CONFIRM:
            q.age = max(q.age, SHINE if q.age < SHINE else OPEN)
        return
    if k in CONFIRM:
        g.trophy = None
        g.audio('dismiss')
    elif k == pg.K_y:
        from vale.ui import summary
        g.trophy = None
        summary.show(g, q.prize.uid, [q.prize.uid])


def click(g, at):
    key(g, pg.K_y if g.trophy.age >= OPEN and SEE.collidepoint(at) else pg.K_RETURN)


def gleam(s, x, y, r, a=1.):
    """Brilho de quatro pontas, fino e dourado."""
    if r < 1.5:
        return
    for size, tone in ((r, GLEAM), (r * .55, (255, 253, 238))):
        w = size * .16
        pg.draw.polygon(s, tone, [(x, y - size), (x + w, y - w), (x + size, y), (x + w, y + w), (x, y + size), (x - w, y + w), (x - size, y), (x - w, y - w)])


def draw(g, s):
    q = g.trophy
    p, t = q.prize, q.age
    if p.uid not in g.progress.instances:
        g.trophy = None
        return
    entry = get_catalog().species[p.species]
    element = entry['types'][0]
    tone = tuple(C(mix(hue(element), 'fff2d0', .6))[:3])
    stage(s, element, 660, 500)
    im = art(p.species, 380)
    halo = aura(GLEAM if t > SHINE else tone)
    s.blit(halo, halo.get_rect(center=(270, 320)))
    if t < SHINE:                   # primeiro com as cores de sempre
        cast(s, im, midbottom=(270, FEET))
        k = fade(t, SHINE - .5, SHINE)
        if k and g.effects:
            light = im.copy()
            light.fill((round(235 * k), round(225 * k), round(190 * k)), special_flags=pg.BLEND_RGB_ADD)
            s.blit(light, light.get_rect(midbottom=(270, FEET)))
    else:
        cast(s, recolor_shiny(im, p.species), midbottom=(270, FEET + round(4 * sin(t * 2.2))))
        if g.effects:
            for i in range(24):     # abre em volta e continua piscando
                a, out = i * 2.4 + .3, fade(t, SHINE, SHINE + .8)
                r = (110 + 130 * (i * .618 % 1)) * (.35 + .65 * out)
                beat = max(0., sin(t * 2.1 + i * 1.7)) if t > SHINE + 1 else 1 - .3 * unit(t - SHINE)
                gleam(s, 270 + cos(a) * r, 320 + sin(a) * r * .95, (5 + 13 * (i * .37 % 1)) * beat)
    facts(g, s, p, entry, t)
    if t >= OPEN:
        button(s, g, *SEE, 'Y    Ver ficha')
        button(s, g, *GO, 'Enter    Continuar', True)
    k = 1 - unit(t / .35)
    if k > 0:
        cover(s, (8, 9, 12), 255 * k)


def facts(g, s, p, entry, t):
    inst = g.progress.instances[p.uid]
    x = 652
    label(s, x, 62, 'Shiny capturado!', 28, GOLD, 'midleft', True, True)
    label(s, x - 4, 108, entry['name'], fit(entry['name'], 400, 62, True, 34, True), PAPER, 'midleft', True, True)
    a = x - 12
    for element in entry['types']:
        kind(s, a, 154, element, 70)
        a += 76
    label(s, a + 8, 153, f'Nível {p.level}', 22, PAPER, 'midleft', True, True)
    from vale.ui.summary import STATS
    mod = NATURES[inst.nature]
    for i, key_ in enumerate(STAT_KEYS):
        k = fade(t, SHINE + .2 + .1 * i, SHINE + .8 + .1 * i)
        y, xx = 200 + 28 * i, x - 24 - 6 * i
        iv = inst.ivs.get(key_, 15)
        label(s, xx, y, STATS[key_], 18, JADE if mod and mod[0] == key_ else 'ff9a86' if mod and mod[1] == key_ else PAPER, 'midleft', False, True)
        slant(s, xx + 126, y - 4, 210, 9, iv * k / 31, GOLD)
        label(s, xx + 392, y, f'{round(iv * k)} de 31', 18, GOLD if iv >= 28 else SOFT, 'midright', True, True)
    y = 390
    for text, value in (('Potencial', f'{inst.iv_pct}%'), ('Natureza', inst.nature), ('Força', '20% maior que a de um comum'), ('Agora em', p.where),
                        ('Raridade', '1 em cada 3000 selvagens')):
        xx = x - 66 - 7 * ((y - 390) // 30)
        label(s, xx, y, text, 18, MUTED, 'midleft', False, True)
        label(s, xx + 96, y, value, 20, PAPER, 'midleft', True, True)
        y += 30
