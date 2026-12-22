"""Common game interface. Coordinates are in the 1100x660 design space."""

from vale.gameplay.combat import *
from vale.gameplay.skills import BOOKS
from vale.world.village_art import scenery
from vale.actors.nurse import portrait
from vale.gameplay import party, clinic
from vale.world import east
from vale.gameplay.capture import shell
from vale.engine import field_sheets as fs
from vale.engine.spritesheet import gallery
from vale.catalog import get_catalog, type_ui_table, dex_table
from vale.paths import map_path
from vale.engine import kanto
from vale import controls
from vale.gameplay.tactics import matchup
from vale.gameplay.mob import reach_of
from vale.ui.design import *

ITEMS = get_catalog().item_names
ICONS = get_catalog().item_icons
TYPES = type_ui_table()


@lru_cache(None)
def move_icon(name, element):
    s = blank(96, 96)
    c = TYPES.get(element, TYPES["normal"])[1]
    dot(s, c, 48, 48, 46)
    p.draw.circle(s, C("c1e9ff"), (48, 48), 44, 3)

    def poly(points, col="ffffff"):
        p.draw.polygon(s, C(col), points)

    w = "ffffff"
    if name == "Bite":
        for i in (-1, 1):
            for x in (26, 41, 56):
                poly([(x, 48 + 21 * i), (x + 14, 48 + 21 * i), (x + 6, 48 + 2 * i)])
    elif name in ("Confusion", "Psychic", "Hypnose", "Rapid Spin", "Pulso d’Água"):
        pts = [
            (48 + 0.22 * j * cos(j * 0.115), 48 + 0.22 * j * sin(j * 0.115))
            for j in range(142)
        ]
        p.draw.lines(s, C(w), False, pts, 6)
        if name in ("Confusion", "Hypnose"):
            dot(s, w, 48, 48, 9)
    elif name in ("Aqua Tail", "Megahorn"):
        poly([(17, 70), (39, 50), (51, 16), (57, 43), (78, 40), (52, 65)])
    elif name in ("Raio de Bolhas", "Dança da Chuva"):
        for x, y in [(30, 56), (56, 33), (63, 66)]:
            p.draw.circle(s, C(w), (x, y), 12, 4)
            dot(s, w, x - 3, y - 4, 3)
    elif name == "Surf":
        poly(
            [
                (14, 64),
                (28, 49),
                (38, 30),
                (56, 22),
                (71, 29),
                (55, 34),
                (52, 47),
                (62, 58),
                (79, 63),
                (64, 70),
                (47, 65),
                (30, 70),
            ]
        )
    elif element in ("water", "psychic"):
        for j in range({"Hydro Pump": 2, "Hydro Cannon": 3}.get(name, 1)):
            v = 18 * j - 9 * ({"Hydro Pump": 2, "Hydro Cannon": 3}.get(name, 1) - 1)
            poly(
                [
                    (18 + v // 2, 61 + v // 2),
                    (61 + v // 2, 18 + v // 2),
                    (69 + v // 2, 26 + v // 2),
                    (26 + v // 2, 69 + v // 2),
                ]
            )
        dot(s, w, 24, 72, 5)
    else:
        k = {"Skull Bash": 6, "Stomp": 5, "Take Down": 9}.get(name, 8)
        poly(
            [
                (
                    48 + (34 if i % 2 else 16) * cos(i * m.pi / k),
                    48 + (34 if i % 2 else 16) * sin(i * m.pi / k),
                )
                for i in range(2 * k)
            ]
        )
        dot(s, c, 48, 48, 9)
    return p.transform.smoothscale(s, (48, 48))


MOVE_SYMBOLS = {
    "Hydro Pump": "fast-forward",
    "Hydro Cannon": "target",
    "Jato d’Água": "droplet",
    "Tackle": "move-right",
    "Skull Bash": "shield",
    "Dança da Chuva": "cloud-rain",
    "Rapid Spin": "tornado",
    "Confusion": "brain",
    "Psychic": "orbit",
    "Psybeam": "radar",
    "Zen Headbutt": "focus",
    "Stomp": "footprints",
    "Take Down": "biceps-flexed",
    "Megahorn": "cone",
    "Hypnose": "eye",
}


@lru_cache(64)
def skill_art(name, element, size=42):
    if name in kanto.ICONS:
        return kanto.icon(kanto.ICONS[name],size)
    c = TYPES.get(element, TYPES["normal"])[1]
    c = {
        "water": "2288de",
        "normal": "636789",
        "dark": "603b68",
        "bug": "698622",
        "psychic": "c34387",
    }.get(element, c)
    im = blank(96, 96)
    for j in range(45):
        color = C(c).lerp(C("ffffff"), 0.24 * j / 45)
        p.draw.rect(
            im, color, (j, j, 96 - 2 * j, 96 - 2 * j), border_radius=max(0, 27 - j)
        )
    if name in MOVE_SYMBOLS:
        symbol(im, MOVE_SYMBOLS[name], 48, 48, 62)
    else:
        old = move_icon(name, element)
        # Retain the authored white silhouette without the previous disk.
        for x in range(5, 44):
            for y in range(5, 44):
                if (x - 24) ** 2 + (y - 24) ** 2 < 395 and old.get_at((x, y)).r > 215:
                    im.fill("white", (2 * x, 2 * y, 2, 2))
    return p.transform.smoothscale(im, (size, size))


def team_rects(g):
    slot = 0
    for key in party.roster(g):
        if key == g.progress.key:
            yield key, p.Rect(16, 16, 202, 62)
        else:
            yield key, p.Rect(16 + slot * 44, 84, 41, 42)
            slot += 1


def partybar(g, s):
    for i, (key, r) in enumerate(team_rects(g)):
        pr, hp, ready = party.stats(g, key)
        inst = g.progress.instance(key)
        active = key == g.progress.key
        hover = r.collidepoint(g.cursor)
        color = JADE if hp * 3 > pr.max_hp else RED
        card(
            s,
            *r,
            SLATE if hover else INK,
            18 if active else 15,
            235 if active else 204,
            GOLD if hover else None,
        )
        im = party.portrait(pr.form, 'circle', 48, inst.shiny)
        if active:
            s.blit(im, im.get_rect(center=(46, 44)))
            label(
                s,
                78,
                35,
                pr.name(),
                fit(pr.name(), 119 - face(12).size(f"Nv.{pr.level}")[0], 16),
                GOLD if inst.shiny else PAPER,
                "midleft",
                True,
            )
            label(s, 205, 35, f"Nv.{pr.level}", 12, MUTED, "midright")
            from vale.ui import pxg_hud
            pxg_hud.bar(s, 78, 47, 128, 10, hp / pr.max_hp, "hp" if hp * 3 > pr.max_hp else "danger")
            pxg_hud.bar(s, 78, 60, 128, 7, pr.xp / pr.need, "xp")
        else:
            im = p.transform.smoothscale_by(im, 0.64)
            s.blit(im, im.get_rect(center=(r.centerx, 102)))
            meter(s, r.x + 7, 119, 27, 3, hp / pr.max_hp, color)
            if inst.shiny:
                star(s, V(r.right - 5, r.y + 6), 5, GOLD)
        if hover and not g.paused:
            x, y = 16, 135
            sheet(s, x, y, 239, 132)
            label(s, x + 16, y + 110, "Clique para ver a ficha" if active else "Botão direito para a ficha", 13, MUTED, "midleft")
            label(
                s,
                x + 16,
                y + 21,
                f"F{i+1}    {pr.name()}   Nv. {pr.level}",
                16,
                JADE,
                "midleft",
                True,
            )
            label(
                s,
                x + 16,
                y + 45,
                f"{hp}/{pr.max_hp} HP    {pr.xp}/{pr.need} EXP",
                14,
                PAPER,
                "midleft",
            )
            label(
                s,
                x + 16,
                y + 67,
                f"{inst.nature}    •    IV {inst.iv_pct}%",
                14,
                MUTED,
                "midleft",
            )
            label(
                s,
                x + 16,
                y + 89,
                (
                    "Sem energia"
                    if not hp
                    else "Em campo" if active else "Clique para chamar"
                ),
                14,
                GOLD,
                "midleft",
            )
    if g.swap_ready > g.t:
        chip(
            s,
            110,
            259 if any(r.collidepoint(g.cursor) for _, r in team_rects(g)) else 143,
            f"Troca em {g.swap_ready-g.t:.1f} s",
        )


def expanded(g):
    return bool(g.active or g.target_locked or g.bar_time > 0)


def hover_actor(g, pt, actor):
    return actor.rig.contains(pt,g.cursor)


@lru_cache(1)
def chart():
    return p.image.load(map_path("sectors/chart.png")).convert()


def compass(g, s):
    q = V(1009, 91)
    dot(s, "100d0c", *q, 72)
    dot(s, JADE, *q, 70)
    dot(s, INK, *q, 68)
    im = blank(130, 130)
    im.fill(C("122127"))
    from vale.world.sectors import LAYERS
    from vale.world import vale
    if vale.here(g.pos):
        im.blit(vale.world().chart(),V(65,65)-(g.pos-vale.ORIGIN)*.1875-V(306,906))
    else:
        im.blit(chart(), V(65, 65) - (g.pos - V(LAYERS["surface"]["origin"])) * 0.2)
    mask = blank(130, 130)
    dot(mask, "ffffff", 65, 65, 65)
    im.blit(mask, (0, 0), special_flags=p.BLEND_RGBA_MULT)
    s.blit(im, q - V(65, 65))
    from vale.world.cities import nearest
    city = nearest(g.pos)
    markers = [(V(city.center), JADE, True), (east.DOOR, GOLD, False), (V(-1155,-396), GOLD, False), (V(city.market),JADE,False)]
    if vale.here(g.pos):
        _,center,shop=vale.nearest(g.pos)
        markers=[(vale.door(center),JADE,True),(vale.door(shop),GOLD,False)]
    if not g.caught and g.hp:
        markers.append((g.foe, RED, False))
    if hasattr(g, "spawns"):
        for _, pos, sp in g.spawns.visible(g):
            markers.append((pos, "ffe680" if sp.shiny else "ff7c5e", False))
    for pos, c, clamp in markers:
        d = (pos - g.pos) * (.1875 if vale.here(g.pos) else .2)
        if d.length() > 52:
            if not clamp:
                continue
            d.scale_to_length(52)
        x, y = map(round, q + d)
        badge(s, x, y, 8) if clamp else gem(s, x, y, 5, c)
    dot(s, INK, *q, 7)
    dot(s, PAPER, *q, 5)
    chip(s, 1009, 16, "N", GOLD)
    minute = int(g.hour * 60)
    card(s, 931, 149, 156, 29, INK, 14, 239)
    symbol(
        s,
        (
            "cloud-rain"
            if g.weather.rain >= 0.32
            else "sun" if 6 <= g.hour < 19 else "moon"
        ),
        950,
        163,
        16,
        GOLD,
    )
    label(s, 1020, 163, f"{minute//60:02d}h{minute%60:02d}   •   {g.weather.name}", 13)
    if g.weather.rain >= 0.32:
        chip(s, 1009, 187, "Água +25%", JADE)


def move_rect(index):
    return p.Rect(160 + index * 60, 580, 54, 65)


def action_rect(index):
    return p.Rect(761 + index * 60, 582, 58, 64)


def versus(g):
    """Espécie do alvo em luta ou travado, para comparar os tipos na barra."""
    if g.tactical and g.hp and not g.caught and (g.active or g.target_locked) and not g.herd.selected:
        return g.target_info()[0]


def verdict(s, x, y, mult):
    """Selo do golpe: seta verde para forte, laranja para fraco e X para sem efeito."""
    c = "58e07c" if mult > 1 else "ff9a5c" if mult else "9aa6b5"
    dot(s, INK, x, y, 10)
    dot(s, c, x, y, 8)
    if not mult:
        for d in (-1, 1):
            p.draw.line(s, C(INK), (x - 3, y - 3 * d), (x + 3, y + 3 * d), 2)
        return
    up = -1 if mult > 1 else 1
    rows = (-3, 1) if mult >= 4 or mult <= .25 else (-1,)
    for dy in rows:
        p.draw.lines(s, C(INK), False, [(x - 4, y + dy + 1 - 2 * up), (x, y + dy + 1 + 2 * up), (x + 4, y + dy + 1 - 2 * up)], 2)


def hotbar(g, s, icon):
    card(s, 89, 576, 68 + 60 * len(g.book), 76, INK, 19, 243)
    card(s, 763, 576, 246, 76, INK, 19, 243)
    tip = None
    deer = g.progress.form == "stantler"
    foe = versus(g)
    g.preview = None
    for i in range(-1, len(g.book)):
        x = 187 + i * 60
        if i < 0:
            name, elem, cd = (
                ("Hypnose", "psychic", 14) if deer else ("Dança da Chuva", "water", 45)
            )
            locked = False
            wait = g.support_ready - g.t
            info = (
                "Sono por 3,5 s   •   Intimidate reduz o dano em 20%"
                if deer
                else "Água +25%   •   Torrent fortalece golpes com até 1/3 de HP"
            )
            if not deer and g.progress.form not in ("squirtle","wartortle","blastoise"):
                name,elem,cd="Defesa","normal",20
                info="Reduz o dano recebido pela metade por 4 s"
            if g.progress.form=="bulbasaur":
                name,elem,cd="Síntese","grass",30
                info="Recupera 30% da vida   •   Recarga de 30 s"
        else:
            skill = g.book[i]
            name = skill.name
            elem = skill.move.element
            locked = g.progress.level < skill.level
            wait = g.ready_in(skill)
            cd = skill.cooldown
            wide = reach_of(skill.move)
            info = f"Nv. {skill.level}      {skill.summary}      {'Área' if wide else 'Um alvo'}      Alcance {skill.reach}      Recarga {cd:g} s"
        hover = move_rect(i).collidepoint(g.cursor)
        current = i >= 0 and g.move == skill.move and g.t - g.hit < skill.move.duration
        y = 604 if hover else 608
        if hover or current:
            card(s, x - 24, y - 24, 48, 48, GOLD if hover else JADE, 14)
        im = skill_art(name, elem).copy()
        if locked:
            im.fill((60, 68, 78), special_flags=p.BLEND_RGB_MULT)
        elif wait > 0:
            h = min(42, round(42 * wait / cd))
            im.fill((51, 57, 69), (0, 42 - h, 42, h), special_flags=p.BLEND_RGB_MULT)
        s.blit(im, (x - 21, y - 21))
        if locked:
            symbol(s, "lock-keyhole", x, y - 6, 14, MUTED)
            label(s, x, y + 9, f"Nv.{skill.level}", 12)
        elif wait > 0:
            chip(s, x, y, f"{wait:.1f}")
        label(
            s,
            x,
            639,
            controls.of("support") if i < 0 else (i + 1) % 10,
            13,
            GOLD if hover or i < 0 else MUTED,
            title=True,
        )
        mult = matchup(skill.move, foe) if i >= 0 and foe and not locked else None
        if mult is not None and mult != 1:
            verdict(s, x + 17, y - 19, mult)
        if hover and i >= 0 and not locked:
            g.preview = skill.move
        if hover:
            tip = (name + "   /   " + TYPES.get(elem, TYPES["normal"])[0], info)
            if mult is not None and mult != 1:
                word = "Sem efeito em" if not mult else "Forte contra" if mult > 1 else "Fraco contra"
                tip = (f"{tip[0]}   /   {word} {foe.capitalize()}" + (f"  ×{mult:g}" if mult else ""), info)
    for i, key in enumerate((controls.of("catch"), controls.of("follow"), controls.of("bag"), "Esc")):
        x = 790 + i * 60
        hover = action_rect(i).collidepoint(g.cursor)
        if hover or (i == 2 and g.bag):
            card(s, x - 23, 585, 46, 45, EDGE, 12)
        if i == 0:
            from vale.gameplay.capture import BALL_NAMES, BALL_CATCH_RATE
            sel_ball = getattr(g.progress, "selected_ball", "pokeball")
            b_im = p.transform.smoothscale(shell(0, sel_ball), (28, 28))
            s.blit(b_im, b_im.get_rect(center=(x, 606)))
            chip(s, x + 15, 620, g.balls, GOLD)
        else:
            symbol(
                s,
                ("", "mouse-pointer-2", "backpack", "pause")[i],
                x,
                607,
                25,
                JADE if hover else PAPER,
            )
        label(s, x, 639, key, 13, GOLD if hover else MUTED, title=True)
        if hover:
            sel_ball = getattr(g.progress, "selected_ball", "pokeball")
            from vale.gameplay.capture import BALL_NAMES, BALL_CATCH_RATE
            rate = BALL_CATCH_RATE.get(sel_ball, 1.0)
            cap_desc = (
                "100% garantida com qualquer vida  •  Q troca"
                if sel_ball == "masterball"
                else f"{rate:g}x chance (alvo ≤30% HP)  •  Q troca"
            )
            tip = [
                (f"Capturar  •  {BALL_NAMES.get(sel_ball, 'Pokébola')}", cap_desc),
                ("Seguir", "O parceiro volta a seguir Kaio"),
                ("Mochila", "Consulte seus itens e troque a Pokébola"),
                ("Pausa", "Atalhos e configurações"),
            ][i]
    if g.bag or g.paused or g.attempt or g.growing is not None:
        return None
    if tip:
        sheet(s, 300, 493, 500, 75)
        label(s, 550, 516, tip[0], 19, GOLD, title=True)
        label(s, 550, 545, tip[1], 15)
    return tip


BL_X, BL_Y, BL_W, BL_PITCH = 913, 247, 171, 44
BATTLE_TOGGLE = p.Rect(BL_X, BL_Y, BL_W, 32)


def battle_button(g):
    return p.Rect(1039, 202, 45, 34) if g.folded else BATTLE_TOGGLE


def battle_rows(g):
    """Battle List rows (rect, entry), shared by drawing and click hit-testing."""
    if getattr(g, "legacy", False) or not hasattr(g, "spawns") or g.area or g.folded:
        return []
    return [
        (p.Rect(BL_X, BL_Y + 32 + BL_PITCH * i, BL_W, 42), e)
        for i, e in enumerate(g.spawns.targets(g))
    ]


def battle_list(g, s):
    rows = battle_rows(g)
    if getattr(g, "legacy", False):
        return
    if g.folded:
        card(
            s,
            1039,
            202,
            45,
            34,
            SLATE if battle_button(g).collidepoint(g.cursor) else INK,
            16,
            223,
        )
        symbol(s, "crosshair", 1054, 219, 15, JADE)
        label(s, 1071, 219, controls.of("list"), 12, PAPER, title=True)
        return
    card(
        s,
        BL_X,
        BL_Y,
        BL_W,
        32 + BL_PITCH * len(rows),
        SLATE if BATTLE_TOGGLE.collidepoint(g.cursor) else INK,
        12,
        229,
    )
    symbol(s, "crosshair", BL_X + 17, BL_Y + 16, 16, JADE)
    label(s, BL_X + 32, BL_Y + 16, "Por perto", 14, PAPER, "midleft", True)
    label(
        s,
        BL_X + BL_W - 15,
        BL_Y + 16,
        "B    +" if g.folded else "B    –",
        14,
        GOLD,
        "midright",
    )
    for r, e in rows:
        locked = e["selected"] and (getattr(g, "target_locked", False) or g.active)
        hover = r.collidepoint(g.cursor)
        card(
            s,
            r.x + 3,
            r.y,
            r.w - 6,
            r.h,
            "573545" if locked else EDGE if hover else BASE,
            10,
            255,
            RED if locked else None,
        )
        im = p.transform.smoothscale_by(party.portrait(e["species"], "circle", 48, bool(e["shiny"])), 0.5)
        s.blit(im, im.get_rect(center=(r.x + 21, r.y + 21)))
        is_boss = bool(e.get("boss"))
        if is_boss:
            p.draw.rect(s, C("ff5e6c"), (r.x + 3, r.y, r.w - 6, r.h), 1, border_radius=10)
            cx, cy = r.x + 21, r.y + 7
            cpts = [(cx - 5, cy + 3), (cx - 6, cy - 2), (cx - 2, cy), (cx, cy - 4), (cx + 2, cy), (cx + 6, cy - 2), (cx + 5, cy + 3)]
            p.draw.polygon(s, C("ffd84d"), cpts)
        name = e["species"].capitalize()
        label(
            s,
            r.x + 40,
            r.y + 13,
            name,
            13,
            "ff7c88" if is_boss else ("ffe680" if e["shiny"] else PAPER),
            "midleft",
            title=is_boss,
        )
        if e["shiny"]:
            star(s, V(r.x + 40 + face(13).size(name)[0] + 8, r.y + 13), 5, "ffe680")
        label(s, r.right - 8, r.y + 13, f"Nv.{e['level']}", 12, GOLD, "midright")
        k = e["hp"] / max(1, e["max_hp"])
        meter(
            s,
            r.x + 40,
            r.y + 26,
            r.w - 62,
            5,
            k,
            JADE if k > 0.5 else GOLD if k > 0.3 else RED,
        )
        if locked:
            gem(s, r.right - 11, r.y + 29, 5, "ff4d5e")
        elif e.get("engaged"):
            symbol(s, "swords", r.right - 14, r.y + 29, 13, "ff7c88")
        elif e["aggro"]:
            gem(s, r.right - 11, r.y + 29, 4, "ffb347")
    if rows and not g.active:
        chip(s, BL_X + BL_W // 2, rows[-1][0].bottom + 17, "T    Alternar alvo", MUTED)


def hud_rects(g):
    """Screen rects covered by field HUD panels (used to hide world tags beneath them)."""
    rows = 0 if g.bag else len(battle_rows(g))
    out = [
        p.Rect(16, 16, 202, max((r.bottom for _, r in team_rects(g)), default=16) - 16),
        p.Rect(910, 8, 184, 290 + BL_PITCH * rows),
        p.Rect(85, 570, 930, 85),
        p.Rect(375, 8, 350, 90),
    ]
    if g.bag:
        out.append(p.Rect(780, 192, 312, 374))
    from vale.ui import tutorial
    if g.tactical and tutorial.visible(g) and tutorial.tutorial.lines(g):
        out.append(tutorial.RECT)
    return out


def lock_reticle(s, pt, t, rx=46, ry=15, c="ff4d5e"):
    """Rotating 2.5D target-lock brackets drawn on the ground under the locked Pokémon."""
    rect = p.Rect(0, 0, 2 * rx, 2 * ry)
    rect.center = (round(pt.x), round(pt.y))
    glow = blank(rect.w + 8, rect.h + 6)
    p.draw.ellipse(glow, (255, 60, 80, 46 + round(18 * sin(t * 5))), glow.get_rect())
    s.blit(glow, glow.get_rect(center=rect.center))
    p.draw.ellipse(s, C("3a0910"), rect.inflate(4, 2), 1)
    for j in range(4):
        a = t * 1.9 + j * m.pi / 2
        p.draw.arc(s, C(c), rect, a, a + 0.85, 3)
    for j in range(4):
        a = -t * 1.9 + j * m.pi / 2 + 0.4
        q = V(pt.x + (rx + 7) * cos(a), pt.y + (ry + 4) * sin(a))
        gem(s, round(q.x), round(q.y), 3, "ffd6da")


def pause(g, s):
    shade(s)
    sheet(s, 219, 58, 662, 544)
    heading(s, 254, 90, "Jogo pausado", "pause")
    badge(s, 670, 110, 12)
    label(
        s,
        831,
        111,
        "Kaio   /   " + str(len(party.roster(g))) + " na equipe",
        15,
        JADE,
        "midright",
    )
    rows = (
        [
            ("WASD", "Caminhar"),
            ("Enter", "Interagir"),
            ("Tab", "Alternar aba"),
            ("Q / E", "Trocar Box"),
            ("Cima / baixo", "Selecionar"),
            ("Esquerda", "Retirar"),
            ("Direita", "Guardar"),
            ("Esc", "Voltar"),
        ]
        if g.area
        else [
            (controls.walking(), "Caminhar"),
            (controls.of("run"), "Correr"),
            ("F1 – F6", "Escolher parceiro"),
            ("1 – 0", "Golpes"),
            (controls.of("support"), "Suporte"),
            (controls.of("dodge"), "Esquivar"),
            (controls.of("auto"), "Auto-ataque"),
            (controls.of("target"), "Alternar alvo"),
            (controls.of("catch"), "Capturar"),
            (controls.of("bag"), "Mochila"),
            ("Tab", "Pokédex"),
            (controls.of("map"), "Mapa do Vale"),
            (controls.of("jobs"), "Contratos"),
            (controls.of("explore"), "Exploração"),
        ]
    )
    for i, (key, desc) in enumerate(rows):
        col, row = divmod(i, len(rows) // 2)
        x = 254 + 310 * col
        y = (166 + 36 * row) if not g.area else 169 + 40 * row
        card(s, x, y - 15, 94, 30, SLATE, 9)
        label(s, x + 47, y, key, 14, JADE, title=True)
        label(s, x + 109, y, desc, 16, PAPER, "midleft")
    button(
        s,
        g,
        346,
        418,
        200,
        46,
        "F8    Efeitos " + ("ligados" if g.effects else "desligados"),
    )
    button(s, g, 554, 418, 200, 46, "O    Configurações")
    button(s, g, 346, 484, 408, 54, "Esc    Voltar ao jogo", True)
    label(
        s,
        550,
        566,
        east.region(g)
        + ("" if not g.progress.path else "   •   Falha ao salvar" if g.progress.error else "   •   Progresso salvo"),
        15,
        MUTED,
    )


def bag_tab_rects():
    """Two tabs inside the Mochila panel: 0 = Itens, 1 = Pedras."""
    return [(0, p.Rect(804, 250, 128, 24)), (1, p.Rect(940, 250, 128, 24))]


def bag_ball_rects():
    """Five clickable Pokeball selector tiles inside the Mochila panel."""
    from vale.gameplay.capture import BALL_IDS
    return [(bid, p.Rect(804 + i * 54, 286, 48, 48)) for i, bid in enumerate(BALL_IDS)]


def bag_stone_rects():
    """Nine clickable elemental evolution stone tiles (3x3 grid) in Mochila -> Pedras."""
    from vale.gameplay.evolution import STONE_IDS
    return [
        (sid, p.Rect(804 + (i % 3) * 90, 284 + (i // 3) * 76, 84, 70))
        for i, sid in enumerate(STONE_IDS)
    ]


def bag_item_rects():
    """Clickable usable item rows (Poção, Éter, Fruta) inside Mochila -> Itens."""
    return [(idx, p.Rect(804, 362 + row_i * 40 - 17, 264, 34)) for row_i, idx in enumerate((1, 2, 3))]


def bag_shop_rect():
    """Clickable Poké Mart shortcut button inside the Mochila footer."""
    return p.Rect(956, 522, 112, 26)


def world(g, s, icon):
    if g.hidden:
        if g.paused and g.options is None:
            pause(g, s)
        return
    partybar(g, s)
    compass(g, s)
    berry_on = getattr(g, "berry_buff", False)
    chain_n = int(getattr(g, "catch_chain", 0))
    if not g.bag and not g.paused:
        if berry_on:
            chip(s, 298, 31, "Fruta: +20% cap.", "ff96a8")
        if chain_n > 0:
            chip(s, 298, 57 if berry_on else 31, f"Chain ×{chain_n}", GOLD)
    if not g.bag:
        card(
            s,
            920,
            202,
            112,
            34,
            SLATE if p.Rect(920, 200, 112, 40).collidepoint(g.cursor) else INK,
            16,
            223,
        )
        badge(s, 941, 219, 10)
        label(s, 955, 219, "Pokédex", 14, PAPER, "midleft", True)

    if not g.bag:
        battle_list(g, s)
    from vale.ui.gym import score
    score(g, s)
    sp_name, sp_lv, cur_hp, max_hp, sp_shiny, _ = g.target_info()
    is_boss = bool(hasattr(g, "spawns") and g.spawns.selected is not None and getattr(g.spawns.selected, "is_boss", False))
    engaged = g.active and cur_hp and not g.caught
    locked = (
        getattr(g, "target_locked", False) and cur_hp and not g.caught and not g.legacy
    )
    if engaged or locked:
        card(s, 378, 13, 344, 66, INK, 18, 243, "ff5e6c" if is_boss else None)
        symbol(s, "crosshair", 405, 35, 20, GOLD if is_boss else RED)
        lbl = f"{'Alfa ' if is_boss else ''}{sp_name.capitalize()}   /   Nv. {sp_lv}"
        label(s, 425, 34, lbl, 16 if is_boss else 17, "ff7c88" if is_boss else ("ffe680" if sp_shiny else PAPER), "midleft", True)
        label(s, 708, 35, f"{cur_hp} / {max_hp}", 14, PAPER, "midright")
        if sp_shiny:
            star(s, V(425 + face(17, True).size(lbl)[0] + 10, 34), 6, "ffe680")
        from vale.ui import pxg_hud
        pxg_hud.bar(s, 396, 51, 310, 14, cur_hp / max(1, max_hp), "danger")
        foe_eff = g.statuses.get("foe", g.t) if getattr(g, "tactical", False) else None
        if foe_eff is not None:
            chip(s, 550, 91, foe_eff.label, foe_eff.color)
        elif not engaged:
            chip(s, 550, 91, "Alvo travado   •   1 – 0 para atacar", GOLD)
    elif g.t < getattr(g,"region_until",2.6) or g.cursor.distance_to(V(1009, 91)) < 73:
        card(s, 443, 15, 214, 37, INK, 18, 225)
        symbol(s, "map-pin", 466, 33, 18, JADE)
        label(
            s,
            563,
            33,
            east.region(g),
            fit(east.region(g), 164, 17),
            PAPER,
            title=True,
        )
    if getattr(g, "tactical", False) and expanded(g) and not g.bag and not g.paused:
        dq = max(0.0, g.dodge_ready - g.t)
        chip(
            s,
            178,
            554,
            "Espaço    Esquiva" if dq <= 0 else f"Esquiva: {dq:.1f}s",
            JADE if dq <= 0 else MUTED,
        )
        chip(
            s,
            920,
            554,
            (
                "V    Auto-ataque ligado"
                if g.auto_attack
                else "V    Auto-ataque desligado"
            ),
            GOLD if g.auto_attack else MUTED,
        )
    tip = None
    if expanded(g) and not g.attempt and not g.bag:
        tip = hotbar(g, s, icon)
    elif not g.attempt and not g.bag:
        # Compact exploration tray.
        card(s, 429, 612, 242, 34, INK, 17, 213)
        symbol(s, "swords", 453, 629, 15, JADE)
        label(s, 526, 629, "Golpes   1 – 0", 14)
        symbol(s, "backpack", 605, 629, 18)
        symbol(s, "pause", 647, 629, 18)
    if not tip and g.growing is None:
        msg = ""
        if g.attempt:
            a = g.attempt
            card(s, 392, 522, 316, 48, INK, 18)
            badge(s, 421, 546, 14)
            if a.age < a.result:
                label(s, 448, 546, "Capturando...", 17, PAPER, "midleft", True)
                for j in range(3):
                    lit = j < len(a.rocks) and a.age >= a.rocks[j]
                    dot(s, GOLD if lit else EDGE, 624 + 24 * j, 546, 6)
            else:
                label(
                    s,
                    448,
                    546,
                    "Captura confirmada!" if a.success else "Escapou!",
                    18,
                    JADE if a.success else RED,
                    "midleft",
                    True,
                )
        elif not g.life and any(party.stats(g, k)[1] for k in party.roster(g)):
            msg = "P    Escolher outro parceiro"
        elif g.life and g.primary_respawn_at is not None and not g.legacy and (g.caught or not g.hp):
            if g.expire > g.t:
                msg = g.note
            elif g.t + 14 < g.primary_respawn_at:
                msg = "Explore a região   •   L   Contratos"
        elif g.tactical and not g.life and g.whiteout_age is None:
            msg = f"{g.progress.form.capitalize()} desmaiou     •     C   Achar um Centro"
        elif (g.caught or not g.hp or not g.life) and not g.tactical:
            msg = (
                f"{sp_name.capitalize()} capturado" if g.caught else "Fim do combate"
            ) + "     •     R   Reiniciar"
        elif g.expire > g.t:
            msg = g.note
        elif east.spot(g):
            msg = "Baú vazio" if g.progress.crystal_loot else "Enter    Abrir baú"
        elif getattr(g, "fishing", None) and g.fishing.phase == "bite":
            msg = controls.of("fish") + " / " + controls.of("dodge") + "    Puxar agora!"
        elif getattr(g, "fishing", None) and g.fishing.phase == "waiting":
            from vale.gameplay.fishing import BAITS, fishing_need
            b_cfg = BAITS.get(g.fishing.active_bait, BAITS["simple"])
            msg = f"Pescando ({b_cfg['short']})…   •   Aguarde o !"
        elif cur_hp * 100 <= max_hp * 30 and not g.duel:
            msg = f"E    Capturar {sp_name.capitalize()}"
        elif getattr(g, "fishing", None) and not g.legacy and not g.active:
            from vale.gameplay.fishing import BAITS, fishing_need, nearest_water
            if nearest_water(g.pos) is not None:
                lv = max(1, int(getattr(g.progress, "fishing_lv", 1)))
                xp = int(getattr(g.progress, "fishing_xp", 0))
                need = fishing_need(lv)
                bid = getattr(g.progress, "selected_bait", "simple")
                b_cfg = BAITS.get(bid, BAITS["simple"])
                b_qty = "∞" if bid == "simple" else str(g.progress.bait_count(bid))
                chip(s, 550, 108 if (engaged or locked) else 66, f"Pesca Nv.{lv} ({xp}/{need} XP)  •  {b_cfg['short']} ({b_qty})", "7ee6ff")
                msg = "K    Pescar   •   U    Trocar isca"
        if msg:
            toast(s, msg)
    if g.bag:
        from vale.gameplay.capture import BALL_SHORT, BALL_COLORS
        from vale.gameplay import evolution
        sheet(s, 786, 198, 300, 362)
        heading(s, 805, 203, "Mochila", "backpack")
        button(s, g, 1029, 205, 42, 38, "×")
        tab = getattr(g, "bag_tab", 0)
        total_stones = sum(g.progress.stones.values())
        tab_labels = ("Itens", f"Pedras ({total_stones})" if total_stones else "Pedras")
        for ti, trect in bag_tab_rects():
            sel = ti == tab
            hov = trect.collidepoint(g.cursor)
            card(s, trect.x, trect.y, trect.w, trect.h, JADE if sel else (EDGE if hov else SLATE), 8)
            label(s, trect.centerx, trect.centery, tab_labels[ti], 13, INK if sel else PAPER, title=sel)
        if tab == 0:
            sel_ball = getattr(g.progress, "selected_ball", "pokeball")
            for bid, rect in bag_ball_rects():
                qty = g.progress.ball_count(bid)
                active = bid == sel_ball
                hover = rect.collidepoint(g.cursor)
                _, spark_hex = BALL_COLORS[bid]
                card(
                    s,
                    rect.x,
                    rect.y,
                    rect.w,
                    rect.h,
                    SLATE if active or hover else BASE,
                    9,
                    255,
                    spark_hex if active else (JADE if hover else None),
                )
                im = p.transform.smoothscale(shell(0, bid), (25, 25))
                if qty <= 0:
                    im = im.copy()
                    im.set_alpha(95)
                s.blit(im, im.get_rect(center=(rect.centerx, rect.y + 17)))
                label(s, rect.centerx, rect.y + 38, BALL_SHORT[bid], 12, spark_hex if active else PAPER)
                chip(s, rect.right - 9, rect.y + 10, str(qty), GOLD if qty > 0 else MUTED)
            reg_indices = [idx for idx, it in enumerate(get_catalog().items) if it.get("category") != "ball"]
            from vale.gameplay import economy
            usable_map = dict(bag_item_rects())
            short_hints = {
                economy.POTION_IDX: "+HP",
                economy.ETHER_IDX: "zera recarga",
                economy.BERRY_IDX: "+20% captura",
            }
            berry_on = bool(getattr(g, "berry_buff", False))
            for row_i, idx in enumerate(reg_indices):
                y = 362 + row_i * 40
                qty = g.progress.pack[idx]
                u_rect = usable_map.get(idx)
                hov = bool(u_rect and u_rect.collidepoint(g.cursor))
                active_berry = idx == economy.BERRY_IDX and berry_on
                border = (
                    "ff96a8" if active_berry
                    else (JADE if (hov and qty > 0) else (EDGE if hov else None))
                )
                card(s, 804, y - 17, 264, 34, SLATE if (hov or row_i % 2 == 0) else BASE, 10, 255, border)
                icon(828, y, ICONS[idx])
                label(s, 854, y, ITEMS[idx], 16, PAPER if (qty > 0 or idx == economy.COIN_IDX) else MUTED, "midleft")
                if idx in short_hints:
                    hint_txt = "Ativa!" if active_berry else short_hints[idx]
                    hint_col = "ff96a8" if active_berry else (JADE if (hov and qty > 0) else MUTED)
                    label(s, 1018, y, hint_txt, 13, hint_col, "midright")
                label(s, 1054, y, qty, 16, GOLD if qty > 0 else MUTED, "midright", True)
            label(s, 808, 535, controls.of("ball") + "   Trocar bola", 13, MUTED, "midleft")
            sr = bag_shop_rect()
            s_hov = sr.collidepoint(g.cursor)
            card(s, sr.x, sr.y, sr.w, sr.h, GOLD if s_hov else EDGE, 8, 255, GOLD)
            label(s, sr.centerx, sr.centery, "Achar loja", 13, INK if s_hov else GOLD, title=True)
        else:
            cur_form = g.progress.form
            is_shiny = bool(g.progress.instance().shiny)
            for sid, rect in bag_stone_rects():
                cfg = evolution.STONES[sid]
                qty = g.progress.stone_count(sid)
                can_evo = (not is_shiny) and bool(evolution.stone_target(cur_form, sid))
                usable = can_evo and qty > 0
                hover = rect.collidepoint(g.cursor)
                border = JADE if usable else (cfg["color"] if hover else None)
                card(s, rect.x, rect.y, rect.w, rect.h, SLATE if usable or hover else BASE, 10, 255, border)
                ic = evolution.stone_icon(sid, 26)
                if qty <= 0:
                    ic = ic.copy()
                    ic.set_alpha(95)
                s.blit(ic, ic.get_rect(center=(rect.centerx, rect.y + 22)))
                label(s, rect.centerx, rect.y + 45, cfg["short"], 13, cfg["accent"] if qty > 0 else MUTED, title=usable)
                if usable:
                    label(s, rect.centerx, rect.y + 59, "Evoluir!", 12, JADE, title=True)
                elif can_evo:
                    label(s, rect.centerx, rect.y + 59, "Compatível", 12, GOLD)
                chip(s, rect.right - 10, rect.y + 11, str(qty), GOLD if qty > 0 else MUTED)
            hint = "Pokémon Shiny não evoluem" if is_shiny else "Clique numa pedra compatível"
            label(s, 936, 534, hint, 13, GOLD if is_shiny else MUTED)
    if g.paused and g.options is None:
        pause(g, s)


def depot(s, g, icon):
    shade(s)
    sheet(s, 169, 37, 762, 586)
    heading(s, 204, 60, "PC de Kaio", "monitor")
    from vale.world import village
    if g.tab == 0:
        for r, txt in (
            (village.SORT_BOX, "O    " + village.SORTS[g.pc_sort]),
            (village.FILTER_BOX, "F    " + village.FILTERS[g.pc_filter]),
        ):
            card(s, *r, EDGE if r.collidepoint(g.cursor) else BASE, 12, 255, EDGE)
            label(s, r.x + 14, r.centery, ("Ordem   " if r is village.SORT_BOX else "Mostrar   ") + txt[5:], 15, PAPER, "midleft")
            label(s, r.right - 14, r.centery, txt[0], 14, GOLD, "midright", True)
    button(s, g, 862, 60, 42, 38, "×")
    for j, name in enumerate(("Pokémon", "Itens")):
        button(s, g, 204 + j * 349, 118, 342, 47, name, g.tab == j)
    if g.tab == 0:
        for b in range(4):
            cnt = len(g.progress.box_uids(b))
            x = 204 + b * 116
            sel = g.box_index == b
            card(
                s,
                x,
                171,
                110,
                25,
                (
                    JADE
                    if sel
                    else (
                        EDGE
                        if p.Rect(x, 171, 110, 25).collidepoint(g.cursor)
                        else SLATE
                    )
                ),
                9,
            )
            label(
                s,
                x + 55,
                183,
                f"Box {b+1}   /   {cnt}",
                13,
                INK if sel else PAPER,
                title=sel,
            )
        all_items = village._depot_list(g)
        if not all_items:
            label(s, 550, 350, "Nenhum Pokémon neste filtro.   F   Mostrar outros", 16, MUTED)
        max_page = max(0, (len(all_items) - 1) // 5)
        if g.page > 0:
            button(s, g, 744, 171, 40, 25, "<")
        label(s, 820, 183, f"{g.page+1} / {max_page+1}", 14, MUTED)
        if g.page < max_page:
            button(s, g, 855, 171, 40, 25, ">")
        page_items = all_items[g.page * 5 : g.page * 5 + 5]
        label(s, 349, 204, f"{len(all_items)} Pokémon", 12, MUTED)
        label(s, 617, 204, "Equipe", 12, MUTED)
        label(s, 799, 204, f"Box {g.box_index+1}", 12, MUTED)
    else:
        all_items = list(ITEMS)
        max_page = max(0, (len(all_items) - 1) // 5)
        if g.page > 0:
            button(s, g, 744, 171, 40, 25, "<")
        label(s, 820, 183, f"{g.page+1} / {max_page+1}", 14, MUTED)
        if g.page < max_page:
            button(s, g, 855, 171, 40, 25, ">")
        for x, txt in [(349, "Item"), (617, "Mochila"), (799, "Depósito")]:
            label(s, x, 204, txt, 13, GOLD)
        page_items = all_items[g.page * 5 : g.page * 5 + 5]
    for i, key in enumerate(page_items):
        abs_i = g.page * 5 + i
        y = 238 + i * 57
        hover = p.Rect(203, y - 26, 693, 53).collidepoint(g.cursor)
        card(
            s,
            203,
            y - 26,
            693,
            53,
            SLATE if hover or abs_i == g.row else BASE,
            12,
            255,
            JADE if abs_i == g.row else None,
        )
        if g.tab:
            dot(s, SLATE, 241, y, 20)
            icon(241, y, ICONS[abs_i])
            a, b = g.progress.pack[abs_i], g.progress.vault[abs_i]
            name = key
            sub = ""
            is_shiny = False
        else:
            pr, hp, _ = party.stats(g, key)
            inst = g.progress.instance(key)
            im = party.portrait(pr.form, 'square', 46, inst.shiny)
            s.blit(im, im.get_rect(center=(244, y)))
            is_shiny = inst.shiny
            name = f"{pr.name()}   Nv. {pr.level}"
            species = f"{pr.form.capitalize()} • " if inst.nickname else ""
            sub = f"{species}{inst.nature} • Potencial {inst.iv_pct}%" + (
                " • Shiny" if is_shiny else ""
            )
            if key in g.progress.stored:
                slot_txt = f"Box {inst.box+1}"
                a, b = ("Retirar", slot_txt if inst.box == g.box_index else "Guardar")
            else:
                f_idx = party.roster(g).index(key) + 1 if key in party.roster(g) else 0
                a, b = (
                    "Em campo" if key == g.progress.key else f"Equipe F{f_idx}",
                    "Guardar",
                )
        label(
            s,
            285,
            y - (7 if sub else 0),
            name,
            16,
            "ffe680" if is_shiny else PAPER,
            "midleft",
        )
        if is_shiny:
            star(s, V(285 + face(16).size(name)[0] + 10, y - 7), 6, "ffe680")
        if sub:
            label(s, 285, y + 11, sub, 12, MUTED, "midleft")
        for x, v in [(617, a), (799, b)]:
            if v in ("Retirar", "Guardar"):
                button(s, g, x - 67, y - 19, 134, 38, v, abs_i == g.row)
            elif g.tab:
                hot = p.Rect(x - 67, y - 19, 134, 38).collidepoint(g.cursor)
                card(s, x - 67, y - 19, 134, 38, EDGE if hot else INK, 10)
                symbol(
                    s, "arrow-left" if x == 617 else "arrow-right", x - 40, y, 15, JADE
                )
                label(s, x + 8, y, v, 16, PAPER, title=True)
            else:
                label(s, x, y, v, 15, MUTED)
    if not g.tab:
        portraits = party.roster(g)
        label(
            s, 213, 515, f"Equipe ({len(portraits)}/6)", 14, GOLD, "midleft", title=True
        )
        for i, key in enumerate(portraits):
            im = p.transform.smoothscale_by(
                party.portrait(party.stats(g, key)[0].form), 0.50
            )
            s.blit(im, im.get_rect(center=(335 + i * 32, 515)))
        label(
            s,
            710,
            515,
            g.message if g.until > g.clock else "Q / E    Trocar Box",
            13,
            JADE,
        )
    else:
        label(
            s,
            550,
            513,
            (
                g.message
                if g.until > g.clock
                else "Clique na quantidade de destino para transferir uma unidade."
            ),
            14,
            JADE,
        )
    for name, r, t in village.ACTIONS:
        if g.tab == 0 or name not in ("sheet", "free"):
            button(s, g, *r, t)
    label(s, 550, 594, "Esc   Fechar", 14, MUTED)
    if g.freeing:
        pr, _, _ = party.stats(g, g.freeing)
        inst = g.progress.instance(g.freeing)
        shade(s, 120)
        sheet(s, 332, 196, 436, 262)
        im = party.portrait(pr.form, "square", 64, inst.shiny)
        s.blit(im, im.get_rect(center=(396, 256)))
        label(s, 446, 242, f"Soltar {pr.name()}?", fit(f"Soltar {pr.name()}?", 296, 24), PAPER, "midleft", True)
        label(s, 446, 272, f"Nv. {pr.level}   •   Potencial {inst.iv_pct}%", 15, GOLD if inst.shiny else MUTED, "midleft")
        label(s, 550, 322, "Ele volta para a natureza e não pode ser recuperado.", 15, PAPER)
        label(s, 550, 346, "Este é um Pokémon Shiny!" if inst.shiny else "O registro na Pokédex continua.", 14, GOLD if inst.shiny else JADE)
        button(s, g, *village.FREE_YES, "Enter    Soltar")
        button(s, g, *village.FREE_NO, "Esc    Ficar com ele", True)


def hall(g, s, here, icon):
    if g.menu == "depot":
        depot(s, g, icon)
    elif g.menu == "guide":
        shade(s)
        sheet(s, 227, 114, 646, 432)
        heading(s, 262, 146, "Guia da Praça de Pallet", "compass")
        for j, (a, b) in enumerate(
            [
                ("Balcão", "Recupere sua equipe com Lia."),
                ("Terminal direito", "Guarde Pokémon e itens (Boxes)."),
                ("Ponte ao sul", "Vá a leste até a cachoeira."),
                ("L   •   Contratos", "J   •   Objetivos") if g.progress.starter else ("F1 a F6", "Troque de parceiro na trilha."),
            ]
        ):
            card(s, 260, 218 + j * 52, 582, 46, SLATE if j % 2 == 0 else BASE, 10)
            label(s, 278, 241 + j * 52, a, 16, JADE, "midleft")
            label(s, 820, 241 + j * 52, b, 16, PAPER, "midright")
        button(s, g, 410, 452, 280, 52, "Enter   Fechar", True)
    elif g.menu or g.care is not None:
        sheet(s, 71, 429, 958, 215)
        card(s, 90, 447, 260, 178, "554059", 19)
        dot(s, "a55969", 220, 535, 86)
        im = portrait(301)
        s.blit(im, im.get_rect(midbottom=(220, 642)))
        symbol(s, "heart-pulse", 403, 468, 27, RED)
        label(s, 431, 467, "Enfermeira Lia", 26, PAPER, "midleft", True)
        line(s, EDGE, 388, 490, 983, 490)
        if g.care is not None:
            msg = (
                "Prontinho! Todos recuperados."
                if g.care >= 3.25
                else "Só um momento, Kaio. Vou cuidar deles."
            )
            team = party.roster(g)
            two_rows = len(team) > 3
            for i, key in enumerate(team):
                pr, hp, _ = party.stats(g, key)
                col_i = i % 3 if two_rows else i
                row_i = i // 3 if two_rows else 0
                x = 388 + 200 * col_i
                yy = (556 + 44 * row_i) if two_rows else 574
                label(s, x, yy, pr.form.capitalize(), 15, PAPER, "midleft")
                label(s, x + 173, yy, f"{hp}/{pr.max_hp}", 14, JADE, "midright")
                meter(s, x, yy + 16, 174, 6, hp / pr.max_hp, JADE if hp else RED)
                at = 0.95 + i * (1.95 / (len(team) - 1) if two_rows else 0.65)
                if g.care >= at:
                    symbol(s, "check", x + 184, yy + 1, 14, JADE)
        else:
            msg = {
                "delivery": "Obrigada pelo estojo, Kaio! Guarde este Éter." if not g.progress.error else "Recebi o estojo, mas houve uma falha ao salvar.",
                "talk": "Olá, Kaio! Quer que eu cuide dos seus Pokémon?",
                "done": "Toda a equipe está com a vida cheia. Boa viagem!",
                "healthy": "Seus Pokémon já estão com a vida cheia!",
            }[g.menu]
            button(
                s,
                g,
                388,
                559,
                288,
                54,
                "Enter    Curar equipe" if g.menu == "talk" else "Enter    Obrigado!",
                True,
            )
            if g.menu == "talk":
                button(s, g, 702, 559, 271, 54, "Esc    Agora não")
        label(s, 387, 521, msg, 20, PAPER, "midleft")
    else:
        card(s, 17, 16, 224, 44, INK, 22, 241)
        badge(s, 42, 38, 13)
        label(s, 144, 38, "Centro Pokémon", 18, PAPER, title=True)
        hints = {
            "guide": "Ler o guia",
            "mart": "Abrir Poké Mart",
            "talk": "Falar com Lia",
            "depot": "Abrir depósito",
        }
        toast(
            s,
            (
                g.message
                if g.until > g.clock
                else (
                    "Enter    " + hints[here]
                    if here
                    else "WASD    Aproxime-se do balcão ou dos terminais"
                )
            ),
            616,
        )
    if g.paused and g.options is None:
        pause(g, s)


def pause_click(g, q):
    if p.Rect(346, 418, 200, 46).collidepoint(q):
        g.action(p.K_F8)
    elif p.Rect(554, 418, 200, 46).collidepoint(q) and hasattr(g, "open_options"):
        g.open_options()
    elif p.Rect(346, 484, 408, 54).collidepoint(q):
        g.action(p.K_ESCAPE)


DEX = dex_table()


def dex_select(g, index):
    g.audio("dex" if g.dex is None else "page")
    g.dex = index % len(DEX)
    g.specimen = party.Motion(party.RIGS[tuple(DEX)[g.dex]], 2, seed=23)
    g.dex_time = 0
    g.dex_digits = ""
    g.dex_preview = None
    g.dex_field = None


def dex_key(g, k):
    if k in (p.K_TAB, p.K_ESCAPE):
        g.audio("dismiss")
        g.dex = None
        g.specimen = None
    elif k == p.K_x:
        from vale.gameplay import records
        mode = fs.animation(tuple(DEX)[g.dex])
        if mode and not records.hidden(g, tuple(DEX)[g.dex]):
            g.dex_field = None if g.dex_field else mode
            g.dex_preview = None
            g.audio("tick")
    elif p.K_0 <= k <= p.K_9:
        digits = (g.dex_digits if g.dex_time < 1.5 else "") + str(k-p.K_0)
        index = next((i for i, entry in enumerate(DEX.values()) if entry[0]==int(digits)),None)
        if index is not None:
            dex_select(g,index)
        g.dex_digits = digits if len(digits)<3 else ""
        g.dex_time = 0
    elif k in (p.K_PAGEUP, p.K_PAGEDOWN):
        dex_select(g,g.dex + (DEX_PAGE if k==p.K_PAGEDOWN else -DEX_PAGE))
    elif k in (p.K_LEFT, p.K_RIGHT):
        dex_select(g, g.dex + (1 if k == p.K_RIGHT else -1))
    elif k in (p.K_UP, p.K_DOWN):
        g.audio("tick")
        g.specimen.facing = (g.specimen.facing + (1 if k == p.K_UP else -1) * (2 if g.specimen.rig.cardinal else 1)) % 8


DEX_PAGE = 4


def dex_page(g):
    return (g.dex // DEX_PAGE) * DEX_PAGE


def silhouette(im):
    """Sombra de uma espécie ainda não vista."""
    im = im.copy()
    im.fill((0, 0, 0, 255), special_flags=p.BLEND_RGBA_MULT)
    im.fill((11, 20, 34, 0), special_flags=p.BLEND_RGBA_ADD)
    return im


def dex_owned(g):
    if g.progress.starter:
        return set(g.progress.caught)
    try:
        return {party.stats(g, k)[0].form for k in party.owned(g)}
    except Exception:
        return set()


def dex_click(g, q):
    from vale.gameplay import records
    unknown = records.hidden(g, tuple(DEX)[g.dex])
    for i,skill in enumerate(() if unknown else BOOKS[tuple(DEX)[g.dex]]):
        if skill.move.vfx and p.Rect(486+235*(i//5),289+37*(i%5),221,34).collidepoint(q):
            g.dex_field = None
            g.dex_preview = skill.move, g.dex_time
            g.audio(skill.move.sound)
            return
    if p.Rect(880, 78, 65, 42).collidepoint(q):
        dex_key(g, p.K_ESCAPE)
        return
    start = dex_page(g)
    for i in range(min(DEX_PAGE, len(DEX) - start)):
        if p.Rect(163 + 195 * i, 502, 186, 70).collidepoint(q):
            dex_select(g, start + i)
            return
    if len(DEX) > DEX_PAGE:
        if start > 0 and p.Rect(143, 519, 18, 36).collidepoint(q):
            dex_select(g, max(0, start - DEX_PAGE))
        elif start + DEX_PAGE < len(DEX) and p.Rect(941, 519, 18, 36).collidepoint(q):
            dex_select(g, min(len(DEX) - 1, start + DEX_PAGE))
    if p.Rect(153, 136, 310, 342).collidepoint(q):
        dex_key(g, p.K_UP)


@lru_cache(8)
def habitat(element):
    art = p.image.load(DIR / "vale.png").convert()
    view = art.subsurface(
        (437, 285, 620, 510) if element == "water" else (62, 298, 620, 510)
    )
    im = blank(310, 342)
    im.fill(C("e5f1f1"))
    im.blit(p.transform.smoothscale(view, (310, 255)), (0, 0))
    for y in range(168, 255):
        a = ((y - 168) / 87) ** 1.6
        wash = blank(310, 1)
        wash.fill((213, 237, 239, int(a * 255)))
        im.blit(wash, (0, y))
    im.blit(
        tile(310, 342, PAPER, 20, 255, None), (0, 0), special_flags=p.BLEND_RGBA_MULT
    )
    return im


def diorama(s, g, element):
    s.blit(habitat(element), (153, 136))
    t = g.dex_time
    for i in range(17):
        x = 175 + (i * 73 + 13 * sin(t + i)) % 265
        y = 198 + (i * 45 - t * 18) % 151
        star(
            s, V(x, y), 2.5 + 2 * sin(4 * t + i), PAPER if element == "water" else GOLD
        )
    for i in range(2):
        u = (0.7 * t + 0.5 * i) % 1
        rect = p.Rect(0, 0, 90 + 140 * u, 13 + 26 * u)
        rect.center = (308, 361)
        p.draw.ellipse(s, C("ffffff"), rect, 2)


def pokedex(g, s):
    shade(s)
    sheet(s, 117, 41, 866, 578)
    form = tuple(DEX)[g.dex]
    num, element, height, mass, bio, evo = DEX[form]
    start = dex_page(g)
    keys = tuple(DEX)
    from vale.gameplay import records
    owned = dex_owned(g)
    unknown = records.hidden(g, form)
    pages = (len(keys) + DEX_PAGE - 1) // DEX_PAGE
    heading(s, 155, 73, "Pokédex", "book-open")
    badge(s, 353, 95, 10)
    label(
        s,
        374,
        95,
        f"{len(owned & set(keys))} capturados   •   {len(g.progress.seen & set(keys))} vistos   •   {len(keys)} no total"
        if g.progress.starter
        else f"{len(owned & set(keys))} de {len(keys)} na coleção",
        15,
        JADE,
        "midleft",
    )
    label(s, 868, 95, "← →   ou número", 15, MUTED, "midright")
    button(s, g, 880, 78, 65, 42, "Esc")
    diorama(s, g, element)
    chip(s, 195, 166, f"#{num:03}")
    name, c = TYPES[element]
    card(s, 340, 151, 105, 32, INK, 16)
    label(s, 393, 167, "???" if unknown else name, 16, PAPER, title=True)
    if g.dex_field:
        im = fs.preview(g.dex_field, form, g.specimen.facing, g.dex_time)
    else:
        im = gallery(form, g.specimen.facing, 248, 185)
    if unknown:
        im = silhouette(im)
    shadow(s, 308, 365, round(im.get_width() * 0.41), 10)
    s.blit(
        im,
        im.get_rect(
            midbottom=(308, 370 - round(14 * sin(min(1, g.dex_time / 0.35) * m.pi)))
        ),
    )
    if g.dex_preview:
        move, stamp = g.dex_preview
        kanto.effect(s,move,(308,287),(g.dex_time-stamp)/.8,202)
    symbol(s, "rotate-cw", 232, 396, 17, INK)
    hint = "Clique para girar"
    if fs.animation(form) and not unknown:
        hint = "Girar   •   X  Animação" if not g.dex_field else "Girar   •   X  Voltar"
        if g.dex_field == "Teleport":
            hint = "Teleport   •   X  Voltar"
    label(s, 326, 395, hint, 15, INK)
    for x, key, v in [(230, "ALTURA", height), (385, "PESO", mass)]:
        label(s, x, 427, key, 11, "415773", title=True)
        label(s, x, 451, "???" if unknown else v, 19, INK, title=True)
    label(s, 490, 157, "???" if unknown else get_catalog().species[form]["name"], 34, PAPER, "midleft", True)
    if not unknown:chip(s,879,157,"Porte "+get_catalog().species[form]["size_class"],JADE)
    places = records.where(g, form)
    label(s, 490, 200, "Ainda não encontrado. Chegue perto de um para registrar." if unknown else bio, 16, PAPER, "midleft")
    from vale.gameplay import evolution
    if not unknown:
        label(s, 490, 223, evolution.evolution_hint(form), 14, JADE, "midleft")
    symbol(s, "map-pin", 497, 246, 14, GOLD)
    spots = ", ".join(places) if places else "Ainda não aparece nesta parte de Kanto"
    if unknown and places:
        spots = "Pista: " + places[0].split(" (")[0]
    spots = spots[0].upper() + spots[1:]
    label(s, 510, 246, spots, fit(spots, 440, 14, False), GOLD if places else MUTED, "midleft")
    if not unknown:
        label(s, 490, 272, "GOLPES", 14, MUTED, "midleft", True)
    from vale.gameplay.field import options
    field_moves = options(form)
    detail = None
    if unknown:
        field_moves = ()
        label(s, 717, 370, "Os golpes aparecem depois do primeiro encontro.", 16, MUTED)
    elif any(s.move.vfx for s in BOOKS[form]):
        label(s,940,269,"Clique em um golpe para ver o efeito",13,JADE,"midright")
    for i, skill in enumerate(() if unknown else BOOKS[form]):
        x = 490 + 235 * (i // 5)
        y = 306 + 37 * (i % 5)
        hot = p.Rect(x - 4, y - 17, 221, 34).collidepoint(g.cursor)
        if hot:
            card(s, x - 4, y - 17, 221, 34, SLATE, 8)
            detail = f"{skill.name}    /    {TYPES[skill.move.element][0]}      •      {skill.summary}      •      Alcance {skill.reach}      •      Recarga {skill.cooldown:g} s"
        s.blit(skill_art(skill.name, skill.move.element, 26), (x, y - 13))
        label(s, x + 35, y, skill.name, 13 if len(skill.name)>15 else 15, PAPER, "midleft")
        label(
            s,
            x + 212,
            y,
            "Nv. " + str(skill.level),
            13,
            GOLD if hot else MUTED,
            "midright",
        )
    for i, k in enumerate(keys[start : start + DEX_PAGE]):
        x = 163 + 195 * i
        idx = start + i
        active = idx == g.dex
        hot = p.Rect(x, 502, 186, 70).collidepoint(g.cursor)
        card(s, x, 502, 186, 70, GOLD if active else EDGE if hot else SLATE, 14)
        im = party.portrait(k, 'square', 48)
        far = records.hidden(g, k)
        if far:
            im = silhouette(gallery(k, 0, 50, 50))
        s.blit(im, im.get_rect(center=(x + 34, 537)))
        label(
            s, x + 68, 524, f"#{DEX[k][0]:03}", 13, INK if active else MUTED, "midleft"
        )
        label(
            s,
            x + 68,
            547,
            "???" if far else get_catalog().species[k]["name"],
            16,
            INK if active else PAPER,
            "midleft",
            True,
        )
        if k in owned:
            badge(s, x + 166, 521, 9)
        elif g.progress.starter and not far:
            symbol(s, "eye", x + 166, 521, 15, INK if active else MUTED)
    if pages > 1:
        for bx, txt, on in (
            (143, "chevron-left", start > 0),
            (941, "chevron-right", start + DEX_PAGE < len(keys)),
        ):
            if on:
                symbol(s, txt, bx + 9, 537, 19, GOLD)
    label(
        s,
        550,
        593,
        "Passe perto de selvagens para completar os vistos." if unknown else detail or ("Exploração    •    " + "    /    ".join(field_moves) if field_moves else "Passe o mouse sobre um golpe para ver os detalhes."),
        15,
        JADE if detail else MUTED,
    )


def field_panel(g, s):
    from vale.gameplay.field import ACTIONS, SPEED, action_cooldown, mount_speed, row

    f = g.field
    if f.menu:
        shade(s, 130)
        card(s, 242, 50, 616, 557, INK, 24, 248, EDGE)
        label(s, 270, 85, "Exploração", 26, PAPER, "midleft", True)
        label(
            s,
            830,
            85,
            g.progress.form.capitalize() + "   •   Nv. " + str(g.progress.level),
            18,
            JADE,
            "midright",
        )
        from vale.ui import pxg_hud
        for i, (key, info) in enumerate(ACTIONS.items()):
            r = row(i)
            why = f.error(key)
            valid = g.progress.form in info["species"]
            color = GOLD if not why else JADE if valid else MUTED
            card(s, *r, SLATE if r.collidepoint(g.cursor) else BASE, 10)
            label(s, 280, r.centery, str(i + 1), 16, color, title=True)
            art = pxg_hud.action_icon(key, 32, dimmed=not valid)
            if art is not None:
                s.blit(art, art.get_rect(center=(312, r.centery)))
            else:
                symbol(s, info["icon"], 312, r.centery, 21, color)
            label(s, 336, r.centery, key, 18, color, "midleft", True)
            badge_txt = ""
            if valid and not why:
                if key in SPEED:
                    badge_txt = f"{round(mount_speed(key, g.progress.form))} px/s"
                elif key == "Teleport":
                    badge_txt = f"{round(action_cooldown(key, g.progress.form))}s CD"
            hint_text = (why or info["hint"]) if valid else info["hint"]
            if not valid:
                symbol(s, "lock-keyhole", 816, r.centery, 15, MUTED)
            elif badge_txt:
                label(s, 826, r.centery, badge_txt, 13, GOLD, "midright", True)
            label(
                s,
                430,
                r.centery,
                hint_text,
                fit(hint_text, 300 if badge_txt else 366, 15, False),
                PAPER if valid else MUTED,
                "midleft",
            )
        label(
            s,
            550,
            582,
            "1 – 9   Usar     •     Cadeado   Espécie incompatível     •     X   Fechar",
            15,
            MUTED,
        )
    elif f.aim:
        p.draw.circle(s, C(JADE), g.pos - g.cam, 190, 2)
        p.draw.circle(s, C(GOLD), g.cursor, 13, 2)
        toast(s, "Blink    •    Clique no destino    /    Esc para cancelar")
    elif f.mode:
        from vale.ui import pxg_hud
        spd = round(mount_speed(f.mode, g.progress.form))
        txt = f"{f.mode}  {spd} px/s   •   X  Descer"
        tw = face(13).size(txt)[0] + 46
        card(s, 550 - tw // 2, 80, tw, 30, INK, 12, 232, EDGE)
        art = pxg_hud.action_icon(f.mode, 22)
        if art is not None:
            s.blit(art, art.get_rect(center=(550 - tw // 2 + 18, 95)))
        label(s, 550 + 11, 95, txt, 13, GOLD)
    elif not f.casting and not expanded(g) and not g.duel:
        chip(s, 550, 590, "X    Exploração", JADE)
