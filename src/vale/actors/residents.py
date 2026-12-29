"""Moradores do Vale. Cada linha da prancha vai da frente às costas."""

from functools import lru_cache, partial
from math import sin, cos, pi, asin
import numpy as np
from pygame import Vector2 as V
import pygame as pg
from vale.engine import detail
from vale.engine.motion import Rig, Temperament
from vale.engine.stage import Canvas, like, raw, sketch
from vale.paths import MAPS_DIR

# Altura, respiração, velocidade, início da perna, mão em cada vista.
PEOPLE = {
    "guide": (70, 16, 43, 78, [(34, 69), (41, 69), (51, 69), (63, 69), (65, 69)]),
    "scout": (66, 23, 66, 78, [(38, 70), (41, 70), (48, 70), (61, 70), (62, 70)]),
    "miner": (76, 18, 51, 72, [(35, 67), (38, 67), (45, 67), (62, 67), (65, 67)]),
    "angler": (74, 17, 37, 72, [(35, 68), (39, 68), (49, 68), (62, 68), (65, 68)]),
    "leader": (82, 19, 58, 75, [(33, 64), (38, 64), (51, 64), (64, 64), (69, 64)]),
    "gardener": (72, 17, 46, 77, [(36, 69), (40, 69), (50, 69), (61, 69), (64, 69)]),
    "geologist": (74, 19, 52, 73, [(35, 69), (39, 69), (50, 69), (61, 69), (65, 69)]),
}
VIEWS = ("front", "down", "side", "up", "back")


@lru_cache(2)
def atlas(specialists=False):
    path = MAPS_DIR / "vale" / ("especialistas.png" if specialists else "moradores.png")
    return pg.image.load(path), detail.atlas(path, (500, 200 if specialists else 500))


def equipment(s, key, hand, d, ground, cast=False):
    x, y = hand

    def line(a, b, color, w=1):
        pg.draw.line(s, color, a, b, w)

    if key == "angler":
        top = (x + d * (26 + 4 * cast), y - 49 + 3 * cast)
        line((x - d * 3, y + 5), top, "#372230", 3)
        line((x, y), top, "#c58842")
        if not cast:
            line(top, (top[0], y - 23), "#dce2cd")
            pg.draw.circle(s, "#4b2421", (top[0], y - 23), 3)
            pg.draw.circle(s, "#ef4a31", (top[0], y - 23), 2)
        pg.draw.circle(s, "#474251", (x + d * 5, y - 4), 4)
        pg.draw.circle(s, "#b2af93", (x + d * 5, y - 4), 2)
    elif key == "guide":
        line((x + d * 4, ground - 2), (x, y - 12), "#422922", 5)
        line((x + d * 4, ground - 2), (x, y - 12), "#bc864e", 2)
        pg.draw.circle(s, "#49291e", (x, y - 12), 5)
        pg.draw.circle(s, "#b5793b", (x, y - 13), 3)
    elif key == "scout":
        top = (x + d * 22, y - 36)
        line((x - d * 3, y + 5), top, "#49291c", 3)
        line((x, y), top, "#d59954")
        net = pg.Rect(top[0] - 9, top[1] - 21, 19, 23)
        pg.draw.ellipse(s, "#b9d3df", net)
        for j in (-4, 0, 4):
            line((top[0] - 3 + j, top[1] - 16), (top[0] + 3 + j, top[1] - 4), "#8d9db2")
        pg.draw.ellipse(s, "#374757", net, 2)
    elif key == "miner":
        top = (x + d * 20, y - 35)
        line((x - d * 4, y + 7), top, "#42271d", 5)
        line((x - d * 4, y + 7), top, "#b6773e", 2)
        a, b = top
        pg.draw.polygon(
            s,
            "#322837",
            [(a - d * 12, b - 8), (a, b - 4), (a + d * 10, b + 8), (a, b + 3)],
        )
        line((a - d * 9, b - 6), (a + d, b - 1), "#adb6be", 2)
        line((a + d, b - 1), (a + d * 7, b + 5), "#71727a", 2)


def strike(s, hand, step):
    axis = V(1, 0).rotate(-68 + step * 6)
    cross = axis.rotate(90)
    head = hand + axis * 37
    pg.draw.line(s, "#372124", hand - axis * 7, head, 5)
    pg.draw.line(s, "#e5aa63", hand - axis * 7, head, 2)
    edge = [head + cross * i - axis * (i * i * 0.035) for i in range(-12, 13, 3)]
    pg.draw.lines(s, "#2d2434", False, edge, 6)
    pg.draw.lines(s, "#8795aa", False, edge, 4)
    pg.draw.lines(s, "#f5ead6", False, [v + axis for v in edge], 1)


