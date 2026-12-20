"""Temporary training party. All actions are run by the game input handlers."""

import pygame as p
from pygame import Vector2 as V
from test_field import profile
from vale.gameplay.field import ACTIONS, BANKS, NODES
from vale.ui import interface as ux


def tour(ui, cue, write_frame, new_sheets=False, rapidash=False):
    scenes = (
        [
            ("Ride", "arcanine", 35, "Pela trilha dos cedros"),
            ("Ride", "rapidash", 40, "Galope na mata"),
            ("Fly", "pidgeot", 36, "Voo sobre o Salto"),
            ("Fly", "charizard", 40, "Sobre as copas"),
            ("Surf", "blastoise", 40, "Travessia de prancha"),
            ("Surf", "lapras", 30, "De margem a margem"),
            ("Teleport", "alakazam", 30, "Retorno à praça"),
        ]
        if new_sheets
        else [
            ("Ride", "stantler", 12, "Montaria terrestre"),
            ("Fly", "pidgeotto", 18, "Voo sobre a mata"),
            ("Surf", "wartortle", 16, "Travessia do Salto"),
            ("Cut", "charmander", 9, "Remoção de espinhos"),
            ("Break", "geodude", 12, "Rocha fissurada"),
            ("Flash", "pikachu", 10, "Luz na trilha"),
            ("Blink", "abra", 16, "Salto curto"),
            ("Blind", "pidgeotto", 18, "Um ataque perdido"),
            ("Teleport", "alakazam", 25, "Retorno à praça"),
        ]
    )
    if rapidash:
        scenes = [("Ride", "rapidash", 40, "Galope em quatro direções")]
    for key, sid, level, desc in scenes:
        g = profile(sid, level)
        if new_sheets:
            g.hidden = True
        g.audio = cue
        g.hour = 22 if key == "Flash" else 14
        g.progress.delivered = True
        g.hero.facing = 0
        g.companion.facing = 0
        g.roll.seed(52)
        if key == "Surf":
            g.pos = BANKS[0][0].copy()
        if key in ("Cut", "Break"):
            pt = NODES["silva" if key == "Cut" else "pedra"][1]
            g.pos = pt - V(119, 0)
        if key == "Fly":
            g.pos = V(1800, 670)
        if key == "Ride":
            g.pos = V(464, 412)
        if rapidash:
            g.pos = V(650, 380)
            g.companion.facing = g.hero.facing = 2
        if key == "Teleport":
            g.pos = V(1960, 466)
        g.pet = g.pos + V(57, -12)
        g._cam_pos = g._cam_target()
        if key == "Blind":
            g.active = True
            g.next = 1.3
            g.foe = g.pos + V(197, 20)
        g.cursor = V(782, 372)

        def tick(count, d=V(), menu=False):
            for _ in range(count):
                g.step(1 / 30, d)
                g.draw(menu)
                if not menu:
                    size = (704, 422) if key in ("Fly", "Teleport") else (590, 354)
                    if new_sheets:
                        size = (700, 420) if key == "Fly" else (540, 324)
                    if rapidash:
                        size = (450, 270)
                    box = p.Rect(0, 0, *size)
                    box.center = (
                        g.pos
                        - g.cam
                        + V(0 if g.field.mode else 55, -63 if key == "Fly" else -39)
                    )
                    if new_sheets:
                        box.center = (
                            g.pos
                            - g.cam
                            + V(
                                25 if key == "Teleport" else 0,
                                {"Fly": -122, "Ride": -81}.get(key, -51),
                            )
                        )
                    box.clamp_ip(ui.get_rect())
                    ui.blit(
                        p.transform.scale(ui.subsurface(box).copy(), ui.get_size()),
                        (0, 0),
                    )
                    ux.card(ui, 24, 21, 342, 86, ux.INK, 21, 235)
                    ux.symbol(ui, ACTIONS[key]["icon"], 67, 64, 39, ux.JADE)
                    ux.label(ui, 105, 49, key, 32, ux.PAPER, "midleft", True)
                    ux.label(
                        ui,
                        105,
                        83,
                        f"{sid.capitalize()}  •  Nv. {level}",
                        20,
                        ux.JADE,
                        "midleft",
                    )
                    ux.card(ui, 724, 28, 350, 53, ux.INK, 18, 235)
                    ux.label(ui, 899, 54, desc, 21, ux.GOLD, title=True)
                write_frame()

        if key == "Ride" and not new_sheets:
            g.keydown(p.K_x)
            tick(65, menu=True)
        else:
            tick(19)
            g.keydown(p.K_x)
        g.keydown(p.K_1 + list(ACTIONS).index(key))
        if key == "Blink":
            g.click(g.pos + V(167, -30) - g.cam, 1)
        assert g.field.casting == key, (key, g.note)
        if key in ("Ride", "Fly", "Surf"):
            tick(36)
            if rapidash:
                for d in (V(0, 1), V(1, 0), V(0, -1), V(-1, 0), V(0, 1)):
                    tick(18 if d.x else 36, d)
                    tick(10)
            elif key == "Ride":
                tick(41, V(1, 0))
                tick(26, V(0, 1))
                tick(22, V(1, 1))
            if key == "Fly":
                tick(76 if new_sheets else 84, V(1, 0))
                tick(14 if new_sheets else 12, V(-1, 0))
                tick(5 if new_sheets else 9, V(0, 1))
            if key == "Surf":
                tick(5, V(0, 1))
                tick(26 if new_sheets else 30, V(1, 0))
                tick(6 if new_sheets else 8, V(0, 1))
            tick(14)
            g.keydown(p.K_x)
            assert g.field.exiting, (key, g.pos, g.note)
            tick(48)
        else:
            tick(105 if key == "Blind" else 78)
