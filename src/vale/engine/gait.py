"""Passada de Kaio, movida pela distância andada.

As pernas são as do próprio desenho parado: cada uma balança a partir do quadril,
linha por linha, e o sapato acompanha inteiro. Assim o tecido, o contorno e o
tamanho dos pés são os mesmos parado e andando.
"""

from functools import lru_cache
from math import cos, pi, sin, tau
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
    "side": ((0, 44),),
    "up": ((0, 32), (53, 80)),
    "back": ((0, 29), (51, 80)),
}
HAND_END = 62


# Braço de perfil: manga fixa no ombro, antebraço e luva balançam a partir do cotovelo.
ELBOW, WRIST = 45, 59
FOREARM = ((33, 47, 7, 9), (33, 56, 10, 5))
# No perfil o desenho parado mostra os dois tênis. Estas áreas são da perna de trás.
FAR_LEG = ((48, HIP - 4, 32, 12), (47, 65, 33, 3), (45, 67, 35, 3), (46, 70, 34, 2), (49, 72, 31, 2), (50, 74, 30, 14))
# Sobras da outra perna presas ao pé esquerdo nas costas em diagonal.
SCRAPS = {"up": ((41, 60, 1, 9), (39, 74, 3, 14))}


@lru_cache(16)
def pieces(base, view):
    """Desenho parado separado em pernas, corpo e, de perfil, antebraço."""
    legs, body, arm = base.copy(), base.copy(), None
    wide, tall = base.get_size()
    body.fill((0, 0, 0, 0), (0, HIP + 1, wide, tall))
    for x0, x1 in HANDS[view]:
        at = (x0, HIP - 4, x1 - x0, HAND_END - HIP + 4)
        if view != "side":
            body.blit(base, at, at)
        # A calça continua por trás da mão, espelhada das linhas logo abaixo.
        legs.fill((0, 0, 0, 0), at)
        for y in range(HIP - 4, HAND_END):
            legs.blit(base, (x0, y), (x0, min(2 * HAND_END - y, 67), x1 - x0, 1))
    if view == "side":
        # Uma perna só, com o contorno refeito onde ela encostava na outra.
        for at in FAR_LEG:
            legs.fill((0, 0, 0, 0), at)
        for at in ((47, HIP - 4, 1, 12), (46, 65, 1, 2), (45, 67, 1, 3), (46, 70, 1, 2), (48, 72, 1, 2)):
            legs.fill(INK, at)
        arm = like(base)
        for at in FOREARM:
            arm.blit(base, at, at)
        # Jaqueta que aparece quando o braço sai da frente.
        body.fill(INK, (33, 47, 1, 11))
        body.fill("#1b3952", (34, 47, 6, 10))
        body.fill(INK, (34, 56, 9, 2))
    if view == "up":
        left = like(base)
        left.blit(legs, (0, 0), (0, 0, VIEWS[view][0], tall))
        for at in SCRAPS[view]:
            left.fill((0, 0, 0, 0), at)
        left.fill(INK, (41, 69, 1, 4))
        legs.fill((0, 0, 0, 0), (0, 0, VIEWS[view][0], tall))
        legs.blit(left, (0, 0))
    return legs, body, arm


def bend(base, top, x0, x1, shift, lift=0, dark=False):
    """Um membro do desenho dobrado: `shift(y)` diz quanto cada linha avança."""
    out = like(base)
    # Trabalha nos pontos da imagem: na versão nítida a borda não fica em degraus.
    k = getattr(base, "k", 1)
    src, dst = getattr(base, "real", base), getattr(out, "real", out)
    # Perna de apoio esticada até o chão: a linha dupla cobre o vão entre as linhas.
    thick = 2 if lift < 0 else 1
    left, wide = round(x0 * k), round(x1 * k) - round(x0 * k)
    for y in range(round(top * k), src.get_height()):
        raised = lift * max(0, min(1, (y / k - HIP) / (ANKLE - HIP)))
        dst.blit(src, (left + round(shift(y / k) * k), y - round(raised * k)), (left, y, wide, thick))
    if dark:
        out.fill((178, 184, 200, 255), special_flags=pg.BLEND_RGBA_MULT)
    return out


def leg(base, x0, x1, reach, lift, dark, knee=0, root=0):
    """Uma perna inclinada até `reach`, com o joelho `knee` à frente e o pé erguido `lift`."""
    def shift(y):
        k = max(0, min(1, (y - HIP) / (ANKLE - HIP)))
        return root + reach * k + knee * sin(pi * k)
    return bend(base, HIP - 4, x0, x1, shift, lift, dark)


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
    legs, body, forearm = pieces(base, view)
    sole = legs.get_bounding_rect().bottom
    limbs = []
    for i in (-near, near):
        step = i * cos(angle)
        swing = max(0, -i * sin(angle))
        reach = side * step * 7
        lift = 3.4 * swing + (1 - side) * max(0, -step) * 0.8
        x0, x1 = (0, wide) if split is None else ((split, wide) if i > 0 else (0, split))
        pose = [x0, x1, reach, lift, bool(i != near and side), side * swing * 2, 0 if split else 1 if i == near else 4]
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
    if forearm:
        swing = -4.5 * cos(angle)
        reach = lambda y: swing * max(0, min(1, (y - ELBOW) / (WRIST - ELBOW)))
        out.blit(bend(forearm, ELBOW, 0, wide, reach), (0, -rise))
    return out
