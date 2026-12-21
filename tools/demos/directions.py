"""Three synchronized PC scene studies. No save file or main-map changes."""

import sys
from pathlib import Path
from math import sin
from test_clinic import Motion, RIGS, V, p
from vale.engine.render import draw_group
from vale.ui.design import face

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "world"))
from studies import Ward, coast

NAMES = ("Enxaimel", "Pomar", "Vila costeira")
TONES = ("#ffac78", "#c8ed80", "#7ee6ef")


def badge(screen, k, x, y):
    p.draw.rect(screen, "#102032", (x, y, 236, 53), border_radius=13)
    p.draw.rect(screen, TONES[k], (x + 6, y + 6, 41, 41), border_radius=9)
    im = face(26, True).render("ABC"[k], True, "#102032")
    screen.blit(im, im.get_rect(center=(x + 26, y + 26)))
    screen.blit(face(25, True).render(NAMES[k], True, "#fff8e6"), (x + 60, y + 10))


def route():
    actors = [
        Motion(RIGS[s], 2, seed=11 + i) for i, s in enumerate(("trainer", "pikachu"))
    ]
    coords = [V(560, 451), V(496, 451)]
    for frame in range(330):
        target = (
            V(560, 520) if frame < 71 else V(980, 520) if frame < 174 else V(980, 954)
        )
        for i, (actor, pos) in enumerate(zip(actors, coords)):
            delta = (coords[0] if i else target) - pos
            distance = max(0, delta.length() - 64 * i)
            actor.move(
                pos,
                delta,
                1 / 30,
                lambda q: True,
                min(5, distance) if frame >= 50 else 0,
            )
            actor.react(1 / 30)
            assert 430 <= pos.y <= 570 or 929 <= pos.x <= 1030
        assert 63 <= coords[0].distance_to(coords[1]) <= 80
        yield frame, [
            (q.copy(), actor.pose(frame / 30)[0], actor)
            for q, actor in zip(coords, actors)
        ]
    assert coords[0] == target and coords[1].distance_to(target) < 66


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
            badge(ui, k, 22, 21)
            write()
    ui.blit(compare, (0, 0))
    for _ in range(135):
        write()
