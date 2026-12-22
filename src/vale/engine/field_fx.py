"""Registered rider poses and world-space effects for exploration actions."""

from functools import lru_cache
from math import sin, cos, pi
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.actors import looks
from vale.engine.kanto import strip
from vale.engine.stage import along, easel, settle
from vale.engine import field_sheets as fs
from vale.gameplay.combat import fade, light, star, ripple, C
from vale.gameplay.field import BANKS, NODES, SPEED
from vale.paths import map_prop_path


@lru_cache(4)
def obstacle(kind, idx=0):
    from vale.engine import hm_fx
    if kind in hm_fx.ACTION_TO_HM:
        return hm_fx.scaled_frame(kind, idx, 128)
    return hm_fx.scaled_frame("cut", idx, 128)


def props(g, s, items):
    from vale.engine import hm_fx
    for id, (kind, q) in NODES.items():
        pt = q - g.cam
        if not s.get_rect().inflate(200, 200).collidepoint(pt):
            continue
        is_casting = g.field.casting in ("Cut", "Break") and g.field.node == id
        if id in g.progress.cleared and not is_casting:
            # Persistent cleared remnant (cut stump / rubble pile) drawn flat on the ground
            hm_fx.draw(s, kind, pt, 3, 128)
            continue
        idx = hm_fx.frame_index(g.field.phase) if is_casting else 0
        im = obstacle(kind, idx)
        pos = hm_fx.anchored_pos(kind, pt, 128)
        if is_casting and idx == 1:
            pos.x += round(3 * sin(g.t * 58))
        items.append((im, pos, pt.y))
        if not is_casting and q.distance_to(g.pos) < 130:
            star(s, pt - V(0, 62), 6 + 3 * sin(g.t * 5), "ffdf63")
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
    if key == "Surf":
        return surf(g, s, h, human)
    k = fade(f.phase, 0, 1)
    if f.exiting:
        k = 1 - k
    actor = g.companion
    sid = g.progress.form
    face = actor.facing
    row = fs.ROWS[face]
    col = fs.cycle(actor, key, g.t)
    air = key == "Fly"
    q = (f.start_pet - g.cam).lerp(h, fade(k, 0, 0.46))
    phase = g.t * 2 * pi * 2.05
    lift = f.elevation
    base = V(260, 382)
    canvas = easel((520, 434))
    if fs.exists(key, sid):
        img, foot, seat = fs.pose(key, sid, row, col)
    else:
        # Forms without a mount sheet retain their own native field poses.
        img = actor.pose(g.t)[0]
        r = img.get_bounding_rect()
        foot = V(img.get_width() / 2, actor.rig.anchor)
        seat = V(r.centerx, r.top + r.h * (0.15, 0.36, 0.36, 0.36)[row])
        if sid == "stantler":       # behind the withers, clear of the antlers
            side = r.w * (0.13 if row == 2 else -0.13) if row > 1 else 0
            seat = V(r.centerx + side, r.top + r.h * (0.27, 0.42, 0.5, 0.5)[row])
    at = base - foot - V(0, lift)
    if air and sid == "pidgeotto":
        wings(canvas, at + seat, img.get_bounding_rect().w, phase)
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
        rider, anchor = looks.rider(getattr(g, "look", None), key, row, col)
        point = (base + h - q).lerp(saddle, u) - V(0, 42 * sin(pi * u))
        canvas.blit(rider, point - V(rider.get_width() / 2, anchor))
        if row == 0 and u > 0.76:
            # Tails and raised wings pass behind the rider. Only the
            # foreground below the seat can overlap the rider's legs.
            clip = canvas.get_clip()
            top = 0 if sid == "stantler" else round(saddle.y - 6)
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
    return (q, settle(canvas), actor, 382)


def surf(g, s, h, human):
    """The trainer alone on the board. The board is made of the partner's power."""
    f = g.field
    actor = g.companion
    row, col = fs.ROWS[actor.facing], fs.cycle(actor, "Surf", g.t)
    canvas = easel((520, 434))
    base = V(260, 382)
    bob = V(0, 2 * sin(g.t * 2 * pi / 0.9))
    k = fade(f.phase, 0, 1)
    if f.exiting:
        k = 1 - k
    if k < 1:
        water, shore = (f.origin, f.dest) if f.exiting else (f.dest, f.origin)
        at = base + water - g.cam - h
        partner = base + f.start_pet - g.cam - h - V(0, actor.rig.tag * 0.45)
        grow = fade(k, 0.1, 0.42)
        if grow > 0.05:
            size = round(74 * grow)
            im = fs.board(row, max(4, size - size % 4))
            canvas.blit(im, im.get_rect(center=at - V(0, 4) + bob))
        for i in range(26):     # water leaves the partner and becomes the board
            u = (k * 1.9 - i * 0.03) % 1
            if k > 0.75 or k * 1.9 < i * 0.03:
                continue
            q = partner.lerp(at, u) + V(9 * sin(i * 2.4), 6 * cos(i * 3.1) - 46 * sin(pi * u))
            p.draw.circle(canvas, ("#e9fbff", "#7fdcf5", "#35a9e0")[i % 3], q, 2 + i % 3)
        u = fade(k, 0.42, 0.95)
        spot = (base + shore - g.cam - h).lerp(at + bob, u) - V(0, 46 * sin(pi * u))
        canvas.blit(human, spot - V(human.get_width() / 2, g.hero.rig.anchor))
        if k > 0.86:
            for i in range(14):
                v = (k - 0.86) / 0.14
                q = at + V((i - 6.5) * 7 * v, -26 * sin(pi * v) * (0.5 + i % 3 * 0.3))
                p.draw.circle(canvas, "#eafaff", q, 3 - 2 * v)
        ripple(s, at - base + h, 20 + 30 * k, "85dbef", 0.3 * grow)
        return (h, settle(canvas), actor, 382)
    im, line = looks.surfer(getattr(g, "look", None), row, col)
    canvas.blit(im, base + bob - V(im.get_width() / 2, line))
    for i in range(3):
        age = (g.t * 1.1 + i / 3) % 1
        ripple(s, h, 24 + age * 35, "85dbef", 0.23)
    return (h, settle(canvas), actor, 382)


