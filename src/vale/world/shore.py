"""Pallet waterfront. Shoreline and posts share the baker's world coordinates."""

from math import sin, pi
from functools import lru_cache
import pygame as pg

WEST = 5120
STREETS = (-4520, -3020, -1580, -770)
DOCKS = ((-4520, 632), (-3020, 792), (-1580, 626), (-770, 694))
# Keys also identify each location in the save and in the indoor layer registry.
PLACES = {
    "inn": (
        182,
        -459,
        "Pousada de Pallet",
        "O cais fica a oeste. Siga até o laboratório e vire ao sul na primeira travessa.",
    ),
    "tailor": (
        1180,
        -459,
        "Ateliê de Pallet",
        "O guia de Pallet atende no lado esquerdo do Centro.",
    ),
    "mill": (
        -4060,
        -414,
        "Usina de vento",
        "Quando o vento vem do mar, esta turbina acende a vila inteira.",
    ),
    "baker": (
        -3510,
        -414,
        "Padaria de Pallet",
        "O pão de hoje saiu cedo. Até os Pidgey vieram atrás das migalhas.",
    ),
    "school": (
        -2610,
        -414,
        "Escola de treinadores",
        "Use T para mirar. Derrote o selvagem e lance a Pokébola no corpo com E.",
    ),
    "archive": (
        -2050,
        -414,
        "Arquivo de Pallet",
        "A Rota 1 segue para Viridian. A Rota 21 leva a Cinnabar por mar.",
    ),
    "beacon": (
        -4170,
        111,
        "Farol do poente",
        "A lanterna marca a entrada da enseada. A travessia ainda está fechada.",
    ),
    "net": (
        -3580,
        111,
        "Loja de pesca",
        "Encontrei uma caixa no barco encalhado a leste da casa de Kaio.",
    ),
    "wharf": (
        -2580,
        111,
        "Armazém do porto",
        "A maresia enferruja tudo. Aqui a gente guarda as ferramentas em óleo.",
    ),
    "guild": (
        -2010,
        111,
        "Central de expedições",
        "Use L na rua para escolher uma caçada ou fazer uma ronda.",
    ),
}
LIGHTS = [(x + 94, y) for x in STREETS for y in (-417, 109, 415)] + [
    (-218, -420),
]


def shore(x):
    return 512 + 29 * sin(x * 0.008) + 15 * sin(x * 0.021) + 6 * sin(x * 0.052)


def region(x, y):
    if y < -3730:
        from vale.world.woodlands import region as route_region
        return route_region(x, y)
    if y < -2170:
        return "Viridian"
    if y < -730:
        return "Rota 1"
    if y > 340:
        return "Pallet • Orla"
    if x < -3020:
        return "Pallet • Poente" if y < 0 else "Pallet • Farol"
    if x < -1580:
        return "Pallet • Escola" if y < 0 else "Pallet • Porto"
    return "Pallet • Vila"


def passable(x, y):
    if any(abs(x - u) < 48 and 360 <= y <= end for u, end in DOCKS):
        return True
    if not -4590 <= x <= -1440:
        return False
    if any(abs(x - u) <= 65 for u in STREETS) and -405 <= y <= 403:
        return True
    return -410 <= y <= -257 or 115 <= y <= 405


@lru_cache(8192)
def bank(x):
    return round(shore(x))


