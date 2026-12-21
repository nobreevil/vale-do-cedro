"""Three synchronized PC scene studies. No save file or main-map changes."""

import sys
from pathlib import Path
from math import sin, cos, radians, pi
from test_clinic import Motion, RIGS, V, p
from vale.engine.render import draw_group
from vale.ui.design import face

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "world"))
from studies import Ward, coast

NAMES = ("Enxaimel", "Pomar", "Vila costeira", "Isométrica", "Farol")
TONES = ("#ffac78", "#c8ed80", "#7ee6ef", "#c6beff", "#ffcb80")


def badge(screen, k, x, y):
    p.draw.rect(screen, "#102032", (x, y, 236, 53), border_radius=13)
    p.draw.rect(screen, TONES[k], (x + 6, y + 6, 41, 41), border_radius=9)
    im = face(26, True).render("ABCDE"[k], True, "#102032")
    screen.blit(im, im.get_rect(center=(x + 26, y + 26)))
    screen.blit(face(25, True).render(NAMES[k], True, "#fff8e6"), (x + 60, y + 10))


def project(k, x, y):
    # Ground-plane transform from the two Blender cameras. Units are 60 px/m.
    if k < 3:
        return V(560 + x * 60, 520 - y * 60)
    angle, elevation = (36, 47) if k == 3 else (-12, 32)
    q = V(x - 4, y + 2).rotate(-angle)
    return V(1200 + 60 * q.x, 1200 - 60 * q.y * sin(radians(elevation))) * (
        0.9 if k == 4 else 1
    )


def path(k):
    # Fillet the street corners. Walk at constant projected speed through each bend.
    h = 1.15 if k < 3 else 1.05 if k == 3 else 1.65
    points = [(0, h)] if k == 3 else [(0, h), (0, 1.05)]
    for j in range(1, 33):
        a = j * pi / 64
        points.append((1.05 * (1 - cos(a)), 1.05 * (1 - sin(a))))
    points.append((5.65, 0))
    for j in range(1, 33):
        a = j * pi / 64
        points.append((5.65 + 1.35 * sin(a), 1.35 * (cos(a) - 1)))
    points.append((7, -7.25 if k < 3 else -10.4))
    return [project(k, *xy) for xy in points]


def route(k=2, fps=30):
    actors = [
        Motion(RIGS[s], 2, seed=11 + i) for i, s in enumerate(("trainer", "pikachu"))
    ]
    points = path(k)
    lengths = [a.distance_to(b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    coords = [points[0].copy(), points[0] - (V(53, 36) if k == 3 else V(64, 0))]
    for frame in range(11 * fps):
        t = frame / fps
        # Short acceleration and braking, with no idle frames at the crossings.
        u = max(0, min(7.6, t - 1.65))
        ramp = 0.48
        d = (
            u * u / (2 * ramp)
            if u < ramp
            else (
                7.6 - ramp - (7.6 - u) ** 2 / (2 * ramp)
                if u > 7.6 - ramp
                else u - ramp / 2
            )
        )
        distance = total * d / (7.6 - ramp)
        for j, length in enumerate(lengths):
            if distance <= length + 1e-5:
                target = points[j].lerp(points[j + 1], min(1, distance / length))
                break
            distance -= length
        for i, (actor, pos) in enumerate(zip(actors, coords)):
            delta = (coords[0] if i else target) - pos
            actor.move(
                pos, delta, 1 / fps, lambda q: True, max(0, delta.length() - 64 * i)
            )
            actor.react(1 / fps)
        assert 63 <= coords[0].distance_to(coords[1]) <= 80, (frame, k, coords)
        yield frame, [
            (q.copy(), actor.pose(t)[0], actor) for q, actor in zip(coords, actors)
        ]
    assert coords[0].distance_to(points[-1]) < 0.01


def compare_ports(ui, write):
    from vale.paths import MAPS_DIR

    compare = p.Surface(ui.get_size())
    compare.fill("#102032")
    for k in (2, 3, 4):
        if k == 2:
            backdrop = p.transform.scale(Ward(k).im, (1664, 1376))
        else:
            backdrop = p.image.load(
                MAPS_DIR / "studies" / ("porto.png" if k == 3 else "farol.png")
            ).convert()
        if k == 4:
            backdrop = p.transform.smoothscale(backdrop, (2160, 2160))
        for frame, actors in route(k, 60):
            t = frame / 60
            focus = actors[0][0]
            blend = min(1, max(0, (t - 1.4) / 5.8))
            blend = blend * blend * (3 - 2 * blend)
            offset = (395, 528, 603)[k - 2]
            wanted = focus - V(550, offset * (1 - blend) + 397 * blend)
            cam = wanted if frame == 0 else cam.lerp(wanted, 0.105)
            origin = V(round(cam.x), round(cam.y))
            assert backdrop.get_rect().contains(ui.get_rect(topleft=origin))
            ui.blit(backdrop, -origin)
            for i in range(190):
                x = (i * 193 % 2400) / 100 - 5
                if abs(x - 7) < 1.65:
                    continue
                age = (i * 0.355 + t * 0.29) % 1
                if k == 2:
                    u = 280 + x * 30
                    a = V(2 * u, 2 * coast(u) + 12 + age * age * 500)
                else:
                    a = project(k, x, -8.75 - age * age * 13) + V(0, 20)
                p.draw.line(
                    ui, "#b5eae4", a - origin, a - origin + V(15 * sin(age * pi), 0), 1
                )
            draw_group(ui, [(pos - origin, img, a) for pos, img, a in actors])
            if frame == 72:
                compare.blit(ui, ((k - 2) * 368, 0), (366, 0, 364, 660))
                badge(compare, k, 63 + 368 * (k - 2), 22)
            badge(ui, k, 842 if k == 4 else 22, 21)
            write()
    ui.blit(compare, (0, 0))
    for _ in range(210):
        write()


def demo(ui, write):
    compare = p.Surface(ui.get_size())
    compare.fill("#102032")
    for k in range(3):
        ward = Ward(k)
        for frame, actors in route():
            x, y = actors[0][0]
            cam = V(round(x) - 550, round(y) - 396)
            # Pan slightly ahead toward the tide line.
            t = min(1, max(0, (frame - 135) / 80))
            cam.y += round(84 * t * t * (3 - 2 * t))
            if frame == 0:
                backdrop = p.transform.scale(ward.im, (1664, 1376))
            ui.blit(backdrop, -cam)
            for i in range(260):
                u = (i * 173) % 824
                if 440 < u < 533:
                    continue
                age = (i * 0.355 + frame / 90) % 1
                v = coast(u) + 6 + age * age * 285 + sin(u * 0.3) * 3
                a = V(2 * u, 2 * v) - cam
                p.draw.line(
                    ui,
                    "#a5ead5" if age < 0.5 else "#398f9c",
                    a,
                    a + V(round(14 * sin(age * 3.14)), 0),
                    2,
                )
            draw_group(ui, [(pos - cam, img, a) for pos, img, a in actors])
            if frame == 43:
                compare.blit(ui, (k * 368, 0), (366, 0, 364, 660))
                badge(compare, k, 63 + 368 * k, 22)
            badge(ui, k, 842 if k == 4 else 22, 21)
            write()
    ui.blit(compare, (0, 0))
    for _ in range(135):
        write()
