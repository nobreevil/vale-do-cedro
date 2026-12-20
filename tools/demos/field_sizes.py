"""Fixed-camera lineup using the game renderer and real walk cycles."""

import pygame as pg
from pygame import Vector2 as V
from vale.game import get_terrain, Motion, RIGS, get_catalog
from vale.engine.render import draw_group
from vale.ui import interface as ux

GROUPS = [
    ("A chama de Kanto", "charmander charmeleon charizard"),
    ("Do broto à flor", "bulbasaur ivysaur venusaur"),
    ("A força dos cascos", "squirtle wartortle blastoise"),
    ("Na trilha do Cedro", "pikachu raichu stantler"),
    ("Na pedreira", "geodude golem onix"),
    ("Gigantes das águas", "magikarp lapras gyarados"),
    ("A linhagem dos dragões", "dratini dragonair dragonite"),
    ("De perto, no Vale", "eevee arcanine snorlax"),
    ("Os três pássaros", "articuno zapdos moltres"),
    ("Lado a lado", "venusaur charizard blastoise"),
]
COLORS = {
    "pequeno": "72efd9",
    "médio": "91ceff",
    "grande": "ffdd7e",
    "gigante": "ffa182",
    "treinador": "ffffff",
}


def lineup(ui, cue, write_frame):
    terrain = get_terrain()
    for n, (title, line) in enumerate(GROUPS):
        actors = []
        for x, sid in zip((128, 368, 615, 883), ["trainer", *line.split()]):
            actor = Motion(RIGS[sid], 2, seed=23)
            actors.append((V(x, 410), sid, actor))
        cue("dex" if not n else "page")
        for frame in range(135):
            t = frame / 30
            ui.blit(terrain, (-168, -85))
            images = []
            for pos, sid, actor in actors:
                direction = V()
                if 30 <= frame < 48:
                    direction = V(-1, 0)
                if 48 <= frame < 68:
                    direction = V(0, -1)
                if 68 <= frame < 86:
                    direction = V(1, 0)
                if 86 <= frame < 106:
                    direction = V(0, 1)
                actor.move(pos, direction, 1 / 30, lambda q: True, limit=2.3)
                actor.react(1 / 30)
                images.append((pos, actor.pose(t)[0], actor))
            draw_group(ui, images)
            ux.card(ui, 245, 24, 610, 90, ux.INK, 24, 242)
            ux.label(
                ui,
                550,
                51,
                f"VALE DO CEDRO     /     {n+1:02} DE {len(GROUPS)}",
                17,
                ux.JADE,
                title=True,
            )
            ux.label(ui, 550, 83, title, 32, ux.PAPER, title=True)
            for (pos, sid, actor), x in zip(actors, (128, 368, 615, 883)):
                sp = get_catalog().species.get(sid, {})
                kind = sp.get("size_class", "treinador")
                ux.card(ui, x - 104, 476, 208, 85, ux.INK, 19, 242)
                ux.label(ui, x, 502, sp.get("name", "Kaio"), 25, ux.PAPER, title=True)
                ux.label(ui, x, 535, kind.upper(), 17, COLORS[kind], title=True)
            ux.card(ui, 324, 592, 452, 39, ux.INK, 18, 222)
            ux.label(ui, 550, 611, "Câmera fixa   •   Escala do jogo", 18, ux.PAPER)
            pg.draw.rect(
                ui,
                ux.C(ux.GOLD),
                (0, 655, round(1100 * (n + (frame + 1) / 135) / len(GROUPS)), 5),
            )
            write_frame()
