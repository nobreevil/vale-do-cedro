"""Moradores em cinco vistas. Motion espelha o perfil e controla o ciclo do passo."""

from math import sin, cos, pi, asin
from functools import partial
import pygame as pg
from vale.engine.motion import Rig, Temperament
from vale.engine.paint import volume, finish, tint

# Altura, ritmo, velocidade, casaco, calças e cabelo.
PEOPLE = {
    "guide": (68, 16, 43, "537046", "523e34", "ded6c8"),
    "scout": (65, 23, 66, "89a14b", "895432", "653720"),
    "miner": (78, 18, 51, "926040", "55443b", "523023"),
    "angler": (74, 17, 37, "ec9227", "334358", "593e32"),
    "leader": (82, 19, 58, "bf3431", "423341", "352632"),
}


def resident(key, t, phase, walking, view, mood, attention=0, **action):
    h, _, _, coat, pants, hair = PEOPLE[key]
    canvas = pg.Surface((108, 110), pg.SRCALPHA)
    ink = "281c29"
    skin = "f4af74"
    gold = "f6bd58"

    def ball(c, x, y, w, r):
        volume(canvas, c, x, y, w, r)

    def line(c, a, b, w=1):
        pg.draw.line(canvas, "#" + c, a, b, w)

    def poly(c, *points):
        pg.draw.polygon(canvas, "#" + c, points)

    def limb(c, a, b, r):
        line(ink, a, b, 2 * r + 2)
        line(c, a, b, 2 * r)
        line(tint_hex(c), (a[0] - r // 2, a[1]), (b[0] - r // 2, b[1]), 2)
        ball(c, *b, r, r)

    def tint_hex(c):
        return bytes(tint(c, 1.15)).hex()

    fx, fy = {
        "side": (1, 0),
        "front": (0, 1),
        "back": (0, -1),
        "up": (0.72, -0.7),
        "down": (0.72, 0.7),
    }[view]
    rear = fy < 0
    side = view == "side"
    x = 54
    ground = 92
    stride = sin(phase) if walking else 0
    bob = round(1.6 * abs(stride)) if walking else int(mood.breath > 0.25)
    hip = ground - round(h * 0.30) - bob
    y = hip - round(h * 0.34) - int(attention > 0.5)
    face = y - 11
    width = (10 if side else 13) + (key in ("leader", "miner"))

    # O pé de apoio recua a mesma distância que o quadril avança.
    def foot(i):
        a = phase + (pi if i < 0 else 0)
        f = (2 / pi) * asin(sin(a)) * 10 if walking else 0
        lift = max(0, cos(a)) * 6 if walking else 0
        dx = round(f * fx + i * 6 * abs(fy))
        dy = round(f * fy * 0.42 - i * 2 * fx - lift)
        return x + dx, ground - 5 + dy

    for i in sorted((-1, 1), key=lambda i: foot(i)[1]):
        u, v = foot(i)
        knee = (
            round((x + u) / 2 + i * abs(fy) * 3 + fx * max(0, ground - v - 6)),
            hip + 10,
        )
        shade = pants if i < 0 else bytes(tint(pants, 0.72)).hex()
        limb(shade, (x + round(i * 5 * abs(fy)), hip - 2), knee, 5)
        limb(shade, knee, (u, v), 4)
        ball(ink, u + fx * 2, v, 7, 5)
        ball("70412b", u + fx * 2, v - 1, 6, 4)
        line("bc8150", (u - 3, v - 2), (u + 3, v - 2), 2)
    if key == "leader":
        tail = x - 12 - round(6 * fx + 3 * stride)
        poly("762132", (x - 11, y), (x + 8, y), (x + 6, hip + 10), (tail, hip + 14))

    def arm(i):
        carried = i == -1 and key != "leader"
        u = x + round(i * width * abs(fy))
        v = y + 6 - i * 2
        reach = round((10 if carried else -i * stride * 9) * fx)
        hand = (
            u + reach + round(i * 3 * abs(fy)),
            hip - (7 if carried else 0) + round(i * stride * fy * 4),
        )
        a, b = hand
        if carried:
            if key == "guide":
                line("4b2a23", (a, ground - 2), (a + 2, b - 14), 5)
                line("bd8851", (a - 1, ground - 2), (a + 1, b - 14), 2)
                ball("8b572e", a + 2, b - 14, 5, 5)
            # O cabo parte da mão. No perfil, a ferramenta fica à frente do rosto.
            d = 1 if side else -1
            outer = a + d * (20 if side else 24)
            if key == "angler":
                line("502c1d", (a - d * 3, b + 6), (outer, b - 44), 3)
                line("ecb165", (a, b), (outer, b - 44))
                line("dedcc6", (outer, b - 44), (outer, b - 18))
                ball("df4332", outer, b - 17, 2, 3)
            if key == "miner":
                line("502b17", (a - d * 5, b + 8), (outer, y - 11), 5)
                line("d79b58", (a - d * 5, b + 8), (outer, y - 11), 2)
                poly(
                    "3e3945",
                    (outer - d * 12, y - 17),
                    (outer, y - 15),
                    (outer + d * 10, y - 6),
                    (outer, y - 9),
                )
                line("c1c9d1", (outer - d * 11, y - 17), (outer + d, y - 14), 2)
            if key == "scout":
                line("693e1a", (a - d * 4, b + 6), (outer, y - 14), 3)
                net = pg.Rect(outer - 10, y - 36, 21, 25)
                pg.draw.ellipse(canvas, "#b8d5d6", net)
                for j in (-4, 0, 4):
                    line("8399a1", (outer - 4 + j, y - 31), (outer + 4 + j, y - 15))
                pg.draw.ellipse(canvas, "#4f5463", net, 2)
        elbow = (u + round(i * 3 * abs(fy)) - 2, v + 8)
        limb(coat, (u, v), elbow, 5)
        limb(pants if key in ("leader", "miner") else coat, elbow, hand, 4)
        ball(skin, a, b, 4, 4)
        if key == "leader":
            ball("8d2732", u, v, 7, 6)
            line(gold, (u - 5, v + 2), (u + 4, v + 3), 2)

    arm(1)
    ball(coat, x, y + 12, width + 1, round((hip - y) * 0.64))
    if not rear:
        seam = x + round(fx * (width - 2))
        line("513535", (seam, y + 2), (seam, hip - 2), 2)
        for j in (7, 13, 19):
            ball(gold, seam, y + j, 1, 1)
    line("513122", (x - width, hip - 2), (x + width, hip - 2), 5)
    ball(gold, x + fx * 6, hip - 2, 3, 2)
    if key in ("miner", "scout", "angler") and view not in ("front", "down"):
        pack = x - round(fx * 10)
        ball("77452c", pack, y + 11, 9, 12)
        ball("b5733d", pack, y + 6, 9, 6)
        ball(gold, pack, y + 10, 2, 2)
    arm(-1)
    # Pescoço e rosto giram juntos. Em perfil fica visível um único olho.
    ball(coat, x, y, 13, 5)
    if rear and key == "leader":
        poly("982433", (x - 11, y), (x + 11, y), (x + 13, hip + 10), (tail, hip + 14))
        line(gold, (tail, hip + 12), (x + 12, hip + 8), 2)
    ball(hair, x, face - 2, 14, 15)
    if not rear:
        center = x + round(5 * fx)
        ball(skin, center, face + 2, 12, 12)
        if key in ("guide", "angler"):
            ball(hair, center, face + 10, 11, 7)
            ball(skin, center + 2 * fx, face + 7, 6, 3)
        ball(skin, center + round(fx * 11), face + 4, 3, 3)
        for off in ([5] if side else [-5, 5]):
            eye = center + off + round(2 * fx)
            if key == "guide":
                pg.draw.circle(canvas, "#594138", (eye, face + 2), 5, 1)
            if mood.blink:
                line(ink, (eye - 2, face + 2), (eye + 2, face + 2))
            else:
                ball(ink, eye, face + 2, 2, 3)
                ball("fff5df", eye, face + 1, 1, 1)
            line(hair, (eye - 3, face - 3), (eye + 2, face - 2), 2)
        line(
            "964834",
            (center + round(fx * 6) - 2, face + 8),
            (center + round(fx * 6) + 2, face + 8),
        )
        if fx:
            ball(skin, x - 5, face + 3, 3, 4)
    if key in ("scout", "miner", "angler"):
        color = {"miner": "f7aa1b", "scout": "d79946", "angler": "314661"}[key]
        ball(color, x, face - 9, 15, 10)
        brim = 21 if key == "scout" else 16
        ball("523126", x + 2 * fx, face - 5, brim, 4)
        ball(color, x + 2 * fx, face - 7, brim, 4)
        if key == "miner" and not rear:
            ball("423841", x + fx * 13, face - 10, 6, 6)
            ball("fff9c2", x + fx * 13, face - 10, 4, 4)
    elif key == "leader":
        for k in range(-12, 13, 6):
            poly(
                hair,
                (x + k - 4, face - 6),
                (x + k - 4, face - 19 - abs(k) // 3),
                (x + k + 7, face - 6),
            )
        ball(hair, x, face - 10, 14, 7)
    elif not rear:
        ball("ecc099", x + 3 * fx, face - 8, 10, 7)
    return finish(canvas, 1), []


def resident_rigs():
    return {
        key: Rig(
            partial(resident, key),
            speed,
            40,
            92,
            (17, 6),
            height,
            Temperament(breaths=rate, curiosity=135),
            pixel_step=1,
            pre_finished=True,
            gait_frames=12,
        )
        for key, (height, rate, speed, *_) in PEOPLE.items()
    }
