"""Creche do Viveiro de Viridian: escolha do par, ovos na mochila e nascimento."""
from functools import lru_cache
from math import cos, exp, pi, sin

import pygame as pg
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.stage import along, sketch
from vale.gameplay import breeding, economy, party
from vale.ui.design import (C, GOLD, JADE, MUTED, PAPER, SOFT, button, card, cast, fit, heading, hot, hue, label, meter,
                            mix, paragraph, portrait, rule, shade, sheet, stage)

SHEET = pg.Rect(150, 40, 800, 580)
CLOSE = pg.Rect(906, 48, 34, 32)
COLS, PER = 6, 24
PREV, NEXT = pg.Rect(478, 96, 30, 28), pg.Rect(546, 96, 30, 28)
SLOTS = [pg.Rect(614 + 164 * i, 100, 152, 128) for i in range(2)]
MAIN, BACK = pg.Rect(614, 338, 316, 42), pg.Rect(614, 386, 316, 34)
NEST = [pg.Rect(614 + 108 * i, 462, 100, 110) for i in range(breeding.CARRY)]


def cell(i):
    return pg.Rect(166 + 69 * (i % COLS), 132 + 104 * (i // COLS), 65, 98)


class Crib:
    """Estado da janela: quem já foi escolhido e a página da lista."""
    def __init__(self):
        self.picks, self.row, self.note, self.good = [], 0, '', True


# ----- o ovo ----------------------------------------------------------------
@lru_cache(300)
def egg(species, n, crack=0):
    """Ovo pintado com as cores do tipo da espécie. `crack` vai de 0 a 3."""
    tint = hue(get_catalog().species[species]['types'][0])
    shell_c, spot, dark = mix('fff4dc', tint, .16), mix(tint, 'ffffff', .12), mix(tint, '241a14', .62)
    k = n / 40

    def paint(s):
        def oval(c, x, y, w, h):
            pg.draw.ellipse(s, C(c), (x * k, y * k, w * k, h * k))
        def form(c, m):
            pts = []
            for i in range(48):
                a = 2 * pi * i / 48
                y = 21 - 18.5 * cos(a)
                # A ponta de cima é mais estreita que a base.
                pts.append(((20 + (14.6 - 2.6 * cos(a) - m) * sin(a)) * k, (y + (m if y < 21 else -m)) * k))
            pg.draw.polygon(s, C(c), pts)
        form(dark, 0)
        form(mix(shell_c, dark, .28), 1.2)
        oval(shell_c, 8, 4, 21.5, 31)
        for x, y, w, h in ((11, 8, 6, 5), (21, 14, 8, 7), (9, 21, 8, 7), (22, 27, 6, 5), (18, 4, 4, 3)):
            oval(spot, x, y, w, h)
        oval('fffdf4', 12, 6, 4, 6)
        path = [(6, 21), (11, 17), (15, 22), (20, 16), (24, 21), (29, 16), (34, 20)]
        if crack:
            pg.draw.lines(s, C(dark), False, [(x * k, y * k) for x, y in path[:1 + 2 * crack]], max(1, round(1.6 * k)))
    return sketch((n, n), paint)


def tilt(im, angle):
    if abs(angle) < .4:
        return im
    return along(pg.transform.rotate(im, angle), im, lambda q, k: pg.transform.rotate(q, angle))


# ----- janela ------------------------------------------------------------------
def show(g):
    g.crib = Crib()
    g.audio('open')


def close(g):
    g.crib = None
    g.audio('dismiss')


def listed(g):
    q = g.crib
    if breeding.pair(g.progress):
        return []
    first = q.picks[0] if q.picks else None
    return ([first] if first else []) + breeding.candidates(g.progress, first)


def tell(g, ok, text):
    g.crib.note, g.crib.good = text, ok
    g.audio('accept' if ok else 'dismiss')


def pick(g, uid):
    q = g.crib
    q.note = ''
    if uid in q.picks:
        q.picks.remove(uid)
    elif len(q.picks) < 2:
        q.picks.append(uid)
    else:
        q.picks[1] = uid
    items = listed(g)
    q.row = items.index(uid) if uid in items else 0
    g.audio('tick')


def main_text(g):
    """Rótulo do botão principal, e se ele faz alguma coisa agora."""
    pr = g.progress
    if breeding.pair(pr):
        return (f'Enter    Pegar o ovo ({breeding.PRICE} moedas)', True) if breeding.ready(pr) else ('Esperando o ovo', False)
    return 'Enter    Deixar na creche', len(g.crib.picks) == 2


def act(g):
    pr, q = g.progress, g.crib
    if breeding.ready(pr):
        return tell(g, *breeding.pick(pr, g.roll))
    if breeding.pair(pr):
        return g.audio('dismiss')
    if len(q.picks) < 2:
        items = listed(g)
        if items:
            pick(g, items[min(q.row, len(items) - 1)])
        return
    ok, text = breeding.leave(pr, *q.picks)
    if ok:
        q.picks = []
    tell(g, ok, text)


def key(g, k):
    q, n = g.crib, len(listed(g))
    if k == pg.K_ESCAPE:
        if q.picks:
            q.picks.pop()
            q.row = 0
            g.audio('tick')
        else:
            close(g)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        act(g)
    elif k == pg.K_r and breeding.pair(g.progress):
        tell(g, *breeding.fetch(g.progress))
    elif k in (pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_DOWN, pg.K_q, pg.K_e) and n:
        step = {pg.K_LEFT: -1, pg.K_RIGHT: 1, pg.K_UP: -COLS, pg.K_DOWN: COLS, pg.K_q: -PER, pg.K_e: PER}[k]
        q.row = max(0, min(n - 1, q.row + step))
        g.audio('tick')
    elif k == pg.K_SPACE and n:
        pick(g, listed(g)[min(q.row, n - 1)])


def click(g, at):
    q, items = g.crib, listed(g)
    if CLOSE.collidepoint(at) or not SHEET.collidepoint(at):
        return close(g)
    if MAIN.collidepoint(at):
        return act(g) if main_text(g)[1] else g.audio('dismiss')
    if breeding.pair(g.progress):
        if BACK.collidepoint(at):
            key(g, pg.K_r)
        return
    for i, r in enumerate(SLOTS):
        if r.collidepoint(at) and i < len(q.picks):
            return pick(g, q.picks[i])
    for r, k in ((PREV, pg.K_q), (NEXT, pg.K_e)):
        if len(items) > PER and r.collidepoint(at):
            return key(g, k)
    page = q.row // PER
    for i, uid in enumerate(items[page * PER:(page + 1) * PER]):
        if cell(i).collidepoint(at):
            return pick(g, uid)


def clock(t):
    t = int(t + .99)
    return f'{t // 60}:{t % 60:02}'


def draw(g, s):
    pr, q = g.progress, g.crib
    shade(s)
    sheet(s, *SHEET)
    heading(s, 164, 44, 'Creche do Viveiro', 'egg')
    label(s, CLOSE.x - 14, 65, f'{economy.coins(pr)} moedas', 16, GOLD, 'midright', True)
    button(s, g, *CLOSE, '×')
    rule(s, 151, 86, 798)
    rule(s, 596, 87, h=533)
    couple = breeding.pair(pr)
    items = listed(g)
    if couple:
        label(s, 373, 112, 'O par está na creche', 18, PAPER, title=True)
        species, wait = breeding.match(*(breeding.form_of(pr, u) for u in couple))
        ready = breeding.ready(pr)
        im = tilt(egg(species, 150), 5 * sin(g.clock * 3) if ready else 0)
        if not ready:
            im = im.copy()
            im.set_alpha(70)
        s.blit(im, im.get_rect(center=(373, 260)))
        name = get_catalog().species[species]['name']
        label(s, 373, 372, 'O ovo está pronto!' if ready else 'Próximo ovo em ' + clock(pr.nursery['left']), 22, GOLD if ready else PAPER, title=True)
        meter(s, 233, 396, 280, 10, 1 - pr.nursery['left'] / wait, GOLD)
        paragraph(s, 373, 436, f'Daqui sai um ovo de {name}. O tempo passa enquanto você joga, em qualquer lugar do Vale.', 380, 16, SOFT, anchor='center')
        paragraph(s, 373, 512, 'O par fica no PC, reservado. Para usar, trocar ou soltar um deles, encerre a estadia.', 380, 15, MUTED, anchor='center')
    else:
        page, pages = q.row // PER, max(1, -(-len(items) // PER))
        label(s, 166, 110, 'Escolha o segundo, já filtrado por quem combina' if q.picks else 'Escolha dois Pokémon', 16, SOFT, 'midleft')
        if pages > 1:
            button(s, g, *PREV, '<')
            label(s, 527, 110, f'{page + 1}/{pages}', 13, SOFT)
            button(s, g, *NEXT, '>')
        for i, uid in enumerate(items[page * PER:(page + 1) * PER]):
            r, on = cell(i), page * PER + i == q.row
            inst, (prof, _, _) = pr.instance(uid), party.stats(g, uid)
            card(s, *r, '000000', 0, 120, (255, 255, 255, 30))
            hot(s, r, uid in q.picks, r.collidepoint(g.cursor))
            s.blit(portrait(prof.form, 61, inst.shiny), (r.x + 2, r.y + 2))
            text = prof.name()
            label(s, r.centerx, r.y + 72, text, fit(text, 61, 13), GOLD if inst.shiny else PAPER)
            label(s, r.centerx, r.y + 87, f'Nv. {prof.level}', 12, MUTED)
            if on:
                pg.draw.rect(s, C(GOLD), r, 2)
        if len(items) <= bool(q.picks):
            paragraph(s, 373, 330, 'Ninguém combina com este. Escolha outro, ou capture um Pokémon do mesmo grupo.' if q.picks else
                      'Você precisa de dois Pokémon além do parceiro em campo.', 340, 16, SOFT, anchor='center')
    shown = couple or q.picks
    for i, r in enumerate(SLOTS):
        card(s, *r, '000000', 0, 110, (255, 255, 255, 40))
        if i < len(shown):
            inst, (prof, _, _) = pr.instance(shown[i]), party.stats(g, shown[i])
            hot(s, r, False, not couple and r.collidepoint(g.cursor))
            s.blit(portrait(prof.form, 88, inst.shiny), (r.centerx - 44, r.y + 4))
            label(s, r.centerx, r.y + 102, prof.name(), fit(prof.name(), 140, 16), GOLD if inst.shiny else PAPER, title=True)
            label(s, r.centerx, r.y + 118, f'Potencial {inst.iv_pct}%', 13, MUTED)
        else:
            label(s, *r.center, f'{i + 1}º Pokémon', 15, MUTED)
    held = {pr.instance(u).held for u in shown}
    facts = [('Atributos', 'Herda 5 dos 6 IVs' if 'destiny_knot' in held else 'Herda 3 dos 6 IVs'),
             ('Natureza', 'A de quem usa a Pedra Eterna' if 'everstone' in held else 'Sorteada')]
    if len(shown) == 2 and (found := breeding.match(*(breeding.form_of(pr, u) for u in shown))):
        facts.insert(0, ('Filhote', get_catalog().species[found[0]]['name'] + (f', em {clock(found[1])}' if not couple else '')))
    for i, (a, b) in enumerate(facts):
        label(s, 614, 250 + 24 * i, a, 15, MUTED, 'midleft')
        label(s, 930, 250 + 24 * i, b, 15, PAPER, 'midright')
    text, on = main_text(g)
    if on:
        button(s, g, *MAIN, text, True)
    else:
        label(s, *MAIN.center, text, 16, MUTED)
    if couple:
        button(s, g, *BACK, 'R    Encerrar a estadia')
    rule(s, 614, 430, 316)
    label(s, 614, 447, 'Ovos com você', 15, MUTED, 'midleft')
    label(s, 930, 447, f'{len(pr.eggs)}/{breeding.CARRY}', 15, SOFT, 'midright')
    for i, r in enumerate(NEST):
        nest(s, g, r, pr.eggs[i] if i < len(pr.eggs) else None)
    if q.note:
        label(s, 772, 596, q.note, fit(q.note, 330, 15), JADE if q.good else 'ff9a86', title=True)
    else:
        label(s, 772, 596, 'O ovo nasce no nível 5. Um Shiny é raríssimo: 1 em 1000.', 13, MUTED)


def nest(s, g, r, q):
    """Um ovo carregado, com quanto falta para nascer."""
    card(s, *r, '000000', 0, 110, (255, 255, 255, 30))
    if q is None:
        label(s, *r.center, 'Vazio', 14, MUTED)
        return
    done = 1 - q['left'] / breeding.need(q['species'])
    im = tilt(egg(q['species'], 62, min(2, int(done * 3))), 7 * sin(g.clock * 9) if done > .85 and int(g.clock * 1.3) % 3 == 0 else 0)
    s.blit(im, im.get_rect(center=(r.centerx, r.y + 42)))
    meter(s, r.x + 10, r.y + 82, r.w - 20, 7, done, GOLD)
    label(s, r.centerx, r.y + 99, 'Quase!' if done > .85 else f'{round(done * 100)}%', 13, SOFT)


# ----- na sala ----------------------------------------------------------------------
@lru_cache(8)
def _pair_actors(forms):
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion
    return [Motion(RIGS[f], 0 if i == 0 else 4, seed=31 + 8 * i) for i, f in enumerate(forms)]


SPOTS = (V(212, 452), V(892, 452))


def room_step(g, dt):
    if breeding.pair(g.progress):
        for q in _pair_actors(tuple(breeding.form_of(g.progress, u) for u in breeding.pair(g.progress))):
            q.react(dt)


def room_draw(g, s):
    """O par descansa ao lado do tapete e o ovo pronto fica no balcão."""
    pr = g.progress
    couple = breeding.pair(pr)
    if not couple:
        return
    for actor, uid, at in zip(_pair_actors(tuple(breeding.form_of(pr, u) for u in couple)), couple, SPOTS):
        im = actor.pose(g.clock)[0]
        if pr.instance(uid).shiny:
            from vale.engine.shiny import recolor_shiny
            im = recolor_shiny(im, breeding.form_of(pr, uid))
        z = min(2., 150 / im.get_bounding_rect().h)
        big = along(pg.transform.scale_by(im, z), im, lambda q, k: pg.transform.scale_by(q, z))
        w = round(im.get_bounding_rect().w * z * .82)
        dark = pg.Surface((w, 20), pg.SRCALPHA)
        pg.draw.ellipse(dark, (27, 16, 14, 112), dark.get_rect())
        s.blit(dark, dark.get_rect(center=at))
        s.blit(big, (at.x - big.width / 2, at.y - actor.rig.anchor * z))
    if breeding.ready(pr):
        species = breeding.match(*(breeding.form_of(pr, u) for u in couple))[0]
        im = tilt(egg(species, 52), 4 * sin(g.clock * 3))
        pg.draw.ellipse(s, C('5b3518'), (410, 244, 62, 16))
        pg.draw.ellipse(s, C('b98645'), (414, 243, 54, 11))
        s.blit(im, im.get_rect(midbottom=(441, 254)))


# ----- nascimento ----------------------------------------------------------------------
BREAK, OPEN = 2.2, 3.0


class Birth:
    def __init__(self, egg_data, uid, where):
        self.egg, self.uid, self.where, self.age, self.done = egg_data, uid, where, 0., 0


def born(g, i):
    data = g.progress.eggs[i]
    uid, where = breeding.hatch(g.progress, i)
    g.bag = False
    g.birth = Birth(data, uid, where)
    g.audio('open')


def birth_step(g, dt):
    q = g.birth
    q.age += dt
    for i, (at, sound) in enumerate(((.7, 'tick'), (1.3, 'tick'), (1.8, 'tick'), (BREAK, 'won'))):
        if q.done == i and q.age >= at:
            q.done += 1
            g.audio(sound)


def birth_key(g, k):
    q = g.birth
    if q.age < OPEN:
        if k in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_ESCAPE, pg.K_SPACE):
            q.age = max(q.age, OPEN)
        return
    if k in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_ESCAPE, pg.K_SPACE):
        g.birth = None
        g.audio('dismiss')
    elif k == pg.K_y:
        from vale.ui import summary
        uid, g.birth = q.uid, None
        summary.show(g, uid, [uid])