def watering_can(s, x, y):
    # Arco preso à mão, bico inclinado na direção da floreira.
    pg.draw.arc(s, "#233e43", (x - 3, y - 4, 19, 17), 0, pi, 3)
    pg.draw.polygon(
        s, "#223642", [(x + 12, y + 6), (x + 26, y - 3), (x + 29, y), (x + 14, y + 14)]
    )
    pg.draw.line(s, "#b7ecd5", (x + 14, y + 8), (x + 27, y - 1), 2)
    pg.draw.rect(s, "#233642", (x - 3, y + 3, 21, 15), 0, 4)
    pg.draw.rect(s, "#3f9193", (x - 1, y + 4, 17, 12), border_radius=3)
    pg.draw.line(s, "#b7ecd5", (x, y + 6), (x + 14, y + 6), 2)


def resident(key, t, phase, walking, view, mood, attention=0, **action):
    """Desenha em unidades. A versão nítida repete o mesmo desenho sobre a prancha detalhada."""
    breath, blink = mood.breath, mood.blink
    return sketch((116, 110), lambda s: figure(s, key, phase, walking, view, breath, blink, action)), []


def figure(s, key, phase, walking, view, breath, blink, action):
    outfit = OUTFITS.get(key)
    if outfit:
        key = outfit[0]
    row = tuple(PEOPLE).index(key)
    col = VIEWS.index(view)
    _, _, _, cut, hands = PEOPLE[key]
    art = body(row, col, outfit and outfit[1], isinstance(s, Canvas))
    side = col == 2
    fx = (0, 0.7, 1, 0.7, 0)[col]
    fy = (1, 0.7, 0, -0.7, -1)[col]
    stride = sin(phase) if walking else 0
    bob = round(2 * abs(stride)) if walking else int(breath > 0.25)
    x, y = 8, 2 - bob
    # As botas em perfil se sobrepõem. A perna distante passa atrás da próxima.
    if walking:
        for sign in (-1, 1):
            a = phase if sign > 0 else phase + pi
            travel = 20 / pi * asin(sin(a))
            lift = round(max(0, cos(a)) * 5)
            dx = round(travel * fx)
            dy = round(travel * fy * 0.36) - lift
            limb = leg(row, col, sign, outfit and outfit[1], isinstance(s, Canvas))
            if side and sign < 0:
                dy -= 1
            # A articulação acompanha o quadril, mantendo a sola firme no apoio.
            src, k = raw(limb)
            dst, _ = raw(s)
            tall = 90 - cut
            for n in range(src.get_height()):
                bend = min(1, (n / k + 1) / (tall * 0.69))
                dst.blit(src, (round((x + dx * bend) * k), round((y + cut + (dy + bob) * bend) * k) + n), (0, n, src.get_width(), 2))
        s.blit(art, (x, y), (0, 0, 100, cut + 1))
        if row == CAPED:
            s.blit(hem(row, col, outfit and outfit[1], isinstance(s, Canvas)), (x, y + cut))
    else:
        s.blit(art, (x, y), (0, 0, 100, 79))
        s.blit(art, (x, 79), (0, 77, 100, 14))
    hx, hy = hands[col]
    d = -1 if col < 2 else 1
    if side:
        # O antebraço oscila a partir do ombro. A ferramenta segue a mão.
        swing = round(-stride * 3)
        arm = art.subsurface((hx - 5, hy - 15, 11, 20)).copy()
        for n in range(arm.height):
            s.blit(
                arm,
                (x + hx - 5 + round(swing * min(1, n / 15)), y + hy - 15 + n),
                (0, n, 11, 1),
            )
        hx += swing
    if row < 4 and not (outfit and outfit[2]):
        reach = 13 if side else 0
        if reach:
            sleeve = ("#675d36", "#dfac79", "#734230", "#24304a")[row]
            pg.draw.line(
                s, "#352029", (x + hx, y + hy), (x + hx + reach, y + hy - 4), 8
            )
            pg.draw.line(s, sleeve, (x + hx, y + hy), (x + hx + reach, y + hy - 4), 6)
            hx += reach
            hy -= 4
        if key == "miner" and action.get("work"):
            strike(s, V(x + hx, y + hy), action["work"])
        else:
            equipment(s, key, (x + hx, y + hy), d, 92, action.get("cast", False))
        ax, ay = hands[col]
        s.blit(art, (x + hx - 3, y + hy - 3), (ax - 3, ay - 3, 7, 7))
    if key == "gardener" and action.get("work"):
        grip = (x + hx + 8, y + hy - 7)
        pg.draw.line(s, "#573220", (x + hx, y + hy), grip, 8)
        pg.draw.line(s, "#f0b481", (x + hx, y + hy), grip, 5)
        watering_can(s, *grip)
    if blink and col < 3:
        eyes = (
            ((44, 56, 39), (52, 61, 39), (62, 37)),
            ((45, 55, 45), (51, 60, 45), (59, 45)),
            ((45, 55, 36), (51, 60, 36), (58, 36)),
            ((45, 55, 35), (52, 60, 35), (60, 35)),
            ((45, 55, 30), (51, 60, 30), (58, 30)),
            ((45, 55, 39), (51, 60, 39), (58, 39)),
            ((45, 55, 35), (51, 60, 35), (57, 35)),
        )[row][col]
        for ex in eyes[:-1]:
            pg.draw.rect(s, "#edaa76", (x + ex - 2, y + eyes[-1] - 1, 5, 4))
            pg.draw.line(
                s,
                "#532f23",
                (x + ex - 2, y + eyes[-1] + 1),
                (x + ex + 2, y + eyes[-1] + 1),
            )


