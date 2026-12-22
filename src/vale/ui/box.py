"""PC de Kaio: equipe à esquerda, grade ao centro e o escolhido à direita."""
import pygame as p
from vale.catalog import get_catalog
from vale.gameplay import gear, party
from vale.ui import focus
from vale.ui.design import (BLUE, C, GOLD, INK, JADE, MUTED, PAPER, RED, SOFT, box, button, caption, card, clip, fit, heading, hot,
                            kind, label, meter, portrait, rule, shade, sheet, tab, tint)

SHEET = p.Rect(100, 30, 900, 600)
CLOSE = p.Rect(958, 38, 34, 32)
COLS, LINES = 6, 5
PER = COLS * LINES
TABS = [p.Rect(300 + 130 * i, 34, 126, 42) for i in range(2)]
BOXES = [p.Rect(296 + 74 * i, 88, 70, 28) for i in range(4)]
SORT, FILTER = p.Rect(296, 572, 200, 30), p.Rect(504, 572, 200, 30)
PREV, NEXT = p.Rect(614, 88, 30, 28), p.Rect(676, 88, 30, 28)
TAKE, STORE = p.Rect(732, 452, 122, 38), p.Rect(860, 452, 122, 38)
OPEN, FREE = p.Rect(732, 498, 122, 34), p.Rect(860, 498, 122, 34)


