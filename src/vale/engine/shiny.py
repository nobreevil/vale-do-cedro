"""Shiny Pokémon palette recoloring (cached, numpy-vectorized) and golden sparkle aura."""
from math import cos, sin
import numpy as np
import pygame as p
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.engine.stage import along, sharp
from vale.gameplay.combat import star, dot

# Iconic Kanto Shiny color recipes: (hue_shift_deg, sat_mult, val_mult)
# Dark outlines (V < 0.22) and near-whites (S < 0.12) are preserved intact.
ICONIC_SHINY = {
    'bulbasaur': (-24, 1.12, 1.08),
    'ivysaur': (-26, 1.12, 1.08),
    'venusaur': (-28, 1.15, 1.08),
    'charmander': (34, 1.12, 1.12),
    'charmeleon': (34, 1.12, 1.10),
    'charizard': (195, 0.32, 0.56),   # Iconic black/charcoal Shiny Charizard!
    'squirtle': (-22, 1.05, 1.06),
    'wartortle': (68, 1.12, 1.04),
    'blastoise': (68, 1.12, 1.02),    # Iconic purple/lavender Shiny Blastoise!
    'pikachu': (-14, 1.25, 1.00),     # Rich golden-amber Shiny Pikachu
    'raichu': (-16, 1.22, 0.98),
    'gyarados': (152, 1.22, 1.02),    # Iconic Red Gyarados!
    'dragonite': (-82, 1.05, 0.92),   # Classic green Shiny Dragonite
    'gengar': (-18, 0.65, 1.15),
    'mewtwo': (168, 1.15, 1.02),      # Green-tail Shiny Mewtwo
    'mew': (-118, 1.18, 1.02),        # Iconic light-blue Shiny Mew
    'eevee': (0, 0.22, 1.18),         # Silver-white Shiny Eevee
    'umbreon': (180, 1.15, 1.05),
    'stantler': (-88, 1.15, 1.04),    # Iconic lime-green Shiny Stantler!
    'geodude': (22, 1.45, 1.08),      # Golden Shiny Geodude
    'graveler': (16, 1.35, 1.04),
    'golem': (14, 1.35, 1.04),
    'ponyta': (192, 1.22, 1.05),      # Blue-flame Shiny Ponyta
    'rapidash': (210, 0.72, 1.02),    # Silver-violet flame Shiny Rapidash
}

_SHINY_CACHE: dict[tuple[int, str], tuple] = {}
_CACHE_MAX = 256


def _recipe(species_id: str) -> tuple[float, float, float]:
    if species_id in ICONIC_SHINY:
        return ICONIC_SHINY[species_id]
    sp = get_catalog().species.get(species_id)
    dex = int(sp['dex_number']) if sp else sum(ord(c) for c in species_id)
    # Deterministic vibrant hue shift in [45..315] deg so every species looks clearly Shiny
    shift = 55.0 + ((dex * 97) % 250)
    return (shift, 1.10, 1.03)


def recolor_shiny(surf: p.Surface, species_id: str) -> p.Surface:
    """Cópia Shiny guardada, com a versão nítida junto."""
    out = _recolor(surf, species_id)
    return out if sharp(out) else along(out, surf, lambda im, k: _recolor(im, species_id))


def _recolor(surf: p.Surface, species_id: str) -> p.Surface:
    """Return a cached Shiny-recolored copy of `surf`, keeping outlines & highlights clean."""
    key = (id(surf), species_id)
    cached = _SHINY_CACHE.get(key)
    if cached is not None and cached[0] is surf:
        return cached[1]

    hue_deg, sat_m, val_m = _recipe(species_id)
    out = surf.copy()
    rgb = p.surfarray.pixels3d(out).astype(np.float32) / 255.0
    alpha = p.surfarray.pixels_alpha(out)

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    # Vectorized RGB -> HSV
    h = np.zeros_like(cmax)
    nz = delta > 1e-5
    mr = nz & (cmax == r)
    mg = nz & (cmax == g) & ~mr
    mb = nz & ~mr & ~mg
    h[mr] = ((g[mr] - b[mr]) / delta[mr]) % 6.0
    h[mg] = ((b[mg] - r[mg]) / delta[mg]) + 2.0
    h[mb] = ((r[mb] - g[mb]) / delta[mb]) + 4.0
    h = h / 6.0
    s = np.where(cmax > 1e-5, delta / np.maximum(cmax, 1e-5), 0.0)
    v = cmax

    # Only recolor visible mid/bright colored pixels (preserve black outlines & white highlights)
    mask = (alpha > 40) & (v >= 0.22) & ((s >= 0.12) | (species_id in ('geodude', 'graveler', 'golem', 'eevee')))
    h2 = np.where(mask, (h + hue_deg / 360.0) % 1.0, h)
    s2 = np.where(mask, np.clip(s * sat_m + (0.28 if species_id in ('geodude', 'graveler', 'golem') else 0.0), 0.0, 1.0), s)
    v2 = np.where(mask, np.clip(v * val_m, 0.0, 1.0), v)

    # Vectorized HSV -> RGB
    h6 = h2 * 6.0
    hi = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p1 = v2 * (1.0 - s2)
    q1 = v2 * (1.0 - f * s2)
    t1 = v2 * (1.0 - (1.0 - f) * s2)

    nr = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [v2, q1, p1, p1, t1, v2])
    ng = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [t1, v2, v2, q1, p1, p1])
    nb = np.select([hi == 0, hi == 1, hi == 2, hi == 3, hi == 4, hi == 5], [p1, p1, t1, v2, v2, q1])

    out_arr = p.surfarray.pixels3d(out)
    out_arr[..., 0] = np.clip(nr * 255.0, 0, 255).astype(np.uint8)
    out_arr[..., 1] = np.clip(ng * 255.0, 0, 255).astype(np.uint8)
    out_arr[..., 2] = np.clip(nb * 255.0, 0, 255).astype(np.uint8)
    del out_arr, alpha

    if len(_SHINY_CACHE) >= _CACHE_MAX:
        _SHINY_CACHE.clear()
    _SHINY_CACHE[key] = surf, out
    return out


def draw_shiny_aura(surface, pos_sc: V, ht: float, t: float):
    """Draw shimmering golden stars rising and orbiting around a Shiny Pokémon."""
    rx = max(18.0, min(36.0, ht * 0.36))
    for j in range(4):
        u = (t * 0.9 + j * 0.25) % 1.0
        ang = t * 2.4 + j * 1.57
        px = pos_sc.x + rx * cos(ang)
        py = pos_sc.y - 10 - ht * 0.85 * u + 4 * sin(ang)
        sz = max(2, round(6.5 * sin(u * 3.14159)))
        if sz >= 3:
            star(surface, V(px, py), sz, 'fff4a8' if j % 2 == 0 else 'ffd659')
        elif sz >= 2:
            dot(surface, 'fff9d6', px, py, 2)
