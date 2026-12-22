"""Passada de Kaio, movida pela distância andada.

As pernas são as do próprio desenho parado: cada uma balança a partir do quadril,
linha por linha, e o sapato acompanha inteiro. Assim o tecido, o contorno e o
tamanho dos pés são os mesmos parado e andando.
"""

from functools import lru_cache
from math import cos, sin, tau
import pygame as pg
from vale.engine.stage import Canvas, along, like

HIP, ANKLE = 57, 71
# Coluna que separa as pernas, avanço para a frente do personagem e perna da direita na frente.
VIEWS = {
    "front": (44, 0, 1),
    "down": (47, 0.55, -1),
    "side": (None, 1, 1),
    "up": (42, 0.55, 1),
    "back": (40, 0, 1),
}
INK = "#101426"
# Mãos que descem até a altura da coxa: ficam com o corpo, não balançam com as pernas.
HANDS = {
    "front": ((0, 34), (53, 80)),
    "down": ((0, 38), (57, 80)),
    "side": ((0, 36),),
    "up": ((0, 32), (53, 80)),
    "back": ((0, 29), (51, 80)),
}
HAND_END = 62


@lru_cache(16)
def pieces(base, view):
    """Desenho parado separado em pernas e corpo."""
    legs, body = base.copy(), base.copy()
    wide, tall = base.get_size()
    body.fill((0, 0, 0, 0), (0, HIP + 1, wide, tall))
    for x0, x1 in HANDS[view]:
        at = (x0, HIP - 4, x1 - x0, HAND_END - HIP + 4)
        if view != "side":
            body.blit(base, at, at)
        legs.fill((0, 0, 0, 0), at)
    if view == "side":          # tira o braço parado, que aqui é desenhado em movimento
        legs.fill("#1c3048", (37, HIP, 6, 4))
        legs.fill(INK, (36, HIP, 1, 4))
        body.fill((0, 0, 0, 0), (33, 55, 3, 6))
        body.fill("#1b3952", (36, 44, 7, 12))
        body.fill("#23567c", (41, 46, 2, 9))
        body.fill(INK, (35, 45, 1, 12))
        body.fill(INK, (35, 56, 8, 2))
    return legs, body


def leg(base, x0, x1, reach, lift, dark):
    """Uma perna do desenho, inclinada até `reach` pixels e erguida `lift` pixels no pé."""
    out = like(base)
    tall = base.get_height()
    for y in range(HIP - 4, tall):
        k = max(0, min(1, (y - HIP) / (ANKLE - HIP)))
        # Perna de apoio esticada até o chão: a linha dupla cobre o vão entre as linhas.
        out.blit(base, (x0 + round(reach * k), y - round(lift * k)), (x0, y, x1 - x0, 2 if lift < 0 else 1))
    if dark:
        out.fill((178, 184, 200, 255), special_flags=pg.BLEND_RGBA_MULT)
    return out


def walk(base, view, phase):
    """Um quadro da passada, com a versão nítida feita do mesmo jeito."""
    def change(im, k):
        return stride(im, view, phase) if k == 1 else stride(Canvas(im, k, base.get_size()), view, phase).real

    return along(change(base, 1), base, change)


def stride(base, view, phase):
    split, side, near = VIEWS[view]
    angle = tau * int((phase % tau) * 16 / tau) / 16
    out = like(base)
    rise = round(1.4 * sin(angle) ** 2)
    wide = base.get_width()
    legs, body = pieces(base, view)
    sole = legs.get_bounding_rect().bottom
    limbs = []
    for i in (-near, near):
        step = i * cos(angle)
        swing = max(0, -i * sin(angle))
        reach = side * step * (9 if split is None else 7)
        lift = 3.4 * swing + (1 - side) * max(0, -step) * 0.8
        x0, x1 = (0, wide) if split is None else ((split, wide) if i > 0 else (0, split))
        pose = [x0, x1, reach, lift, bool(i != near and side)]
        limbs.append([leg(legs, *pose), pose])
    # Um pé está sempre no chão: o mais baixo estica até a sola, sem o corpo saltar.
    low = max(limbs, key=lambda q: q[0].get_bounding_rect().bottom)
    for _ in range(4):
        if (gap := sole - low[0].get_bounding_rect().bottom) <= 0:
            break
        low[1][3] -= gap
        low[0] = leg(legs, *low[1])
    for limb, _ in limbs:
        out.blit(limb, (0, 0))
    out.blit(body, (0, -rise))
    if view == "side":
        arm(out, angle, rise)
    return out


def arm(out, angle, rise):
    """Braço de perfil, com a manga, o antebraço e a luva do desenho parado."""
    swing = cos(angle)
    shoulder = pg.Vector2(39, 43 - rise)
    elbow = shoulder + (round(3 * swing), 4)
    wrist = elbow + (round(6 * swing), 8 - round(2 * max(0, swing)))
    for w, c in ((8, INK), (6, "#d98a55"), (4, "#ffbc78")):
        pg.draw.line(out, c, elbow, wrist, w)
    for w, c in ((10, INK), (7, "#23567c"), (4, "#3a7ba4")):
        pg.draw.line(out, c, shoulder, elbow, w)
        pg.draw.circle(out, c, elbow, w // 2 - 1)
    hand = wrist + (round(swing), 1)
    pg.draw.circle(out, INK, hand, 4)
    pg.draw.circle(out, "#2b3c52", hand, 3)
    pg.draw.line(out, "#5c7389", hand + (-1, -2), hand + (0, -2))
    pg.draw.line(out, "#ffbc78", hand + (-1, 2), hand + (1, 2))
