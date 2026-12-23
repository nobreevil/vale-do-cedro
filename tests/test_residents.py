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

# Ninguém amontoado: quem se encontra fica frente a frente, e nem o outro morador nem o viajante passa por cima.
from vale.world import travelers

line = lambda a, b: [a.lerp(b, i / 40) for i in range(41)]
post = lambda k: V(vale.point(*vale.SPECIAL[k][:2]))
stop = lambda k: V(vale.point(*vale.ROUNDS[k][0]))
walks = {k: line(post(k), stop(k)) for k in vale.ROUNDS}
for city, (a, b) in vale.life.PAIRS.items():
    assert 60 <= stop(a).distance_to(stop(b)) <= 110, city
    assert min(u.distance_to(v) for u in walks[a] for v in walks[b]) >= 60, city
for i in range(len(travelers.TRAVELERS)):
    q = travelers.born(i)
    steps = [p for u, v in zip(q.path, q.path[1:]) for p in line(u, v)]
    for k, walk in walks.items():
        assert min(u.distance_to(v) for u in steps for v in walk) >= 40, (q.key, k)

# A fala desvia dos painéis, do aviso de Enter e de Kaio, sem sair da tela nem de perto de quem fala.
panels = [p.Rect(10, 300, 250, 100), p.Rect(300, 360, 220, 30)]
for x in range(20, 810, 30):
    for y in range(60, 480, 20):
        spot = vale.life.balloon((825, 495), V(x, y), "Achou algo na rocha?", (V(400, 250),), panels)
        if spot:
            r = spot[0]
            assert p.Rect(0, 0, 825, 495).contains(r) and r.collidelist(panels) == -1
            assert not r.colliderect(p.Rect(376, 176, 48, 76))
            assert y - r.bottom < 100 and r.x - 110 < x < r.right + 110
assert vale.life.balloon((825, 495), V(270, 380), "Achou algo na rocha?", (), panels)
