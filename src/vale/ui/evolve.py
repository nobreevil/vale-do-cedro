"""Cartão de nível no campo e a cena da evolução em tela cheia."""
from functools import lru_cache
from math import cos, pi, sin, tau

import pygame as pg

from vale.catalog import get_catalog
from vale.engine.stage import give, live
from vale.gameplay import rise
from vale.gameplay.combat import fade, unit
from vale.ui.design import (GOLD, INK, JADE, PAPER, SOFT, HAIR, C, button, card, cast, fit, hue, kind, label, mix, portrait, slant, stage, width)

SHORT = dict(hp='Vida', atk='Ataque', **{'def': 'Defesa'}, sp_atk='At. esp.', sp_def='Def. esp.', speed='Veloc.')

# ----- cartão no campo ---------------------------------------------------------------
LEFT, TOP = 702, 54         # ao lado da barra do alvo, fora do meio da luta


def card_rect(g):
    """Lugar do cartão, ou None."""
    q = rise.cheer(g)
    if not q or q.seen or g.legacy or not g.tactical or g.versus or g.bag:
        return None
    from vale.ui import people
    return pg.Rect(LEFT, people.PROMPT.bottom + 8 if g.net and people.visible(g) else TOP, 226, 60 + 40 * min(2, len(q.moves)))


def card_draw(g, s):
    r = card_rect(g)
    if not r:
        return
    q = rise.cheer(g)
    age = g.t - q.born
    k = fade(age, 0, .22) * (1 - fade(age, q.length - .4, q.length))
    v = pg.Surface(r.size, pg.SRCALPHA)
    paint(v, q, age, rise.title(g, q))
    if k < 1:
        v.set_alpha(round(255 * k))
    s.blit(live(v) if k < 1 else _sharp(q, rise.title(g, q), r.size), (r.x, r.y - round(14 * (1 - k))))


def paint(v, q, age, name):
    w, h = v.get_size()
    card(v, 0, 0, w, h, INK, 0, 226, HAIR)
    v.fill(C(GOLD), (0, 0, w, 2))
    im = portrait(q.form, 44)
    v.blit(im, (8, 8))
    if q.evolved:
        text = f"Evoluiu para {get_catalog().species[q.form]['name']}!"
        label(v, 62, 20, text, fit(text, w - 74, 17), PAPER, 'midleft', True)
    else:
        a = label(v, w - 10, 20, f'Nível {q.level}', 18, GOLD, 'midright', True)
        label(v, 62, 20, name, fit(name, a.x - 70, 18), PAPER, 'midleft', True)
    # Só o que cabe na linha, do que mais importa; a ficha mostra todos.
    x = 62
    for key, n in sorted(q.gains.items(), key=lambda t: (t[0] != 'hp', -t[1])):
        if x + width(SHORT[key], 13) + width(f'+{n}', 14, True) + 16 > w:
            break
        a = label(v, x, 42, SHORT[key], 13, SOFT, 'midleft')
        x = label(v, a.right + 4, 42, f'+{n}', 14, JADE, 'midleft', True).right + 11
    if not q.gains:
        label(v, 62, 42, 'Algo está mudando…', 14, SOFT, 'midleft')
    if not q.moves:
        return
    from vale.ui.interface import art_of
    for j, (i, skill) in enumerate(q.moves[-2:]):
        y = 60 + 40 * j
        v.fill((255, 255, 255, 30), (8, y, w - 16, 1))
        v.blit(art_of(skill, 32), (14, y + 4))
        label(v, 62, y + 12, f'Golpe novo, tecla {(i + 1) % 10}', 12, GOLD, 'midleft', True)
        label(v, 62, y + 28, skill.name, fit(skill.name, w - 74, 17), PAPER, 'midleft', True)


_ready = {}


def _sharp(q, name, size):
    """O cartão parado, montado uma vez e nítido no palco."""
    from vale.engine.stage import sketch
    key = (id(q), name)
    if key not in _ready:
        _ready.clear()
        _ready[key] = sketch(size, lambda v: paint(v, q, 1., name))
    return _ready[key]


