"""Pewter limestone shelves, scree and hand-laid plaza."""

from random import Random
import pygame as p
from vale.world import pewter
from valley import plant_art


def decorate(stage, pt, detail, track, objects):
    rng = Random(325)
    s = stage.im
    for _ in range(9800):
        i, j = pt(rng.randrange(-2620, -180), rng.randrange(-9140, -6760))
        c = s.get_at((i, j))
        if track.get_at((i, j)).r or c.r > c.g:
            if rng.random() < 0.4:
                stage.box("#a58b65", i, j, 2, 2)
                stage.box("#d6c299", i, j - 1, 2, 1)
        else:
            stage.line((c.r - 21, c.g - 23, c.b - 11), i - 1, j, i + 2, j, 1)
            for dx in [-1, 1]:
                stage.line(
                    (c.r + 16, c.g + 24, c.b + 3),
                    i,
                    j - 1,
                    i + dx,
                    j - rng.randint(2, 4),
                    1,
                )
    for j in range(pt(0, -8800)[1], pt(0, -7780)[1], 9):
        for i in range(pt(-2130, 0)[0] + 7 * ((j // 9) % 2), pt(-705, 0)[0], 15):
            if track.get_at((i, j)).r and j < pt(0, -7830)[1] + rng.randrange(-3, 4):
                if j > pt(0, -7890)[1] and rng.random() < 0.26:
                    continue
                stage.box("#7f7061", i - 7, j - 4, 15, 9, 2)
                stage.box(
                    rng.choice(["#b8ada0", "#b4a494", "#aea297", "#c0b09e"]),
                    i - 7,
                    j - 4,
                    14,
                    7,
                    2,
                )
                stage.line("#dbcfb7", i - 5, j - 4, i + 3, j - 4, 1)

    def add(x, y, art):
        objects.append((y, art.get_rect(midbottom=pt(x, y)), art))

    for x, y, _, i, width in pewter.DOORS.values():
        add(x + {2: 45, 3: -53}.get(i, 0), y, detail(i, width // 2, "pewter"))
    # Stagger the ledges to frame bends, keeping feet and doorways clear.
    for i, (x, y, w) in enumerate(
        [
            (-2380, -9080, 654),
            (-1860, -9090, 527),
            (-1360, -9190, 620),
            (-800, -8950, 560),
            (-395, -8740, 533),
            (-710, -8510, 437),
            (-2640, -8550, 603),
            (-2410, -8330, 427),
            (-2510, -7820, 568),
            (-420, -7850, 497),
            (-2010, -7480, 530),
            (-1730, -7490, 325),
            (-634, -7200, 478),
            (-898, -7000, 383),
            (-2140, -6820, 466),
            (-1820, -6710, 378),
            (-518, -6520, 381),
        ]
    ):
        art = detail(4, w // 2, "pewter")
        art = p.transform.scale(
            art, (art.width, round(art.height * rng.uniform(0.57, 0.89)))
        )
        art = p.transform.flip(art, i % 2 == 0, False)
        art.fill(
            (rng.randint(205, 249), rng.randint(217, 250), 248),
            special_flags=p.BLEND_RGB_MULT,
        )
        add(x, y, art)
    for i, (x, y, w) in enumerate(
        [
            (-1770, -6490, 151),
            (-1430, -6540, 106),
            (-700, -6730, 207),
            (-1110, -6830, 108),
            (-1900, -6930, 131),
            (-1820, -7220, 168),
            (-1340, -7190, 110),
            (-1240, -7165, 62),
            (-930, -7560, 149),
            (-853, -7330, 85),
            (-1560, -7670, 120),
            (-1790, -7740, 206),
            (-2180, -8510, 120),
            (-769, -8650, 223),
            (-530, -8370, 115),
            (-2170, -8040, 116),
        ]
    ):
        add(x, y, p.transform.flip(detail(5, w // 2, "pewter"), i % 2 == 0, False))
    for i, (x, y, w) in enumerate(
        [
            (-1550, -6440, 220),
            (-747, -6300, 208),
            (-789, -6490, 162),
            (-1700, -6680, 175),
            (-2100, -7250, 201),
            (-2010, -7640, 199),
            (-770, -7710, 215),
            (-2150, -7740, 253),
            (-2220, -8140, 220),
            (-1610, -8290, 149),
            (-1100, -8270, 155),
            (-485, -8100, 190),
            (-963, -8670, 194),
            (-2350, -8630, 213),
        ]
    ):
        add(x, y, plant_art(i % 4, x, w // 2))
    for x, y, w in [
        (-2050, -8010, 98),
        (-1710, -8110, 110),
        (-1040, -8110, 95),
        (-671, -8000, 117),
        (-1610, -8680, 98),
        (-1140, -8690, 94),
        (-1820, -8450, 91),
        (-1150, -8350, 74),
    ]:
        add(x, y, detail(3, w // 2))
    for x, y in pewter.LAMPS:
        stage.lamp(*pt(x, y))


def interiors(out):
    from vale.paths import MAPS_DIR

    sheet = p.image.load(MAPS_DIR / "library/pewter_rooms.png")
    for i, key in enumerate(("pw_museum", "pw_mason")):
        art = sheet.subsurface((0, 701 * i + 4, 1122, 693))
        p.image.save(
            p.transform.scale_by(p.transform.smoothscale(art, (550, 330)), 2),
            out / (key + ".png"),
        )