def waves(s, cam, t):
    if cam.x >= -32 or cam.y + s.height < 438:
        return
    # Broken reflections below the timber caps, always outside the deck.
    for dock, end in DOCKS:
        if not -108 < dock - cam.x < s.width + 108:
            continue
        for side in (-1, 1):
            for i in range(9):
                u = dock + side * (69 + round(4 * sin(t * 2 + i)))
                y = end + 19 + i * 3
                pg.draw.line(
                    s,
                    "#206983" if i % 2 else "#388597",
                    (u - cam.x, y - cam.y),
                    (u - cam.x - side * (11 - i), y - cam.y),
                    2,
                )
        for j in range(532, end, 80):
            for i in range(2):
                phase = (t * 0.6 + j * 0.19 + i * 0.5) % 1
                a = dock + (-78 if i else 79) - cam.x
                pg.draw.ellipse(
                    s,
                    "#99e7da",
                    (
                        a - 9 * phase,
                        j - cam.y + 5 * phase,
                        5 + 19 * phase,
                        3 + 6 * phase,
                    ),
                    1,
                )
    left = int(cam.x) // 8 * 8
    for x in range(left, min(-36, left + s.width + 8), 8):
        if any(abs(x - u) < 64 for u, _ in DOCKS):
            continue
        a = x - cam.x
        for j in (0, 1):
            phase = (t * 0.23 + x * 0.00031 + j * 0.5 + 0.044 * sin(x * 0.018)) % 1
            y = (
                bank(x)
                - cam.y
                + int(53 * (1 - phase) ** 2 + 3 * sin(x * 0.047 + t * 2))
            )
            if phase < 0.86:
                pg.draw.line(
                    s,
                    ("#b8f5d9" if phase < 0.51 else "#edffe8"),
                    (a, y),
                    (a + 8, y + bank(x + 8) - bank(x)),
                    2,
                )
            if 0.38 < phase < 0.91:
                pg.draw.line(s, "#d0f6df", (a, y + 6), (a + 3, y + 5), 1)
    for j in range(left // 16, (left + s.width) // 16 + 1):
        x = j * 16
        if x >= -35:
            continue
        for i in range(8):
            f = (t * 0.36 + i * 0.618 + j * 1.731) % 1
            y = bank(x) + 21 + (j * 83 + i * 197) % 490 + 8 * sin(6 * f)
            if any(abs(x - u) < 85 and y < end + 50 for u, end in DOCKS):
                continue
            a = x - cam.x + 7 * sin(j + t * 1.9)
            b = y - cam.y
            if 0 <= b < s.height:
                w = (sin(pi * f) ** 4) * 16
                if w > 2:
                    pg.draw.line(
                        s, "#89eade" if i % 3 else "#d7fff3", (a, b), (a + w, b), 2
                    )


def conversation(g):
    # Retired deliveries can still be turned in on older saves.
    flags = g.progress.cleared
    for destination, parcel, reward in (("baker", "farinha", 2), ("beacon", "óleo", 3)):
        token = "pallet_" + parcel
        if g.room == destination and token in flags and token + "_done" not in flags:
            flags.remove(token)
            flags.add(token + "_done")
            g.progress.pack[0] += reward
            g.progress.save()
            g.audio("won")
            return f"Obrigado pela entrega de {parcel}!   +{reward} Pokébolas"
    from vale.world import vale
    if vale.here(g.pos):
        if g.room=="net":return "Há uma caixa no barco encalhado a oeste da casa do pescador."
        if g.room=="inn":return "Siga ao sul para o cais. A ponte fica a leste da praça."
        if g.room=="tailor":return "O guia atende na praça, em frente ao Centro."
    return PLACES[g.room][3]


@lru_cache(1)
def rotor():
    from vale.paths import MAPS_DIR

    return pg.image.load(MAPS_DIR / "pallet/rotor.png").convert_alpha()


def landmarks(s, cam, t):
    x, y = PLACES["mill"][:2]
    hub = pg.Vector2(x, y - 231) - cam
    if -200 < hub.x < s.width + 200 and -200 < hub.y < s.height + 200:
        sails = pg.transform.rotozoom(rotor(), -t * 12, 1)
        s.blit(sails, sails.get_rect(center=hub))
    if -4520 - cam.x < s.width and -4326 - cam.x > -100:
        from vale.ui import interface as ux

        ux.light(
            s,
            pg.Vector2(-4326, -261) - cam,
            90,
            (255, 204, 87),
            0.43 + 0.34 * sin(2 * t),
        )
