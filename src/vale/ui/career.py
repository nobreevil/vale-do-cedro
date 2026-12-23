"""Janela da carreira (F9): nível do treinador, vocação e ofício."""
import pygame as pg
from vale.gameplay import career, economy
from vale.gameplay.pokemon import xp_for_level
from vale.ui.design import (GOLD, JADE, MUTED, PAPER, SOFT, button, card, fit, heading, hot, kind, label, meter, paragraph,
                            rule, shade, sheet, symbol)

SHEET = pg.Rect(130, 26, 840, 608)
CHOOSE = pg.Rect(150, 574, 330, 44)
PREPARE = pg.Rect(496, 574, 260, 44)
CLOSE = pg.Rect(772, 574, 180, 44)
ALL = career.VOCATIONS + career.CRAFTS


def tile(i):
    """Nove vocações em três colunas e os quatro ofícios embaixo."""
    if i < 9:
        return pg.Rect(150 + 270 * (i % 3), 190 + 62 * (i // 3), 262, 56)
    return pg.Rect(150 + 202 * (i - 9), 412, 196, 72)


def show(g):
    j = g.progress.journal
    g.bag = g.hidden = False
    now = j.vocation if j.level < career.CRAFT_LEVEL or not j.vocation else j.craft or career.CRAFTS[0].key
    g.career = next((i for i, q in enumerate(ALL) if q.key == now), 0)
    g.career_note = ''
    g.audio('open')


def close(g):
    g.career = None
    g.audio('dismiss')


def move(g, dx, dy):
    i = g.career
    if i < 9:
        x, y = i % 3, i // 3
        if dy and not 0 <= y + dy < 3:
            i = 9 + min(3, round(x * 1.5)) if dy > 0 else i
        else:
            i = (x + dx) % 3 + 3 * (y + dy)
    elif dy:
        i = 6 + min(2, round((i - 9) / 1.5)) if dy < 0 else i
    else:
        i = 9 + (i - 9 + dx) % 4
    pick(g, i)


def pick(g, i):
    g.career, g.career_note = i, ''
    g.audio('tick')


def choose(g):
    q, pr = ALL[g.career], g.progress
    why = career.refusal(pr.journal, economy.coins(pr), q)
    if why:
        g.career_note = why
        g.audio('dismiss')
    elif career.choose(pr, q):
        g.career_note = f'{q.name}: escolha feita'
        g.vigor = min(g.vigor, career.vigor(pr.journal))
        g.audio('won')


def prepare(g):
    pr = g.progress
    why = career.lack(pr)
    if why or not career.prepare(pr):
        g.career_note = why
        g.audio('dismiss')
        return
    q = career.craft(pr.journal)
    g.career_note = f'+{q.get[1]} {economy.get_catalog().item_names[q.get[0]]}'
    g.audio('accept')


def key(g, k):
    step = {pg.K_LEFT: (-1, 0), pg.K_a: (-1, 0), pg.K_RIGHT: (1, 0), pg.K_d: (1, 0), pg.K_UP: (0, -1), pg.K_w: (0, -1),
            pg.K_DOWN: (0, 1), pg.K_s: (0, 1)}.get(k)
    if step:
        move(g, *step)
    elif k in (pg.K_ESCAPE, pg.K_F9):
        close(g)
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        choose(g)
    elif k == pg.K_p:
        prepare(g)


def click(g, q):
    if CLOSE.collidepoint(q) or not SHEET.collidepoint(q):
        return close(g)
    if CHOOSE.collidepoint(q):
        return choose(g)
    if PREPARE.collidepoint(q):
        return prepare(g)
    for i in range(len(ALL)):
        if tile(i).collidepoint(q):
            pick(g, i)


def draw(g, s):
    j, pr = g.progress.journal, g.progress
    shade(s)
    sheet(s, *SHEET)
    heading(s, 150, 32, 'Carreira do treinador', 'cap')
    label(s, 952, 52, f'{economy.coins(pr)} moedas', 15, GOLD, 'midright')
    rule(s, 131, 78, 838)
    level = j.level
    low, high = xp_for_level(level), xp_for_level(level + 1)
    label(s, 150, 104, f'Nível {level}', 32, PAPER, 'midleft', True, True)
    label(s, 270, 95, career.title(j), 17, GOLD if j.vocation else SOFT, 'midleft', True)
    meter(s, 270, 110, 300, 8, (j.xp - low) / (high - low), GOLD)
    label(s, 580, 113, f'{j.xp - low}/{high - low} XP', 14, SOFT, 'midleft')
    for x, name, value in ((720, 'Sua vida', career.vigor(j)), (812, 'Corrida', f'+{round(100 * career.pace(j) - 100)}%'),
                           (890, 'Patente', f'{career.tier(level)} de 5')):
        label(s, x, 96, value, 20, PAPER, 'midleft', True, True)
        label(s, x, 116, name, 14, MUTED, 'midleft')

    opened = level >= career.TIERS[0]
    label(s, 150, 158, 'Vocação', 20, PAPER, 'midleft', True)
    after = next((n for n in career.TIERS if n > level), None)
    text = ('Fortalece dois tipos em lutas contra selvagens e treinadores' if opened else f'Abre no nível {career.TIERS[0]}')
    if opened and after:
        text += f'. Próxima patente no nível {after}'
    label(s, 232, 159, text, 15, SOFT, 'midleft')
    for i, q in enumerate(ALL):
        r = tile(i)
        mine = q.key in (j.vocation, j.craft)
        card(s, *r, '000000', 0, 70)
        hot(s, r, i == g.career, r.collidepoint(g.cursor))
        if i < 9:
            label(s, r.x + 14, r.y + 17, q.name, 18, GOLD if mine else PAPER if opened else MUTED, 'midleft', True)
            for n, t in enumerate(q.types):
                kind(s, r.x + 14 + 84 * n, r.y + 40, t, 78)
        else:
            free = level >= career.CRAFT_LEVEL
            label(s, r.x + 14, r.y + 17, q.name, 18, GOLD if mine else PAPER if free else MUTED, 'midleft', True)
            grade = career.rank(j, q.key)
            label(s, r.x + 14, r.y + 38, f'+{round(100 * q.gain * grade)}% de {q.text}', fit(f'+{round(100 * q.gain * grade)}% de {q.text}', 168, 14, False), SOFT, 'midleft')
            done = j.practice.get(q.key, 0)
            top = career.STEPS[grade] if grade < 5 else career.STEPS[-1]
            base = career.STEPS[grade - 1]
            meter(s, r.x + 14, r.y + 55, 110, 7, 1 if grade == 5 else (done - base) / (top - base), GOLD)
            label(s, r.right - 14, r.y + 58, f'Grau {grade}', 14, MUTED, 'midright')
        if mine:
            symbol(s, 'check', r.right - 18, r.y + 17, 18, JADE)
    label(s, 150, 394, 'Ofício', 20, PAPER, 'midleft', True)
    label(s, 212, 395, 'Melhora com a prática e prepara itens' if level >= career.CRAFT_LEVEL else f'Abre no nível {career.CRAFT_LEVEL}', 15, SOFT, 'midleft')

    q = ALL[g.career]
    rule(s, 131, 494, 838)
    if g.career < 9:
        n = max(1, career.tier(level))
        a, b = (economy.get_catalog().types[t]['name'] for t in q.types)
        text = f'{a} e {b}: +{round(100 * career.POWER * n)}% de dano nos seus golpes e -{100 * career.POWER / 2 * n:g}% do que você recebe'.replace('.', ',')
        extra = q.motto + ' Não vale em duelos entre jogadores.'
    else:
        names = economy.get_catalog().item_names
        text = f'{q.how} Cada grau soma {round(100 * q.gain)}% de {q.text}.'
        extra = f'Receita: {q.give[1]}× {names[q.give[0]]}' + (f' e {q.cost} moedas' if q.cost else '') + f' viram {q.get[1]}× {names[q.get[0]]}.'
    label(s, 150, 516, text, fit(text, 800, 17, False), PAPER, 'midleft')
    label(s, 150, 540, extra, fit(extra, 520, 15, False), SOFT, 'midleft')
    if g.career_note:
        label(s, 952, 540, g.career_note, 16, GOLD, 'midright', True)
    kind_ = 'vocation' if g.career < 9 else 'craft'
    cost = career.price(j, kind_)
    mine = q.key == getattr(j, kind_)
    button(s, g, *CHOOSE, 'Escolha atual' if mine else f'Enter    Escolher {q.name}' + (f', {cost} moedas' if cost else ''), not mine)
    button(s, g, *PREPARE, 'P    Preparar receita', False)
    button(s, g, *CLOSE, 'Esc    Voltar')
