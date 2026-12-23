"""A pose acompanha a direção real de deslocamento e a volta da ronda."""

import _bootstrap
from math import pi
from vale.engine.motion import Motion
from vale.game import Game, Growth, V, ensure_display, p
from vale.world import vale

ensure_display()
g = Game(Growth.begin(None, "pikachu"), tactical=True)
g.audio = lambda *a: None
vale.start(g)
for key, (actor, pos) in g.residents.items():
    poses = []
    for direction in range(8):
        a = Motion(actor.rig, seed=44)
        d = V(1, 0).rotate(direction * 45)
        a.move(V(), d, 0.05, lambda _: True)
        assert a.facing == direction
        frames = []
        for n in range(12):
            a.phase = n * pi / 6
            image = a.pose(0)[0]
            assert image.get_rect().inflate(-2, -2).contains(image.get_bounding_rect())
            frames.append(p.image.tobytes(image, "RGBA"))
        assert len(set(frames)) >= 6, (key, direction)
        poses.append(frames[0])
    assert len(set(poses)) == 8, key
    # O perfil não pode ser uma frente deslocada: só um olho e as botas sobrepostas.
    forward, profile = Motion(actor.rig, 2), Motion(actor.rig, 0)

    def shoe_width(actor):
        frame = actor.pose(0)[0]
        return (
            frame.subsurface((0, actor.rig.anchor - 9, frame.width, 16))
            .get_bounding_rect()
            .width
        )

    assert 0 < shoe_width(profile) < shoe_width(forward), key
    vale.arrive(g, pos + V(0, 200))
    headings = set()
    for _ in range(480):
        before = pos.copy()
        vale.step_residents(g, 1 / 30)
        if actor.walking:
            v = V(1, 0).rotate(actor.facing * 45)
            assert v.dot((pos - before).normalize()) > 0.99
            headings.add(actor.facing)
    assert headings == ({2, 6} if key in ("angler", "guarda") else {0, 4}), (key, headings)

# As duas faces inferiores da pedra precisam tocar a sombra em todas as escalas.
for index, width in [(139, 100), (139, 145), (139, 86), (-139, 86)]:
    stone = vale.sprite(index, width)
    shade = vale.pedestal(index, width)
    for x in range(width // 10, width * 9 // 10):
        bottom = max(y for y in range(stone.height) if stone.get_at((x, y)).a > 95)
        assert shade.get_at((x + 6, bottom + 1)).a >= 100
    assert not shade.get_at((width // 2 + 6, stone.height + 8)).a
