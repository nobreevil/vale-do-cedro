"""Registered rider poses and world-space effects for exploration actions."""

from functools import lru_cache
from math import sin, cos, pi
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.engine.kanto import strip
from vale.gameplay.combat import fade, light, star, ripple, C
from vale.gameplay.field import BANKS, NODES, SPEED
from vale.paths import map_prop_path


@lru_cache(2)
def obstacle(kind):
    if kind == "Break":
        return p.transform.scale(
            p.image.load(map_prop_path("cedro_rock_se.png")), (77, 64)
        )
    rng = Random(58)
    s = p.Surface((92, 72), p.SRCALPHA)
    for j in range(24):
        x = rng.randrange(10, 80)
        p.draw.lines(
            s, "#382327", False, [(46, 67), (x, 41), (x + rng.randrange(-8, 9), 19)], 5
        )
    for i in range(220):
        x = rng.randrange(7, 85)
        y = rng.randrange(10, 55) + int(abs(x - 46) * 0.18)
        v = V(rng.choice([-5, 6]), -6)
        pt = V(x, y)
        color = rng.choice(
            ["#578c22", "#309143", "#74a22a", "#afc63a"]
            if y < 36
            else ["#305723", "#22502a", "#498635"]
        )
        p.draw.polygon(
            s, "#102f23", [pt + V(-4, 1), pt + v * 1.4, pt + V(5, 1), pt + V(0, 6)]
        )
        p.draw.polygon(s, color, [pt + V(-3, 1), pt + v, pt + V(3, 1), pt + V(0, 3)])
        if i % 13 == 0:
            p.draw.circle(s, "#93203a", pt, 4)
            p.draw.circle(s, "#ff7860", pt - V(1, 1), 2)
    return s


def props(g, s, items):
    for id, (kind, q) in NODES.items():
        if id in g.progress.cleared:
            continue
        pt = q - g.cam
        if not s.get_rect().inflate(200, 200).collidepoint(pt):
            continue
        im = obstacle(kind)
        pos = pt - V(im.get_width() / 2, im.get_height() - 7)
        if g.field.casting and g.field.node == id:
            pos.x += round(3 * sin(g.t * 58))
        items.append((im, pos, pt.y))
        if q.distance_to(g.pos) < 130:
            star(s, pt - V(0, 76), 6 + 3 * sin(g.t * 5), "ffdf63")
    for bank, shore in BANKS:
        q = shore - g.cam
        if not s.get_rect().collidepoint(q):
            continue
        ripple(s, q, 14 + 4 * sin(g.t * 3), "a1deff")
        y = q.y + 2 * sin(g.t * 4)
        p.draw.line(s, "#41252a", (q.x, y), (q.x, y - 18), 4)
        p.draw.circle(s, "#95272b", (q.x, y - 9), 8)
        p.draw.circle(s, "#ff5121", (q.x, y - 11), 7)
        p.draw.line(s, "white", (q.x - 6, y - 10), (q.x + 6, y - 10), 3)


def wings(s, base, w, t):
    # A shoulder, wrist and six overlapping primary feathers per side.
    for side in (-1, 1):
        a = base + V(side * w * 0.13, 0)
        b = a + V(side * w * 0.34, w * 0.34 * sin(t))
        c = b + V(side * w * 0.48, w * 0.44 * sin(t - 0.68))
        for i in range(6):
            k = i / 6
            root = a.lerp(b, 0.98 - k * 0.8)
            tip = c.lerp(b, 0.9 * k) + V(-side * w * k * 0.12, w * k * 0.44)
            pts = [
                root - V(0, w * 0.08),
                tip,
                tip + V(-side * w * 0.12, w * 0.11),
                root + V(0, w * 0.15),
            ]
            p.draw.polygon(s, "#47232b", pts)
            p.draw.polygon(
                s, "#efd190" if i % 2 else "#d9a464", [v.lerp(root, 0.1) for v in pts]
            )
            p.draw.lines(s, "#5a352d", True, pts, 2)
        for color, n in [("#482633", 0.22), ("#b56534", 0.17), ("#e39a53", 0.10)]:
            p.draw.lines(s, color, False, [a, b, c.lerp(b, 0.48)], round(w * n))


