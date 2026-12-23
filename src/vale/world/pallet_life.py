"""Animações das cidades do Vale. Posições fixas no mundo, tempo da simulação."""

from functools import lru_cache
from itertools import groupby
from math import sin, cos, pi
import pygame as pg
from pygame import Vector2 as V
from vale.engine.stage import along, shrink
from vale.ui import design as ui

TREES = (72, 73, 74, 75, 149, 146, 250, 251, 252, 253, 254, 255, 281, 282, 291, 292, 311, 312, 331, 332)
FACADES = (230, 231, 233, 275, 280, 287)       # sirene, solda, colmeias, serra e chafariz
CHIMNEYS = {
    260: (0.775, 0.125),
    265: (0.275, 0.01),
    275: (0.17, 0.0),
    231: (0.716, 0.05),
}
TALK = 5.4
CAST = 6.0


def bent(tree, bend):
    if not bend:
        return tree

    def change(im, k):
        w, h = im.get_size()
        pad = round(6 * k)
        out = pg.Surface((round((w / k + 12) * k), h), pg.SRCALPHA)
        # Linhas vizinhas com o mesmo desvio vão numa faixa só.
        for x, group in groupby(range(h), lambda y: round(bend * k * (1 - y / h) ** 2)):
            rows = list(group)
            out.blit(im, (pad + x, rows[0]), (0, rows[0], w, len(rows)))
        return out

    return along(change(tree, 1), tree, change)


def breeze(t, seed):
    return (
        3 * sin(t * 1.68 + seed)
        + 1.7 * sin(0.85 * t + seed * 0.36)
        + sin(3.3 * t + seed)
    )


def foliage(g, tree, idx, foot):
    from vale.engine import alive
    seed = (foot.x + g.cam.x) * 0.013 + (foot.y + g.cam.y) * 0.005
    t = g.t
    if g.vale_dense and int(seed * 97) % 2:      # na mata fechada, metade das copas basta para o vento aparecer
        return tree
    if idx in (72, 74, 75, 149, 250, 251, 253, 282, 291, 292, 311, 312, 331, 332):
        # Na mata fechada só uma árvore em três solta folhas, e uma de cada vez.
        dense = g.vale_dense
        for n in range(2 if not dense else int(seed * 53) % 3 == 0):
            phase = (t * 0.21 + seed * 0.74 + n * 0.48) % 1
            if phase > 0.79:
                continue
            drop = phase / 0.79
            x = tree.width * (0.23 * sin(seed * 7 + n * 4) + 0.18 * drop) + 16 * sin(
                11 * drop + seed
            )
            y = tree.height * (-0.75 + 0.74 * drop)
            color = ("#b7bb46", "#e6b953", "#86ad31")[int(abs(seed * 17 + n)) % 3]
            if idx == 292:
                color = ("#f3c22c", "#ffe064", "#d99a1c")[n % 3]
            elif idx in (75, 291):
                color = ("#cf5426", "#f39b32", "#f8c058")[n % 3]
            elif idx == 253:
                color = ("#f7b7c8", "#fbd3dc", "#ee93ad")[n % 3]
            leaf = alive.leaf(color, int(24 + 5 * sin(14 * drop + seed) + n * 7) % 24, round(5 * min(1, drop * 8, (1 - drop) * 6)))
            g.vale_props.append((leaf, foot + V(x, y) - V(7, 7), foot.y + 1))
    k = alive.wind(g, foot.x + g.cam.x)
    if g.vale_dense:                    # copas vizinhas da mata balançam juntas e em passos maiores
        return alive.swing(g, tree, round(breeze(t, seed) * .45 + 2.4 * k), bent, 1)
    bend = breeze(t, seed) * (.62 + .3 * k) + 2.6 * k
    return alive.swing(g, tree, max(-6, min(6, round(bend * 2) / 2)), bent)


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


@lru_cache(17)
def canopy_light(power):
    a = pg.Surface((240, 136))
    for i in range(65):
        k = .075 * (i / 65) ** 1.5 * power / 16
        pg.draw.ellipse(a, (round(255 * k), round(221 * k), round(149 * k)), (i, i, 240 - 2 * i, 136 - 2 * i))
    return a


def sunlight(air, g):
    """Manchas de sol que passam devagar, somadas ao ar da cena em 1/4 do tamanho."""
    strength = (
        min(1, g.hour - 6, 18 - g.hour) * (1 - g.weather.rain) * (1 - g.weather.fog)
    )
    if strength <= 0:
        return False
    a = canopy_light(round(16 * strength))
    x = (g.t * 54 - g.cam.x) % 1250
    y = (-g.cam.y + 55 * sin(g.t * 0.37)) % 740
    for u in (x - 1250, x):
        for v in (y - 740, y):
            air.blit(a, (round(u / 4), round(v / 4)), special_flags=pg.BLEND_RGB_ADD)
    return True