SEE, GO = pg.Rect(366, 584, 176, 44), pg.Rect(558, 584, 176, 44)


def birth_click(g, q):
    birth_key(g, pg.K_y if g.birth.age >= OPEN and SEE.collidepoint(q) else pg.K_RETURN)


def birth_draw(g, s):
    from vale.engine.spritesheet import gallery
    q = g.birth
    species, t = q.egg['species'], q.age
    entry = get_catalog().species[species]
    stage(s, entry['types'][0], 420, 250)
    if t < BREAK:
        beat = max(exp(-6 * (t - at)) if t >= at else 0 for at in (0, .7, 1.3, 1.8))
        im = tilt(egg(species, 220, sum(t >= at for at in (.7, 1.3, 1.8))), 15 * beat * sin(t * 40))
        cast(s, im, center=(550, 310))
        label(s, 550, 500, 'O ovo está se mexendo…', 38, PAPER, title=True, tall=True)
        return
    art = gallery(species, 1, 330, 330)
    if q.egg['shiny']:
        from vale.engine.shiny import recolor_shiny
        art = recolor_shiny(art, species)
    cast(s, art, midbottom=(550, 470))
    glow = 1 - min(1, (t - BREAK) / (OPEN - BREAK))
    if glow > 0:
        light = pg.Surface((1100, 660), pg.SRCALPHA)
        light.fill((255, 250, 232, round((255 if g.effects else 120) * glow)))
        s.blit(light, (0, 0))
    inst = g.progress.instance(q.uid)
    label(s, 550, 506, f"{entry['name']} nasceu!", 46, GOLD if inst.shiny else PAPER, title=True, tall=True)
    where = 'Entrou na sua equipe' if q.where == 'party' else f'Foi para o PC, {q.where}'
    label(s, 550, 546, f"{'Shiny     ' if inst.shiny else ''}Potencial {inst.iv_pct}%     {inst.nature}     {where}", 19, SOFT, tall=True)
    button(s, g, *SEE, 'Y    Ver ficha')
    button(s, g, *GO, 'Enter    Continuar', True)
