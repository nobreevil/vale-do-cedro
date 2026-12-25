"""Menu de pausa: lista de telas à esquerda e cartão do treinador à direita."""
import pygame as p
from vale import controls
from vale.gameplay import economy, party, records
from vale.ui import focus
from vale.ui.design import (BLUE, C, GOLD, INK, JADE, MUTED, PAPER, RED, SOFT, badge, caption, card, fit, footer, label, meter,
                            paragraph, poly, portrait, rule, shade, symbol, tint)

ROWS = (('back', 'gear', 'Voltar ao jogo', p.K_ESCAPE), ('sheet', 'cap', 'Equipe', p.K_y), ('bag', 'bag', 'Mochila', p.K_i),
        ('dex', 'pokedex', 'Pokédex', p.K_TAB), ('map', 'map', 'Mapa', p.K_m), ('goals', 'goals', 'Objetivos', p.K_j), ('career', 'cap', 'Carreira', p.K_F9),
        ('people', 'cap', 'Jogadores', p.K_r), ('world', 'map', 'Mundo online', p.K_F7), ('look', 'cap', 'Aparência', None), ('secret', 'gear', 'Trocar senha', None), ('jobs', 'jobs', 'Contratos', p.K_l), ('field', 'boot', 'Exploração', p.K_x), ('options', 'gear', 'Configurações', p.K_o),
        ('keys', 'claw', 'Teclas e controle', None))


def items(g):
    """Dentro do Centro antigo só valem as opções que não abrem telas do campo."""
    if g.area:
        return [q for q in ROWS if q[0] in ('back', 'options', 'keys')]
    return [q for q in ROWS if (g.net or q[0] not in ('people', 'secret', 'world')) and not (g.legacy and q[0] in ('goals', 'career', 'jobs', 'field', 'sheet'))]


def row(i):
    return p.Rect(58 - round(i * 3.5), 104 + 35 * i, 330, 33)


def choose(g, i):
    name, _, _, k = items(g)[i]
    if name in ('options', 'keys'):
        g.open_options()
        if name == 'keys':
            g.options.open_keys()
        return
    g.action(p.K_ESCAPE)
    if name == 'look':
        from vale.ui.wardrobe import Wardrobe
        g.wardrobe = Wardrobe(g.look, g.audio)
        return
    if name == 'secret':
        from vale.ui.secret import Secret
        g.net.secret = Secret(g.net)
        return
    if k != p.K_ESCAPE:
        g.keydown(k)


def pause_key(g, k):
    """Setas e Enter no menu. Devolve False quando a tecla não é daqui."""
    n = len(items(g))
    at = min(getattr(g, 'pause_row', 0), n - 1)
    if k in (p.K_UP, p.K_w, p.K_DOWN, p.K_s):
        g.pause_row = (at + (1 if k in (p.K_DOWN, p.K_s) else -1)) % n
        g.audio('tick')
    elif k in (p.K_RETURN, p.K_KP_ENTER):
        choose(g, at)
    elif k == p.K_o:
        g.open_options()
    else:
        return False
    return True


def pause_click(g, q):
    for i in range(len(items(g))):
        if row(i).collidepoint(q):
            g.pause_row = i
            choose(g, i)
            return