@lru_cache(512)
def body(row, col, dye, fine):
    """Desenho de um morador numa vista, já com a roupa tingida. Fica guardado: andar não repinta nada."""
    plain, sharp = atlas(row >= 5)
    art = Canvas(*sharp[:2]) if fine and sharp else plain
    art = art.subsurface((100 * col, 100 * (row % 5), 100, 100))
    if not dye:
        return art
    sheet = like(art, (108, 100))       # a roupa é marcada com a folga de 8 que `figure` deixa à esquerda
    sheet.blit(art, (8, 0))
    dye(sheet, 0)
    return sheet.subsurface((8, 0, 100, 100))


PROFILE = ((46, 60), (42, 61), (40, 62), (41, 62), (46, 66), (44, 60), (42, 60))     # perna próxima, de lado


@lru_cache(35)
def seam(row, col):
    """Coluna que separa as pernas em cada linha: segue o vão ou o contorno escuro, sem cortar o calçado."""
    cut = tuple(PEOPLE.values())[row][3]
    art = body(row, col, None, False)
    lanes = range(42, 60)
    price = [[(.5 * abs(x - 50) + (0 if art.get_at((x, y)).a < 90 else 3 + sum(art.get_at((x, y))[:3]) / 30)) for x in lanes] for y in range(cut, 90)]
    best, back = price[-1][:], []
    for line in price[-2::-1]:
        step = [min(range(max(0, i - 1), min(len(best), i + 2)), key=lambda j: best[j]) for i in range(len(best))]
        best = [v + best[j] for v, j in zip(line, step)]
        back.append(step)
    i = min(range(len(best)), key=best.__getitem__)
    path = [i]
    for step in reversed(back):
        i = step[i]
        path.append(i)
    return tuple(lanes[i] for i in path)


