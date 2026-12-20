"""Registered rider poses and world-space effects for exploration actions."""

from functools import lru_cache
from math import sin, cos, pi
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.engine.kanto import strip
from vale.engine import field_sheets as fs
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
    k = fade(f.phase, 0, 1)
    if f.exiting:
        k = 1 - k
    actor = g.companion
    sid = g.progress.form
    face = actor.facing
    row = fs.ROWS[face]
    col = fs.cycle(actor, key, g.t)
    air = key == "Fly"
    sea = key == "Surf"
    q = (f.start_pet - g.cam).lerp(h, fade(k, 0, 0.46))
    phase = g.t * 2 * pi * 2.05
    lift = k * (64 + 5 * sin(phase - 0.4)) if air else 0
    base = V(260, 382)
    canvas = p.Surface((520, 434), p.SRCALPHA)
    if fs.exists(key, sid):
        img, foot, seat = fs.pose(key, sid, row, col)
    else:
        # Forms without a mount sheet retain their own native field poses.
        img = actor.pose(g.t)[0]
        r = img.get_bounding_rect()
        foot = V(img.get_width() / 2, actor.rig.anchor)
        seat = V(r.centerx, r.top + r.h * (0.15, 0.36, 0.36, 0.36)[row])
        if sea:
            foot.y -= r.h * 0.2
    at = base - foot - V(0, lift)
    if air and sid == "pidgeotto":
        wings(canvas, at + seat, img.get_bounding_rect().w, phase)
    if sea:
        # The trainer balances on the supplied board alongside the swimmer.
        offset = img.get_bounding_rect().w * 0.26 + 12
        at.x -= offset * k
        at.y += 2 * sin(g.t * 5)
        canvas.blit(img, at)
        canvas.fill((0, 0, 0, 0), (0, round(base.y + 6), 520, 46))
        board = fs.scaled("surf_prancha", "player", row * 3 + col, 93)
        pivot = base + V(offset * k, -7 + 2 * sin(g.t * 5 + 0.5))
        if k > 0.14:
            canvas.blit(board, board.get_rect(center=pivot))
            for i in range(3):
                age = (g.t * 1.1 + i / 3) % 1
                ripple(s, q + V(offset, 0), 24 + age * 35, "85dbef", 0.23)
        saddle = pivot + V(0, 3)
    else:
        saddle = at + seat
        shadow = p.Surface((184, 46), p.SRCALPHA)
        radius = min(87, actor.rig.shadow[0])
        p.draw.ellipse(
            shadow, (18, 14, 32, 80 if air else 125), (92 - radius, 14, 2 * radius, 18)
        )
        s.blit(shadow, q - V(92, 23))
        if air and actor.walking:
            for j in range(5):
                v = (g.t * 1.7 + j / 5) % 1
                a = (
                    q
                    + V(0, -lift - 28)
                    + V((j % 2 * 2 - 1) * (35 + j * 5), -v * 56).rotate(face * 45 - 90)
                )
                p.draw.line(
                    s, "#bce3ee", a, a - V(15 * sin(pi * v), 0).rotate(face * 45), 1
                )
        canvas.blit(img, at)
    # Both layers share the same directional row and phase. Keep hands,
    # boots, scarf and body together through the jump and landing.
    u = fade(k, 0.24, 0.84)
    if u > 0:
        rider = fs.scaled(key, "player", row * 3 + col, 76 if not sea else 78)
        foot_y = rider.get_bounding_rect().bottom
        point = (base + h - q).lerp(saddle, u) - V(0, 42 * sin(pi * u))
        anchor = foot_y if sea else foot_y - 14
        if key == "Ride":
            anchor = round(fs.RIDER_HIPS[row][col] * rider.get_height() / 64)
        canvas.blit(rider, point - V(rider.get_width() / 2, anchor))
        if row == 0 and not sea and u > 0.76:
            # Tails and raised wings pass behind the rider. Only the
            # foreground below the seat can overlap the rider's legs.
            clip = canvas.get_clip()
            top = round(saddle.y - 6)
            if key == "Ride" and sid == "rapidash":
                # Forelock in front of the torso, legs straddling the neck.
                radius = round(img.get_width() * 5 / 64)
                top = round(at.y + img.get_height() * 22 / 64)
                for width in (2, 3, 4):
                    r = round(width * img.get_width() / 64)
                    canvas.set_clip(
                        (round(saddle.x) - r, top - (5 - width) * 2, 2 * r, 2)
                    )
                    canvas.blit(img, at)
                canvas.set_clip(
                    (
                        round(saddle.x) - radius,
                        top,
                        2 * radius,
                        canvas.get_height() - top,
                    )
                )
            else:
                canvas.set_clip((0, top, canvas.get_width(), canvas.get_height() - top))
            canvas.blit(img, at)
            canvas.set_clip(clip)
    else:
        canvas.blit(human, base + h - q - V(human.get_width() / 2, g.hero.rig.anchor))
    return (q, canvas, actor, 382)


def actors(g, s, h, b, human, pet):
    f = g.field
    key = f.mode or f.casting
    if key in SPEED:
        return [mount(g, s, h, human)]
    if key == "Teleport":
        hu, im = fs.teleport(g.progress.form, f.phase)
        return [
            (h, hu, g.hero, 83),
            (b, im, g.companion, round(im.get_height() * 0.87)),
        ]
    if key == "Blink":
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
            radius = round(80 * sin(pi * u) ** 4)
            if radius > 3 and abs(u - 0.5) < 0.11:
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
