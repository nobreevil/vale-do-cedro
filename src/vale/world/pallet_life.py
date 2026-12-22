"""Animações das cidades do Vale. Posições fixas no mundo, tempo da simulação."""

from functools import lru_cache
from math import sin, cos, pi
import pygame as pg
from pygame import Vector2 as V
from vale.ui import design as ui

TREES = (72, 73, 74, 75, 149, 146)
CHIMNEYS = {
    104: (0.70, 0.04),
    100: (0.28, 0.08),
    217: (0.252, 0.115),
    211: (0.847, 0.03),
}
TALK = 5.4
CAST = 6.0


@lru_cache(256)
def bent(tree, bend):
    if not bend:
        return tree
    w, h = tree.get_size()
    out = pg.Surface((w + 12, h), pg.SRCALPHA)
    for y in range(h):
        x = round(bend * (1 - y / h) ** 2)
        out.blit(tree, (6 + x, y), (0, y, w, 1))
    return out


def breeze(t, seed):
    return (
        3 * sin(t * 1.68 + seed)
        + 1.7 * sin(0.85 * t + seed * 0.36)
        + sin(3.3 * t + seed)
    )


def foliage(g, tree, idx, foot):
    seed = (foot.x + g.cam.x) * 0.013 + (foot.y + g.cam.y) * 0.005
    t = g.t
    if idx in (72, 74, 75, 149):
        for n in range(2):
            phase = (t * 0.21 + seed * 0.74 + n * 0.48) % 1
            if phase > 0.79:
                continue
            drop = phase / 0.79
            x = tree.width * (0.23 * sin(seed * 7 + n * 4) + 0.18 * drop) + 16 * sin(
                11 * drop + seed
            )
            y = tree.height * (-0.75 + 0.74 * drop)
            leaf = pg.Surface((16, 12), pg.SRCALPHA)
            color = ("#b7bb46", "#e6b953", "#86ad31")[int(abs(seed * 17 + n)) % 3]
            if idx == 75:
                color = ("#cf5426", "#f39b32", "#f8c058")[n % 3]
            pg.draw.ellipse(leaf, "#545d27", (2, 4, 11, 5))
            pg.draw.ellipse(leaf, color, (2, 3, 10, 4))
            pg.draw.line(leaf, "#ffe28a", (4, 5), (8, 4))
            leaf = pg.transform.rotate(leaf, 48 * sin(14 * drop + seed))
            leaf.set_alpha(round(255 * min(1, drop * 8, (1 - drop) * 6)))
            g.vale_props.append((leaf, foot + V(x, y) - V(8, 6), foot.y + 1))
    return bent(tree, round(breeze(t, seed)))


@lru_cache(100)
def puff(n):
    r = 6 + n // 5
    a = pg.Surface((2 * r, 2 * r), pg.SRCALPHA)
    for i in range(6):
        pg.draw.circle(
            a, (255, 241, 212, int((13 + i * 10) * (1 - n / 100))), (r, r), r - i
        )
    return a


def smoke(g, rect, idx):
    u, v = CHIMNEYS[idx]
    base = V(rect.x + u * rect.w, rect.y + v * rect.h)
    seed = (base.x + g.cam.x) * 0.04
    for i in range(12):
        k = (g.t * 0.24 + seed + i / 12) % 1
        c = base + V(k * (53 + 13 * sin(2 * g.t - 7 * k)) + 6 * sin(k * 10), -k * 115)
        img = puff(int(k * 100))
        g.vale_props.append((img, V(img.get_rect(center=c).topleft), rect.bottom - 4))


