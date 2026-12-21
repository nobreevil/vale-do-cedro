"""Pallet field guide filmed on temporary starter profiles."""

from test_clinic import Game, Growth, V, p, Weather
from vale.ui import interface as ux


def demo(ui, cue, write):
    def tick(n, line="", direction=V()):
        for _ in range(n):
            g.step(1 / 30, direction)
            g.draw()
            if line:
                ux.card(ui, 246, 12, 608, 50, ux.INK, 16)
                ux.label(ui, 550, 37, line, 20, ux.GOLD, title=True)
            write()

    for i, (code, position, line) in enumerate(
        [
            ("campina", (560, 490), "Pallet   •   Pidgey na campina oeste"),
            ("capim", (891, 536), "Rattata   •   Capim da trilha leste"),
            ("pomar", (636, 637), "Caterpie   •   Pomar ao sul"),
            ("margem", (2422, 506), "Oddish   •   Absorb ajuda contra Pedra e Terra"),
            ("fishing", (2190, 490), "Poliwag   •   Pesca com isca simples na ponte"),
            ("galeria", (2670, -105), "Zubat   •   Galeria oeste da gruta"),
            ("cristais", (2830, -65), "Geodude   •   Testando Absorb com Oddish"),
        ]
    ):
        profile = Growth.begin(None, "charmander")
        if code == "cristais":
            profile.key = profile.add_captured("oddish", 9)[0]
            profile.refresh()
        g = Game(profile, tactical=True)
        g.hour = 14
        g.weather = Weather(10)
        g.audio = cue
        g.cursor = V(35, 350)
        g.pos = V(position)
        g.pet = g.pos + V(-46, 20)
        g._cam_pos = g._cam_target()
        g.expire = 0
        g.roll.seed(3)
        if i in (0, 3):
            g.keydown(p.K_l)
            for _ in range(1 if not i else 2):
                g.keydown(p.K_RIGHT)
            tick(86)
            g.keydown(p.K_1)
        if code == "fishing":
            g.keydown(p.K_k)
            while g.fishing.phase == "waiting":
                tick(1, line)
            tick(10, line)
            g.keydown(p.K_k)
            assert g.target_info()[0] == "poliwag"
            tick(77, line)
            continue
        sp = next(sp for sp in g.spawns.spawns if sp.id == code)
        g.spawns.lock(g, next(e for e in g.spawns.targets(g) if e["obj"] is sp))
        tick(12, line, sp.pos - g.pos)
        tick(62, line)
        if i in (0, 6):
            g.keydown(p.K_1)
            tick(57, line)
            if g.spawns.selected:
                g.keydown(p.K_1)
                tick(50, line)
        else:
            tick(26, line)
