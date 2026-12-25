"""Interface do campo: equipe, alvo, minimapa, golpes, mochila e diálogos.

Coordenadas no espaço lógico de 1100 × 660. Desenho e clique usam os mesmos retângulos.
"""

from vale.gameplay.combat import *
from vale.engine.stage import shrink
from vale.gameplay.skills import BOOKS
from vale.actors.nurse import portrait as portrait_lia
from vale.gameplay import bodies, party, clinic
from vale.world import east
from vale.gameplay import flow
from vale.gameplay.capture import shell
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
    elif name in ("Confusion", "Psychic", "Hypnosis", "Rapid Spin", "Water Pulse", "Pulso d’Água"):
        pts = [
            (48 + 0.22 * j * cos(j * 0.115), 48 + 0.22 * j * sin(j * 0.115))
            for j in range(142)
        ]
        p.draw.lines(s, C(w), False, pts, 6)
        if name in ("Confusion", "Hypnosis"):
            dot(s, w, 48, 48, 9)
    elif name in ("Aqua Tail", "Megahorn"):
        poly([(17, 70), (39, 50), (51, 16), (57, 43), (78, 40), (52, 65)])
    elif name in ("Bubble", "Raio de Bolhas", "Rain Dance"):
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
    return shrink(s, (48, 48))


