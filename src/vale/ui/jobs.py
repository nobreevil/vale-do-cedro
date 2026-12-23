"""Optional keyboard and pointer controls for the Pallet board."""

import pygame as pg
from vale.gameplay import economy
from vale.gameplay.contracts import JOBS
from vale.gameplay.pokemon import xp_for_level
from vale.ui.design import (BLUE, GOLD, JADE, MUTED, PAPER, SOFT, button, caption, card, heading, hot, label, meter, portrait,
                            rule, shade, sheet, symbol, tab as tab_line)

TABS = ("Pallet", "Trilha", "Águas", "Rota 2", "Floresta", "Pewter", "Rota 3", "Monte Lua", "Minas", "Galerias", "Lago", "Cume", "Fornalha",
        "Rota 4", "Cerulean", "Rota 5", "Vermilion", "Diglett")
PAGES = (
    ("forest", "quarry", "patrol"),
    ("campina", "capim", "pomar"),
    ("margem", "galeria", "fishing"),
    ("r2_moita", "vf_casulo", "vf_ninho"),
    ("vf_flores", "vf_colmeia", "ronda_floresta"),
    ("pw_areia", "pw_pedra", "ronda_rota3"),
    ("r3_ninho", "r3_fenda", "r3_mirante"),
    ("lua_cogumelos", "lua_golbat", "lua_roda"),
    ("lua_galeria", "lua_pedreira", "ronda_lua"),
    ("df_graveler", "df_parasect", "df_machoke"),
    ("lg_golduck", "lg_dewgong", "lg_starmie"),
    ("cm_fearow", "cm_kangaskhan", "cm_machamp"),
    ("fo_rapidash", "fo_magmar", "fo_golem"),
    ("r4_areia", "r4_mirante", "ronda_rota4"),
    ("r24_juncos", "r25_enseada", "ronda_ponte"),
    ("r5_prado", "r5_abra", "ronda_sul"),
    ("r6_riacho", "r6_brejo", "ronda_porto"),
    ("tc_diglett", "tc_salao", "tc_dugtrio"),
)


CLOSE = pg.Rect(904, 50, 34, 32)


def tab(i):
    return pg.Rect(152 + 88 * (i % 9), 88 + 28 * (i // 9), 86, 27)


def row(i):
    return pg.Rect(151, 204 + 112 * i, 798, 111)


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
    if CLOSE.collidepoint(q):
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
    sheet(s, 150, 42, 800, 552)
    heading(s, 168, 46, "Contratos", "jobs")
    label(s, 890, 66, f"{j.finished} concluídos     Insígnias {len(g.progress.badges)}/8", 15, SOFT, "midright")
    button(s, g, *CLOSE, "×")
    for i, title in enumerate(TABS):
        tab_line(s, tab(i), title, i == g.board_page, tab(i).collidepoint(g.cursor))
        if j.active in PAGES[i] or any(j.counts.get(k) == JOBS[k].goal for k in PAGES[i]):
            pg.draw.circle(s, pg.Color("#" + GOLD), (tab(i).right - 6, tab(i).y + 8), 3)
    level = j.level
    xp, need = j.xp - xp_for_level(level), xp_for_level(level + 1) - xp_for_level(level)
    for x, name, lv, value, goal, c in (
        (174, "Kaio", level, xp, need, GOLD),
        (566, g.progress.name(), g.progress.level, g.progress.xp, g.progress.need, BLUE),
    ):
        label(s, x, 158, f"{name}, nível {lv}", 16, PAPER, "midleft", True)
        label(s, x + 360, 158, f"{value} / {goal}", 14, SOFT, "midright")
        meter(s, x, 174, 360, 9, value / max(1, goal), c)
    rule(s, 151, 200, 798)
    from vale.world import vale
    zones = {"campina": "Sul de Pallet", "capim": "Capim a oeste", "margem": "Margem sul do lago", "galeria": "Galeria leste da gruta"}
    for i, code in enumerate(PAGES[g.board_page]):
        job, r = JOBS[code], row(i)
        y, count = r.centery, j.counts.get(code, 0)
        ready, chosen = count == job.goal, j.active == code
        hot(s, r, chosen or ready, r.collidepoint(g.cursor))
        if job.target:
            s.blit(portrait(job.target, 80), (r.x + 22, y - 40))
        else:
            card(s, r.x + 22, y - 40, 80, 80, "000000", 0, 100)
            symbol(s, "boot", r.x + 62, y, 48)
        habitat = job.habitat
        if vale.here(g.pos) and code in zones:
            habitat = zones[code] + "  •  " + habitat.split("•")[-1].strip()
        label(s, r.x + 124, y - 28, job.title, 20, PAPER, "midleft", True)
        label(s, r.x + 124, y - 4, habitat.replace("  •  ", ", "), 15, SOFT, "midleft")
        hint = "Pronto para receber" if ready else job.stops[count][0] if job.stops else "Vitórias"
        meter(s, r.x + 124, y + 20, 90, 9, count / job.goal, JADE if ready else GOLD)
        label(s, r.x + 224, y + 24, f"{count}/{job.goal}   {hint}", 15, JADE if ready else MUTED, "midleft")
        label(s, 744, y - 11, f"{job.reward} XP", 18, GOLD, "midright", True)
        label(s, 744, y + 12, f"{job.reward} moedas", 15, SOFT, "midright")
        verb = "Receber" if ready else "Pausar" if chosen else "Retomar" if count else "Aceitar"
        button(s, g, 768, y - 20, 160, 40, f"{i + 1}    {verb}", ready or not chosen and not j.active)
        rule(s, r.x + 16, r.bottom, r.w - 32)
    caption(s, 550, 570, "< >    Mudar página   •   L    Fechar   •   Trocar de tarefa mantém o progresso", 14, MUTED)
