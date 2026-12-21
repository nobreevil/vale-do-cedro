"""Distance-driven trainer gait. The sprite's belt is the common hip pivot."""

from math import cos, sin, tau
import pygame as pg

# Waist center, projected forward axis, projected hip spacing, near leg.
VIEWS = {
    "front": (44, 0, 7, 1),
    "down": (44, 0.72, 5, -1),
    "side": (44, 1, 1, -1),
    "up": (43, 0.72, 5, 1),
    "back": (40, 0, 7, 1),
}


def walk(base, view, phase):
    center, side, gap, near = VIEWS[view]
    angle = tau * int((phase % tau) * 16 / tau) / 16
    out = pg.Surface(base.get_size(), pg.SRCALPHA)
    lift = round(1.8 * sin(angle) ** 2)
    ink = "#101426"

    def stroke(a, b, width, color):
        pg.draw.line(out, color, a, b, width)
        pg.draw.circle(out, color, b, width // 2)

    for i in (-near, near):
        step = i * cos(angle)
        swing = max(0, -i * sin(angle))
        bend = round(4 * swing)
        hip = (center + i * gap, 54 - lift)
        ankle = (
            round(hip[0] + side * step * 12),
            72 - bend - round((1 - side) * max(0, -step) * swing * 4),
        )
        knee = (
            round((hip[0] + ankle[0]) / 2 + side * (1 + 4 * swing)),
            62 - lift - bend,
        )
        for w, c in [
            (13, ink),
            (9, "#182b44"),
            (6, "#26496a" if i == near else "#203854"),
        ]:
            stroke(hip, knee, w, c)
            stroke(knee, ankle, w, c)
        stroke((knee[0] - 2, knee[1]), (knee[0] + 1, knee[1] - 1), 2, "#497596")
        x, y = ankle
        x += round(side * 2)
        for offset, w, h, c in [
            (0, 15, 9, ink),
            (-1, 11, 6, "#65798a"),
            (-1, 11, 3, "#d74f32"),
            (2, 11, 2, "#d2e3dc"),
        ]:
            pg.draw.rect(
                out, c, (x - w // 2, y + offset - h // 2, w, h), border_radius=3
            )
        pg.draw.rect(out, "#ffe8bf", (x - 2, y - 2, 4, 2))
    out.blit(base, (0, -lift), (0, 0, 80, 57))
    # Carry the glove opposite the near foot, keeping the shoulder fixed.
    if view == "side":
        pg.draw.rect(out, "#1b3952", (34, 46 - lift, 9, 11))
        pg.draw.rect(out, "#102238", (33, 50 - lift, 3, 7))
        wrist = (37 + round(10 * cos(angle)), 54 - lift - round(3 * cos(angle) ** 2))
        shoulder = (39, 43 - lift)
        for w, c in [(11, ink), (7, "#ba663d"), (4, "#ffbc78")]:
            stroke(shoulder, wrist, w, c)
        pg.draw.circle(out, ink, wrist, 6)
        pg.draw.circle(out, "#3e5974", wrist, 4)
        pg.draw.circle(out, "#abb8c3", (wrist[0] - 2, wrist[1] - 2), 2)
    return out