MOVE_SYMBOLS = {
    "Hydro Pump": "fast-forward",
    "Hydro Cannon": "target",
    "Jato d’Água": "droplet",
    "Protect": "shield",
    "Tackle": "move-right",
    "Skull Bash": "shield",
    "Rain Dance": "cloud-rain",
    "Rapid Spin": "tornado",
    "Confusion": "brain",
    "Psychic": "orbit",
    "Psybeam": "radar",
    "Zen Headbutt": "focus",
    "Stomp": "footprints",
    "Take Down": "biceps-flexed",
    "Megahorn": "cone",
    "Hypnosis": "eye",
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
    return shrink(im, (size, size))


def art_of(skill, n):
    """Arte do golpe sem a borda, para encostar na casa da barra."""
    return _art_of(skill.name, skill.move.element, n)


@lru_cache(200)
def _art_of(name, element, n):
    im = skill_art(name, element, 64)
    return shrink(im.subsurface((5, 5, 54, 54)), (n, n))


# ----- equipe ---------------------------------------------------------------
def team_rects(g):
    slot = 0
    for key in party.roster(g):
        if key == g.progress.key:
            yield key, p.Rect(14, 14, 196, 62)
        else:
            yield key, p.Rect(14, 80 + slot * 38, 140, 35)
            slot += 1


def partybar(g, s):
    from vale.gameplay import anomalies
    for i, (key, r) in enumerate(team_rects(g)):
        pr, hp, ready = party.stats(g, key)
        inst = g.progress.instance(key)
        active = key == g.progress.key
        over = r.collidepoint(g.cursor)
        k = hp / pr.max_hp
        glass(s, *r, 212 if over else 184, CYAN if active else None)
        if active:
            s.fill(C(CYAN), (r.x, r.y + 1, 3, r.h - 2))
        name = pr.name()
        an = anomalies.get_anomaly(getattr(inst, "variant", None))
        if an is not None and not inst.nickname:
            name = f"{name} {an.title}"
        c = an.color if an is not None else GOLD if inst.shiny else PAPER if hp else MUTED
        if active and g.mega:
            from vale.gameplay import mega
            name = inst.nickname or mega.name(g.mega.form)
        if active:
            card(s, 20, 19, 52, 52, "060c14", 0, 210, (94, 230, 255, 130))
            s.blit(portrait(g.body_form, 48, inst.shiny), (22, 21))
            card(s, 20, 56, 22, 14, INK, 0, 225, (94, 230, 255, 140))
            label(s, 31, 63, f"F{i+1}", 10, CYAN, "center", True)
            label(s, 79, 26, clip(name, 88, fit(name, 88, 15)), fit(name, 88, 15), c, "midleft", True)
            label(s, 203, 26, f"Nv.{pr.level}", 12, GOLD, "midright", True)
            meter(s, 79, 38, 124, 13, k, tint(k))
            label(s, 141, 44, f"{hp}/{pr.max_hp}", 11, PAPER, "center", True)
            meter(s, 79, 55, 124, 5, pr.xp / pr.need, BLUE)
        else:
            im = portrait(pr.form, 27, inst.shiny)
            if not hp:
                im = p.transform.grayscale(im)
            card(s, 18, r.y + 3, 29, 29, "060c14", 0, 190, HAIR)
            s.blit(im, (19, r.y + 4))
            card(s, 18, r.y + 3, 17, 11, INK, 0, 215)
            label(s, 26, r.y + 8, f"F{i+1}", 9, SOFT, "center", True)
            label(s, 52, r.y + 11, clip(name, 66, fit(name, 66, 13, False)), fit(name, 66, 13, False), c, "midleft")
            label(s, 148, r.y + 11, f"Nv.{pr.level}", 11, GOLD, "midright")
            meter(s, 52, r.y + 23, 96, 5, k, tint(k))
        if over and not g.paused:
            x, y = 218, 14
            sheet(s, x, y, 252, 122)
            label(s, x + 14, y + 20, name, fit(name, 160, 17), c, "midleft", True)
            label(s, x + 238, y + 20, f"F{i+1}   Nv. {pr.level}", 14, CYAN, "midright", True)
            label(s, x + 14, y + 44, f"Vida {hp}/{pr.max_hp}     Exp. {pr.xp}/{pr.need}", 14, SOFT, "midleft")
            label(s, x + 14, y + 65, f"{inst.nature}     Potencial {inst.iv_pct}%", 14, SOFT, "midleft")
            state = "Sem energia" if not hp else "Em campo" if active else "Pronto para entrar"
            label(s, x + 14, y + 86, state, 14, tint(k), "midleft")
            label(s, x + 14, y + 106, "Clique abre a ficha" if active else "Clique chama. Botão direito abre a ficha", 12, MUTED, "midleft")
    if g.swap_ready > g.t:
        chip(s, 88, max(r.bottom for _, r in team_rects(g)) + 16, f"Nova troca em {g.swap_ready-g.t:.1f} s")


def hover_actor(g, pt, actor):
    return actor.rig.contains(pt, g.pointer)


# ----- minimapa (Radar Circular Tactical Glass) -----------------------------
@lru_cache(1)
def chart():
    return p.image.load(map_path("sectors/chart.png")).convert()


@lru_cache(4)
def _radar_mask(d):
    m = blank(d, d)
    p.draw.circle(m, (255, 255, 255, 255), (d // 2, d // 2), d // 2 - 1)
    return m


@lru_cache(4)
def _radar_ring(d):
    im = blank(d, d)
    r = d // 2
    # Subtle tactical radar crosshair & concentric range ring
    p.draw.circle(im, (145, 220, 255, 34), (r, r), r // 2, 1)
    p.draw.line(im, (145, 220, 255, 26), (r, 6), (r, d - 6), 1)
    p.draw.line(im, (145, 220, 255, 26), (6, r), (d - 6, r), 1)
    # Outer glass ring
    p.draw.circle(im, (10, 18, 28, 220), (r, r), r - 1, 3)
    p.draw.circle(im, (130, 222, 255, 165), (r, r), r - 1, 1)
    p.draw.circle(im, (220, 245, 255, 55), (r, r), r - 3, 1)
    return im


COMPASS = p.Rect(936, 14, 150, 168)
VIEW = p.Rect(936, 14, 150, 130)


def compass(g, s):
    from vale.world import vale
    from vale.world.cities import nearest
    from vale.world.sectors import LAYERS

    here = vale.here(g.pos)
    d = 124
    rad = d // 2
    radar = blank(d, d)
    radar.fill((12, 25, 38, 235))
    c_pt = V(rad, rad)
    if here:
        radar.blit(vale.world().chart(), c_pt - (g.pos - vale.ORIGIN) * .1875 - V(306, 906))
    else:
        radar.blit(chart(), c_pt - (g.pos - V(LAYERS["surface"]["origin"])) * .2)
    city = nearest(g.pos)
    marks = [(V(city.center), JADE, True), (east.DOOR, GOLD, False), (V(-1155, -396), GOLD, False), (V(city.market), BLUE, False)]
    if here:
        _, center, shop = vale.nearest(g.pos)
        marks = [(vale.door(center), JADE, True), (vale.door(shop), BLUE, False)]
    if not g.caught and g.hp:
        marks.append((g.foe, RED, False))
    if hasattr(g, "spawns"):
        for _, pos, sp in g.spawns.visible(g, 460):
            col = "8ef5ff" if getattr(sp, "variant", None) else "ffe680" if sp.shiny else RED
            marks.append((pos, col, False))
    if g.net:
        mates = g.net.ties.mates
        marks += [(q.pos, "d79bff", False) for q in g.net.visible() if q.name not in mates]
        marks += [(m.pos, "8fdc98", None) for m in mates.values() if m.uid and m.pos and not m.room]
    for pos, c, keep in marks:
        delta = (pos - g.pos) * (.1875 if here else .2)
        if keep or keep is None:
            if delta.length() > rad - 9:
                delta.scale_to_length(rad - 9)
        x, y = map(round, c_pt + delta)
        if keep:
            badge(radar, x, y, 6)
        else:
            dot(radar, "040810", x, y, 4)
            dot(radar, c, x, y, 3)
    # Player chevron dot in bright cyan-white
    dot(radar, "040810", rad, rad, 5)
    dot(radar, CYAN, rad, rad, 4)
    dot(radar, PAPER, rad, rad, 2)
    # Mask radar into crisp circle + overlay glass bezel
    radar.blit(_radar_mask(d), (0, 0), special_flags=p.BLEND_RGBA_MULT)
    radar.blit(_radar_ring(d), (0, 0))
    s.blit(radar, (COMPASS.centerx - rad, COMPASS.y + 2))
    # Sleek Tactical Glass location + time/weather pill cleanly below the radar
    glass(s, 936, 144, 150, 38, 196, CYAN)
    place = east.region(g)
    label(s, 944, 154, place, fit(place, 134, 13), PAPER, "midleft", True)
    minute = int(g.hour * 60)
    wet = g.weather.rain >= .32
    symbol(s, "rain" if wet else "sun" if 6 <= g.hour < 19 else "moon", 952, 171, 15, CYAN if wet else PAPER)
    label(s, 965, 171, f"{minute//60:02d}:{minute%60:02d}", 12, SOFT, "midleft")
    label(s, 1078, 171, "Água +25%" if wet else g.weather.name, 12, CYAN if wet else MUTED, "midright")


# ----- barra de golpes ------------------------------------------------------
SLOT = 46
BAR_X = 205
BAR_Y = 602
FEWEST = 3          # a barra não fica menor que isto
ACTIONS = ("catch", "potion", "follow")


def places(g):
    """Quantas casas de golpe a barra tem: só as do Pokémon em campo."""
    return max(FEWEST, min(10, len(g.book)))


def bar_x(n=10):
    """Começo da barra, que fica centrada com qualquer número de golpes."""
    return BAR_X + (10 - n) * 24


def move_rect(index, n=10):
    """Casa -1 é o suporte, 0 a 9 são os golpes. `n` é o número de casas da barra."""
    return p.Rect(bar_x(n) + (index + 1) * 48 + (8 if index >= 0 else 0), BAR_Y, SLOT, SLOT)


def action_rect(index, n=10):
    return p.Rect(bar_x(n) + (n + 1) * 48 + 20 + index * 48, BAR_Y, SLOT, SLOT)


def mega_rect(n=10):
    return p.Rect(bar_x(n) - 56, BAR_Y, SLOT, SLOT)


def dodge_rect(n=10):
    return p.Rect(bar_x(n), 576, 130, 22)


def auto_rect(n=10):
    return p.Rect(action_rect(2, n).right - 192, 576, 190, 22)


TRAY = (("bag", "bag", "I", "Mochila"), ("dex", "pokedex", "Tab", "Pokédex"),
        ("map", "map", "M", "Mapa"), ("goals", "goals", "J", "Objetivos"), ("jobs", "jobs", "L", "Contratos"),
        ("field", "boot", "X", "Exploração"), ("sheet", "cap", "Y", "Ficha"), ("menu", "gear", "Esc", "Menu"))
TRAY_KEYS = dict(bag=p.K_i, dex=p.K_TAB, map=p.K_m, goals=p.K_j, jobs=p.K_l, field=p.K_x, sheet=p.K_y, menu=p.K_ESCAPE)


TRAY_BOX = p.Rect(936, 568, 150, 78)


def tray_rect(name):
    i = next(i for i, q in enumerate(TRAY) if q[0] == name)
    return p.Rect(TRAY_BOX.x + 4 + 36 * (i % 4), TRAY_BOX.y + 4 + 36 * (i // 4), 34, 34)


def corner(s, r, txt, c=PAPER):
    """Tecla no canto da casa em micro-keycap de PC."""
    t = str(txt)
    kw = max(14, width(t, 10, True) + 6)
    card(s, r.x + 2, r.y + 2, kw, 13, "050b14", 0, 215, (145, 220, 255, 70))
    label(s, r.x + 2 + kw // 2, r.y + 8, t, 10, c, "center", True)


def tray(g, s):
    """Atalhos das janelas, no canto inferior direito em Tactical Glass."""
    glass(s, *TRAY_BOX, 182, CYAN)
    tip = None
    for name, icon, k, title in TRAY:
        r = tray_rect(name)
        over = r.collidepoint(g.cursor)
        card(s, *r, "16293d" if over else "08111d", 0, 175 if over else 115, (94, 230, 255, 165) if over else (145, 220, 255, 36))
        symbol(s, icon, r.centerx + 1, r.centery + 3, 22, CYAN if over else PAPER)
        k = controls.localize(k + "    ").strip() if len(k) == 1 else k
        label(s, r.x + 3, r.y + 6, k, 10, CYAN if over else SOFT, "midleft", True)
        if over:
            tip = r, title
    if tip:
        w = width(tip[1], 13) + 16
        chip(s, TRAY_BOX.x - 6 - w // 2, tip[0].centery, tip[1])


def versus(g):
    """Espécie do alvo em luta ou travado, para comparar os tipos na barra."""
    if g.tactical and g.hp and not g.caught and (g.active or g.target_locked) and not g.herd.selected:
        return g.target_info()[0]


def verdict(s, x, y, mult):
    """Selo do golpe: seta verde para forte, laranja para fraco e X para sem efeito."""
    c = GREEN if mult > 1 else "f0934a" if mult else "9aa0a8"
    dot(s, INK, x, y, 9)
    dot(s, c, x, y, 7)
    if not mult:
        for d in (-1, 1):
            p.draw.line(s, C(INK), (x - 3, y - 3 * d), (x + 3, y + 3 * d), 2)
        return
    up = -1 if mult > 1 else 1
    rows = (-3, 1) if mult >= 4 or mult <= .25 else (-1,)
    for dy in rows:
        p.draw.lines(s, C(INK), False, [(x - 4, y + dy + 1 - 2 * up), (x, y + dy + 1 + 2 * up), (x + 4, y + dy + 1 - 2 * up)], 2)


def support_skill(g):
    form = g.progress.form
    if form == "stantler":
        return "Hypnosis", "psychic", 14, "O alvo dorme por 3,5 s. Intimidate reduz o dano recebido em 20%."
    if form == "bulbasaur":
        return "Synthesis", "grass", 30, "Recupera 30% da vida."
    if form in ("squirtle", "wartortle", "blastoise"):
        return "Rain Dance", "water", 45, "Chuva deixa a água 25% mais forte. Torrent ajuda com pouca vida."
    return "Protect", "normal", 20, "Reduz pela metade o dano recebido por 4 s."


def mega_button(g, s):
    """Casa da Mega Evolução. Só aparece para quem carrega a pedra certa."""
    from vale.gameplay import mega, rules
    from vale.ui.gear_icons import icon as gear_icon
    form = mega.stone(g)
    if not form:
        return
    r = mega_rect(places(g))
    box(s, *r, 200)
    im = gear_icon(g.progress.instance().held, 38)
    s.blit(im, im.get_rect(center=r.center))
    wait = g.mega_ready - g.t
    if g.mega:
        left = max(0, g.mega.until - g.t)
        p.draw.rect(s, C(GOLD), r, 2)
        meter(s, r.x + 3, r.bottom - 7, r.w - 6, 5, left / rules.MEGA_TIME, GOLD)
        label(s, r.centerx, r.centery, round(left), 17, title=True)
    elif wait > 0:
        cooling(s, r, min(wait, rules.MEGA_REST), rules.MEGA_REST)
    elif g.active:
        p.draw.rect(s, C(GOLD), r, 1)
    corner(s, r, controls.of("mega"))
    if r.collidepoint(g.cursor):
        p.draw.rect(s, C(GOLD), r, 2)
        return r, mega.name(form), None, "30 s em luta     Recarga 90 s", " / ".join(TYPES[k][0] for k in get_catalog().megas[form]["types"])


def cooling(s, r, wait, cd):
    """Escurece a casa de baixo para cima e mostra os segundos."""
    h = max(1, min(r.h - 4, round((r.h - 4) * wait / cd)))
    card(s, r.x + 2, r.bottom - 2 - h, r.w - 4, h, "000000", 0, 175)
    label(s, r.centerx, r.centery + 2, f"{wait:.1f}" if wait < 10 else round(wait), 17, title=True)


def hotbar(g, s, icon):
    from vale.gameplay import economy
    from vale.gameplay.capture import BALL_CATCH_RATE, BALL_NAMES

    from vale.ui import evolve
    foe = versus(g)
    g.preview = None
    tip = None
    n = places(g)
    opened = evolve.fresh_moves(g)
    # Unified Tactical Frosted Glass PC Action Bar dock behind all skill & quick slots
    left_r = move_rect(-1, n)
    right_r = action_rect(2, n)
    dock_r = p.Rect(left_r.x - 6, left_r.y - 5, right_r.right - left_r.x + 12, SLOT + 10)
    glass(s, *dock_r, 178, CYAN)
    # Subtle vertical divider between skills and quick items
    sep_x = action_rect(0, n).x - 10
    s.fill((145, 220, 255, 58), (sep_x, dock_r.y + 7, 1, dock_r.h - 14))
    for i in range(-1, min(10, len(g.book))):
        r = move_rect(i, n)
        card(s, *r, "070e18", 0, 175, (145, 220, 255, 52))
        locked, mult, skill = False, None, None
        if i < 0:
            name, elem, cd, info = support_skill(g)
            wait, facts = g.support_ready - g.t, f"Suporte     Recarga {cd} s"
            im = _art_of(name, elem, 42)
        else:
            skill = g.book[i]
            name, elem, cd, info = skill.name, skill.move.element, skill.cooldown, ""
            locked, wait = g.progress.level < skill.level, g.ready_in(skill)
            power = f"Dano {skill.move.power}     " if skill.move.power else ""
            facts = f"{power}Alcance {skill.reach}     Recarga {cd:g} s".replace(".", ",")
            info = "Acerta vários alvos em área." if reach_of(skill.move) else "Acerta um alvo."
            im = art_of(skill, 42)
            mult = matchup(skill.move, foe) if foe and not locked else None
        over = r.collidepoint(g.cursor)
        if locked:
            im = p.transform.grayscale(im)
            im.set_alpha(95)
        s.blit(im, (r.x + 2, r.y + 2))
        if locked:
            symbol(s, "lock", r.centerx + 1, r.centery - 2, 20)
            label(s, r.centerx, r.bottom - 8, f"Nv. {skill.level}", 11, title=True)
        elif wait > 0:
            cooling(s, r, wait, cd)
        busy = skill and flow.flying(g, skill.move)
        if i in opened:     # golpe recém-aprendido
            beat = .5 + .5 * sin(g.t * 7)
            p.draw.rect(s, C(GOLD), r.inflate(2 + 4 * beat, 2 + 4 * beat), 2)
            card(s, r.x + 2, r.bottom - 15, r.w - 4, 13, INK, 0, 215)
            label(s, r.centerx, r.bottom - 9, "Novo", 12, GOLD, title=True)
        if busy:        # o golpe no ar acende a própria casa
            from vale.engine import strikes
            light, tone, _ = strikes.ink(elem)
            s.fill([c // 4 for c in tone], r, p.BLEND_RGB_ADD)
            p.draw.rect(s, tone, r.inflate(2, 2), 3)
            p.draw.rect(s, light, r, 1)
        if over:
            p.draw.rect(s, C(CYAN), r, 2)
        if not locked:
            corner(s, r, controls.of("support") if i < 0 else (i + 1) % 10, CYAN if over else PAPER)
        if mult is not None and mult != 1:
            verdict(s, r.right - 9, r.y + 9, mult)
        if over:
            if skill and not locked:
                g.preview = skill.move
            if mult is not None and mult != 1:
                word = "Sem efeito em" if not mult else "Forte contra" if mult > 1 else "Fraco contra"
                info = f"{word} {foe.capitalize()}" + (f"  ×{mult:g}. " if mult else ". ") + info
            if locked:
                info = f"Aprende no nível {skill.level}."
            tip = r, name, elem, facts, info
    tip = mega_button(g, s) or tip
    ball = getattr(g.progress, "selected_ball", "pokeball")
    rate = BALL_CATCH_RATE.get(ball, 1.0)
    about = {
        "catch": (BALL_NAMES.get(ball, "Pokébola"), f"Usos {g.balls}     {controls.of('ball')} troca a Pokébola",
                  "Captura garantida." if ball == "masterball" else "Shiny: a chance cai para menos de um décimo, em até cinco Pokébolas." if g.target_info()[4]
                  else f"Chance ×{rate:g}. Derrote o selvagem e lance no corpo.".replace(".", ",", rate % 1 > 0)),
        "potion": ("Poção", f"Usos {g.progress.pack[economy.POTION_IDX]}", "Recupera a vida do parceiro em campo."),
        "follow": ("Chamar ou parar", "Ordem", "O parceiro fica onde está, ou volta a seguir Kaio. Botão direito manda ele ir até um ponto."),
    }
    for i, name in enumerate(ACTIONS):
        r = action_rect(i, n)
        over = r.collidepoint(g.cursor)
        card(s, *r, "070e18", 0, 175, (145, 220, 255, 52))
        cx, cy = r.centerx, r.centery + 2
        if name == "catch":
            im = shrink(shell(0, ball), (30, 30))
            im.set_alpha(255 if g.balls else 90)
            s.blit(im, im.get_rect(center=(cx, cy)))
            label(s, r.right - 4, r.bottom - 9, g.balls, 12, PAPER if g.balls else RED, "midright", True)
        elif name == "potion":
            icon(cx, cy, ICONS[economy.POTION_IDX])
            left = g.progress.pack[economy.POTION_IDX]
            label(s, r.right - 4, r.bottom - 9, left, 12, PAPER if left else RED, "midright", True)
        else:
            symbol(s, "cap", cx, cy, 26)
        corner(s, r, controls.of(name), CYAN if over else PAPER)
        if over:
            p.draw.rect(s, C(CYAN), r, 2)
            title, facts, info = about[name]
            tip = r, title, None, facts, info
    if g.bag or g.paused or g.attempt or g.growing is not None or not tip:
        return None
    r, name, elem, facts, info = tip
    w = max(260, width(info, 13) + 26, width(facts, 14) + 26, width(name, 17, True) + 110)
    x = max(8, min(1092 - w, r.centerx - w // 2))
    glass(s, x, 510, w, 76, 236, CYAN)
    label(s, x + 12, 526, name, 16, PAPER, "midleft", True)
    if elem:
        kind(s, x + w - 12, 526, elem, anchor="midright")
    label(s, x + 12, 548, facts, 13, SOFT, "midleft")
    label(s, x + 12, 569, info, 12, GREEN if "Forte" in info else "f0934a" if "Fraco" in info or "Sem efeito" in info else MUTED, "midleft")
    return tip


# ----- lista de batalha -----------------------------------------------------
BL_X, BL_Y, BL_W, BL_PITCH = 936, 188, 150, 31
BATTLE_TOGGLE = p.Rect(BL_X, BL_Y, BL_W, 24)


def battle_button(g):
    return BATTLE_TOGGLE


def battle_rows(g):
    """Linhas da lista (retângulo, dados), usadas pelo desenho e pelo clique."""
    if getattr(g, "legacy", False) or not hasattr(g, "spawns") or g.area or g.folded:
        return []
    return [
        (p.Rect(BL_X, BL_Y + 24 + BL_PITCH * i, BL_W, BL_PITCH), e)
        for i, e in enumerate(g.spawns.targets(g))
    ]


def battle_list(g, s):
    if getattr(g, "legacy", False):
        return
    rows = battle_rows(g)
    empty = not g.folded and not rows
    glass(s, BL_X, BL_Y, BL_W, 24 + BL_PITCH * len(rows) + 26 * empty, 178, CYAN if not g.folded else None)
    if empty:
        label(s, BL_X + 8, BL_Y + 35, "Ninguém por perto", 12, MUTED, "midleft")
    if BATTLE_TOGGLE.collidepoint(g.cursor):
        card(s, *BATTLE_TOGGLE, CYAN, 0, 28)
    label(s, BL_X + 8, BL_Y + 12, ("> " if g.folded else "v ") + "Batalha", 12, PAPER if not g.folded else SOFT, "midleft", True)
    label(s, BL_X + BL_W - 8, BL_Y + 12, controls.of("list"), 12, CYAN, "midright", True)
    for r, e in rows:
        locked = e["selected"] and (getattr(g, "target_locked", False) or g.active)
        boss = bool(e.get("boss"))
        if locked:
            card(s, r.x + 1, r.y, r.w - 2, r.h, RED, 0, 60)
            s.fill(C(RED), (r.x + 1, r.y, 2, r.h))
        elif r.collidepoint(g.cursor):
            card(s, r.x + 1, r.y, r.w - 2, r.h, CYAN, 0, 26)
        s.blit(portrait(e["species"], 25, bool(e["shiny"])), (r.x + 7, r.y + 3))
        name = e["species"].capitalize()
        c = "ff8f86" if boss else "ffe680" if e["shiny"] else PAPER
        label(s, r.x + 39, r.y + 10, name, fit(name, 78, 13, False), c, "midleft", boss)
        label(s, r.right - 7, r.y + 10, f"Nv.{e['level']}", 11, GOLD, "midright")
        k = e["hp"] / max(1, e["max_hp"])
        busy = e.get("engaged") or locked
        meter(s, r.x + 39, r.y + 21, r.w - (62 if e["aggro"] or busy else 46), 5, k, RED if busy else tint(k))
        if busy or e["aggro"]:
            gem(s, r.right - 12, r.y + 23, 3, RED if busy else "ffb347")


def bar_rect(g):
    """Área da barra de golpes, com a casa da Mega e as linhas de Esquivar e Auto-ataque."""
    n = places(g)
    x = bar_x(n) - 62
    return p.Rect(x, 572, action_rect(2, n).right + 6 - x, 88)


def hud_rects(g):
    """Áreas ocupadas pelos painéis fixos, onde as etiquetas do mundo somem."""
    rows = 0 if g.bag else len(battle_rows(g))
    from vale.ui import people
    out = [r for _, r in people.rects(g)] + [
        p.Rect(14, 14, 196, max((r.bottom for _, r in team_rects(g)), default=14) - 14),
        p.Rect(930, 8, 164, 206 + BL_PITCH * rows),
        bar_rect(g),
    ]
    # No alto só há painel com alvo travado, em duelo ou com o nome do lugar à vista.
    hp = g.target_info()[2]
    if g.duel or hp and (g.active or getattr(g, "target_locked", False)) or getattr(g, "region_until", 2.6) > g.t:
        out.append(p.Rect(405, 8, 290, 76))
    if people.visible(g):
        out.append(people.PROMPT)
    from vale.ui import dock
    if g.bag:
        out.append(BAG)
    else:
        out += dock.rects(g)
        out.append(TRAY_BOX)
    from vale.ui import evolve, trophy, tutorial
    out += [r for r in (evolve.card_rect(g), trophy.card_rect(g)) if r]
    if g.tactical and tutorial.visible(g) and tutorial.tutorial.lines(g):
        out.append(tutorial.RECT)
    return out


def lock_reticle(s, pt, t, rx=46, ry=15, c="ff4d5e"):
    """Marcador discreto do alvo, no chão, embaixo dele."""
    from vale.engine import strikes
    strikes.stain(s, pt, rx + 4, ry + 3, (255, 70, 84), 60)
    # Duas curvas finas, uma de cada lado, que respiram devagar.
    n = 1 + .05 * sin(t * 3.2)
    for turn in (0, m.pi):
        pts = [V(pt.x + rx * n * cos(a), pt.y + ry * n * sin(a)) for a in (turn - .8 + i * .1 for i in range(17))]
        strikes.ribbon(s, pts, [.3 + 1.5 * sin(m.pi * i / 16) for i in range(17)], C(c))


def post(s, pt, t, there):
    """Ponto para onde o parceiro foi mandado. Parado nele, vira a marca do posto."""
    from vale.engine import strikes
    n = 1 + .06 * sin(t * 4)
    strikes.ring(s, pt, (22 if there else 16) * n, (255, 222, 122), 1.8 if there else 2.6)
    if not there:
        k = (t * 1.6) % 1
        strikes.ring(s, pt, 10 + 24 * k, (255, 240, 190), 2.4 * (1 - k))


# ----- mochila --------------------------------------------------------------
BAG = p.Rect(496, 186, 590, 424)
BAG_CLOSE = p.Rect(1046, 192, 34, 32)
BAG_TABS = ("Itens", "Pedras", "Equipar", "Ovos")


def bag_tab_rects():
    return [(i, p.Rect(BAG.x + 1, BAG.y + 50 + 38 * i, 122, 36)) for i in range(len(BAG_TABS))]


def bag_cell(i):
    return p.Rect(BAG.x + 140 + 54 * (i % 5), BAG.y + 78 + 54 * (i // 5), 50, 50)


def bag_ball_rects():
    from vale.gameplay.capture import BALL_IDS
    return [(bid, bag_cell(i)) for i, bid in enumerate(BALL_IDS)]


def bag_item_rects():
    """Itens que o parceiro usa na hora: Poção, Éter e Fruta."""
    return [(idx, bag_cell(10 + i)) for i, idx in enumerate((1, 2, 3))]


def bag_bait_rects():
    from vale.gameplay.fishing import BAITS
    return [(bid, bag_cell(20 + i)) for i, bid in enumerate(BAITS)]


def bag_stone_rects():
    from vale.gameplay.evolution import STONE_IDS
    return [(sid, bag_cell(i)) for i, sid in enumerate(STONE_IDS)]


def bag_gear(g):
    """Itens equipáveis: o do parceiro primeiro, depois os da mochila. (item, quantidade, casa)"""
    from vale.gameplay import gear
    held = g.progress.instance().held
    have = dict(gear.owned(g.progress))
    names = ([held] if held else []) + [k for k in have if k != held]
    return [(k, have.get(k, 0) + (k == held), bag_cell(i)) for i, k in enumerate(names)]


def bag_shop_rect():
    return p.Rect(BAG.x + 12, BAG.bottom - 44, 100, 30)


def cell(s, r, im, qty, on=False, over=False, strong=PAPER):
    """Casa quadrada de item com a quantidade no canto."""
    focus.mark(r)
    card(s, *r, "000000", 0, 120, HAIR)
    if im is not None:
        if qty == 0:
            im = im.copy()
            im.set_alpha(85)
        s.blit(im, im.get_rect(center=(r.centerx, r.centery - 2)))
    if qty is not None:
        label(s, r.right - 4, r.bottom - 9, qty, 13, strong if qty else MUTED, "midright", True)
    if on or over:
        p.draw.rect(s, C(GOLD if on else PAPER), r, 2 if on else 1)


@lru_cache(40)
def item_art(index, size=34):
    """Ícone pintado do item numa superfície própria."""
    if index >= 100:
        from vale.ui.gear_icons import by_index
        return by_index(index, size)
    from vale import game
    im = blank(44, 44)
    old, game.get_ui = game.get_ui, lambda: im
    try:
        game.icon(22, 22, index)
    finally:
        game.get_ui = old
    return shrink(im, (round(44 * size / 34),) * 2)


def bag(g, s):
    from vale.gameplay import economy, evolution, fishing
    from vale.gameplay.capture import BALL_CATCH_RATE, BALL_NAMES

    pr = g.progress
    focus.begin()
    sheet(s, *BAG)
    x, y = BAG.topleft
    heading(s, x + 14, y + 4, "Mochila", "bag")
    label(s, BAG_CLOSE.x - 14, y + 24, f"{economy.coins(pr)} moedas", 15, GOLD, "midright", True)
    button(s, g, *BAG_CLOSE, "×")
    rule(s, x + 1, y + 46, BAG.w - 2)
    rule(s, x + 124, y + 47, h=BAG.h - 48)
    rule(s, x + 424, y + 47, h=BAG.h - 48)
    tab_now = getattr(g, "bag_tab", 0)
    for i, r in bag_tab_rects():
        on, over = i == tab_now, r.collidepoint(g.cursor)
        hot(s, r, on, over)
        label(s, r.x + 18, r.centery, BAG_TABS[i], 16, PAPER if on or over else MUTED, "midleft", on)
        if n := (0, sum(pr.stones.values()), len(bag_gear(g)), len(pr.eggs))[i]:
            label(s, r.right - 12, r.centery, n, 14, GOLD, "midright")
    r = bag_shop_rect()
    button(s, g, *r, "Achar loja")
    info = None
    if tab_now == 0:
        for top, title, k in ((0, "Pokébolas", controls.of("ball")), (10, "Uso rápido", None), (20, "Iscas", controls.of("bait"))):
            q = bag_cell(top)
            label(s, q.x, q.y - 14, title, 14, MUTED, "midleft")
            if k:
                caption(s, bag_cell(4).right, q.y - 14, f"{k}    Trocar", 13, MUTED, "midright")
        picked = getattr(pr, "selected_ball", "pokeball")
        for bid, r in bag_ball_rects():
            over, n = r.collidepoint(g.cursor), pr.ball_count(bid)
            cell(s, r, shrink(shell(0, bid), (30, 30)), n, bid == picked, over)
            if over or (info is None and bid == picked):
                rate = "Captura garantida." if bid == "masterball" else "Chance normal de captura." if BALL_CATCH_RATE[bid] == 1 else f"Chance de captura ×{BALL_CATCH_RATE[bid]:g}.".replace("1.5", "1,5")
                info = shrink(shell(0, bid), (54, 54)), BALL_NAMES[bid], rate, "Em uso" if bid == picked else "Clique para escolher"
        hints = {economy.POTION_IDX: "Recupera a vida do parceiro em campo.", economy.ETHER_IDX: "Zera a recarga de todos os golpes.",
                 economy.BERRY_IDX: "Aumenta em 20% a chance da próxima captura."}
        for idx, r in bag_item_rects():
            over, n = r.collidepoint(g.cursor), pr.pack[idx]
            cell(s, r, item_art(ICONS[idx]), n, idx == economy.BERRY_IDX and getattr(g, "berry_buff", False), over)
            if over:
                info = item_art(ICONS[idx], 54), ITEMS[idx], hints[idx], "Clique para usar" if n else "Você não tem nenhuma"
        for bid, r in bag_bait_rects():
            over = r.collidepoint(g.cursor)
            n = None if bid == "simple" else pr.bait_count(bid)
            cell(s, r, fishing.bait_icon(bid, 34), n, bid == getattr(pr, "selected_bait", "simple"), over)
            if over:
                info = fishing.bait_icon(bid, 54), fishing.BAITS[bid]["name"], fishing.BAITS[bid]["desc"] + ".", "Troque com " + controls.of("bait")
    elif tab_now == 2:
        from vale.gameplay import gear
        label(s, bag_cell(0).x, bag_cell(0).y - 14, f"Itens para {pr.name()} carregar", 14, MUTED, "midleft")
        held = pr.instance().held
        rows = bag_gear(g)
        for k, n, r in rows:
            over = r.collidepoint(g.cursor)
            cell(s, r, item_art(ICONS[gear.slots()[k]]), n, k == held, over)
            if over or (info is None and k == held):
                info = item_art(ICONS[gear.slots()[k]], 54), gear.name(k), gear.about(k), "Clique para tirar" if k == held else "Clique para equipar"
        if info is None:
            info = None, "", "Cada Pokémon carrega um item. O Poké Mart vende todos." if not rows else "Passe o mouse sobre um item para ver o efeito.", ""
        if not rows:
            label(s, x + 274, y + 200, "Nenhum item equipável ainda", 15, MUTED)
    elif tab_now == 3:
        from vale.gameplay import breeding
        from vale.ui.nursery import nest
        label(s, bag_cell(0).x, bag_cell(0).y - 14, "Ovos nascem com a caminhada", 14, MUTED, "midleft")
        for i in range(breeding.CARRY):
            q = pr.eggs[i] if i < len(pr.eggs) else None
            nest(s, g, p.Rect(x + 140 + 92 * i, y + 78, 84, 110), q)
        couple = breeding.pair(pr)
        text = "O par na creche já tem um ovo." if breeding.ready(pr) else "Há um par na creche de Viridian." if couple else "Deixe um par no Viveiro de Viridian para receber ovos."
        paragraph(s, x + 274, y + 222, text, 270, 15, GOLD if breeding.ready(pr) else SOFT, anchor="center")
        info = None, "", "Nem trocar de parceiro nem lutar atrapalha o ovo. Viagens rápidas não contam.", ""
    else:
        label(s, bag_cell(0).x, bag_cell(0).y - 14, "Pedras Elementais", 14, MUTED, "midleft")
        shiny = bool(pr.instance().shiny)
        for sid, r in bag_stone_rects():
            cfg, n, over = evolution.STONES[sid], pr.stone_count(sid), r.collidepoint(g.cursor)
            fits = not shiny and bool(evolution.stone_target(pr.form, sid))
            cell(s, r, evolution.stone_icon(sid, 34), n, fits and n > 0, over)
            if over or (info is None and fits):
                into = evolution.stone_target(pr.form, sid)
                text = "Pokémon Shiny não evoluem." if shiny else f"Evolui {pr.form.capitalize()} para {into.capitalize()}." if fits else f"Não serve para {pr.form.capitalize()}."
                info = evolution.stone_icon(sid, 54), cfg["name"], text, "" if not fits else "Clique para evoluir" if n else "Você não tem nenhuma"
        if info is None:
            info = None, "", "Passe o mouse sobre uma pedra para saber quem evolui com ela.", ""
    im, name, text, state = info
    cx = x + 507
    if im is not None:
        s.blit(im, im.get_rect(center=(cx, y + 106)))
    label(s, cx, y + 158, name, fit(name, 150, 19), PAPER, title=True)
    paragraph(s, cx, y + 188, text, 144, 15, SOFT, anchor="center")
    label(s, cx, y + BAG.h - 28, state, fit(state, 150, 14, False), GOLD)


def bag_click(g, q):
    """Clique dentro da mochila."""
    from vale.gameplay import economy
    from vale.gameplay.capture import BALL_NAMES

    if BAG_CLOSE.collidepoint(q):
        g.bag = False
        g.audio("dismiss")
        return
    for i, r in bag_tab_rects():
        if r.collidepoint(q):
            g.bag_tab = i
            g.audio("tick")
            return
    if bag_shop_rect().collidepoint(q):
        g.find_shop()
        return
    if g.bag_tab == 2:
        for k, _, r in bag_gear(g):
            if r.collidepoint(q):
                from vale.ui import summary
                summary.equip(g, g.progress.key, None if k == g.progress.instance().held else k)
                return
    if g.bag_tab > 1:
        return
    if g.bag_tab:
        for sid, r in bag_stone_rects():
            if r.collidepoint(q):
                g.use_stone(sid)
                return
        return
    for idx, r in bag_item_rects():
        if r.collidepoint(q):
            ok, info = economy.use_item(g, idx)
            if info:
                g.msg(info)
            if not ok:
                g.audio("dismiss")
            return
    for bid, r in bag_ball_rects():
        if r.collidepoint(q):
            g.progress.select_ball(bid)
            g.audio("tick")
            g.msg(f"{BALL_NAMES[bid]} escolhida ({g.progress.ball_count(bid)})")
            return


# ----- campo ----------------------------------------------------------------
def foe_box(g, s, engaged):
    from vale.gameplay import anomalies
    name, level, hp, top, shiny, _ = g.target_info()
    sel = getattr(g.spawns, "selected", None) if hasattr(g, "spawns") else None
    variant = getattr(sel, "variant", None) if sel is not None else None
    an = anomalies.get_anomaly(variant)
    titan = bool(getattr(sel, "titan", False)) if sel is not None else False
    boss = titan or bool(sel is not None and getattr(sel, "is_boss", False))
    accent = an.color if an is not None else RED if boss else GOLD if shiny else CYAN
    glass(s, 405, 14, 290, 48, 176, accent)
    if boss or an is not None:
        s.fill(C(accent), (406, 14, 288, 2))
    card(s, 409, 18, 40, 40, "060c14", 0, 210, (*C(accent)[:3], 150))
    s.blit(portrait(name, 38, bool(shiny)), (410, 19))
    base_title = ("Chefe " if titan else "Alfa " if boss else "") + name.capitalize()
    title = f"{base_title} {an.title}" if an is not None else base_title
    label(s, 456, 26, title, fit(title, 174, 15), an.color if an is not None else "ff8f86" if boss else "ffe680" if shiny else PAPER, "midleft", True)
    label(s, 687, 26, f"Nv. {level}", 13, GOLD, "midright", True)
    k = hp / max(1, top)
    meter(s, 456, 39, 231, 14, k, RED)
    label(s, 571, 45, f"{hp} / {top}", 11, PAPER, "center", True)
    kinds = an.types if an is not None else get_catalog().species[name]["types"]
    effect = g.statuses.get("foe", g.t) if g.tactical else None
    parts = len(kinds) * 66
    x = 550 - (parts + (width(effect.label, 13, True) + 12 if effect else 0)) // 2
    for q in kinds:
        kind(s, x, 73, q)
        x += 66
    if effect:
        label(s, x + 6, 73, effect.label, 13, effect.color, "midleft", True)
    since, move = g.t - g.pulse, g.foe_move
    if not engaged:
        caption(s, 550, 95, "1 – 0    Atacar", 13, SOFT, accent=CYAN)
    elif g.tactical and move and 0 < since < g.foe_duration:
        # Golpe do alvo: barra fina translúcida de conjuração
        from vale.engine import strikes
        ready = min(1, since / max(.05, g.foe_delay + move.impact))
        w = width(move.name, 13, True) + 26
        glass(s, 550 - w // 2, 86, w, 22, 196, CYAN)
        label(s, 550, 95, move.name, 13, "%02x%02x%02x" % strikes.ink(move.element)[0], title=True)
        s.fill(strikes.ink(move.element)[1], (550 - w // 2 + 1, 105, max(1, round((w - 2) * ready)), 2))


@lru_cache(24)
def _fade_rule(half):
    """Linha dourada que some para os dois lados."""
    im = p.Surface((2 * half - 1, 2))
    for i in range(half):
        c = C(GOLD).lerp(C("26331f"), i / half)
        for x in (half - 1 - i, half - 1 + i):
            im.fill(c, (x, 0, 1, 2))
    return im


def banner(g, s):
    """Nome do lugar ao chegar, solto sobre o cenário."""
    place = east.region(g)
    left = getattr(g, "region_until", 2.6) - g.t
    if left <= 0:
        return
    im = words(place, 38, PAPER, True, True).copy()
    a = round(255 * min(1, left / .5))
    im.set_alpha(a)
    r = im.get_rect(center=(550, 40))
    s.blit(im, r)
    half = r.w // 2
    if a > 90:
        s.blit(_fade_rule(half + 30), (550 - half - 29, 66))


def announce(s, title, detail):
    """Subida de nível e evolução: faixa larga atrás de um título solto."""
    band = blank(1100, 96)
    for x in range(1100):
        band.fill((10, 11, 14, round(205 * (1 - abs(x - 550) / 550) ** .7)), (x, 0, 1, 96))
    s.blit(band, (0, 456))
    label(s, 550, 488, title, 38, GOLD, title=True, tall=True)
    caption(s, 550, 526, detail, 17, PAPER)


def message(g, engaged, locked):
    """Frase do rodapé, da mais urgente para a menos."""
    name, _, hp, top, _, _ = g.target_info()
    line = getattr(g, "fishing", None)
    if g.versus:
        if not g.life and not g.swapping:
            return "F1 a F6    Escolher o próximo Pokémon"
        if g.life and not g.hp:
            return f"{g.versus.name} está escolhendo outro Pokémon"
        return g.note if g.expire > g.t else ""
    if not g.life and any(party.stats(g, k)[1] for k in party.roster(g)):
        return "P    Escolher outro parceiro"
    if g.life and g.primary_respawn_at is not None and not g.legacy and (g.caught or not g.hp):
        if g.expire > g.t:
            return g.note
        return "Explore a região   •   L    Contratos" if g.t + 14 < g.primary_respawn_at else ""
    if g.exposed and g.active:
        return f"{controls.of('dodge')}    Esquivar   •   {controls.of('run')}    Correr para longe"
    if g.tactical and not g.life and g.whiteout_age is None:
        return f"{g.progress.form.capitalize()} desmaiou   •   C    Achar um Centro"
    if (g.caught or not g.hp or not g.life) and not g.tactical:
        return (f"{name.capitalize()} capturado" if g.caught else "Fim do combate") + "   •   R    Reiniciar"
    if g.expire > g.t:
        return g.note
    if east.spot(g):
        return "Baú vazio" if g.progress.crystal_loot else "Enter    Abrir baú"
    if line and line.phase == "bite":
        return f"{controls.of('dodge')}    Puxar agora!"
    if line and line.phase == "waiting":
        from vale.gameplay.fishing import BAITS
        return f"Pescando com isca {BAITS.get(line.active_bait, BAITS['simple'])['short'].lower()}. Aguarde o !"
    if not bodies.on(g) and hp * 100 <= top * 30 and not g.duel:
        return f"E    Capturar {name.capitalize()}"
    if line and not g.legacy and not g.active:
        from vale.gameplay.fishing import nearest_water
        if nearest_water(g.pos) is not None:
            return "K    Pescar   •   U    Trocar isca"
    return ""


def angler(g, s, y):
    """Nível de pesca, quando há água por perto."""
    from vale.gameplay.fishing import BAITS, fishing_need
    lv = max(1, int(getattr(g.progress, "fishing_lv", 1)))
    bid = getattr(g.progress, "selected_bait", "simple")
    left = "" if bid == "simple" else f" ({g.progress.bait_count(bid)})"
    chip(s, 550, y, f"Pesca nível {lv}   {getattr(g.progress, 'fishing_xp', 0)}/{fishing_need(lv)}   Isca {BAITS[bid]['short'].lower()}{left}", ICE)


def world(g, s, icon):
    if g.hidden:
        if g.paused and g.options is None:
            pause(g, s)
        return
    if g.paused:
        if g.options is None:
            pause(g, s)
        return
    partybar(g, s)
    if g.net:
        from vale.ui import people
        people.bars(g, s)
    if not g.bag:
        compass(g, s)
        battle_list(g, s)
    from vale.ui.gym import score
    if not g.versus:
        score(g, s)
    x = 222
    if getattr(g, "berry_buff", False) and not g.bag:
        chip(s, x + 62, 26, "Captura +20%", "ff9fb0")
        x += 130
    if (n := int(getattr(g, "catch_chain", 0))) and not g.bag:
        chip(s, x + 40, 26, f"Série ×{n}", GOLD)
    hp = g.target_info()[2]
    engaged = bool(g.active and hp and not g.caught)
    locked = bool(getattr(g, "target_locked", False) and hp and not g.caught and not g.legacy)
    if engaged or locked:
        foe_box(g, s, engaged)
    else:
        banner(g, s)
    tip = None
    if not g.attempt and not g.bag:
        from vale.ui import dock
        dock.draw(g, s)
        tray(g, s)
        if g.tactical and getattr(g, "duo", None) is not None:
            from vale.gameplay import duo as duo_mod
            duo_mod.draw_hud(s, g)
        if g.tactical and getattr(g, "stealth", None) is not None:
            from vale.gameplay import stealth as stealth_mod
            stealth_mod.draw_hud(s, g)
        if g.tactical and getattr(g, "camp", None) is not None:
            from vale.gameplay import camp as camp_mod
            camp_mod.draw_hud(s, g)
        if g.tactical and getattr(g, "ranch", None) is not None:
            from vale.gameplay import ranch as ranch_mod
            ranch_mod.draw_hud_button(s, g)
        tip = hotbar(g, s, icon)
        if engaged or locked:
            if g.tactical and not tip:
                left = max(0., g.dodge_ready - g.t)
                dodge, auto = dodge_rect(places(g)), auto_rect(places(g))
                caption(s, dodge.x + 2, dodge.centery, f"{controls.of('dodge')}    Esquivar" if left <= 0 else f"Esquiva em {left:.1f} s", 13,
                        PAPER if left <= 0 else MUTED, "midleft", accent=CYAN)
                caption(s, auto.right, auto.centery, f"{controls.of('auto')}    Auto-ataque " + ("ligado" if g.auto_attack else "desligado"), 13,
                        PAPER if g.auto_attack else MUTED, "midright", accent=CYAN)
        if g.tactical and not tip and getattr(g, "synchro", None) is not None:
            from vale.gameplay import synchro as syn_mod
            syn_mod.draw_hud(s, g)
    if g.attempt:
        a = g.attempt
        box(s, 402, 522, 296, 48, 225)
        badge(s, 428, 546, 14)
        if a.age < a.result:
            label(s, 454, 545, "Capturando", 18, PAPER, "midleft", True)
            for j in range(3):
                lit = j < len(a.rocks) and a.age >= a.rocks[j]
                dot(s, GOLD if lit else EDGE, 620 + 24 * j, 546, 6)
        else:
            label(s, 454, 545, "Captura confirmada!" if a.success else "Escapou!", 19, JADE if a.success else RED, "midleft", True)
    elif not tip and g.growing is None:
        text = "" if g.versus and g.versus.phase == "count" else message(g, engaged, locked)
        if text.startswith("K    Pescar"):
            angler(g, s, 118 if engaged or locked else 92)
        if text:
            syn_on = getattr(g, "synchro", None) is not None and g.synchro.active
            if syn_on and not g.bag:
                from vale.gameplay import synchro as syn_mod
                ty = syn_mod.button_rect(places(g)).y - 68
            else:
                ty = 640 if g.bag else 547
            toast(s, text, ty)
    if g.bag:
        bag(g, s)
    from vale.ui import evolve, trophy
    evolve.card_draw(g, s)
    trophy.card_draw(g, s)


# ----- Centro Pokémon da simulação antiga -----------------------------------
YES = p.Rect(400, 574, 260, 46)
NO = p.Rect(676, 574, 200, 46)


@lru_cache(2)
def _dialog(h):
    im = blank(1100, h)
    for y in range(h):
        im.fill((10, 11, 14, round(235 * min(1, y / (h * .32)) ** 1.2)), (0, y, 1100, 1))
    return im


def speech(s, name, im, text, sub=""):
    """Fala com o retrato solto sobre a cena, sem caixa."""
    s.blit(_dialog(260), (0, 400))
    cast(s, im, midbottom=(218, 660))
    label(s, 400, 474, name, 34, GOLD, "midleft", True, True)
    if sub:
        label(s, 404 + width(name, 34, True, True), 480, sub, 18, MUTED, "midleft", False, True)
    paragraph(s, 400, 514, text, 640, 21, PAPER, 28)


def hall(g, s, here, icon):
    if g.menu == "depot":
        depot(s, g, icon)
    elif g.menu == "guide":
        shade(s)
        sheet(s, 250, 140, 600, 380)
        heading(s, 274, 152, "Guia da Praça de Pallet", "map")
        rule(s, 251, 204, 598)
        rows = [("Balcão", "Recupere sua equipe com Lia."), ("Terminal direito", "Guarde Pokémon e itens."), ("Ponte ao sul", "Vá a leste até a cachoeira."),
                ("Contratos", "L no campo") if g.progress.starter else ("F1 a F6", "Troque de parceiro na trilha.")]
        for j, (a, b) in enumerate(rows):
            label(s, 280, 236 + j * 46, a, 17, PAPER, "midleft", True)
            label(s, 820, 236 + j * 46, b, 16, SOFT, "midright")
            rule(s, 274, 258 + j * 46, 552)
        button(s, g, 430, 446, 240, 48, "Enter    Fechar", True)
    elif g.menu or g.care is not None:
        if g.care is not None:
            speech(s, "Enfermeira Lia", portrait_lia(250), "Prontinho! Todos recuperados." if g.care >= 3.25 else "Só um momento, Kaio. Vou cuidar deles.")
            team = party.roster(g)
            for i, key in enumerate(team):
                pr, hp, _ = party.stats(g, key)
                x, y = 400 + 220 * (i % 3), 560 + 50 * (i // 3)
                s.blit(portrait(pr.form, 38), (x, y))
                label(s, x + 48, y + 11, pr.name(), fit(pr.name(), 104, 16), PAPER, "midleft", True)
                label(s, x + 202, y + 11, f"{hp}/{pr.max_hp}", 14, SOFT, "midright")
                meter(s, x + 48, y + 24, 154, 8, hp / pr.max_hp, tint(hp / pr.max_hp))
        else:
            speech(s, "Enfermeira Lia", portrait_lia(250), {
                "delivery": "Obrigada pelo estojo, Kaio! Guarde este Éter." if not g.progress.error else "Recebi o estojo, mas houve uma falha ao salvar.",
                "talk": "Olá, Kaio! Quer que eu cuide dos seus Pokémon?",
                "done": "Toda a equipe está com a vida cheia. Boa viagem!",
                "healthy": "Seus Pokémon já estão com a vida cheia!",
            }[g.menu])
            button(s, g, *YES, "Enter    Curar equipe" if g.menu == "talk" else "Enter    Obrigado!", True)
            if g.menu == "talk":
                button(s, g, *NO, "Esc    Agora não")
    else:
        label(s, 20, 30, "Centro Pokémon", 30, PAPER, "midleft", True, True)
        text = {"guide": "Ler o guia", "mart": "Abrir Poké Mart", "talk": "Falar com Lia", "depot": "Abrir depósito"}
        toast(s, g.message if g.until > g.clock else "Enter    " + text[here] if here else "Aproxime-se do balcão ou dos terminais", 626)
    if g.paused and g.options is None:
        pause(g, s)


# ----- exploração -----------------------------------------------------------
def field_panel(g, s):
    from vale.gameplay.field import ACTIONS, SPEED, action_cooldown, mount_speed, row
    from vale.ui import pxg_hud

    f = g.field
    if f.menu:
        shade(s)
        sheet(s, 240, 48, 620, 556)
        heading(s, 262, 58, "Exploração", "boot")
        label(s, 836, 79, f"{g.progress.name()}   Nv. {g.progress.level}", 16, SOFT, "midright")
        rule(s, 241, 106, 618)
        for i, (key, info) in enumerate(ACTIONS.items()):
            r = row(i)
            why = f.error(key)
            valid = g.progress.form in info["species"]
            hot(s, r, False, r.collidepoint(g.cursor))
            label(s, 276, r.centery, i + 1, 16, GOLD if not why else MUTED, title=True)
            art = pxg_hud.action_icon(key, 34, dimmed=not valid)
            if art is None:
                art = hm_icon(key, 34)
                art.set_alpha(255 if valid else 80)
            s.blit(art, art.get_rect(center=(312, r.centery)))
            label(s, 344, r.centery, key, 17, PAPER if valid else MUTED, "midleft", True)
            extra = ""
            if valid and not why:
                extra = f"{round(mount_speed(key, g.progress.form))} px/s" if key in SPEED else f"{round(action_cooldown(key, g.progress.form))} s" if key == "Teleport" else ""
            text = (why or info["hint"]) if valid else info["hint"]
            label(s, 430, r.centery, text, fit(text, 306 if extra else 370, 15, False), SOFT if valid else "757a82", "midleft")
            if not valid:
                symbol(s, "lock", 822, r.centery, 20)
            elif extra:
                label(s, 832, r.centery, extra, 14, GOLD, "midright", True)
        caption(s, 550, 585, "1 – 9    Usar   •   X    Fechar", 15, MUTED)
    elif f.aim:
        p.draw.circle(s, C(PAPER), g.spot(g.pos), 190 * g.zoom, 2)
        p.draw.circle(s, C(GOLD), g.cursor, 13, 2)
        toast(s, "Blink: clique no destino   •   Esc    Cancelar")
    elif f.mode:
        chip(s, 550, 132, f"X    Descer de {f.mode}")


@lru_cache(12)
def hm_icon(key, n):
    from vale.paths import ASSETS_DIR
    file = {"Cut": "cut", "Break": "rock_smash", "Flash": "flash_light", "Blind": "flash_light"}.get(key, "dig")
    im = p.image.load(ASSETS_DIR / "hm" / f"{file}.png").convert_alpha()
    frames = [im.subsurface((64 * i, 0, 64, 64)) for i in range(im.width // 64)]
    im = max(frames, key=lambda q: p.mask.from_surface(q).count())
    im = im.subsurface(im.get_bounding_rect())
    k = n / max(im.get_size())
    return shrink(im, (max(1, round(im.width * k)), max(1, round(im.height * k))))


DEX = dex_table()

# As telas grandes têm módulos próprios e continuam acessíveis por aqui.
from vale.ui.hub import pause, pause_click, pause_key  # noqa: E402
from vale.ui.dex import dex_cell, dex_skill, dex_click, dex_key, dex_owned, dex_page, dex_select, pokedex, silhouette  # noqa: E402
from vale.ui.box import depot  # noqa: E402