def currents(s, g, world, cam):
    # Faixas contínuas de reflexo seguem o rio e a costa, antes dos objetos.
    from vale.world.vale import ORIGIN

    origin = cam - ORIGIN
    t = g.t
    for j in range(int(origin.y // 31), int((origin.y + s.height) // 31) + 1):
        cycles, shift = divmod(t * (15 + 4 * sin(j)) + j * 57, 101)
        for i in range(int(origin.x // 101) - 1, int((origin.x + s.width) // 101) + 1):
            stream = i - cycles
            k = sin(t * 2.5 + stream * 28 + j * 31)
            p = ORIGIN + V(101 * i + shift, 31 * j + 7 * sin(stream * 17 + j) + 2 * k)
            if world.material(p) != 3 or world.material(p + V(26, 0)) != 3:
                continue
            a = p - cam
            width = 14 + 8 * k
            pg.draw.lines(
                s, "#60b7c2", False, [a, a + V(width * 0.5, -1), a + V(width, 0)], 2
            )
            if k > 0:
                pg.draw.line(s, "#b3ede5", a + V(3, 0), a + V(3 + width * 0.6, 0))
                pg.draw.line(s, "#75d4dc", a + V(11, 4), a + V(17, 4))


@lru_cache(1)
def canopy_light():
    a = pg.Surface((240, 136), pg.SRCALPHA)
    for i in range(65):
        pg.draw.ellipse(
            a,
            (255, 221, 149, round(24 * (i / 65) ** 1.5)),
            (i, i, 240 - 2 * i, 136 - 2 * i),
        )
    return pg.transform.smoothscale(a, (960, 544))


def sunlight(s, g):
    strength = (
        min(1, g.hour - 6, 18 - g.hour) * (1 - g.weather.rain) * (1 - g.weather.fog)
    )
    if strength <= 0:
        return
    a = canopy_light()
    a.set_alpha(round(255 * strength))
    x = round((g.t * 54 - g.cam.x) % 1250)
    y = round((-g.cam.y + 55 * sin(g.t * 0.37)) % 740)
    for u in (x - 1250, x):
        for v in (y - 740, y):
            s.blit(a, (u, v), special_flags=pg.BLEND_ALPHA_SDL2)


def speech(s, point, txt, avoid=(), panels=()):
    x, y = map(round, point)
    w = ui.width(txt, 17) + 30
    if not 0 < x < s.width or not 44 < y < s.height:
        return
    center = max(w // 2 + 5, min(s.width - w // 2 - 5, x))
    if any(
        pg.Rect(center - w // 2, y - 42, w, 41).colliderect(
            pg.Rect(pt.x - 24, pt.y - 74, 48, 76)
        )
        for pt in avoid
    ):
        y -= 76
        if y < 43:
            return
        pointer = False
    else:
        pointer = True
    if pg.Rect(center - w // 2, y - 41, w, 41).collidelist(list(panels)) != -1:
        return
    ui.card(s, center - w // 2, y - 41, w, 34, ui.INK, alpha=225, stroke=ui.HAIR)
    if pointer:
        pg.draw.polygon(s, "#" + ui.INK, [(x - 6, y - 9), (x + 6, y - 9), (x, y)])
    ui.label(s, center, y - 25, txt, 17)


def fishing(g):
    actor, pos = g.residents["angler"]
    index, wait = g.rounds["angler"]
    return (
        CAST - wait
        if index == 0
        and wait > 0
        and actor.facing == 0
        and pos.distance_to(g.pos) >= 102
        else None
    )


def rod_angle(elapsed):
    if elapsed is None:
        return 0
    return round(4 * min(1, elapsed / 0.6, (CAST - elapsed) / 0.75))


def line_out(g, s, elapsed):
    actor, pos = g.residents["angler"]
    angle = rod_angle(elapsed)
    if not angle:
        return  # A boia recolhida já faz parte da pose do pescador.
    start = (
        pos
        - g.cam
        + V(38 + 4 * angle, -75 + 3 * angle - int(actor.behavior.face.breath > 0.25))
    )
    k = min(1, elapsed / 0.78, (CAST - elapsed) / 0.85)
    end = start + V(112 * k, 26 + 46 * k - 50 * sin(pi * k) + 2 * sin(6 * elapsed))
    mid = (start + end) * 0.5 + V(0, 8 * k)
    if k == 1:
        for i in range(2):
            f = (elapsed * 0.72 + i * 0.5) % 1
            r = round(4 + 18 * f)
            ring = pg.Surface((50, 24), pg.SRCALPHA)
            pg.draw.ellipse(
                ring,
                (211, 255, 244, int(210 * (1 - f))),
                (25 - r, 12 - r // 3, r * 2, 2 * r // 3),
                2,
            )
            s.blit(ring, end - V(25, 12))
    pg.draw.aalines(s, "#f6efce", False, [start, mid, end])
    pg.draw.circle(s, "#432638", end, 5)
    pg.draw.circle(s, "#f94429", end, 4)
    pg.draw.line(s, "#fff1c3", end - V(3, 1), end + V(3, -1), 2)


PAIRS = {
    "Pallet": ("courier", "guide"),
    "Viridian": ("gardener", "scout"),
    "Pewter": ("geologist", "miner"),
    "Acampamento do Sopé": ("vendor", "climber"),
}
PARTNER = {
    person: pair[1 - i] for pair in PAIRS.values() for i, person in enumerate(pair)
}
OUTDOORS = (*PAIRS, "Costa de Pallet", "Rota 3")
WORK = {"miner": 4.5, "geologist": 4.5, "gardener": 4.5, "scout": 4.5}
LINES = {
    "Pallet": (
        ("O barco já chegou?", "Já! Está amarrado no píer."),
        ("E o laboratório?", "Fica ao sul da praça."),
    ),
    "Viridian": (
        ("Viu as borboletas?", "Uma pousou na clareira!"),
        ("As flores já abriram.", "Vou observar de longe."),
    ),
    "Pewter": (
        ("Achou algo na rocha?", "Quartzo! Separei uma amostra."),
        ("Posso levar esta ao museu?", "Pode. Anote o local da coleta."),
    ),
    "Acampamento do Sopé": (
        ("Vai subir o Monte Lua hoje?", "À noite! Dizem que as Clefairy dançam."),
        ("Leve corda e Poções!", "Boa ideia. Separe duas para mim."),
    ),
}


def rest_direction(key, index):
    if index == 0 and key == "angler":
        return V(1, 0)
    if index == 1 and key in WORK:
        return V(-1, 0) if key == "gardener" else V(1, 0)
    return V(0, 1)


def working(g, key):
    if key not in WORK:
        return None
    index, wait = g.rounds[key]
    actor, pos = g.residents[key]
    if index == 1 and wait > 0 and not actor.walking and pos.distance_to(g.pos) >= 102:
        return WORK[key] - wait


def work_pose(g, key):
    age = working(g, key)
    if age is None:
        return 0
    if key == "miner":
        t = age % 1.5
        return 1 + round(11 * max(0, min(1, (t - 0.24) / 0.38, (1.39 - t) / 0.60)))
    return 1 if key == "gardener" else 0


def facade(g, rect, idx):
    # Efeitos locais recortados pela fachada antes da ordenação por profundidade.
    t = g.t
    layer = pg.Surface(rect.size, pg.SRCALPHA)

    def at(u, v):
        return V(u * rect.w, v * rect.h)

    if idx == 211:
        forge = at(0.78, 0.78)
        for r in range(34, 1, -3):
            pg.draw.circle(
                layer,
                (255, 156, 42, int((35 - r) * (3 + sin(11 * t) + 0.5 * sin(23 * t)))),
                forge,
                r,
            )
        for j in range(7):
            f = (t * 0.83 + j / 7) % 1
            pg.draw.circle(
                layer,
                (255, 235, 128, round(255 * (1 - f))),
                forge + V(8 * sin(14 * f + j * 13), -25 * f),
                1,
            )
    elif 6 < g.hour < 18 and g.weather.rain < 0.25:
        for j in range(7):
            hive = at(0.24 if j % 2 else 0.76, 0.71)
            a = t * (1.3 + 0.14 * j) + j * 3.2
            q = hive + V(22 * sin(a) + 8 * sin(2 * a), -12 + 15 * cos(a * 1.7))
            pg.draw.ellipse(layer, "#39241b", (q.x - 4, q.y - 2, 9, 6))
            pg.draw.line(layer, "#ffce37", q - V(1, 1), q + V(-1, 2), 2)
            pg.draw.circle(
                layer, (235, 252, 255, 205), q - V(0, 3), 2 + int(sin(37 * t + j) > 0)
            )
    g.vale_props.append((layer, V(rect.topleft), rect.bottom - 4))


def local_work(g, s):
    from vale.engine.atmosphere import draw_butterfly

    for key in WORK:
        age = working(g, key)
        if age is None:
            continue
        _, pos = g.residents[key]
        pt = pos - g.cam
        if not s.get_rect().inflate(200, 200).collidepoint(pt):
            continue
        if key == "gardener":
            for j in range(10):
                f = (age * 2.6 + j * 0.1) % 1
                q = pt + V(-36 - 12 * f, -31 + 10 * f * f)
                pg.draw.line(s, "#95dbff", q, q + V(-2, 2 * f), 2)
        elif key == "scout" and g.effects and 6 < g.hour < 18 and g.weather.rain < 0.25:
            draw_butterfly(
                s, pt + V(68 + 24 * sin(2 * age), -53 + 17 * sin(age * 4)), g.t
            )
        elif key == "miner" and g.effects:
            f = (age % 1.5 - 0.62) / 0.42
            if 0 <= f < 1:
                for j in range(8):
                    q = pt + V(
                        44 + f * (j - 3) * 8, -24 - (22 + 6 * (j % 3)) * 4 * f * (1 - f)
                    )
                    pg.draw.circle(
                        s, "#ffe5a4" if j % 2 else "#836e56", q, 2 if f < 0.7 else 1
                    )
        elif key == "geologist":
            # Lente de campo e amostra na altura das mãos.
            q = pt + V(12, -24)
            pg.draw.line(s, "#452b28", pt - V(1, 24), q, 8)
            pg.draw.line(s, "#b77951", pt - V(1, 24), q, 5)
            pg.draw.circle(s, "#d99968", q, 4)
            pg.draw.polygon(
                s, "#5dabc3", [q + V(5, 0), q + V(9, -11), q + V(14, -2), q + V(10, 3)]
            )
            pg.draw.line(s, "#e6ffff", q + V(6, -1), q + V(9, -10), 2)
            lens = q + V(6 + 3 * sin(age * 4), -15 + 2 * sin(3 * age))
            pg.draw.line(s, "#3c291e", q, lens, 3)
            pg.draw.circle(s, "#493329", lens, 7)
            pg.draw.circle(s, "#b6dfe3", lens, 5)
            pg.draw.circle(s, "white", lens - V(2, 2), 2)


def street(g, s):
    if not hasattr(g, "residents"):
        return
    if g.effects:
        sunlight(s, g)
    local_work(g, s)
    elapsed = fishing(g)
    if elapsed is not None:
        line_out(g, s, elapsed)
    if g.chat_left > 0:
        from vale.ui.interface import hud_rects
        first = g.chat_left > TALK / 2
        who = g.chat_pair[0 if first else 1]
        pair = LINES[g.chat_city]
        speech(
            s,
            g.residents[who][1] - g.cam - V(0, 82),
            pair[g.chat_count % 2][0 if first else 1],
            (g.pos - g.cam, g.pet - g.cam),
            hud_rects(g),
        )


def merchant(g, s):
    age = g.clock - getattr(g, "shop_arrival", 0)
    if (age + 1.5) % 3.7 < 0.13:
        for x in (539, 567):
            pg.draw.ellipse(s, "#f4bb76", (x - 7, 174, 14, 15))
            pg.draw.arc(s, "#512d21", (x - 7, 176, 14, 9), pi, 2 * pi, 2)
    nearby = g.indoor.y <= 430 and abs(g.indoor.x - 550) <= 190
    if nearby:
        from vale.gameplay.capture import shell

        # Apresentar uma amostra a partir da mão direita, sobre o balcão.
        welcome = getattr(g, "shop_welcome", 0)
        progress = min(1, welcome / 0.52)
        pt = V(588 - 23 * progress, 237 + 25 * progress)
        ball = pg.transform.smoothscale(shell(), (28, 28))
        pg.draw.ellipse(s, "#672422", (pt.x - 14, pt.y + 8, 29, 8))
        s.blit(ball, ball.get_rect(center=pt))
        text = (
            "Quer comprar ou vender?"
            if welcome < 3
            else "Também compro itens da mochila."
        )
        if welcome < 6:
            speech(s, V(553, 129), text)
    elif age < 3:
        speech(
            s,
            V(553, 129),
            (
                "Bom dia!"
                if 6 <= g.hour < 12
                else "Boa tarde!" if 12 <= g.hour < 18 else "Boa noite!"
            ),
        )