def fresh_moves(g):
    """Casas da barra que acabaram de abrir."""
    q = rise.cheer(g)
    return {i for i, _ in q.moves} if q and q.uid == g.progress.key else set()


# ----- cena da evolução --------------------------------------------------------------
WAKE, TURN, OPEN = .9, 3.6, 4.9        # acende, muda, mostra os botões
SEE, GO = pg.Rect(612, 588, 190, 44), pg.Rect(818, 588, 190, 44)
CONFIRM = (pg.K_RETURN, pg.K_KP_ENTER, pg.K_ESCAPE, pg.K_SPACE)


class Evolution:
    def __init__(self, g, q):
        self.uid, self.old, self.before = q.uid, q.old, q.before
        inst = g.progress.instance(q.uid)
        self.level, _, _, self.new, *_ = stages(inst)
        self.name = inst.nickname or ''
        now = inst.stat_block(self.level, self.new)
        now['hp'] = inst.vitality(self.level)
        self.now = now
        from vale.gameplay.skills import BOOKS
        self.moves = [(i, s) for i, s in enumerate(BOOKS[self.new]) if s.level <= self.level and s.name not in q.before['known']]
        self.age, self.done = 0., 0


def stages(inst):
    from vale.gameplay.progress import LINES
    return inst.compute(LINES)


def show(g, q):
    g.evolution = Evolution(g, q)
    g.cheer = None
    rise.note(g, q.old, g.evolution.new)


def step(g, dt):
    q = g.evolution
    q.age += dt
    for i, (at, sound) in enumerate(((.05, 'evo_rise'), (TURN, 'evo_done'))):
        if q.done == i and q.age >= at:
            q.done += 1
            g.audio(sound)


def key(g, k):
    q = g.evolution
    if q.age < .5:                      # quem estava andando ou esquivando não pula sem querer
        return
    if q.age < OPEN:
        if k in CONFIRM and q.age < TURN:
            q.age, q.done = TURN, 1
            hush()
        elif k in CONFIRM:
            q.age = OPEN
        return
    if k in CONFIRM:
        close(g)
        g.audio('dismiss')
    elif k == pg.K_y:
        from vale.ui import summary
        close(g)
        summary.show(g, q.uid, [q.uid])


def hush():
    if pg.mixer.get_init():
        from vale.gameplay.combat import sound
        sound('evo_rise').stop()


def close(g):
    """Volta ao campo com o corpo novo e a luz da comemoração."""
    q, g.evolution = g.evolution, None
    rise.embody(g, q.uid)
    if q.uid == g.progress.key:
        g.cheer = rise.Cheer(q.uid, q.new, q.before, q.level, {k: q.now[k] - q.before['stats'][k] for k in q.now if q.now[k] > q.before['stats'][k]},
                             q.moves, g.t, True, True)


def click(g, at):
    key(g, pg.K_y if g.evolution.age >= OPEN and SEE.collidepoint(at) else pg.K_RETURN)


@lru_cache(12)
def art(form, size):
    from vale.engine.spritesheet import gallery
    return give(gallery(form, 1, size, size), lambda k: gallery(form, 1, size * k, size * k))


