"""Ficha de um Pokémon: atributos, natureza, evolução, golpes e apelido."""
import pygame as pg
from vale.catalog import get_catalog
from vale.engine.spritesheet import gallery
from vale.gameplay import evolution, party
from vale.gameplay.pokemon import NATURES, STAT_KEYS
from vale.gameplay.skills import BOOKS
from vale.ui.design import (BASE, EDGE, GOLD, INK, JADE, MUTED, PAPER, RED, SLATE, button, card, chip, fit, label,
                            meter, shade, sheet)

STATS = dict(hp='Vida', atk='Ataque', **{'def': 'Defesa'}, sp_atk='Ataque esp.', sp_def='Defesa esp.', speed='Velocidade')
BOX = pg.Rect(117, 34, 866, 592)
NAME = pg.Rect(145, 560, 236, 42)
PREV, NEXT = pg.Rect(500, 560, 46, 42), pg.Rect(700, 560, 46, 42)
CLOSE = pg.Rect(815, 560, 140, 42)
LIMIT = 12


class Summary:
    def __init__(self, uids, uid):
        self.uids = list(uids)
        self.i = self.uids.index(uid)
        self.text = None        # apelido em edição
        self.fresh = False      # ignora a letra da tecla que abriu a edição
        self.warn = ''

    @property
    def uid(self):
        return self.uids[self.i]


def show(g, uid=None, uids=None):
    uid = uid or g.progress.key
    g.bag = False
    g.summary = Summary(uids or party.roster(g), uid)
    g.audio('open')


def key(g, k):
    q = g.summary
    if q.text is not None:
        if k == pg.K_ESCAPE:
            q.text = None
            g.audio('dismiss')
        elif k == pg.K_BACKSPACE:
            q.text = q.text[:-1]
        elif k in (pg.K_RETURN, pg.K_KP_ENTER):
            confirm(g)
        return
    if k in (pg.K_ESCAPE, pg.K_y):
        g.summary = None
        g.audio('dismiss')
    elif k in (pg.K_LEFT, pg.K_UP, pg.K_RIGHT, pg.K_DOWN) and len(q.uids) > 1:
        q.i = (q.i + (1 if k in (pg.K_RIGHT, pg.K_DOWN) else -1)) % len(q.uids)
        q.warn = ''
        g.audio('page')
    elif k in (pg.K_n, pg.K_RETURN, pg.K_KP_ENTER):
        q.text = g.progress.instance(q.uid).nickname or ''
        q.fresh, q.warn = True, ''
        g.audio('tick')


def type_text(g, text):
    """Letras digitadas, com acentos, vindas do sistema."""
    q = g.summary
    if q.text is None or q.fresh:
        return
    q.text = (q.text + ''.join(c for c in text if c.isprintable()))[:LIMIT]


def confirm(g):
    q = g.summary
    ok, q.warn = g.progress.rename(q.uid, q.text)
    if ok:
        q.text = None
    g.audio('accept' if ok else 'dismiss')


def click(g, at):
    q = g.summary
    if q.text is not None:
        if NAME.collidepoint(at):
            return confirm(g)
        q.text = None
    if CLOSE.collidepoint(at) or not BOX.collidepoint(at):
        return key(g, pg.K_ESCAPE)
    for r, k in ((NAME, pg.K_n), (PREV, pg.K_LEFT), (NEXT, pg.K_RIGHT)):
        if r.collidepoint(at):
            return key(g, k)


def nature_text(nature):
    mod = NATURES[nature]
    return f'{nature}: +10% {STATS[mod[0]]}, -10% {STATS[mod[1]]}' if mod else f'{nature}: sem alteração'