def mount(g, s, h, human):
    f = g.field
    key = f.mode or f.casting
    u = fade(f.phase, 0, 1)
    k = 1 - u if f.exiting else u
    actor = g.companion
    face = actor.facing
    sid = g.progress.form
    phase = g.t * 9
    air = key == "Fly"
    sea = key == "Surf"
    if air or sea:
        view = ("east", "east", "south", "west", "west", "west", "north", "east")[face]
        img = actor.rig.draw(g.t, phase, air, view)[0]
    else:
        img = actor.pose(g.t)[0]
    r = img.get_bounding_rect()
    q = (f.start_pet - g.cam).lerp(h, fade(k, 0, 0.46))
    lift = round(
        k
        * (
            (64 + 6 * sin(phase - 0.4))
            if air
            else (3 * sin(g.t * 5) - r.h * 0.2) if sea else 0
        )
    )
    bob = (
        round(2 * sin(2 * actor.phase)) if actor.walking and not sea and not air else 0
    )
    base = V(220, 330)
    canvas = p.Surface((440, 360), p.SRCALPHA)
    origin = base - V(img.get_width() / 2, actor.rig.anchor + lift - bob)
    rect = r.move(origin)
    if air and sid in ("pidgeotto", "pidgeot", "fearow"):
        wings(canvas, V(rect.centerx, rect.centery), r.w, phase)
    canvas.blit(img, origin)
    if sea:
        canvas.fill((0, 0, 0, 0), (0, 330, 440, 30))
        for i in range(4):
            a = (g.t * 1.25 + i / 4) % 1
            ripple(
                s,
                q + V(0, 3),
                max(18, r.w * 0.33) + a * 36,
                "c2ffff" if i % 2 else "54cbee",
                0.26,
            )
        for i in range(30):
            x = sin(i * 2.4) * r.w * 0.42
            p.draw.circle(canvas, "#b3f8ff", (220 + x, 329 + 2 * sin(g.t * 7 + i)), 2)
    if air:
        for j in range(6):
            v = (g.t * 1.7 + j / 6) % 1
            if actor.walking:
                a = (
                    q
                    + V(0, -lift - r.h * 0.4)
                    + V((j % 2 * 2 - 1) * (35 + j * 5), -v * 56).rotate(face * 45 - 90)
                )
                p.draw.line(
                    s, "#c2fbff", a, a - V(16 * sin(pi * v), 0).rotate(face * 45), 1
                )
    if not sea:
        shadow = p.Surface((164, 46), p.SRCALPHA)
        radius = min(80, actor.rig.shadow[0])
        p.draw.ellipse(
            shadow,
            (18, 14, 32, 117 if not air else 75),
            (82 - radius, 14, 2 * radius, 18),
        )
        s.blit(shadow, q - V(82, 23))
    # Sit over the torso, behind the neck in the south view.
    side = 1 if face in (0, 1, 7) else -1 if face in (3, 4, 5) else 0
    seat = 0.57 if sid == "stantler" else 0.69 if key == "Ride" else 0.72
    if sid in ("wartortle", "blastoise"):
        seat = 0.67
    saddle = V(rect.centerx - side * r.w * 0.09, rect.bottom - r.h * seat)
    if not side:
        saddle.y = rect.top + (min(10, r.h * 0.12) if face == 2 else r.h * 0.38)
    if face == 2 and sid in ("stantler", "arcanine"):
        saddle.y += 9
    if k > 0.32:
        cut = human.subsurface(human.get_bounding_rect())
        rider = p.transform.scale_by(cut, 0.85)
        rider = rider.subsurface(
            (0, 0, rider.get_width(), int(rider.get_height() * 0.82))
        )
        progress = fade(k, 0.32, 0.89)
        pos = (base + h - q).lerp(saddle + V(0, 7), progress)
        pos.y -= sin(pi * progress) * 35
        if side and progress > 0.8:
            p.draw.ellipse(canvas, "#452034", (pos.x - 13, pos.y - 10, 26, 12))
            p.draw.line(canvas, "#1b283c", pos, pos + V(6 * side, 9), 9)
            p.draw.line(
                canvas, "#85372c", pos + V(4 * side, 10), pos + V(12 * side, 10), 6
            )
        canvas.blit(rider, rider.get_rect(midbottom=pos))
        if face == 2 and k > 0.7:
            head = p.Rect(r.x, r.y, r.w, int(r.h * 0.54))
            canvas.blit(img, origin + V(head.topleft), head)
    else:
        point = h - V(0, 4 * sin(pi * k / 0.32))
        s.blit(human, point - V(human.get_width() / 2, g.hero.rig.anchor))
    return (q, canvas, actor, 330)


