"""Compose the north exit and forest on Pallet's two-pixel drawing grid."""

from functools import lru_cache
from random import Random
import pygame as p
import numpy as np
from terrain import noise
from valley import plant_art
from vale.paths import MAPS_DIR
from vale.world import woodlands as zone
from vale.world.shore import WEST


@lru_cache(2)
def atlas(name):
    return p.image.load(MAPS_DIR / f"library/{name}.png")


@lru_cache(32)
def detail(i, w, name="bosque"):
    bounds = sorted(
        p.mask.from_surface(atlas(name), 140).get_bounding_rects(),
        key=lambda r: -r.w * r.h,
    )[:6]
    rect = next(r for r in bounds if (r.centerx // 512 + 3 * (r.centery // 512)) == i)
    art = atlas(name).subsurface(rect)
    im = p.transform.smoothscale(art, (w, round(w * rect.h / rect.w)))
    a = p.surfarray.pixels_alpha(im)
    a[:] = np.where(a > 140, 255, 0)
    return im


def put(s, art, xy):
    s.blit(art, art.get_rect(midbottom=xy))


def meadow(stage, pt):
    for x, y, i, w in [
        (-626, -1215, 5, 41),
        (-683, -1281, 3, 40),
        (-781, -1330, 5, 48),
        (-1350, -1670, 5, 54),
        (-1434, -1584, 5, 43),
        (-1398, -1510, 3, 31),
    ]:
        put(stage.im, detail(i, w), pt(x, y))


def pt(x, y):
    return round((WEST + x) / 2), round((zone.TOP + y) / 2)


def expand(base, old_top):
    from coastal import Art

    extra = zone.TOP - old_top
    stage = Art((base.width // 2, extra // 2 + 445))
    s = stage.im
    # Preserve the town right up to the cobbles of the northern street.
    s.blit(
        p.transform.scale_by(base.subsurface((0, 0, base.width, 890)), 0.5),
        (0, extra // 2),
    )
    track = p.Surface(s.get_size())
    track.blit(p.transform.scale_by(zone.track(), 0.5), pt(*zone.ORIGIN))
    soft = p.transform.gaussian_blur(track, 6)
    verge = p.transform.smoothscale(
        p.transform.gaussian_blur(
            p.transform.smoothscale(track, (s.width // 8, s.height // 8)), 5
        ),
        s.get_size(),
    )
    for left in range(0, s.width, 160):
        rect = p.Rect(left, 0, 160, s.height).clip(s.get_rect())
        a, b = np.indices(rect.size)
        x = a + left
        depth = np.clip((zone.TOP - 2 * b - 3970) / 840, 0, 1)
        grain = (
            noise(x, b - 1280, 29, 27)
            + noise(x, b - 1280, 9, 28) * 0.56
            + noise(x, b - 1280, 2, 29) * 0.42
        )
        d = p.surfarray.array_red(verge.subsurface(rect)) / 255
        light = np.clip(d * 2.4 + 0.22 * grain, 0, 1)
        rgb = [99, 166, 91] + np.round(grain * 3)[:, :, None] * [6, 7, 3]
        rgb = rgb - depth[:, :, None] * (
            [49, 62, 28] - light[:, :, None] * [35, 36, 11]
        )
        altitude = np.clip((zone.TOP - 2 * b - 6400) / 750, 0, 1)[:, :, None]
        gravel = np.clip((grain + 0.38) * 0.65 + 0.38, 0, 1)[:, :, None]
        rgb = rgb * (1 - altitude) + altitude * ([103, 135, 75] + gravel * [66, 14, 34])
        pixels = p.surfarray.pixels3d(s.subsurface(rect))
        fade = np.clip((b - extra // 2) / 56, 0, 1)[:, :, None]
        rgb = rgb * (1 - fade) + pixels * fade
        path = p.surfarray.array_red(soft.subsurface(rect)) / 255
        amount = np.clip((path - 0.14 + grain * 0.18) * 1.52, 0, 1)[:, :, None]
        dirt = (
            [191, 147, 88]
            + np.round(grain * 2)[:, :, None] * [8, 7, 5]
            - depth[:, :, None] * [28, 28, 18]
        )
        dirt = dirt + altitude * [35, 34, 29]
        pixels[:] = np.clip(rgb * (1 - amount) + dirt * amount, 0, 255)
        del pixels
    rng = Random(181)
    for _ in range(29500):
        x, y = rng.randrange(730, 3020), rng.randrange(1620, 3045)
        c = s.get_at((x, y))
        if c.g > c.r:
            stage.line((c.r + 13, c.g + 17, c.b - 4), x, y, x + 1, y - 2, 1)
        elif rng.random() < 0.49:
            stage.box("#8a613e", x, y, 3, 1)
            stage.box("#dbb477", x, y - 1, 2, 1)
    # Reserve the entire playable footprint and landmark silhouettes before planting.
    blocked = p.mask.Mask(s.get_size())
    floor = p.transform.scale_by(zone.track(True), 0.5)
    floor.set_colorkey(0)
    playable = p.mask.from_surface(floor)
    assert playable.count() > 100000
    blocked.draw(playable, pt(*zone.ORIGIN))
    objects = []
    for x, y, i, width in [
        zone.POOL[:2] + (1, zone.POOL[2]),
        (-1370, -5140, 0, 472),
        (-800, -5360, 2, 240),
        (-1370, -6215, 4, 329),
        (-2460, -5490, 3, 126),
        (-2240, -5705, 3, 130),
        (-2090, -5770, 3, 106),
        (-2120, -5360, 3, 99),
        (-1850, -4715, 5, 99),
        (-1240, -4170, 5, 104),
        (-1690, -4480, 5, 91),
        (-970, -5300, 5, 80),
        (-570, -5660, 5, 100),
        (-1170, -6250, 3, 77),
        (-1554, -6212, 5, 85),
    ]:
        art = detail(i, width // 2)
        pos = art.get_rect(midbottom=pt(x, y))
        blocked.draw(
            p.mask.Mask(pos.inflate(9, 6).size, fill=True), pos.inflate(9, 6).topleft
        )
        objects.append((y, pos, art))
    # Scattered saplings on Route 2 give way to mature contiguous stands.
    trees = []
    for y in range(-6850, -3800, 126):
        for x in range(-3260, 520, 161):
            u, v = x + rng.randint(-47, 47), y + rng.randint(-28, 28)
            if v > -4600 and (rng.random() < 0.59 or abs(u + 1370) < 180):
                continue
            if v > -3920:
                continue
            variant = rng.choice((0, 1, 2, 3, 5) if v < -4600 else (3, 4, 5))
            w = rng.randint(89, 130) if v < -4600 else rng.randint(63, 98)
            art = plant_art(variant, u, w)
            rect = art.get_rect()
            rect.midbottom = pt(u, v)
            if blocked.overlap(
                p.mask.Mask((w, rect.height + 6), fill=True), (rect.x, rect.y - 6)
            ):
                continue
            if any(abs(u - a) < 112 and abs(v - b) < 105 for a, b in trees):
                continue
            trees.append((u, v))
            art.fill(
                (rng.randint(199, 244), rng.randint(220, 255), 236),
                special_flags=p.BLEND_RGB_MULT,
            )
            objects.append((v, art.get_rect(midbottom=pt(u, v)), art))
    from highlands import decorate

    decorate(stage, pt, detail, track, objects)
    shadow = p.Surface(s.get_size(), p.SRCALPHA)
    for y, r, art in objects:
        p.draw.ellipse(
            shadow,
            (12, 37, 31, 117),
            (r.x + r.w // 6, r.bottom - r.w // 7, r.w * 2 // 3, r.w // 5),
        )
    s.blit(p.transform.gaussian_blur(shadow, 4), (0, 0))
    for y, r, art in sorted(objects, key=lambda e: e[0]):
        s.blit(art, r)
    for lamp in zone.LAMPS:
        stage.lamp(*pt(*lamp))
    out = p.Surface((base.width, base.height + extra))
    out.blit(base, (0, extra))
    out.blit(p.transform.scale_by(s, 2), (0, 0))
    return out
