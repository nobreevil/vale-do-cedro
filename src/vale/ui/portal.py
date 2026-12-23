"""Modal do Portal Dimensional (F10) e HUD ao vivo da Zona Dimensional ativa."""
import pygame as pg
from vale.gameplay import dungeon, evolution, party, tms
from vale.ui.design import (GOLD, HAIR, INK, JADE, MUTED, PAPER, SOFT, button, caption, card, fit, heading, hot, label,
                            rule, shade, sheet)

BOX = pg.Rect(190, 82, 720, 496)
CLOSE = pg.Rect(866, 90, 34, 32)


class PortalMenu:
    def __init__(self):
        self.row = 0


def show(g):
    if getattr(g, 'dz', None) is not None and not (g.dz.completed or g.dz.failed):
        g.msg('Você já está dentro de uma Zona Dimensional! (Esc para sair)')
        g.audio('dismiss')
        return
    if g.active or g.duel or g.attempt or g.area or g.room:
        g.msg('Saia do combate e fique em área aberta para abrir o Portal Dimensional.')
        g.audio('dismiss')
        return
    g.bag = False
    g.portal = PortalMenu()
    g.audio('open')


def row_rect(i: int) -> pg.Rect:
    return pg.Rect(212, 148 + i * 124, 676, 114)


def enter_rect(i: int) -> pg.Rect:
    r = row_rect(i)
    return pg.Rect(r.right - 134, r.centery - 20, 118, 40)


def key(g, k):
    q = g.portal
    if k in (pg.K_ESCAPE, pg.K_F10):
        g.portal = None
        g.audio('dismiss')
    elif k in (pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s):
        q.row = (q.row + (1 if k in (pg.K_DOWN, pg.K_s) else -1)) % len(dungeon.ZONES)
        g.audio('tick')
    elif k in (pg.K_RETURN, pg.K_KP_ENTER):
        spec = dungeon.ZONES[q.row]
        g.portal = None
        g.dz = dungeon.DimensionalRun(g, spec)


def click(g, at):
    if CLOSE.collidepoint(at) or not BOX.collidepoint(at):
        return key(g, pg.K_ESCAPE)
    for i in range(len(dungeon.ZONES)):
        if row_rect(i).collidepoint(at) or enter_rect(i).collidepoint(at):
            g.portal.row = i
            return key(g, pg.K_RETURN)


def draw(g, s):
    q = g.portal
    shade(s, 155)
    sheet(s, *BOX)
    heading(s, BOX.x + 20, BOX.y + 8, 'Zonas Dimensionais (Raids)', 'map')
    button(s, g, *CLOSE, '×')
    rule(s, BOX.x + 1, BOX.y + 52, BOX.w - 2)
    for i, z in enumerate(dungeon.ZONES):
        r = row_rect(i)
        ar = enter_rect(i)
        over = r.collidepoint(g.cursor)
        hot(s, r, i == q.row, over)
        card(s, r.x + 12, r.y + 14, 86, 86, '0d1420', 8, 210, z.color)
        im = party.portrait(z.boss_species, 'circle', 68)
        s.blit(im, im.get_rect(center=(r.x + 55, r.centery)))
        label(s, r.x + 114, r.y + 24, f'{z.name}   •   {z.theme}', 19, z.color, 'midleft', True)
        label(s, r.x + 114, r.y + 49, f'{z.rec_lv}   •   3 salas + Chefe {z.boss_species.capitalize()} (3 Fases)', 14, PAPER, 'midleft')
        label(s, r.x + 114, r.y + 70, z.desc, fit(z.desc, 415, 13, False), SOFT, 'midleft')
        st_name = evolution.STONES[z.reward_stone]['name']
        tm_code = tms.TMS[z.reward_tm].code
        rew = f'Baú: {z.reward_coins} m  •  {st_name}  •  {tm_code} / Held'
        label(s, r.x + 114, r.y + 93, rew, 13, GOLD, 'midleft', True)
        button(s, g, *ar, 'Entrar', i == q.row or over)
    caption(s, BOX.centerx, BOX.bottom - 24, '↑ ↓  Escolher   •   Enter  Entrar na Fenda   •   F10 / Esc  Fechar', 14, MUTED)


def draw_hud(g, s):
    """Faixa compacta no topo quando uma Zona Dimensional está ativa."""
    dz = getattr(g, 'dz', None)
    if dz is None or dz.completed or dz.failed:
        return
    left = int(dz.time_left(g.t))
    mm, ss = divmod(left, 60)
    card(s, 366, 98, 368, 34, INK, 12, 232, dz.spec.color)
    phase_txt = f'  •  Fase {dz.boss_phase}/3' if dz.room == 3 else ''
    txt = f'{dz.spec.name}   •   Sala {dz.room}/3{phase_txt}   •   {mm:02d}:{ss:02d}'
    label(s, 550, 115, txt, 13, dz.spec.color if left > 30 else 'ff5e7c', title=True)
    if dz.boss_spawn is not None and dz.boss_spawn.alive and g.t < dz.vulnerable_until:
        rem = dz.vulnerable_until - g.t
        card(s, 434, 136, 232, 24, '103020', 10, 235, JADE)
        label(s, 550, 148, f'VULNERÁVEL! +50% dano ({rem:.1f}s)', 12, JADE, title=True)
