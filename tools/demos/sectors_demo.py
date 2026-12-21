"""Record the real traversal with cache telemetry. No overlay in normal play."""

from tempfile import TemporaryDirectory
from pathlib import Path
from test_world import journey
from test_clinic import Game, Growth, V, p, walk
from vale.world.sectors import LAYERS, SIZE, layer_at
from vale.ui import design as ux


def demo(ui, cue, write):
    with TemporaryDirectory() as folder:
        path = Path(folder) / "test.json"
        g = Game(Growth.begin(path, "pikachu"), tactical=True)
        g.audio = cue
        g.hidden = True
        g.cursor = V(-100, -100)
        step = 0

        def frame():
            nonlocal step
            step += 1
            if step % 2:
                return
            g.draw()
            name = layer_at(g)
            layer = LAYERS[name]
            stream = g.stream
            title = {
                "surface": "Superfície",
                "cave": "Gruta",
                "clinic": "Centro Pokémon",
            }[name]
            ux.card(ui, 24, 21, 375, 110, ux.INK, 14, 239)
            ux.label(ui, 44, 48, title, 21, ux.PAPER, "midleft", True)
            ux.label(
                ui,
                44,
                78,
                f'Andar {g.world_state["floor"]}    •    {len(stream.tiles)} setores em memória',
                17,
                ux.JADE,
                "midleft",
            )
            ux.label(
                ui,
                44,
                106,
                f"{stream.evictions} liberados    •    Percurso em 2×",
                15,
                ux.MUTED,
                "midleft",
            )
            ux.card(ui, 868, 21, 210, 156, ux.INK, 14, 240)
            ux.label(ui, 973, 43, "Setores carregados", 16, ux.PAPER, "center", True)
            for coord in layer["cells"]:
                i, j = map(int, coord.split(","))
                tint = ux.JADE if (name, i, j) in stream.tiles else "344555"
                ux.card(ui, 886 + 16 * i, 62 + 15 * j, 14, 13, tint, 2)
            x, y = g.pos - V(layer["origin"])
            p.draw.circle(
                ui, "#ffbd39", (int(886 + 16 * x / SIZE), int(62 + 15 * y / SIZE)), 5
            )
            if g.progress.crystal_loot and not g.menu:
                ux.card(ui, 326, 577, 448, 52, ux.INK, 14)
                ux.label(
                    ui,
                    550,
                    603,
                    "Baú da gruta aberto   •   Progresso salvo",
                    19,
                    ux.GOLD,
                    "center",
                    True,
                )
            write()

        journey(g, frame, tour=True)
        assert Growth(path).crystal_loot and Growth(path).delivered
        print("peak", g.stream.peak, "evicted", g.stream.evictions)
