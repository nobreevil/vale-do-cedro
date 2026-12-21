"""Optional keyboard and pointer controls for the Pallet board."""

import pygame as pg
from vale.gameplay import economy
from vale.gameplay.contracts import JOBS
from vale.gameplay.pokemon import xp_for_level
from vale.engine.spritesheet import gallery
from vale.ui.design import (
    shade,
    sheet,
    heading,
    card,
    label,
    symbol,
    JADE,
    PAPER,
    MUTED,
    GOLD,
    INK,
    SLATE,
)

TABS = ("Pallet", "Trilha", "Gruta e águas")
PAGES = (
    ("forest", "quarry", "patrol"),
    ("campina", "capim", "pomar"),
    ("margem", "galeria", "fishing"),
)


def tab(i):
    return pg.Rect(161 + 262 * i, 548, 254, 40)


def row(i):
    return pg.Rect(156, 218 + 108 * i, 788, 98)


def key(g, k):
    if k in (pg.K_l, pg.K_ESCAPE):
        g.board = False
        g.audio("dismiss")
    elif k in (pg.K_LEFT, pg.K_RIGHT, pg.K_TAB):
        g.board_page = (g.board_page + (-1 if k == pg.K_LEFT else 1)) % len(PAGES)
        g.audio("tick")
    elif pg.K_1 <= k < pg.K_1 + 3:
        code = PAGES[g.board_page][k - pg.K_1]
        journal = g.progress.journal
        reward = journal.select(code)
        g.board = False
        if reward:
            economy.add_coins(g.progress, reward)
            g.earn(reward)
            g.msg(
                f"Contrato pago   •   +{reward} XP e +{reward} moedas"
            )
        else:
            g.progress.save()
            g.audio("tick")
            order = JOBS[code]
            target = journal.next_stop()
            hint = (
                target[0]
                if target
                else f"Derrote {order.count} {order.title}   •   L para acompanhar"
            )
            g.msg(hint if journal.active else "Contrato pausado   •   Progresso salvo")


def click(g, q, button):
    if button != 1:
        return
    if pg.Rect(895, 60, 62, 65).collidepoint(q):
        key(g, pg.K_ESCAPE)
    for i in range(len(PAGES)):
        if tab(i).collidepoint(q):
            g.board_page = i
            g.audio("tick")
            return
    for i in range(3):
        if row(i).collidepoint(q):
            key(g, pg.K_1 + i)
            return


def draw(g, s):
    j = g.progress.journal
    shade(s)
    sheet(s, 128, 45, 844, 570)
    heading(s, 158, 73, "Contratos de Pallet", "compass")
    label(s, 878, 94, f"Insígnias {len(g.progress.badges)}/8   •   {j.finished} concluídos", 17, MUTED, "midright")
    symbol(s, "x", 927, 94, 22, MUTED)
    card(s, 156, 136, 788, 67, "18354a", 16)
    level = j.level
    xp = j.xp - xp_for_level(level)
    need = xp_for_level(level + 1) - xp_for_level(level)
    for x, name, lv, value, goal, c in [
        (178, "Kaio", level, xp, need, JADE),
        (
            573,
            g.progress.form.capitalize(),
            g.progress.level,
            g.progress.xp,
            g.progress.need,
            GOLD,
        ),
    ]:
        label(s, x, 158, f"{name}   •   Nv. {lv}", 18, PAPER, "midleft", True)
        label(s, x + 344, 158, f"{value} / {goal} XP", 15, c, "midright")
        card(s, x, 179, 344, 7, INK, 3)
        if value:
            card(s, x, 179, max(3, round(344 * value / goal)), 7, c, 3)
    for i, code in enumerate(PAGES[g.board_page]):
        job = JOBS[code]
        rect = row(i)
        y = rect.centery
        count = j.counts.get(code, 0)
        ready = count == job.goal
        selected = j.active == code
        active = selected or ready
        card(
            s,
            *rect,
            "174347" if active else SLATE,
            16,
            255,
            JADE if active else MUTED if rect.collidepoint(g.cursor) else None,
        )
        if job.target:
            art = gallery(job.target, 2, 77, 75)
            s.blit(art, art.get_rect(center=(214, y)))
        else:
            symbol(s, "footprints", 214, y, 46, JADE)
        label(s, 274, y - 26, job.title, 22, PAPER, "midleft", True)
        from vale.world import vale
        habitat = job.habitat
        if vale.here(g.pos):
            zones = {"campina":"Sul de Pallet","capim":"Capim a oeste","margem":"Margem sul do lago","galeria":"Galeria leste da gruta"}
            if code in zones:
                habitat = zones[code] + "  •  " + habitat.split("•")[-1].strip()
        label(s, 274, y, habitat, 16, MUTED, "midleft")
        hint = (
            "Pronto para receber"
            if ready
            else (job.stops[count][0] if job.stops else "Vitórias")
        )
        label(s, 274, y + 24, f"{count}/{job.goal}   •   {hint}", 16, JADE, "midleft")
        label(s, 686, y - 12, f"+{job.reward} XP", 20, GOLD, "center", True)
        label(s, 686, y + 13, f"+{job.reward} moedas", 15, PAPER)
        verb = (
            "Receber"
            if ready
            else "Pausar" if selected else "Retomar" if count else "Aceitar"
        )
        card(s, 766, y - 21, 155, 42, JADE if active else INK, 13)
        label(
            s, 843, y, f"{i+1}   {verb}", 17, INK if active else PAPER, "center", True
        )
    for i, title in enumerate(TABS):
        rect = tab(i)
        current = i == g.board_page
        card(s, *rect, JADE if current else INK, 12)
        mark = "  •" if j.active in PAGES[i] else ""
        label(
            s, *rect.center, title + mark, 17, INK if current else PAPER, "center", True
        )
    label(
        s,
        550,
        601,
        "←  →   Mudar página      •      L   Fechar      •      Trocar de tarefa mantém o progresso",
        14,
        MUTED,
    )
