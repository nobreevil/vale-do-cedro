"""Moradores que atendem em postos fixos. Cada pose mantém os pés no chão."""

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
    waist = round(h * 0.66)
    # A base do casaco cobre a junção durante a respiração e a saudação.
    pose.blit(body, (8, 8 + waist), (0, waist, w, h - waist))
    lift = int(mood.breath > 0.25) + round(2 * attention)
    lean = round(attention * 2) if view != "front" else 0
    pose.blit(body, (8 + lean, 8 - lift), (0, 0, w, waist + lift + 1))
    return pose, []


def resident_rigs():
    return {
        key: Rig(
            partial(stationed, key),
            80,
            45,
            height + 8,
            (17, 6),
            height,
            Temperament(breaths=rate, curiosity=135),
            pixel_step=1,
            pre_finished=True,
        )
        for key, (_, height, rate) in PEOPLE.items()
    }