@lru_cache(12)
def shape(form, size, tone, k=1):
    """Silhueta clara, com um halo na cor do tipo."""
    from vale.engine.spritesheet import gallery
    big = gallery(form, 1, size * 2, size * 2)
    m, edge = 45, round(45 * k)
    w, h = round(big.get_width() / 2 * k), round(big.get_height() / 2 * k)
    mask = pg.mask.from_surface(big, 90)
    out = pg.Surface((w + 2 * edge, h + 2 * edge), pg.SRCALPHA)
    out.fill((*tone, 0))
    wide = pg.Surface((big.get_width() + 4 * m, big.get_height() + 4 * m), pg.SRCALPHA)
    wide.fill((*tone, 0))
    mask.to_surface(wide, setcolor=(*tone, 255), unsetcolor=None, dest=(2 * m, 2 * m))
    for n, a in ((30, 150), (14, 170)):
        soft = pg.transform.smoothscale(pg.transform.smoothscale(wide, (wide.get_width() // n, wide.get_height() // n)), out.get_size())
        soft.set_alpha(a)
        out.blit(soft, (0, 0))
    body = pg.Surface(big.get_size(), pg.SRCALPHA)
    for y in range(big.get_height()):
        body.fill((*C('fffdf2').lerp(pg.Color(*tone), .75 * (y / big.get_height()) ** 1.6)[:3], 255), (0, y, big.get_width(), 1))
    body.blit(mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0)), (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    out.blit(pg.transform.smoothscale(body, (w, h)), (edge, edge))
    return give(out, lambda z: shape(form, size, tone, z)) if k == 1 else out


@lru_cache(4)
def aura(tone, n=360):
    """Luz redonda e macia."""
    small = pg.Surface((60, 60), pg.SRCALPHA)
    for y in range(60):
        for x in range(60):
            d = ((x - 29.5) ** 2 + (y - 29.5) ** 2) ** .5 / 30
            if d < 1:
                small.set_at((x, y), (*tone, round(190 * (1 - d) ** 1.6)))
    return pg.transform.smoothscale(small, (2 * n, 2 * n))


def size_of(q, form):
    """As duas formas na mesma escala: a nova costuma ser maior."""
    from vale.actors.actors import RIGS
    a, b = RIGS[q.old].tag, RIGS[q.new].tag
    return round(390 * max(.58, RIGS[form].tag / max(a, b)))


CENTER, FEET = 550, 505


def draw(g, s):
    q = g.evolution
    (before if q.age < TURN else after)(g, s, q)
    k = 1 - unit(q.age / .35)
    if k > 0:
        cover(s, (8, 9, 12), 255 * k)


def cover(s, tone, a):
    v = pg.Surface(s.get_size(), pg.SRCALPHA)
    v.fill((*tone, round(a)))
    s.blit(v, (0, 0))


def before(g, s, q):
    entry = get_catalog().species[q.old]
    element = entry['types'][0]
    tone = tuple(C(mix(hue(element), 'fff2d0', .55))[:3])
    stage(s, element, 1240, 1240)
    u = unit((q.age - WAKE) / (TURN - WAKE))
    light = aura(tone)
    if u > 0:
        light = light.copy()
        light.set_alpha(round(90 + 165 * u))
        s.blit(light, light.get_rect(center=(CENTER, 310)))
    size = size_of(q, q.old)
    if q.age < WAKE:
        cast(s, art(q.old, size), midbottom=(CENTER, FEET))
        k = fade(q.age, WAKE - .4, WAKE)
        form, grow = q.old, 1.
    else:
        k = 1.
        beat = (q.age - WAKE) ** 2 * 1.05                       # troca cada vez mais depressa, até umas cinco vezes por segundo
        form = q.new if g.effects and u > .12 and beat % 1 > .5 or not g.effects and u > .5 else q.old
        grow = 1 + .05 * sin(q.age * 9) * u
    if k > 0:
        im = shape(form, size_of(q, form), tone)
        if grow != 1.:
            im = live(pg.transform.smoothscale_by(im, grow))
        elif k < 1:
            im = im.copy()
            im.set_alpha(round(255 * k))
        s.blit(im, im.get_rect(midbottom=(CENTER, FEET + 45 * grow)))
    if g.effects:                       # energia que gira e entra no corpo
        for i in range(34):
            v = (q.age * (.45 + .5 * u) + i * .618) % 1
            a = i * 2.17 + q.age * (1.1 + 1.6 * u)
            r = 400 * (1 - v) ** 1.2 + 24
            x, y = CENTER + cos(a) * r, 310 + sin(a) * r * .62
            n = (1.5 + 4.5 * sin(pi * v)) * unit(q.age / .8)
            if n > .6:
                pg.draw.circle(s, tone, (x, y), n)
                pg.draw.circle(s, (255, 253, 242), (x, y), n * .5)
    name = q.name or entry['name']
    label(s, CENTER, 590, f'{name} está evoluindo…', 40, PAPER, title=True, tall=True)


def after(g, s, q):
    t = q.age - TURN
    entry = get_catalog().species[q.new]
    element = entry['types'][0]
    c = hue(element)
    tone = tuple(C(mix(c, 'fff2d0', .55))[:3])
    stage(s, element, 660, 500)
    x = CENTER + (270 - CENTER) * fade(t, .55, 1.05)
    s.blit(aura(tone), aura(tone).get_rect(center=(x, 320)))
    if g.effects and t < 1.1:
        for i in range(26):
            a, v = i * tau / 26 + i % 3 * .1, unit(t / (.7 + .4 * (i * .618 % 1)))
            if v < 1:
                r = 90 + 420 * (1 - (1 - v) ** 2)
                n = 7 * (1 - v)
                pg.draw.circle(s, tone, (x + cos(a) * r, 310 + sin(a) * r * .7), n)
                pg.draw.circle(s, (255, 253, 242), (x + cos(a) * r, 310 + sin(a) * r * .7), n * .5)
    cast(s, art(q.new, 390), midbottom=(round(x), FEET + round(4 * sin(t * 2.2))))
    slide = 1 - fade(t, .7, 1.15)
    if slide < 1:
        facts(s, q, entry, c, t, round(420 * slide))
    if q.age >= OPEN:
        button(s, g, *SEE, 'Y    Ver ficha')
        button(s, g, *GO, 'Enter    Continuar', True)
    k = 1 - unit(t / .75)
    if k > 0:
        cover(s, (255, 251, 236), (255 if g.effects else 110) * k)


def facts(s, q, entry, c, t, dx):
    x = 652 + dx
    old = q.name or get_catalog().species[q.old]['name']
    label(s, x, 62, f'{old} evoluiu para', 24, SOFT, 'midleft', False, True)
    label(s, x - 4, 106, entry['name'], fit(entry['name'], 400, 62, True, 34, True), PAPER, 'midleft', True, True)
    a = x - 12
    for element in entry['types']:
        kind(s, a, 152, element, 70)
        a += 76
    label(s, a + 8, 151, f'Nível {q.level}', 22, GOLD, 'midleft', True, True)
    top = max(60, max(q.now.values()))
    from vale.ui.summary import STATS, mix_bar
    for i, (key_, name) in enumerate(STATS.items()):
        k = fade(t, .9 + .09 * i, 1.5 + .09 * i)
        y, xx = 192 + 26 * i, x - 22 - 6 * i
        was, now = q.before['stats'][key_], q.now[key_]
        label(s, xx, y, name, 18, PAPER, 'midleft', False, True)
        label(s, xx + 146, y, round(was + (now - was) * k), 20, PAPER, 'midright', True, True)
        slant(s, xx + 160, y - 4, 190, 9, (was + (now - was) * k) / top, mix_bar(entry['types'][0]))
        if k > .3 and now != was:
            label(s, xx + 408, y, f'{now - was:+d}', 20, JADE if now > was else 'ff9a86', 'midright', True, True)
    if not q.moves:
        label(s, x - 66, 380, 'Golpes', 24, PAPER, 'midleft', True, True)
        label(s, x - 74, 410, 'Os golpes continuam os mesmos.', 18, SOFT, 'midleft', False, True)
        return
    from vale.ui.interface import art_of
    label(s, x - 66, 372, 'Golpe novo' if len(q.moves) == 1 else 'Golpes novos', 24, GOLD, 'midleft', True, True)
    for j, (i, skill) in enumerate(q.moves[-6:]):
        k = fade(t, 1.3 + .1 * j, 1.6 + .1 * j)
        if k <= 0:
            continue
        a, b = x - 78 - 12 * (j // 2) + 232 * (j % 2) + round(40 * (1 - k)), 394 + 60 * (j // 2)
        card(s, a, b, 220, 50, '000000', 0, 110, HAIR)
        im = art_of(skill, 38)
        s.blit(im, (a + 6, b + 6))
        label(s, a + 52, b + 17, skill.name, fit(skill.name, 160, 19, True, 13, True), PAPER, 'midleft', True, True)
        kind(s, a + 52, b + 37, skill.move.element, 58)
        label(s, a + 120, b + 36, f'Tecla {(i + 1) % 10}', 14, SOFT, 'midleft', False, True)
