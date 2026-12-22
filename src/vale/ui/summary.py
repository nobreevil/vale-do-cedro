"""Ficha de um Pokémon: atributos, natureza, evolução, golpes e apelido."""
import pygame as pg
from vale.catalog import get_catalog
from vale.engine.spritesheet import gallery
from vale.gameplay import evolution, gear, party
from vale.gameplay.pokemon import NATURES, STAT_KEYS
from vale.gameplay.skills import BOOKS
from vale.ui import focus
from vale.ui.design import (BLUE, GOLD, INK, JADE, MUTED, PAPER, SOFT, button, caption, card, cast, fit, footer, heading, hot,
                            kind, label, number, rule, shade, sheet, slant, stage, tint)

STATS = dict(hp='Vida', atk='Ataque', **{'def': 'Defesa'}, sp_atk='Ataque esp.', sp_def='Defesa esp.', speed='Velocidade')
NAME = pg.Rect(36, 562, 184, 42)
ITEM = pg.Rect(226, 562, 184, 42)
PICK = pg.Rect(250, 60, 600, 530)
PICK_CLOSE = pg.Rect(806, 68, 34, 32)
PICK_PREV, PICK_NEXT = pg.Rect(262, 546, 34, 32), pg.Rect(346, 546, 34, 32)
PER = 7
PREV, NEXT = pg.Rect(24, 280, 38, 60), pg.Rect(398, 280, 38, 60)
CLOSE = pg.Rect(1036, 24, 40, 36)
LIMIT = 12


class Summary:
    def __init__(self, uids, uid):
        self.uids = list(uids)
        self.i = self.uids.index(uid)
        self.text = None        # apelido em edição
        self.fresh = False      # ignora a letra da tecla que abriu a edição
        self.warn = ''
        self.pick = None        # linha na escolha do item, ou None

    @property
    def uid(self):
        return self.uids[self.i]


def show(g, uid=None, uids=None):
    uid = uid or g.progress.key
    g.bag = False
    g.summary = Summary(uids or party.roster(g), uid)
    g.audio('open')


def busy(g):
    """Motivo para não mexer no item agora, ou ''."""
    return 'Termine o combate antes de trocar o item.' if g.active or g.duel or g.attempt else ''


def equip(g, uid, item):
    """Equipa ou tira, ajustando a vida se o máximo mudar."""
    why = busy(g)
    ok, text = (False, why) if why else gear.equip(g.progress, uid, item)
    if ok:
        prof, hp, ready = party.stats(g, uid)
        if uid == g.progress.key:
            g.life = min(g.life, g.progress.max_hp)
        elif hp > prof.max_hp:
            g.reserve[uid] = (prof.max_hp, ready)
    g.audio('accept' if ok else 'dismiss')
    if text:
        g.msg(text)
    if g.summary:
        g.summary.warn = '' if ok else text
    return ok


def options(g):
    """Linhas da escolha: tirar o atual e os itens da mochila."""
    held = g.progress.instance(g.summary.uid).held
    return ([None] if held else []) + [k for k, _ in gear.owned(g.progress) if k != held]


def pick_row(i):
    return pg.Rect(251, 112 + 61 * i, 598, 60)


def pick_key(g, k):
    q, items = g.summary, options(g)
    if k in (pg.K_ESCAPE, pg.K_i):
        q.pick = None
        g.audio('dismiss')
    elif k in (pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_q, pg.K_e) and items:
        step = {pg.K_UP: -1, pg.K_DOWN: 1}.get(k, PER if k in (pg.K_RIGHT, pg.K_e) else -PER)
        q.pick = max(0, min(len(items) - 1, q.pick + step))
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER) and items:
        equip(g, q.uid, items[q.pick])
        q.pick = None


def pick_click(g, at):
    q, items = g.summary, options(g)
    if PICK_CLOSE.collidepoint(at) or not PICK.collidepoint(at):
        return pick_key(g, pg.K_ESCAPE)
    if len(items) > PER:
        for r, k in ((PICK_PREV, pg.K_q), (PICK_NEXT, pg.K_e)):
            if r.collidepoint(at):
                return pick_key(g, k)
    page = q.pick // PER
    for i in range(len(items[page * PER:(page + 1) * PER])):
        if pick_row(i).collidepoint(at):
            q.pick = page * PER + i
            return pick_key(g, pg.K_RETURN)


