"""Moradores do Vale. As passadas acompanham a distância percorrida."""

from math import sin, cos
from functools import lru_cache, partial
import pygame as pg

from vale.engine.motion import Rig, Temperament
from vale.paths import MAPS_DIR

# Recorte do pack, altura da figura, ritmo de respiração
PEOPLE = {
    "guide": (2, 68, 16),
    "scout": (8, 65, 23),
    "miner": (5, 78, 18),
    "angler": (7, 74, 17),
    "leader": (4, 82, 19),
}


@lru_cache(None)
def figure(key):
    index, height, _ = PEOPLE[key]
    image = pg.image.load(MAPS_DIR / "vale" / f"{index}.png")
    image = image.subsurface(image.get_bounding_rect(40))
    if key in ("miner", "leader"):
        image = pg.transform.flip(image, True, False)
    return pg.transform.smoothscale(
        image, (round(image.width * height / image.height), height)
    )


def stationed(key, t, phase, walking, view, mood, attention=0, **action):
    body = figure(key)
    w, h = body.get_size()
    pose = pg.Surface((w + 16, h + 16), pg.SRCALPHA)
    # Limites das pernas em cada recorte, excluindo bengala, rede e capa.
    waist, left, middle, right = {
        "guide": (58, 16, 30, 46),
        "scout": (53, 6, 19, 32),
        "miner": (59, 7, 24, 40),
        "angler": (54, 26, 42, 58),
        "leader": (62, 9, 26, 43),
    }[key]
    pose.blit(body, (8, 8 + waist), (0, waist, left, h - waist))
    pose.blit(body, (8 + right, 8 + waist), (right, waist, w - right, h - waist))
    # A base do casaco cobre a junção durante a respiração e a saudação.
    stride = sin(phase) if walking else 0
    for side in (-1, 1):
        x, end = (left, middle) if side < 0 else (middle, right)
        # Mover a bota em arco e manter o quadril unido ao casaco.
        for y in range(waist, h):
            t = (y - waist) / (h - waist)
            dx = round(side * stride * 3 * t)
            up = round(max(0, side * cos(phase)) * 3 * t) if walking else 0
            pose.blit(body, (8 + x + dx, 8 + y - up), (x, y, end - x, 1))

    lift = int(mood.breath > 0.25) + round(2 * attention)
    lift += round(2 * abs(stride))
    lean = round(attention * 2) if view != "front" else 0
    chest = round(h * 0.56)
    pose.blit(body, (8 + lean, 8 - lift), (0, 0, w, chest))
    pose.blit(
        pg.transform.scale(
            body.subsurface((0, chest, w, waist - chest)), (w, waist - chest + lift)
        ),
        (8, 8 + chest - lift),
    )
    return pose, []


def resident_rigs():
    return {
        key: Rig(
            partial(stationed, key),
            {"guide": 43, "scout": 66, "miner": 51, "leader": 58, "angler": 37}[key],
            36,
            height + 8,
            (17, 6),
            height,
            Temperament(breaths=rate, curiosity=135),
            pixel_step=1,
            pre_finished=True,
            gait_frames=12,
        )
        for key, (_, height, rate) in PEOPLE.items()
    }