def actors(g, s, h, b, human, pet):
    f = g.field
    key = f.mode or f.casting
    if key in SPEED:
        return [mount(g, s, h, human)]
    if key in ("Blink", "Teleport"):
        scale = max(0.03, abs(1 - 2 * f.phase) ** 1.6)
        hu = p.transform.scale_by(human, scale)
        im = p.transform.scale_by(pet, scale)
        return [
            (h, hu, g.hero, round(g.hero.rig.anchor * scale)),
            (b, im, g.companion, round(g.companion.rig.anchor * scale)),
        ]
    if key in ("Cut", "Break"):
        target = NODES[f.node][1] - g.cam
        leap = sin(pi * f.phase)
        approach = (
            target - (target - b).normalize() * min(48, b.distance_to(target) * 0.6)
            if target != b
            else b
        )
        b = b.lerp(approach, leap) - V(0, 38 * sin(pi * min(1, f.phase * 2)))
        pet = g.companion.pose(g.t, brace=leap)[0]
    return [(h, human, g.hero), (b, pet, g.companion)]


def overlay(g, s, h, b, foe):
    f = g.field
    key = f.casting
    u = f.phase
    if f.flash_until > g.t:
        light(s, h - V(0, 40), 220, (45, 37, 15), min(1, f.flash_until - g.t))
        star(s, h + V(32, -86 + sin(g.t * 4) * 6), 9, "fff39b")
    if f.blind_target is g.wild and f.blind_until > g.t and g.hp:
        for j in range(7):
            star(
                s,
                foe
                + V(
                    27 * cos(j * 6.28 / 7 + g.t * 4),
                    -g.wild.rig.tag * 0.74 + 7 * sin(j * 6.28 / 7 + g.t * 4),
                ),
                5,
                "e495ff",
            )
    if not key:
        return
    if key in ("Cut", "Break", "Blind"):
        q = (
            foe - V(0, g.wild.rig.tag * 0.65)
            if key == "Blind"
            else NODES[f.node][1] - g.cam - V(0, 23)
        )
        name = {"Cut": "slash", "Break": "rock_throw", "Blind": "sand_attack"}[key]
        frame = strip(name, False)[min(3, int(4 * fade(u, 0.23, 0.81)))]
        size = int(125 * sin(pi * u))
        if size > 1:
            center = b.lerp(q, fade(u, 0, 0.49)) if key == "Blind" else q
            s.blit(p.transform.scale(frame, (size, size)), center - V(size, size) * 0.5)
        if u > 0.45:
            v = (u - 0.45) / 0.55
            for i in range(22):
                pos = q + V(
                    (i * 47 % 177 - 88) * v,
                    25 * v - (50 + i % 6 * 10) * 4 * v * (1 - v),
                )
                p.draw.rect(
                    s,
                    (
                        "#a1d647"
                        if key == "Cut"
                        else "#95785e" if key == "Break" else "#ac6cd5"
                    ),
                    (*pos, 6, 4),
                )
    elif key in ("Blink", "Teleport", "Flash"):
        color = "fff590" if key == "Flash" else "ce9eff"
        if key == "Blink":
            after = g.hero.pose(g.t)[0].copy()
            for i in range(1, 7):
                v = i / 7
                after.set_alpha(round(130 * max(0, 1 - abs(v - u) * 2) * sin(pi * u)))
                pos = f.origin.lerp(f.dest, v) - g.cam
                s.blit(after, after.get_rect(midbottom=pos))
                star(s, pos + V(0, -40 + 12 * sin(i * 4)), 9 * sin(pi * u), "a3fffe")
            return
        if key == "Teleport":
            center = h - V(0, 45)
            ring = strip("teleport", False)[int(u * 8) % 4]
            radius = round(118 * sin(pi * u))
            if radius > 3:
                s.blit(
                    p.transform.scale(ring, (2 * radius, 2 * radius)),
                    center - V(radius, radius),
                )
            for i in range(14):
                a = center + V(radius * 0.7, 0).rotate(360 * u + i * 360 / 14)
                star(s, a, 7 * sin(pi * u), "a0f4ff")
        for q in (h, b):
            k = sin(pi * u)
            light(
                s,
                q - V(0, 36),
                130,
                (193, 132, 34) if key == "Flash" else (129, 35, 204),
                k,
            )
            for j in range(3):
                ripple(s, q - V(0, (j * 36 + u * 190) % 110), 54 * k, color)
            for i in range(20):
                star(
                    s,
                    q + V(56 * cos(i * 2.4 + u * 8), -120 * ((i / 20 + u) % 1)),
                    7 * k,
                    color,
                )