def drained(g, pet):
    """Partner turning into water while the board appears, or coming back on landing."""
    f = g.field
    k = 1 - f.phase if f.exiting else f.phase
    v = fade(k, 0.3, 0.78)
    if v >= 1:
        return []
    tint = [round(c * v) for c in (40, 110, 170)]

    def change(im, k):
        im = im.copy()
        im.fill((*tint, 0), special_flags=p.BLEND_RGBA_ADD)
        return im

    im = along(change(pet, 1), pet, change)
    im.set_alpha(round(255 * (1 - v)))
    return [(f.start_pet - g.cam, im, g.companion)]


def actors(g, s, h, b, human, pet):
    f = g.field
    key = f.mode or f.casting
    if key in SPEED:
        first = drained(g, pet) if key == "Surf" and f.casting else []
        return first + [mount(g, s, h, human)]
    if key == "Teleport":
        hu, im = fs.teleport(g.progress.form, f.phase, getattr(g, 'look', None), g.hero.facing, human, g.hero.rig.anchor)
        return [
            (h, hu, g.hero, 112),
            (b, im, g.companion, round(im.get_height() * 0.87)),
        ]
    if key == "Blink":
        scale = max(0.03, abs(1 - 2 * f.phase) ** 1.6)
        hu, im = [along(p.transform.scale_by(a, scale), a, lambda q, k: p.transform.scale_by(q, scale)) for a in (human, pet)]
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
    if key in ("Cut", "Break"):
        # The bush/rock 4-frame sequence itself is Y-sorted inside props(); add subtle flying chips on impact.
        if u > 0.35:
            q = NODES[f.node][1] - g.cam - V(0, 24)
            v = (u - 0.35) / 0.65
            col = "#9ad64a" if key == "Cut" else "#9f8266"
            for i in range(12):
                pos = q + V(
                    (i * 47 % 140 - 70) * v,
                    18 * v - (42 + i % 4 * 9) * 4 * v * (1 - v),
                )
                p.draw.rect(s, col, (round(pos.x), round(pos.y), 4, 3))
        return
    if key == "Blind":
        q = foe - V(0, g.wild.rig.tag * 0.65)
        frame = strip("sand_attack", False)[min(3, int(4 * fade(u, 0.23, 0.81)))]
        size = int(125 * sin(pi * u))
        if size > 1:
            center = b.lerp(q, fade(u, 0, 0.49))
            s.blit(p.transform.scale(frame, (size, size)), center - V(size, size) * 0.5)
        if u > 0.45:
            v = (u - 0.45) / 0.55
            for i in range(22):
                pos = q + V(
                    (i * 47 % 177 - 88) * v,
                    25 * v - (50 + i % 6 * 10) * 4 * v * (1 - v),
                )
                p.draw.rect(s, "#ac6cd5", (*pos, 6, 4))
    elif key in ("Blink", "Teleport", "Flash"):
        color = "fff590" if key == "Flash" else "ce9eff"
        if key == "Blink":
            pose = g.hero.pose(g.t)[0]
            after = along(pose.copy(), pose, lambda q, k: q.copy())
            for i in range(1, 7):
                v = i / 7
                after.set_alpha(round(130 * max(0, 1 - abs(v - u) * 2) * sin(pi * u)))
                pos = f.origin.lerp(f.dest, v) - g.cam
                s.blit(after, after.get_rect(midbottom=pos))
                star(s, pos + V(0, -40 + 12 * sin(i * 4)), 9 * sin(pi * u), "a3fffe")
            return
        if key == "Flash":
            from vale.engine import hm_fx
            k = sin(pi * u)
            center = b - V(0, g.companion.rig.tag * 0.55)
            light(s, center, 175, (238, 198, 72), k)
            idx = hm_fx.frame_index(u)
            alpha = 255 if u < 0.78 else max(0, round(255 * (1 - (u - 0.78) / 0.22)))
            hm_fx.draw(s, "flash_light", center, idx, 160, alpha=alpha)
            return
        # The trainer carries the effect of the action pack. Only the partner glows here.
        k = sin(pi * u)
        light(s, h - V(0, 36), 110, (20, 80, 120), k * 0.4)
        light(s, b - V(0, 36), 130, (70, 60, 190), k * 0.5)
        for j in range(3):
            ripple(s, b - V(0, (j * 36 + u * 190) % 110), 54 * k, color)
        for i in range(20):
            star(s, b + V(56 * cos(i * 2.4 + u * 8), -120 * ((i / 20 + u) % 1)), 7 * k, color)
