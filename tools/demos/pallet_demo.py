"""A new adventure, recorded with the same PC controls as the game."""

from test_clinic import Game, Growth, V, p, Weather, TemporaryDirectory, Path
from vale.world import pallet
from vale.ui.title import TitleScreen


def tour(ui, cue, write, path):
    title = TitleScreen(audio=cue)
    title.key(p.K_RETURN)
    for n in (1, 2, 3, 4, 1):
        title.key(p.K_1 + n - 1)
        if ui:
            for _ in range(32):
                title.step(1 / 30)
                title.draw(ui)
                write()
    title.key(p.K_RETURN)
    assert title.result == "new"
    g = Game(Growth.begin(path, title.starter), tactical=True)
    g.audio = cue
    g.hour = 14
    g.weather = Weather(10)
    g.cursor = V(0, 320)
    pallet.start(g)

    def tick(n, d=V(), stride=1):
        for i in range(n):
            g.step(1 / 30, d)
            if ui and stride > 0 and i % stride == 0:
                g.draw()
                write()

    def go(x, y):
        dest = V(x, y)
        for i in range(450):
            delta = dest - g.pos
            if delta.length() < 5:
                break
            tick(1, delta, 1 if i % 2 == 0 else -1)
        else:
            raise AssertionError((dest, g.pos))
        assert g.pos.distance_to(g.pet) < 182, (g.pos, g.pet)

    def enter():
        g.keydown(p.K_RETURN)

    tick(64)
    enter()
    assert g.room == "lab"
    tick(15, V(0, -1))
    enter()
    g.keydown(p.K_t)
    tick(76)
    g.keydown(p.K_ESCAPE)
    go(-770, -345)
    go(-770, 178)
    go(-1254, 167)
    tick(28)
    enter()
    assert g.room == "home"
    tick(24, V(0, -1))
    enter()
    tick(72)
    g.keydown(p.K_ESCAPE)
    go(-445, 175)
    tick(28)
    enter()
    assert g.shop
    tick(55)
    g.keydown(p.K_ESCAPE)
    go(-771, 190)
    go(-770, 659)
    enter()
    tick(62)
    go(-770, 190)
    go(-771, -355)
    go(685, -355)
    go(693, -465)
    tick(46, V(0, -1))
    assert g.area == "hall"
    tick(33)
    return g


def demo(ui, cue, write):
    with TemporaryDirectory() as folder:
        tour(ui, cue, write, Path(folder) / "tour.json")