def key(g, k):
    q = g.summary
    if q.pick is not None:
        return pick_key(g, k)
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
    elif k == pg.K_i:
        q.warn = busy(g)
        q.pick = None if q.warn else 0
        g.audio('dismiss' if q.warn else 'open')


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
    if q.pick is not None:
        return pick_click(g, at)
    if q.text is not None:
        if NAME.collidepoint(at):
            return confirm(g)
        q.text = None
    if CLOSE.collidepoint(at):
        return key(g, pg.K_ESCAPE)
    for r, k in ((NAME, pg.K_n), (ITEM, pg.K_i), (PREV, pg.K_LEFT), (NEXT, pg.K_RIGHT)):
        if r.collidepoint(at):
            return key(g, k)


def nature_text(nature):
    mod = NATURES[nature]
    return f'{nature}: +10% {STATS[mod[0]]}, -10% {STATS[mod[1]]}' if mod else f'{nature}: sem alteração'


def draw(g, s):
    from vale.ui.interface import TYPES, art_of
    q = g.summary
    q.fresh = False
    pr, hp, _ = party.stats(g, q.uid)
    inst = g.progress.instance(q.uid)
    entry = get_catalog().species[pr.form]
    element = entry['types'][0]
    stage(s, element)
    number(s, 6, -34, f"{entry['dex_number']:03}", element)
    art = gallery(pr.form, 1, 330, 330)
    if inst.shiny:
        from vale.engine.shiny import recolor_shiny
        art = recolor_shiny(art, pr.form)
    cast(s, art, midbottom=(230, 492))
    if len(q.uids) > 1:
        button(s, g, *PREV, '<')
        button(s, g, *NEXT, '>')
    where = ('Em campo' if q.uid == g.progress.key else f'Na equipe, F{g.progress.party_uids.index(q.uid) + 1}'
             if q.uid in g.progress.party_uids else f'No PC, Box {inst.box + 1}')
    label(s, 36, 520, where, 22, PAPER, 'midleft', True, True)
    text = f'Origem: {inst.captured_at}'
    label(s, 36, 543, text, fit(text, 370, 15, False), PAPER, 'midleft')
    # Identidade
    title = pr.name()
    r = label(s, 588, 48, title, fit(title, 330, 50, True, 30, True), GOLD if inst.shiny else PAPER, 'midleft', True, True)
    label(s, r.right + 16, 53, f'Nv. {pr.level}', 26, GOLD, 'midleft', True, True)
    button(s, g, *CLOSE, '×')
    x = 580
    for t in entry['types']:
        kind(s, x, 90, t, 70)
        x += 76
    note = ('Shiny, 20% mais forte     ' if inst.shiny else '') + (entry['name'] + '     ' if inst.nickname else '') + f'Potencial {inst.iv_pct}%'
    label(s, x + 8, 90, note, 18, SOFT, 'midleft', False, True)
    for x, name, value, k, c in ((572, 'Vida', f'{hp} / {pr.max_hp}', hp / pr.max_hp, tint(hp / pr.max_hp)),
                                 (824, 'Experiência', f'{pr.xp} / {pr.need}', pr.xp / max(1, pr.need), BLUE)):
        label(s, x, 122, name, 16, SOFT, 'midleft', False, True)
        label(s, x + 226, 122, value, 17, PAPER, 'midright', True, True)
        slant(s, x - 4, 134, 230, 9, k, c)
    # Atributos
    block, mod = inst.stat_block(pr.level, pr.form), NATURES[inst.nature]
    block['hp'] = pr.max_hp
    top = max(60, max(block.values()))
    for i, name in enumerate(STAT_KEYS):
        y = 166 + 24 * i
        x = 560 - 5 * i
        tone = JADE if mod and mod[0] == name else 'ff9a86' if mod and mod[1] == name else PAPER
        label(s, x, y, STATS[name], 18, tone, 'midleft', False, True)
        label(s, x + 148, y, block[name], 20, tone, 'midright', True, True)
        slant(s, x + 164, y - 4, 250, 9, block[name] / top, mix_bar(element))
        iv = inst.ivs.get(name, 15)
        label(s, 1052, y, f'IV {iv}', 15, GOLD if iv >= 28 else MUTED, 'midright', False, True)
    label(s, 528, 314, nature_text(inst.nature), 16, SOFT, 'midleft', False, True)
    if inst.held:
        from vale.ui.gear_icons import icon as gear_icon
        r = label(s, 1052, 314, gear.name(inst.held), 17, GOLD, 'midright', True, True)
        im = gear_icon(inst.held, 24)
        s.blit(im, im.get_rect(center=(r.x - 18, 313)))
    hint = 'Pokémon Shiny não evoluem.' if inst.shiny else evolution.evolution_hint(pr.form).split(' • ')[0].rstrip('.') + '.'
    label(s, 524, 336, hint, 16, SOFT, 'midleft', False, True)
    # Golpes
    book = BOOKS[pr.form]
    label(s, 516, 370, 'Golpes', 24, PAPER, 'midleft', True, True)
    label(s, 1052, 370, f'{sum(k.level <= pr.level for k in book)} de {len(book)} aprendidos', 16, SOFT, 'midright', False, True)
    for i, skill in enumerate(book[:10]):
        x, y = 508 - 9 * (i // 2) + 276 * (i % 2), 388 + 41 * (i // 2)
        ready = skill.level <= pr.level
        icon = art_of(skill, 36)
        if not ready:
            icon = pg.transform.grayscale(icon)
            icon.set_alpha(110)
        s.blit(icon, (x, y))
        label(s, x + 46, y + 11, skill.name, 19, PAPER if ready else MUTED, 'midleft', True, True)
        sort = TYPES.get(skill.move.element, ('',))[0]
        wait = f'{skill.cooldown * inst.tempo():.1f} s'.replace('.', ',')
        note = f'Aprende no nível {skill.level}' if not ready else f'{sort}, dano {skill.move.power}, {wait}' if skill.move.power > 0 else f'{sort}, {wait}'
        label(s, x + 46, y + 28, note, 15, SOFT if ready else MUTED, 'midleft', False, True)
    # Rodapé
    pairs = [('Esc', 'Voltar')]
    if len(q.uids) > 1:
        pairs.insert(0, ('< >', f'Trocar, {q.i + 1} de {len(q.uids)}'))
    if q.text is None:
        footer(s, pairs)
        button(s, g, *NAME, 'N    Trocar apelido' if inst.nickname else 'N    Dar apelido', True)
        button(s, g, *ITEM, 'I    Trocar item' if inst.held else 'I    Equipar item')
    else:
        footer(s, [('Enter', 'Confirmar'), ('Esc', 'Cancelar')])
        card(s, *NAME, INK, 0, 245, GOLD)
        focus.typing(NAME)
        caret = '|' if pg.time.get_ticks() // 450 % 2 else ' '
        label(s, NAME.x + 14, NAME.centery, (q.text or 'Apelido') + caret, 18, PAPER if q.text else MUTED, 'midleft', True)
        label(s, NAME.right - 12, NAME.centery, f'{len(q.text)}/{LIMIT}', 13, MUTED, 'midright')
    tip = q.warn or ('Vazio volta ao nome da espécie.' if q.text is not None else '')
    if tip:
        label(s, 36, 622, tip, 15, 'ff9a86' if q.warn else PAPER, 'midleft')
    if q.pick is not None:
        picker(g, s)


def picker(g, s):
    from vale.ui.gear_icons import icon
    q, items = g.summary, options(g)
    shade(s, 160)
    sheet(s, *PICK)
    heading(s, 264, 66, 'Item para ' + g.progress.name(q.uid), 'bag')
    button(s, g, *PICK_CLOSE, '×')
    rule(s, 251, 111, 598)
    page, pages = q.pick // PER, max(1, -(-len(items) // PER))
    for i, k in enumerate(items[page * PER:(page + 1) * PER]):
        r = pick_row(i)
        hot(s, r, page * PER + i == q.pick, r.collidepoint(g.cursor))
        if k:
            im = icon(k, 44)
            s.blit(im, im.get_rect(center=(r.x + 40, r.centery)))
            label(s, r.right - 16, r.centery, f'×{g.progress.pack[gear.slots()[k]]}', 15, SOFT, 'midright')
        title = gear.name(k) if k else 'Tirar ' + gear.name(g.progress.instance(q.uid).held)
        text = gear.about(k) if k else 'O item volta para a mochila.'
        label(s, r.x + 76, r.y + 20, title, 17, PAPER, 'midleft', True)
        label(s, r.x + 76, r.y + 42, text, fit(text, 450, 14, False), SOFT, 'midleft')
        rule(s, r.x + 16, r.bottom, r.w - 32)
    if not items:
        label(s, 550, 280, 'Nenhum item equipável na mochila.', 18, SOFT)
        label(s, 550, 308, 'O Poké Mart vende todos, na aba Equipar.', 15, MUTED)
    if pages > 1:
        button(s, g, *PICK_PREV, '<')
        label(s, 321, 562, f'{page + 1}/{pages}', 14, SOFT)
        button(s, g, *PICK_NEXT, '>')
    caption(s, 834, 562, 'Enter    Equipar   •   Esc    Voltar', 14, MUTED, 'midright')


def mix_bar(element):
    from vale.ui.design import hue, mix
    return mix(hue(element), 'ffffff', .22)