@lru_cache(512)
def hem(row, col, dye, fine):
    """Barra da capa abaixo do quadril. Faz parte do corpo, não das pernas."""
    cut = tuple(PEOPLE.values())[row][3]
    box_ = (0, cut, 100, 90 - cut)
    im, _ = raw(body(row, col, None, fine).subsurface(box_))
    rgb = pg.surfarray.pixels3d(im).astype(int)
    solid = pg.surfarray.pixels_alpha(im) > 90
    red = solid & (rgb[..., 0] > 96) & (rgb[..., 0] > rgb[..., 1] * 1.9)
    # Só o pano que vem de cima. A bota também tem pontos avermelhados soltos.
    im = pg.mask.Mask(red.shape)
    for x, y in np.argwhere(red):
        im.set_at((int(x), int(y)))
    cloth = pg.mask.Mask(red.shape)
    for part in im.connected_components(12):
        if part.get_bounding_rects()[0].y < 2:
            cloth.draw(part, (0, 0))
    red = pg.surfarray.array_alpha(cloth.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))) > 0
    near = red.copy()                 # o contorno escuro vai junto
    for _ in range(red.shape[0] // 100):
        near[1:] |= near[:-1].copy()
        near[:-1] |= near[1:].copy()
        near[:, 1:] |= near[:, :-1].copy()
    keep = red | near & solid & (rgb.sum(axis=2) < 130)
    out = body(row, col, dye, fine).subsurface(box_).copy()
    alpha = pg.surfarray.pixels_alpha(raw(out)[0])
    alpha[~keep] = 0
    del alpha
    return out


CAPED = 4           # a única figura com capa até as botas


@lru_cache(1024)
def leg(row, col, sign, dye, fine):
    """Uma perna do desenho, do quadril à sola, inteira e sem sobras da outra."""
    cut = tuple(PEOPLE.values())[row][3]
    tall = 90 - cut
    out = body(row, col, dye, fine).subsurface((0, cut, 100, tall)).copy()
    if row == CAPED:                  # a capa fica no corpo
        seen = raw(hem(row, col, None, fine))[0]
        cloth = (pg.surfarray.array_alpha(seen) > 0) & (pg.surfarray.array_red(seen) > 60)
        im = raw(out)[0]
        boot = (pg.surfarray.array_alpha(im) > 90) & ~cloth
        # O cano da bota continua um pouco por baixo do pano, para não abrir vão quando o pé desce.
        reach, under = round(7 * im.get_width() / 100), np.zeros_like(cloth)
        for n in range(1, reach + 1):
            under[:, :-n] |= boot[:, n:]
        rgb = pg.surfarray.pixels3d(im)
        rgb[cloth & under] = (46, 34, 40)
        del rgb
        alpha = pg.surfarray.pixels_alpha(im)
        alpha[cloth & ~under] = 0
        del alpha
    if col == 2:
        left, right = PROFILE[row]
        out.fill((0, 0, 0, 0), (0, 0, left, tall))
        out.fill((0, 0, 0, 0), (right, 0, 100 - right, tall))
        if sign < 0:
            out.fill((170, 170, 180, 255), special_flags=pg.BLEND_RGBA_MULT)
        return out
    out.fill((0, 0, 0, 0), (0, 0, 31, tall))
    out.fill((0, 0, 0, 0), (70, 0, 30, tall))
    for n, x in enumerate(seam(row, col)):
        out.fill((0, 0, 0, 0), (x, n, 100 - x, 1) if sign < 0 else (0, n, x, 1))
    # Sobram pontinhos do contorno da outra perna: fica só a peça maior.
    im, _ = raw(out)
    whole = pg.mask.from_surface(im, 40).connected_component()
    im.blit(whole.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0)), (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    return out


def recolor(s, box, wanted, dye):
    """Troca a cor dos pontos escolhidos. Cada cor é calculada uma vez só."""
    s, k = raw(s)
    x0, y0, x1, y1 = (round(v * k) for v in box)
    area = s.subsurface(pg.Rect(x0, y0, x1 - x0, y1 - y0).clip(s.get_rect()))
    rgb, solid = pg.surfarray.pixels3d(area), pg.surfarray.array_alpha(area) > 0
    tones, where = np.unique(rgb[solid].astype(np.int32) @ (65536, 256, 1), return_inverse=True)
    new = []
    for tone in tones.tolist():
        c = tone >> 16, tone >> 8 & 255, tone & 255
        new.append([max(0, min(255, round(v))) for v in dye(*c)] if wanted(*c) else c)
    if new:
        rgb[solid] = np.array(new, np.uint8)[where]


def apprentice(s, y):
    # Colete azul do aprendiz, mantendo o tecido claro da camisa.
    recolor(s, (40, y + 53, 76, y + 75), lambda r, g, b: g > b * 1.15 and r < g * 1.27,
            lambda r, g, b: (b // 2, g + 14, r + 52))


def peddler(s, y):
    # Capa azul-violeta do mascate, sem tocar na pele, na barba e na bolsa.
    recolor(s, (28, y + 34, 90, y + 84), lambda r, g, b: g > b * 1.12 and g >= r * .86,
            lambda r, g, b: (r * .74, b * 1.08, g * 1.05 + 10))


def mountaineer(s, y):
    # Colete vermelho e gorro verde para o alpinista.
    recolor(s, (28, y + 40, 90, y + 84), lambda r, g, b: r > 120 and g > r * .55 and b < g * .55,
            lambda r, g, b: (r * .86, g * .29, b * .5 + 28))
    recolor(s, (28, y, 90, y + 36), lambda r, g, b: b > r * 1.15 and b > g * 1.1,
            lambda r, g, b: (r * .8, b * .95, g * .95))


# Variações de roupa: anatomia de base, tingimento e mãos livres.
def catcher(s, y):
    # Chapéu verde de abas largas e colete roxo para o caçador de insetos.
    recolor(s, (28, y, 90, y + 37), lambda r, g, b: r > 95 and .62 < g / r < .87 and b < r * .62 and g > b * 1.25,
            lambda r, g, b: (r * .52, g * .92, b * .8))
    recolor(s, (40, y + 53, 76, y + 76), lambda r, g, b: g > b * 1.38 and g > r * .86,
            lambda r, g, b: (r + 18, g * .52, b * 1.5 + 30))


def hiker(s, y):
    # Cabelo loiro-escuro, macacão azul e avental coral da trilheira.
    recolor(s, (24, y, 92, y + 51), lambda r, g, b: r > g * 1.72 and g < 125,
            lambda r, g, b: (r * .84, r * .56, b * 1.1))
    recolor(s, (28, y + 46, 90, y + 90), lambda r, g, b: g > b * 1.45 and r < g * 1.3 and r < 178,
            lambda r, g, b: (r * .42, g * .82, g * 1.25 + 14))


def highlander(s, y):
    # Capacete vermelho e roupa azul-acinzentada do montanhista.
    recolor(s, (24, y, 92, y + 37), lambda r, g, b: r > 120 and g > r * .5 and b < g * .55,
            lambda r, g, b: (r * .85, g * .3, b * .5 + 26))
    recolor(s, (28, y + 40, 90, y + 79), lambda r, g, b: 60 < r < 172 and r > b * 1.25,
            lambda r, g, b: (r * .52, g * .92, b * 1.6 + 8))


def caver(s, y):
    # Jaqueta verde-azulada e gorro laranja do espeleólogo.
    recolor(s, (28, y + 40, 90, y + 84), lambda r, g, b: r > 120 and g > r * .55 and b < g * .55,
            lambda r, g, b: (r * .28, g * .72, b * 1.1 + 78))
    recolor(s, (28, y, 90, y + 36), lambda r, g, b: b > r * 1.15 and b > g * 1.1,
            lambda r, g, b: (b * 1.5 + 34, g * .95 + 12, r * .5))


def naturalist(s, y):
    # Cabelo ruivo-escuro e jaleco verde da naturalista.
    recolor(s, (24, y + 40, 92, y + 88), lambda r, g, b: b > r * 1.12,
            lambda r, g, b: (r * .8, b * .92, g * .62))


def florist(s, y):
    # Viajante de cabelo escuro, macacão lilás e avental azul.
    recolor(s, (24, y, 92, y + 51), lambda r, g, b: r > g * 1.72 and g < 125,
            lambda r, g, b: (r * .38, r * .34, r * .5))
    recolor(s, (28, y + 46, 90, y + 90), lambda r, g, b: g > b * 1.45 and r < g * 1.3 and r < 178,
            lambda r, g, b: (r * .95, g * .62, g * 1.15 + 12))


def sailor(s, y):
    # Viajante do litoral: colete claro e gorro vinho.
    recolor(s, (28, y + 40, 90, y + 84), lambda r, g, b: r > 120 and g > r * .55 and b < g * .55,
            lambda r, g, b: (r * .8, r * .86, r * .9))
    recolor(s, (28, y, 90, y + 36), lambda r, g, b: b > r * 1.15 and b > g * 1.1,
            lambda r, g, b: (b * 1.3, r * .7, g * .8))


def scholar(s, y):
    # Viajante de cachecol vermelho.
    recolor(s, (24, y + 40, 92, y + 88), lambda r, g, b: b > r * 1.12,
            lambda r, g, b: (b * 1.6 + 30, r * .7, g * .6))


def rambler(s, y):
    # Chapéu azul-claro e colete vermelho.
    recolor(s, (28, y, 90, y + 37), lambda r, g, b: r > 95 and .62 < g / r < .87 and b < r * .62 and g > b * 1.25,
            lambda r, g, b: (b * .9, g * .85, r))
    recolor(s, (40, y + 53, 76, y + 76), lambda r, g, b: g > b * 1.38 and g > r * .86,
            lambda r, g, b: (r + 60, g * .4, b * .6))


def surveyor(s, y):
    # Capacete branco e roupa verde de quem mede as trilhas.
    recolor(s, (24, y, 92, y + 37), lambda r, g, b: r > 120 and g > r * .5 and b < g * .55,
            lambda r, g, b: (r * .95, r * .96, r * .97))
    recolor(s, (28, y + 40, 90, y + 79), lambda r, g, b: 60 < r < 172 and r > b * 1.25,
            lambda r, g, b: (r * .62, g * 1.12, b * .9))


def level(r, g, b):
    return (r * 3 + g * 5 + b * 2) / 10


def shade(rgb):
    """Tinge pela luz do pixel, mantendo o relevo pintado."""
    return lambda r, g, b: tuple(c * level(r, g, b) / 128 for c in rgb)


def dress(base, top=None, head=None, hair=None):
    """Roupa nova sobre uma anatomia aprovada: cor do tecido, do chapéu ou gorro e do cabelo."""
    cloth = dict(
        gardener=((28, 46, 90, 90), lambda r, g, b: g > b * 1.45 and r < g * 1.3 and r < 178),
        scout=((40, 53, 76, 76), lambda r, g, b: g > b * 1.38 and g > r * .86),
        angler=((28, 40, 90, 84), lambda r, g, b: r > 120 and g > r * .55 and b < g * .55),
        geologist=((24, 40, 92, 88), lambda r, g, b: b > r * 1.12),
        guide=((28, 34, 90, 84), lambda r, g, b: g > b * 1.12 and g >= r * .86),
        miner=((28, 40, 90, 79), lambda r, g, b: 60 < r < 172 and r > b * 1.25),
        leader=((14, 40, 100, 90), lambda r, g, b: r > g * 1.7 and r > 60),
    )[base]
    hat = dict(
        scout=((28, 0, 90, 37), lambda r, g, b: r > 95 and .62 < g / r < .87 and b < r * .62 and g > b * 1.25),
        angler=((28, 0, 90, 36), lambda r, g, b: b > r * 1.15 and b > g * 1.1),
        miner=((24, 0, 92, 37), lambda r, g, b: r > 120 and g > r * .5 and b < g * .55),
    ).get(base)
    locks = dict(
        gardener=((24, 0, 92, 51), lambda r, g, b: r > g * 1.72 and g < 125),
        leader=((14, 0, 100, 40), lambda r, g, b: 26 < level(r, g, b) < 96 and r < g * 1.75),
        geologist=((24, 0, 92, 52), lambda r, g, b: 26 < level(r, g, b) < 92 and r < g * 1.95),
    ).get(base)

    def paint(s, y):
        for (box, wanted), rgb in ((cloth, top), (hat or cloth, head if hat else None), (locks or cloth, hair if locks else None)):
            if rgb:
                recolor(s, (box[0], y + box[1], box[2], y + box[3]), wanted, shade(rgb))
    return paint


# Leste de Kanto: líderes, treinadores da ponte, moradores e quem atende nos interiores.
EAST = dict(
    misty=("gardener", dict(top=(64, 150, 214), hair=(255, 136, 52)), 71, 19, 48),
    surge=("leader", dict(top=(98, 122, 62), hair=(300, 244, 116)), 80, 15, 44),
    marta=("gardener", dict(top=(196, 96, 128), hair=(120, 84, 60)), 72, 18, 46),
    zeca=("scout", dict(top=(64, 128, 178), head=(214, 224, 232)), 66, 21, 48),
    bento=("angler", dict(top=(156, 164, 174), head=(236, 240, 244)), 74, 16, 44),
    rosa=("gardener", dict(top=(214, 176, 60), hair=(66, 58, 76)), 72, 18, 46),
    bruna=("geologist", dict(top=(226, 152, 52), hair=(150, 92, 66)), 73, 18, 48),
    caue=("scout", dict(top=(224, 92, 72), head=(96, 172, 106)), 66, 23, 54),
    gil=("angler", dict(top=(54, 124, 116), head=(196, 78, 70)), 74, 17, 46),
    helio=("guide", dict(top=(220, 226, 230)), 70, 15, 36),
    guarda=("miner", dict(top=(76, 100, 156), head=(60, 82, 138)), 76, 16, 40),
    bill=("scout", dict(top=(86, 160, 120), head=(150, 106, 66)), 66, 20, 44),
    vera=("geologist", dict(top=(92, 116, 196), hair=(214, 128, 74)), 73, 18, 48),
    capitao=("angler", dict(top=(52, 74, 128), head=(238, 240, 244)), 74, 14, 40),
    # Centro-Sul & Planalto de Kanto (sul.py)
    erika=("gardener", dict(top=(78, 168, 92), hair=(46, 52, 72)), 71, 18, 46),
    sabrina=("geologist", dict(top=(162, 74, 196), hair=(52, 42, 78)), 72, 18, 46),
    koga=("leader", dict(top=(104, 62, 134), hair=(54, 48, 66)), 78, 16, 44),
    blaine=("guide", dict(top=(212, 74, 52)), 72, 15, 38),
    lance=("leader", dict(top=(58, 72, 128), hair=(224, 72, 64)), 80, 16, 46),
    florista=("gardener", dict(top=(118, 192, 108), hair=(180, 110, 68)), 72, 18, 46),
    executivo=("miner", dict(top=(68, 86, 126), head=(44, 56, 88)), 75, 16, 42),
    medium=("geologist", dict(top=(118, 84, 156), hair=(186, 186, 206)), 72, 17, 44),
    guardiao=("scout", dict(top=(136, 122, 74), head=(186, 156, 88)), 70, 20, 46),
    vulcan=("angler", dict(top=(196, 88, 56), head=(82, 54, 48)), 74, 16, 42),
    juiz=("guide", dict(top=(230, 196, 86)), 72, 15, 38),
)
# Visitantes das salas: roupas de cidade sobre as mesmas anatomias.
VISITORS = dict(
    ines=("gardener", dict(top=(92, 142, 206), hair=(96, 62, 52)), 72, 18, 46),
    joca=("scout", dict(top=(72, 150, 140), head=(222, 176, 72)), 66, 22, 50),
    teresa=("geologist", dict(top=(176, 92, 118), hair=(176, 172, 178)), 73, 16, 42),
    rui=("angler", dict(top=(120, 146, 96), head=(92, 104, 122)), 74, 16, 44),
    nara=("gardener", dict(top=(206, 120, 160), hair=(48, 44, 62)), 72, 19, 48),
    davi=("angler", dict(top=(74, 104, 170), head=(196, 84, 70)), 74, 17, 46),
    sonia=("geologist", dict(top=(216, 164, 70), hair=(112, 70, 50)), 73, 18, 46),
    caio=("scout", dict(top=(150, 96, 178), head=(84, 98, 150)), 66, 22, 52),
    bia=("gardener", dict(top=(112, 178, 112), hair=(224, 172, 96)), 72, 20, 50),
    otavio=("guide", dict(top=(128, 146, 176)), 70, 15, 38),
)
OUTFITS = {
    **{k: (q[0], dress(q[0], **q[1]), True) for k, q in VISITORS.items()},
    **{k: (q[0], dress(q[0], **q[1]), True) for k, q in EAST.items()},
    "duda": ("gardener", florist, True),
    "breno": ("angler", sailor, True),
    "celia": ("geologist", scholar, True),
    "otto": ("scout", rambler, True),
    "nilo": ("miner", surveyor, True),
    "courier": ("scout", apprentice, True),
    "vendor": ("guide", peddler, False),
    "climber": ("angler", mountaineer, True),
    "nico": ("scout", catcher, False),
    "lara": ("gardener", hiker, True),
    "tadeu": ("miner", highlander, True),
    "ivo": ("angler", caver, True),
    "dalia": ("geologist", naturalist, True),
}


def resident_rigs():
    return {
        key: Rig(
            partial(resident, key),
            speed,
            40,
            92,
            (17, 6),
            height,
            Temperament(breaths=rate, curiosity=135),
            pixel_step=1,
            pre_finished=True,
            gait_frames=12,
        )
        for key, (height, rate, speed, *_) in dict(PEOPLE, courier=(66, 20, 43), vendor=(70, 15, 38), climber=(74, 19, 48), nico=(66, 24, 60),
                                                  lara=(72, 17, 50), tadeu=(76, 16, 44), ivo=(74, 18, 46), dalia=(73, 18, 48),
                                                  duda=(72, 18, 74), breno=(74, 16, 72), celia=(73, 17, 78), otto=(66, 22, 80), nilo=(76, 16, 70), **{k: q[2:] for k, q in {**EAST, **VISITORS}.items()}).items()
    }