def cell(i):
    """Casa da grade, contada a partir do começo da página."""
    return p.Rect(296 + 69 * (i % COLS), 126 + 87 * (i // COLS), 65, 83)


def mate(i):
    return p.Rect(112, 116 + 70 * i, 164, 64)


def depot(s, g, icon):
    from vale.ui.interface import ICONS, item_art
    from vale.world import village
    pr = g.progress
    shade(s)
    sheet(s, *SHEET)
    heading(s, 114, 34, 'PC de Kaio', 'pc')
    for i, name in enumerate(('Pokémon', 'Itens')):
        tab(s, TABS[i], name, g.tab == i, TABS[i].collidepoint(g.cursor))
    button(s, g, *CLOSE, '×')
    rule(s, 101, 78, 898)
    rule(s, 286, 79, h=550)
    rule(s, 718, 79, h=550)
    team, items = party.roster(g), village._depot_list(g)
    label(s, 114, 97, f'Equipe {len(team)}/6', 15, MUTED, 'midleft')
    chosen = items[g.row] if g.row < len(items) else None
    for i in range(6):
        r = mate(i)
        if i >= len(team):
            card(s, *r, '000000', 0, 60, (255, 255, 255, 16))
            continue
        q, hp, _ = party.stats(g, team[i])
        inst = pr.instance(team[i])
        card(s, *r, '000000', 0, 110)
        hot(s, r, not g.tab and team[i] == chosen, r.collidepoint(g.cursor))
        s.blit(portrait(q.form, 48, inst.shiny), (r.x + 8, r.y + 8))
        label(s, r.x + 64, r.y + 16, q.name(), fit(q.name(), 94, 15), GOLD if inst.shiny else PAPER, 'midleft', True)
        label(s, r.x + 64, r.y + 34, f'Nv. {q.level}', 13, GOLD, 'midleft')
        label(s, r.right - 6, r.y + 34, f'F{i + 1}', 12, MUTED, 'midright')
        meter(s, r.x + 64, r.y + 47, 94, 7, hp / q.max_hp, tint(hp / q.max_hp))
    pages = max(1, -(-len(items) // PER))
    if g.tab == 0:
        for i, r in enumerate(BOXES):
            focus.mark(r)
            on = i == g.box_index
            card(s, *r, GOLD if on else 'ffffff', 0, 255 if on else 40 if r.collidepoint(g.cursor) else 20)
            label(s, *r.center, f'Box {i + 1}', 14, INK if on else PAPER, title=on)
        for r, txt in ((SORT, 'O    Ordem: ' + village.SORTS[g.pc_sort]), (FILTER, 'F    Ver: ' + village.FILTERS[g.pc_filter])):
            button(s, g, *r, txt)
    else:
        label(s, 298, 102, 'Mochila e depósito', 15, MUTED, 'midleft')
    if pages > 1:
        button(s, g, *PREV, '<')
        label(s, 660, 102, f'{g.page + 1}/{pages}', 13, SOFT)
        button(s, g, *NEXT, '>')
    if not items:
        label(s, 502, 300, 'Nenhum Pokémon neste filtro.', 16, SOFT)
        caption(s, 502, 326, 'F    Mostrar outros', 15, SOFT)
    for i, key in enumerate(items[g.page * PER:(g.page + 1) * PER]):
        r, on = cell(i), g.page * PER + i == g.row
        focus.mark(r)
        card(s, *r, '000000', 0, 120, (255, 255, 255, 30))
        if g.tab:
            n = g.page * PER + i
            im = item_art(ICONS[n], 38)
            s.blit(im, im.get_rect(center=(r.centerx, r.y + 32)))
            label(s, r.centerx, r.bottom - 14, f'{pr.pack[n]} | {pr.vault[n]}', 13, PAPER if pr.pack[n] or pr.vault[n] else MUTED)
        else:
            q, _, _ = party.stats(g, key)
            inst = pr.instance(key)
            s.blit(portrait(q.form, 61, inst.shiny), (r.x + 2, r.y + 2))
            label(s, r.x + 5, r.bottom - 11, q.level, 13, GOLD, 'midleft', True)
            where = f'F{team.index(key) + 1}' if key in team else f'B{inst.box + 1}' if inst.box is not None else ''
            label(s, r.right - 5, r.bottom - 11, where, 12, JADE if key in team else MUTED, 'midright')
            if inst.shiny:
                p.draw.polygon(s, C('ffe680'), [(r.right - 14, r.y + 4), (r.right - 4, r.y + 4), (r.right - 4, r.y + 14)])
        if on or r.collidepoint(g.cursor):
            p.draw.rect(s, C(GOLD if on else PAPER), r, 2 if on else 1)
    # Escolhido
    if chosen is not None:
        cx = 857
        if g.tab:
            im = item_art(ICONS[g.row], 84)
            s.blit(im, im.get_rect(center=(cx, 170)))
            label(s, cx, 246, chosen, fit(chosen, 240, 24), PAPER, title=True)
            for i, (name, n) in enumerate((('Mochila', pr.pack[g.row]), ('Depósito', pr.vault[g.row]))):
                label(s, 793 + 128 * i, 316, n, 34, PAPER, title=True, tall=True)
                label(s, 793 + 128 * i, 344, name, 14, MUTED)
        else:
            q, hp, _ = party.stats(g, chosen)
            inst = pr.instance(chosen)
            entry = get_catalog().species[q.form]
            s.blit(portrait(q.form, 132, inst.shiny), (cx - 66, 92))
            label(s, cx, 246, q.name(), fit(q.name(), 240, 24), GOLD if inst.shiny else PAPER, title=True)
            label(s, cx, 272, f"{entry['name']}, Nv. {q.level}" if inst.nickname else f'Nv. {q.level}', 15, SOFT)
            x = cx - len(entry['types']) * 33 + 2
            for t in entry['types']:
                kind(s, x, 298, t)
                x += 66
            for i, (name, value, k, c) in enumerate((('Vida', f'{hp}/{q.max_hp}', hp / q.max_hp, tint(hp / q.max_hp)),
                                                     ('Experiência', f'{q.xp}/{q.need}', q.xp / q.need, BLUE))):
                y = 330 + 34 * i
                label(s, 734, y, name, 14, MUTED, 'midleft')
                label(s, 980, y, value, 14, SOFT, 'midright')
                meter(s, 734, y + 10, 246, 8, k, c)
            label(s, 734, 404, inst.nature, 15, SOFT, 'midleft')
            label(s, 980, 404, f'Potencial {inst.iv_pct}%', 15, SOFT, 'midright')
            tail = ', '.join(t for t in ('Shiny' if inst.shiny else '', gear.name(inst.held) if inst.held else '') if t)
            if tail:
                label(s, cx, 430, tail, fit(tail, 246, 15), 'ffe680' if inst.shiny else GOLD, title=True)
            button(s, g, *OPEN, 'Enter    Ficha')
            button(s, g, *FREE, 'S    Soltar')
        inside = g.tab or chosen in pr.stored
        button(s, g, *TAKE, 'R    Retirar', bool(inside and not g.tab))
        button(s, g, *STORE, 'G    Guardar', bool(not inside or g.tab))
    note = g.message if g.until > g.clock else ''
    if note:
        label(s, 857, 566, note, fit(note, 262, 15), GOLD, title=True)
    caption(s, 857, 604, 'Q / E    Trocar Box   •   Tab    ' + ('Pokémon' if g.tab else 'Itens') if not g.tab else 'Tab    Pokémon   •   Esc    Voltar', 14, MUTED)
    if g.freeing:
        q, _, _ = party.stats(g, g.freeing)
        inst = pr.instance(g.freeing)
        shade(s, 150)
        sheet(s, 332, 196, 436, 262)
        s.blit(portrait(q.form, 84, inst.shiny), (354, 218))
        text = f'Soltar {q.name()}?'
        label(s, 456, 246, text, fit(text, 290, 25), PAPER, 'midleft', True)
        label(s, 456, 276, f'Nv. {q.level}, potencial {inst.iv_pct}%', 15, SOFT, 'midleft')
        label(s, 354, 326, 'Ele volta para a natureza e não pode ser recuperado.', 15, PAPER, 'midleft')
        label(s, 354, 350, 'Este é um Pokémon Shiny!' if inst.shiny else 'O registro na Pokédex continua.', 15, GOLD if inst.shiny else MUTED, 'midleft')
        button(s, g, *village.FREE_YES, 'Enter    Soltar')
        button(s, g, *village.FREE_NO, 'Esc    Ficar com ele', True)