def pause(g, s):
    from vale.world import east
    from vale.ui.design import CYAN, glass
    pr = g.progress
    shade(s, 212)
    poly(s, [(-2, -2), (470, -2), (394, 662), (-2, 662)], (*C(INK)[:3], 240))
    poly(s, [(470, -2), (473, -2), (397, 662), (394, 662)], CYAN)
    label(s, 60, 72, 'Menu' if g.net else 'Pausa', 54, PAPER, 'midleft', True, True)
    rows = items(g)
    for i, (_, icon, text, k) in enumerate(rows):
        r = row(i)
        focus.mark(r)
        if r.collidepoint(g.cursor):
            g.pause_row = i
        on = i == min(getattr(g, 'pause_row', 0), len(rows) - 1)
        if on:
            poly(s, [(r.x + 8, r.y), (r.right + 5, r.y), (r.right, r.bottom), (r.x + 3, r.bottom)], CYAN)
        if text == 'Voltar ao jogo':
            symbol(s, 'play', r.x + 32, r.centery, 24, INK if on else PAPER)
        else:
            symbol(s, icon, r.x + 32, r.centery, 28)
        if text == 'Objetivos' and any(records.owed(g, q) for q in records.GOALS):
            p.draw.circle(s, C(RED), (r.x + 46, r.y + 8), 5)
        label(s, r.x + 60, r.centery - 1, text, 24, INK if on else PAPER, 'midleft', True, True)
        if k:
            name = {p.K_ESCAPE: 'Esc', p.K_TAB: 'Tab', p.K_F7: 'F7', p.K_F9: 'F9'}.get(k) or controls.localize(chr(k).upper() + '    ').strip()
            label(s, r.right - 14, r.centery, name, 16, INK if on else MUTED, 'midright', True)
    # Cartão do treinador em Tactical Glass
    x, w = 520, 540
    glass(s, x - 14, 48, w + 28, 196, 185, CYAN)
    from vale.actors import looks
    im, foot = looks.big(g.still(), g.look, 0, 2.3)
    s.blit(im, (x + 70 - im.get_width() // 2, 228 - foot))
    label(s, x + 160, 82, g.net.name if g.net else looks.SKINS[g.look[0]].name, 46, PAPER, 'midleft', True, True)
    minute = int(g.hour * 60)
    there = '' if not g.net else ', sem conexão' if not g.net.on else f', {g.net.count} no Vale agora' if g.net.count > 1 else ', só você no Vale'
    label(s, x + 160, 120, f'{east.region(g)}, {minute // 60:02}:{minute % 60:02}{there}', 17, SOFT, 'midleft')
    facts = [('Treinador', f'Nv. {pr.journal.level}'), ('Moedas', economy.coins(pr)), ('Insígnias', f'{len(pr.badges)} / 8'), ('Contratos', pr.journal.finished),
             ('Capturados', len(pr.caught) if pr.starter else len(pr.instances))]
    for i, (name, value) in enumerate(facts):
        xx = x + 160 + 80 * i
        label(s, xx, 160, value, fit(str(value), 74, 26, tall=True), CYAN if i % 2 == 0 else GOLD, 'midleft', True, True)
        label(s, xx, 184, name, 14, MUTED, 'midleft')
    label(s, x, 268, 'Equipe', 24, PAPER, 'midleft', True, True)
    rule(s, x, 288, w)
    for i, key in enumerate(party.roster(g)):
        q, hp, _ = party.stats(g, key)
        inst = pr.instance(key)
        xx, y = x + 274 * (i % 2), 300 + 60 * (i // 2)
        glass(s, xx - 4, y - 4, 268, 54, 170, CYAN if i == 0 else None)
        s.blit(portrait(q.form, 46, inst.shiny), (xx, y))
        label(s, xx + 56, y + 11, q.name(), 16, GOLD if inst.shiny else PAPER, 'midleft', True)
        label(s, xx + 258, y + 11, f'Nv. {q.level}', 13, GOLD, 'midright')
        meter(s, xx + 56, y + 24, 202, 8, hp / q.max_hp, tint(hp / q.max_hp))
        meter(s, xx + 56, y + 36, 202, 4, q.xp / q.need, BLUE)
    if pr.starter:
        label(s, x, 508, 'Agora', 24, PAPER, 'midleft', True, True)
        rule(s, x, 526, w)
        paragraph(s, x, 546, g.objective().split('   •   J')[0].replace('   •   ', '. '), w, 16, SOFT)
    saved = online_save(g.net.link) if g.net and pr.sink else '' if not pr.path else 'Falha ao salvar' if pr.error else 'Progresso salvo'
    if saved:
        label(s, 1060, 72, saved, 14, 'ff9a86' if pr.error else JADE, 'midright')
    caption(s, 1060, 634, 'Setas    Escolher   •   Enter    Abrir   •   F8    ' + ('Desligar' if g.effects else 'Ligar') + ' tremor e luzes',
            15, SOFT, 'midright', accent=CYAN)


def online_save(link):
    """Situação do personagem que fica no servidor."""
    if link.denied:
        return 'O servidor recusou o progresso'
    if link.status != 'on':
        return 'Sem conexão, progresso ainda não guardado' if link.kept < link.n else 'Sem conexão'
    return 'Guardado no servidor' if link.kept >= link.n - 1 else 'Guardando no servidor'
