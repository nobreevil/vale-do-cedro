"""Bake terrain in world coordinates, independent of the order of sector requests."""

import numpy as np
import pygame as pg
from vale.world.library import BIOMES


def noise(x, y, unit, seed):
    a, b = x // unit, y // unit
    u, v = x % unit / unit, y % unit / unit

    def sample(i, j):
        n = ((i * 73856093) ^ (j * 19349663) ^ (seed * 83492791)) & 0xFFFFFFFF
        n = ((n ^ (n >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) % 65536) / 32768 - 1

    return ((1 - u) * sample(a, b) + u * sample(a + 1, b)) * (1 - v) + (
        (1 - u) * sample(a, b + 1) + u * sample(a + 1, b + 1)
    ) * v


def road(x):
    return 480 + 36 * np.sin(x * 0.009) + 20 * np.sin(x * 0.003)


def river(y):
    return 1750 + 33 * np.sin((y - 450) * 0.014)


def paint(rect, biomes, seed=17, path=road, stream=river):
    """biomes is an ordered list of (world x, biome name) pairs."""
    x, y = np.mgrid[rect.left : rect.right, rect.top : rect.bottom]

    def n(k):
        return noise(x, y, k, seed + k)

    micro = n(1)
    grains = n(2)
    lumps = n(5)
    soft = n(15)
    macro = n(47)
    shade = n(110)
    edge = soft * 13 + lumps * 6 + macro * 25 + micro * 3

    def mix(a, b, r):
        return a + (b - a) * np.clip(r, 0, 1)[..., None]

    def color(key):
        return np.array(pg.Color("#" + BIOMES[key][0])[:3], float)

    rgb = color(biomes[0][1])
    for boundary, key in biomes[1:]:
        rgb = mix(rgb, color(key), 0.5 + (x - boundary + edge * 2) / 170)
    # Patches of soil under grass, broken up with highlights at blade scale.
    rgb = mix(
        rgb, np.array([116, 83, 42]), (macro + soft * 0.37 + lumps * 0.31 - 0.36) * 1.8
    )
    rgb = (
        rgb
        * (
            1 + shade * 0.29 + soft * 0.20 + lumps * 0.24 + grains * 0.29 + micro * 0.18
        )[..., None]
    )
    straw = noise(x, y // 2, 2, seed + 97)
    rgb += np.maximum(0, straw - 0.36)[..., None] * [123, 124, 32]
    if path:
        d = np.abs(y - path(x))
        track = 56 + edge * 0.63
        pathlight = (
            1
            + 0.15 * soft
            + 0.12 * lumps
            + 0.14 * grains
            + 0.15 * micro
            + 0.12 * shade
            - 0.14 * np.cos(d * 0.21)
        )
        dirt = pathlight[..., None] * [158, 109, 63]
        rgb = mix(rgb, dirt, 0.5 + (track - d) / 20)
        stones = (n(4) + n(3) * 0.25 > 0.71) & (d < track + 18)
        rgb[stones] = (0.9 + 0.35 * micro[stones] + 0.2 * grains[stones])[:, None] * [
            183,
            152,
            112,
        ]
    if stream:
        d = np.abs(x - stream(y))
        depth = np.clip((82 - d + edge * 0.42) / 48, 0, 1)
        water = mix(np.array([61.0, 167, 151]), np.array([9.0, 56, 89]), depth)
        water *= (1 + noise(x // 4, y, 3, seed) * 0.17 + 0.12 * soft + 0.11 * micro)[
            ..., None
        ]
        rgb = mix(rgb, np.array([96.0, 76, 43]), (105 + edge * 0.31 - d) / 12)
        rgb = mix(rgb, water, (87 + edge * 0.49 - d) / 6)
        bank = np.abs(88 + edge * 0.49 - d) < 10
        rock = n(6) + lumps * 0.35
        bank_light = 0.55 + micro * 0.16 + grains * 0.12 + rock * 0.49
        rgb[bank] = bank_light[bank, None] * [120, 108, 79]
        foam = (np.abs(83 + edge * 0.49 - d) < 2) & (lumps > 0)
        rgb[foam] = [156, 210, 186]
    return pg.surfarray.make_surface(np.clip(rgb, 0, 255).astype("uint8"))
