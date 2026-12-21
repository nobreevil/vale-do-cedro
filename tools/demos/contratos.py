"""Demonstrate an actual patrol and a hunt on a temporary new profile."""

from test_clinic import Game, Growth, V, p, Weather
from vale.ui import interface as ux


def demo(ui, cue, write):
    g = Game(Growth.begin(None, "pikachu"), tactical=True)
    g.roll.seed(17)
    g.hour = 14
    g.weather = Weather(10)
    g.wait = 1000
    g.herd.depart = 1000
    g.audio = cue
    g.cursor = V(40, 330)
    j = g.progress.journal

    def tick(n, caption="", d=V(), stride=1):
        for i in range(n):
            g.step(1 / 30, d)
            if stride and i % stride == 0 and ui:
                g.draw()
                if not g.board and caption:
                    ux.card(ui, 263, 12, 574, 51, ux.INK, 16)
                    ux.label(ui, 550, 37, caption, 21, ux.GOLD, title=True)
                write()

    def go(target, caption):
        for n in range(300):
            if g.pos.distance_to(target) < 5:
                return
            tick(
                1,
                caption if n % 2 == 0 else "",
                V(target) - g.pos,
                1 if n % 2 == 0 else 0,
            )
        raise AssertionError((target, g.pos))

    g.keydown(p.K_l)
    tick(85)
    g.keydown(p.K_3)
    caption = "Ronda sem combate   •   Ida e volta entre as pontes"
    route = [(693, 433), (1390, 430), (1600, 445), (1800, 478), (2160, 478)]
    for v in route:
        go(v, caption)
    g.keydown(p.K_l)
    tick(49)
    g.keydown(p.K_l)
    for v in route[-2::-1] + [(693, 75)]:
        go(v, "Volte à ponte sul   •   Ronda de Pallet")
    assert j.counts["patrol"] == 3
    g.keydown(p.K_l)
    tick(68)
    g.keydown(p.K_3)
    tick(51, "+110 XP   •   Kaio e Pikachu")
    g.keydown(p.K_l)
    tick(74)
    g.keydown(p.K_1)
    for v in route[:-1]:
        go(v, "Caça livre   •   Contrato de Stantler ativo")
    tick(16)
    g.keydown(p.K_t)
    for n in range(360):
        if not g.hp:
            break
        if n % 20 == 0:
            g.keydown(p.K_2)
        if n % 20 == 10:
            g.keydown(p.K_1)
        tick(
            1,
            "Cada vitória dá XP, mesmo sem contrato",
            g.foe - g.pos if g.pos.distance_to(g.foe) > 105 else V(),
        )
    print(g.note, g.life, g.hp, j)
    assert j.counts.get("forest") == 1
    tick(60, "Stantler   •   1 de 3")
    g.keydown(p.K_l)
    assert g.board
    tick(90)