def balloon(size, point, txt, avoid=(), panels=()):
    """Onde cabe a fala: (retângulo, com bico) ou None. Desvia de quem está na cena e dos painéis."""
    x, y = map(round, point)
    width, height = size
    w = ui.width(txt, 17) + 30
    if not 0 < x < width or not 44 < y < height:
        return None
    walls = [pg.Rect(q) for q in panels] + [pg.Rect(round(q.x) - 24, round(q.y) - 74, 48, 76) for q in avoid]
    half = w // 2
    clamp = lambda c: max(half + 5, min(width - half - 5, c))
    # Primeiro em cima da cabeça, depois escorregando para os lados com o bico ainda em quem fala.
    side = max(0, half - 16)
    for dy in (0, -22, -44, -66, -88):
        for dx in (0, -side // 2, side // 2, -side, side):
            r = pg.Rect(clamp(x + dx) - half, y - 41 + dy, w, 34)
            if r.y > 2 and r.inflate(4, 8).collidelist(walls) == -1:
                return r, r.x + 10 < x < r.right - 10 and dy > -60
    # Sem lugar em cima, a fala fica ao lado do rosto, sem bico.
    for c in (x - half - 28, x + half + 28):
        r = pg.Rect(c - half, y + 8, w, 34)
        if 4 < r.x and r.right < width - 4 and r.collidelist(walls) == -1:
            return r, False
    return None


def speech(s, point, txt, avoid=(), panels=()):
    spot = balloon((s.width, s.height), point, txt, avoid, panels)
    if not spot:
        return
    r, pointer = spot
    x, y = map(round, point)
    ui.card(s, *r, ui.INK, alpha=225, stroke=ui.HAIR)
    if pointer:
        pg.draw.polygon(s, "#" + ui.INK, [(x - 6, r.bottom - 2), (x + 6, r.bottom - 2), (x, y)])
    ui.label(s, r.centerx, r.y + 16, txt, 17)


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
    "Cerulean": ("marta", "zeca"),
    "Vermilion": ("bento", "rosa"),
}
PARTNER = {
    person: pair[1 - i] for pair in PAIRS.values() for i, person in enumerate(pair)
}
OUTDOORS = (*PAIRS, "Costa de Pallet", "Rota 3", "Rota 4", "Rota 5", "Rota 6", "Rota 24", "Rota 25", "Porto de Vermilion")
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
    "Cerulean": (
        ("Entrega para a Misty?", "Duas toalhas e um Staryu de pelúcia."),
        ("A ponte está cheia hoje.", "Tem treinador novo depois dela."),
    ),
    "Vermilion": (
        ("O S.S. Anne parte quando?", "Só na maré alta. Falta carga."),
        ("Ouviu o trovão agora?", "Era o ginásio do Tenente."),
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

    if idx == 230:
        # Giroflex: um brilho azul que gira devagar.
        beat = .5 + .5 * sin(t * 3.4)
        for r in range(22, 2, -4):
            pg.draw.circle(layer, (120, 200, 255, round((24 - r) * 3 * beat)), at(.708, .2), r)
    elif idx == 231:
        # Solda na linha de montagem: rajadas curtas de faísca clara.
        k = t % 2.6
        spot = at(.825, .81)
        if k < .9 and sin(t * 41) > -.3:
            for r in range(15, 2, -3):
                pg.draw.circle(layer, (190, 232, 255, (17 - r) * 9), spot, r)
            for j in range(6):
                f = (t * 2.1 + j / 6) % 1
                pg.draw.circle(layer, (255, 240, 170, round(255 * (1 - f))), spot + V(15 * sin(j * 2.4) * f, 16 * f * f - 9 * f), 1)
    elif idx == 275:
        # Serra da oficina: faísca curta sobre o bloco de pedra.
        k = t % 3.4
        if k < 1.1:
            for j in range(6):
                f = (t * 2.3 + j / 6) % 1
                pg.draw.circle(layer, (255, 226, 150, round(255 * (1 - f))), at(.73, .72) + V((9 + 13 * f) * cos(j * 1.3), 14 * f * f - 11 * f), 1)
    elif idx == 280:
        # Água: gotas nos quatro fios e ondas na bacia.
        for j in range(20):
            f = (t * 1.25 + j * .37) % 1
            x = (.26, .4, .6, .74)[j % 4]
            q = at(x + .012 * sin(j * 5), .3 + .29 * f)
            pg.draw.line(layer, (232, 250, 255, round(210 * (1 - .5 * f))), q, q + V(0, 4), 1)
        for j in range(4):
            f = (t * .7 + j * .25) % 1
            r = pg.Rect(0, 0, 8 + 22 * f, 3 + 7 * f)
            r.center = at((.2, .8, .38, .63)[j], (.63, .62, .72, .73)[j])
            pg.draw.ellipse(layer, (226, 248, 255, round(170 * (1 - f))), r, 1)
    elif 6 < g.hour < 18 and g.weather.rain < 0.25:
        for j in range(7 if idx == 233 else 4):
            hive = at(0.93, 0.84 if j % 2 else 0.92) if idx == 233 else at(.5, .62)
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
            (g.pos - g.cam, g.pet - g.cam, g.residents[g.chat_pair[1 if first else 0]][1] - g.cam),
            g.panels_below(hud_rects(g) + g.notices()),
        )


def merchant(g, s):
    age = g.clock - getattr(g, "shop_arrival", 0)
    nearby = g.indoor.y <= 430 and abs(g.indoor.x - 550) <= 190
    if nearby:
        from vale.gameplay.capture import shell

        # Apresentar uma amostra a partir da mão direita, sobre o balcão.
        welcome = getattr(g, "shop_welcome", 0)
        progress = min(1, welcome / 0.52)
        pt = V(588 - 23 * progress, 237 + 25 * progress)
        ball = shrink(shell(), (28, 28))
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