def draw(g, s):
    from vale.ui.interface import TYPES, skill_art
    q = g.summary
    q.fresh = False
    pr, hp, _ = party.stats(g, q.uid)
    inst = g.progress.instance(q.uid)
    entry = get_catalog().species[pr.form]
    shade(s)
    sheet(s, *BOX)
    # Retrato e identidade
    card(s, 145, 60, 236, 244, BASE, 18)
    art = gallery(pr.form, 1, 196, 176)
    if inst.shiny:
        from vale.engine.shiny import recolor_shiny
        art = recolor_shiny(art, pr.form)
    pg.draw.ellipse(s, '#0b1829', (193, 268, 140, 22))
    s.blit(art, art.get_rect(midbottom=(263, 282)))
    chip(s, 178, 78, f"#{entry['dex_number']:03}")
    if inst.shiny:
        chip(s, 346, 78, 'Shiny', GOLD)
    title = pr.name()
    label(s, 145, 328, title, fit(title, 160, 25), GOLD if inst.shiny else PAPER, 'midleft', True)
    label(s, 381, 329, f'Nv. {pr.level}', 18, JADE, 'midright', True)
    label(s, 145, 354, entry['name'] + '   •   ' + ' / '.join(TYPES[t][0] for t in entry['types']), 14, MUTED, 'midleft')
    for y, name, a, b, color in ((382, 'Vida', hp, pr.max_hp, JADE if hp * 3 > pr.max_hp else RED),
                                 (416, 'Experiência', pr.xp, pr.need, GOLD)):
        label(s, 145, y, name, 13, MUTED, 'midleft')
        label(s, 381, y, f'{hp if name == "Vida" else a}/{b}', 13, PAPER, 'midright')
        meter(s, 145, y + 11, 236, 7, a / max(1, b), color)
    where = ('Na equipe, em campo' if q.uid == g.progress.key else f'Na equipe, F{g.progress.party_uids.index(q.uid) + 1}'
             if q.uid in g.progress.party_uids else f'No PC, Box {inst.box + 1}')
    origin = inst.captured_at
    label(s, 145, 456, where, 14, PAPER, 'midleft')
    text = f'Origem: {origin}'
    label(s, 145, 478, text, fit(text, 236, 14, False), MUTED, 'midleft')
    hint = ('Pokémon Shiny não evoluem.' if inst.shiny else evolution.evolution_hint(pr.form).split(' • ')[0].rstrip('.') + '.')
    words, line, y = hint.split(), '', 508
    for word in words + [None]:
        from vale.ui.design import face
        if word is None or face(14).size(f'{line} {word}')[0] > 236:
            label(s, 145, y, line.strip(), 14, JADE, 'midleft')
            line, y = '', y + 20
        line += ' ' + (word or '')
    # Atributos
    label(s, 412, 74, 'ATRIBUTOS', 14, MUTED, 'midleft', True)
    label(s, 955, 74, f'Potencial {inst.iv_pct}%', 14, JADE, 'midright', True)
    block, mod = inst.stat_block(pr.level, pr.form), NATURES[inst.nature]
    block['hp'] = pr.max_hp
    top = max(60, max(block.values()))
    for i, name in enumerate(STAT_KEYS):
        y = 104 + 27 * i
        tone = JADE if mod and mod[0] == name else RED if mod and mod[1] == name else PAPER
        label(s, 412, y, STATS[name], 15, tone, 'midleft')
        label(s, 560, y, block[name], 16, tone, 'midright', True)
        if mod and name in mod:
            pg.draw.polygon(s, '#' + tone, [(569, y + 4), (579, y + 4), (574, y - 4)] if name == mod[0]
                            else [(569, y - 4), (579, y - 4), (574, y + 4)])
        meter(s, 592, y - 4, 268, 8, block[name] / top, tone if tone != PAPER else 'ffbf62')
        iv = inst.ivs.get(name, 15)
        label(s, 955, y, f'IV {iv}/31', 13, GOLD if iv >= 28 else MUTED, 'midright')
    label(s, 412, 268, nature_text(inst.nature), 14, GOLD, 'midleft')
    label(s, 955, 268, 'IV de Vida e Vel. sem efeito ainda', 13, MUTED, 'midright')
    # Golpes
    label(s, 412, 304, 'GOLPES', 14, MUTED, 'midleft', True)
    book = BOOKS[pr.form]
    learnt = sum(k.level <= pr.level for k in book)
    label(s, 955, 304, f'{learnt} de {len(book)} aprendidos', 14, JADE, 'midright')
    for i, skill in enumerate(book[:10]):
        x, y = 412 + 276 * (i % 2), 322 + 43 * (i // 2)
        ready = skill.level <= pr.level
        card(s, x, y, 267, 38, SLATE if ready else BASE, 10)
        icon = skill_art(skill.name, skill.move.element, 26).copy()
        icon.set_alpha(255 if ready else 90)
        s.blit(icon, (x + 7, y + 6))
        label(s, x + 42, y + 19, skill.name, fit(skill.name, 122, 15, False), PAPER if ready else MUTED, 'midleft')
        kind = TYPES.get(skill.move.element, ('',))[0]
        note = f'Nv. {skill.level}' if not ready else f'{kind}  {skill.move.power}' if skill.move.power > 0 else kind
        label(s, x + 257, y + 19, note, 13, GOLD if not ready else MUTED, 'midright')
    # Rodapé
    if q.text is None:
        button(s, g, *NAME, 'N    Dar apelido' if not inst.nickname else 'N    Trocar apelido', True)
    else:
        card(s, *NAME, INK, 12, 255, GOLD)
        caret = '|' if pg.time.get_ticks() // 450 % 2 else ' '
        label(s, NAME.x + 14, NAME.centery, (q.text or 'Apelido') + caret, 18, PAPER if q.text else MUTED, 'midleft', True)
        label(s, NAME.right - 12, NAME.centery, f'{len(q.text)}/{LIMIT}', 13, MUTED, 'midright')
    tip = q.warn or ('Enter confirma. Vazio volta ao nome da espécie.' if q.text is not None else '')
    if tip:
        label(s, 145, 613, tip, 13, RED if q.warn else JADE, 'midleft')
    if len(q.uids) > 1:
        button(s, g, *PREV, '<')
        button(s, g, *NEXT, '>')
        label(s, 623, 581, f'{q.i + 1} de {len(q.uids)}', 16, PAPER)
    button(s, g, *CLOSE, 'Esc    Voltar')
