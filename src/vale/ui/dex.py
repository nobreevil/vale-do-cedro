"""Pokédex em tela cheia, na cor do tipo da espécie escolhida."""
from math import pi, sin
import pygame as p
from vale.catalog import dex_table, get_catalog
from vale.engine import field_sheets as fs, kanto
from vale.engine.spritesheet import gallery
from vale.gameplay import party
from vale.gameplay.skills import BOOKS
from vale.ui import focus
from vale.ui.design import (C, GOLD, JADE, MUTED, PAPER, SOFT, badge, button, caption, cast, card, kind, label, number,
                            paragraph, portrait, stage, symbol)

DEX = dex_table()
DEX_PAGE = 13
CLOSE = p.Rect(1036, 24, 40, 36)
STAGE = p.Rect(20, 110, 380, 400)
PREV, NEXT = p.Rect(16, 566, 34, 72), p.Rect(1050, 566, 34, 72)


def dex_cell(i):
    return p.Rect(56 + 76 * i, 566, 72, 72)


def dex_skill(i):
    """Linha de um golpe na lista da espécie."""
    return p.Rect(518 - 9 * (i % 5) + 280 * (i // 5), 286 + 44 * (i % 5), 278, 42)


def dex_select(g, index):
    g.audio('dex' if g.dex is None else 'page')
    g.dex = index % len(DEX)
    g.specimen = party.Motion(party.RIGS[tuple(DEX)[g.dex]], 2, seed=23)
    g.dex_time = 0
    g.dex_digits = ''
    g.dex_preview = None
    g.dex_field = None


def dex_key(g, k):
    if k in (p.K_TAB, p.K_ESCAPE):
        g.audio('dismiss')
        g.dex = None
        g.specimen = None
    elif k == p.K_x:
        from vale.gameplay import records
        mode = fs.animation(tuple(DEX)[g.dex])
        if mode and not records.hidden(g, tuple(DEX)[g.dex]):
            g.dex_field = None if g.dex_field else mode
            g.dex_preview = None
            g.audio('tick')
    elif p.K_0 <= k <= p.K_9:
        digits = (g.dex_digits if g.dex_time < 1.5 else '') + str(k - p.K_0)
        index = next((i for i, entry in enumerate(DEX.values()) if entry[0] == int(digits)), None)
        if index is not None:
            dex_select(g, index)
        g.dex_digits = digits if len(digits) < 3 else ''
        g.dex_time = 0
    elif k in (p.K_PAGEUP, p.K_PAGEDOWN):
        dex_select(g, g.dex + (DEX_PAGE if k == p.K_PAGEDOWN else -DEX_PAGE))
    elif k in (p.K_LEFT, p.K_RIGHT):
        dex_select(g, g.dex + (1 if k == p.K_RIGHT else -1))
    elif k in (p.K_UP, p.K_DOWN):
        g.audio('tick')
        g.specimen.facing = (g.specimen.facing + (1 if k == p.K_UP else -1) * (2 if g.specimen.rig.cardinal else 1)) % 8


def dex_page(g):
    return (g.dex // DEX_PAGE) * DEX_PAGE


def silhouette(im, c=(16, 14, 20)):
    """Sombra de uma espécie ainda não vista."""
    return p.mask.from_surface(im).to_surface(setcolor=(*c, 255), unsetcolor=(0, 0, 0, 0))


def dex_owned(g):
    if g.progress.starter:
        return set(g.progress.caught)
    try:
        return {party.stats(g, k)[0].form for k in party.owned(g)}
    except Exception:
        return set()


def dex_click(g, q):
    from vale.gameplay import records
    form = tuple(DEX)[g.dex]
    if CLOSE.collidepoint(q):
        return dex_key(g, p.K_ESCAPE)
    if not records.hidden(g, form):
        for i, skill in enumerate(BOOKS[form]):
            if skill.move.vfx and dex_skill(i).collidepoint(q):
                g.dex_field = None
                g.dex_preview = skill.move, g.dex_time
                g.audio(skill.move.sound)
                return
    start = dex_page(g)
    for i in range(min(DEX_PAGE, len(DEX) - start)):
        if dex_cell(i).collidepoint(q):
            return dex_select(g, start + i)
    if PREV.collidepoint(q) and start:
        dex_select(g, start - 1)
    elif NEXT.collidepoint(q) and start + DEX_PAGE < len(DEX):
        dex_select(g, start + DEX_PAGE)
    elif STAGE.collidepoint(q):
        dex_key(g, p.K_UP)


def pokedex(g, s):
    from vale.gameplay import evolution, records
    from vale.gameplay.field import options
    from vale.ui.interface import TYPES, art_of
    form = tuple(DEX)[g.dex]
    num, element, height, mass, bio, _ = DEX[form]
    entry = get_catalog().species[form]
    keys, start, owned = tuple(DEX), dex_page(g), dex_owned(g)
    unknown = records.hidden(g, form)
    stage(s, 'normal' if unknown else element)
    number(s, 6, -34, f'{num:03}', 'normal' if unknown else element)
    im = fs.preview(g.dex_field, form, g.specimen.facing, g.dex_time) if g.dex_field else gallery(form, g.specimen.facing, 380, 330)
    hop = round(14 * sin(min(1, g.dex_time / .35) * pi))
    if unknown:
        im = silhouette(im)
        s.blit(im, im.get_rect(midbottom=(222, 498 - hop)))
    else:
        cast(s, im, midbottom=(222, 498 - hop))
    if g.dex_preview:
        move, stamp = g.dex_preview
        kanto.effect(s, move, (222, 330), (g.dex_time - stamp) / .8, 300)
    hint = 'Clique    Girar'
    focus.mark(STAGE)
    if fs.animation(form) and not unknown:
        hint += '   •   X    ' + ('Voltar' if g.dex_field else 'Ver em ação')
    caption(s, 30, 532, hint, 15, PAPER, 'midleft')
    # Identidade
    name = '???' if unknown else entry['name']
    r = label(s, 586, 52, name, 50, PAPER, 'midleft', True, True)
    if form in owned:
        badge(s, r.right + 22, 54, 12)
    button(s, g, *CLOSE, '×')
    count = f'{len(owned & set(keys))} capturados, {len(g.progress.seen & set(keys))} vistos de {len(keys)}' if g.progress.starter \
        else f'{len(owned & set(keys))} de {len(keys)} na coleção'
    x = 580
    if not unknown:
        for t in entry['types']:
            kind(s, x, 96, t, 70)
            x += 76
        label(s, x + 8, 96, f"{height}     {mass}     Porte {entry['size_class']}", 18, SOFT, 'midleft', False, True)
    text = 'Ainda não encontrado. Chegue perto de um para registrar.' if unknown else '' if bio.startswith('Kanto') else bio
    y = paragraph(s, 566, 128, text, 494, 16, PAPER)
    if not unknown:
        text = evolution.evolution_hint(form)
        y = paragraph(s, 558, y + 2, text, 500, 15, SOFT)
    places = records.where(g, form)
    spots = ', '.join(places) if places else 'Ainda não aparece nesta parte de Kanto'
    if unknown and places:
        spots = 'Pista: ' + places[0].split(' (')[0]
    symbol(s, 'map', 558, y + 6, 18)
    paragraph(s, 574, y + 4, spots[0].upper() + spots[1:], 486, 15, GOLD if places else MUTED)
    # Golpes
    detail = None
    if unknown:
        label(s, 518, 340, 'Os golpes aparecem depois do primeiro encontro.', 17, SOFT, 'midleft')
    else:
        label(s, 522, 268, 'Golpes', 24, PAPER, 'midleft', True, True)
        for i, skill in enumerate(BOOKS[form]):
            q = dex_skill(i)
            over = q.collidepoint(g.cursor)
            if skill.move.vfx:
                focus.mark(q)
            if over:
                card(s, *q, 'ffffff', 0, 30)
                detail = f'{TYPES[skill.move.element][0]}.  {skill.summary}.  Alcance {skill.reach}.  Recarga {skill.cooldown:g} s.'.replace('..', '.').replace(f'{skill.cooldown:g}', f'{skill.cooldown:g}'.replace('.', ','))
            s.blit(art_of(skill, 36), (q.x + 3, q.y + 3))
            label(s, q.x + 48, q.centery - 1, skill.name, 20, PAPER, 'midleft', True, True)
            label(s, q.right - 12, q.centery, f'Nv. {skill.level}', 14, GOLD if over else MUTED, 'midright')
        moves = options(form)
        text = detail or ('Exploração: ' + ', '.join(moves) + '.' if moves else 'Clique em um golpe para ver o efeito.')
        label(s, 468, 528, text, 15, PAPER if detail else SOFT, 'midleft')
    # Tira das espécies
    card(s, 0, 554, 1100, 106, '0b0b0e', 0, 175)
    for i, k in enumerate(keys[start:start + DEX_PAGE]):
        q = dex_cell(i)
        far, on = records.hidden(g, k), start + i == g.dex
        focus.mark(q)
        card(s, *q, 'ffffff', 0, 46 if on or q.collidepoint(g.cursor) else 16)
        im = silhouette(gallery(k, 0, 54, 50), (58, 60, 68)) if far else portrait(k, 72)
        if not far and k not in owned:
            im = im.copy()
            im.set_alpha(120)
        s.blit(im, im.get_rect(center=q.center))
        label(s, q.x + 4, q.y + 9, f'{DEX[k][0]:03}', 12, PAPER, 'midleft', True)
        if k in owned:
            badge(s, q.right - 11, q.y + 11, 7)
        if on:
            p.draw.rect(s, C(GOLD), q.inflate(4, 4), 3)
    if start:
        button(s, g, *PREV, '<')
    if start + DEX_PAGE < len(keys):
        button(s, g, *NEXT, '>')
    label(s, 58, 649, count, 13, SOFT, 'midleft')
    caption(s, 1042, 649, '< >    Trocar   •   Número    Ir direto   •   Esc    Voltar', 13, MUTED, 'midright')
