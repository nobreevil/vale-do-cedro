"""Luzes das cidades e vida do cenário no Vale.

`Valley.place` registra em `g.vale_lights` cada poste e fachada em cena. As
janelas acesas ficam atrás do que passa na frente delas.
"""
from functools import lru_cache
from math import sin
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.gameplay.combat import light
from vale.engine.stage import along

LAMP = 88
LIGHTHOUSE = 267
WARM = (255, 190, 92)
COOL = (255, 236, 200)
LAMPS = {LAMP: ((232, 148, 58), 178, (190, 104, 32), (225, 160, 70)), 236: ((196, 172, 132), 196, (120, 104, 78), (176, 160, 126)),
         237: ((196, 172, 132), 236, (120, 104, 78), (176, 160, 126)),
         296: ((206, 134, 66), 128, (150, 88, 34), (210, 146, 74)),
         317: ((70, 168, 176), 118, (34, 120, 132), (90, 170, 176))}      # chão, alcance, halo e centro
SMALL = {240: (70, 120, 140), 242: (80, 110, 140), 247: (120, 50, 40), 295: (40, 96, 120)}         # painel, máquina, baliza e cristais
PLAZA = {298: (176, 100, 38), 319: (56, 150, 170)}        # praça com anel de luz no próprio piso
# Regiões que acendem, em frações do desenho: x, y, largura, altura, modo.
# amber e dim usam os vidros já amarelos, glass ilumina vidro apagado, neon o letreiro.
GLOW = {
    LAMP: [(0, .1, 1, .22, 'dim')],
    92: [(.33, .58, .34, .16, 'neon'), (.1, .72, .17, .17, 'glass'), (.74, .72, .17, .17, 'glass'),
         (.4, .75, .2, .2, 'glass'), (.33, .74, .08, .1, 'dim'), (.6, .74, .08, .1, 'dim')],
    94: [(.24, .22, .33, .19, 'neon'), (.1, .69, .19, .19, 'glass'), (.52, .69, .19, .19, 'glass'),
         (.33, .74, .14, .22, 'dim'), (.27, .72, .05, .1, 'dim'), (.47, .72, .05, .1, 'dim'),
         (.82, .22, .08, .2, 'dim'), (.83, .53, .09, .2, 'dim')],
    96: [(.44, .24, .28, .2, 'dome'), (.4, .56, .08, .13, 'glass'), (.54, .53, .07, .12, 'glass'),
         (.62, .5, .06, .12, 'glass'), (.69, .48, .07, .12, 'glass'), (.83, .45, .07, .13, 'glass'),
         (.41, .77, .07, .13, 'glass'), (.82, .64, .07, .13, 'glass'), (.05, .75, .06, .13, 'glass'),
         (.2, .76, .06, .13, 'glass')],
    104: [(.17, .62, .17, .18, 'glass'), (.79, .56, .1, .16, 'glass'), (.5, .73, .05, .09, 'lamp')],
    100: [(.18, .59, .1, .16, 'glass'), (.19, .39, .08, .12, 'glass'), (.76, .57, .08, .16, 'glass')],
    102: [(.12, .68, .3, .22, 'amber'), (.46, .74, .1, .14, 'amber'), (.77, .63, .1, .14, 'amber')],
    202: [(.46, .61, .09, .12, 'amber')],
    203: [(.44, .58, .12, .1, 'amber')],
    204: [(.38, .34, .17, .14, 'amber'), (.32, .62, .12, .13, 'amber'), (.8, .6, .1, .16, 'amber')],
    205: [(.57, .32, .16, .13, 'amber'), (.25, .65, .15, .13, 'amber'), (.67, .62, .13, .11, 'amber')],
    230: [(.09, .53, .23, .11, 'glass'), (.68, .53, .23, .11, 'glass'), (.09, .78, .23, .11, 'glass'), (.68, .78, .23, .11, 'glass'),
          (.38, .81, .24, .16, 'glass'), (.42, .55, .16, .15, 'neon'), (.66, .16, .1, .08, 'neon')],
    231: [(.08, .52, .22, .08, 'glass'), (.7, .52, .22, .08, 'glass'), (.08, .74, .22, .15, 'glass'), (.38, .75, .24, .24, 'glass'),
          (.41, .42, .18, .24, 'neon'), (.71, .74, .2, .22, 'lab')],
    232: [(.11, .66, .16, .23, 'lab'), (.74, .66, .16, .23, 'lab'), (.34, .72, .32, .24, 'glass'), (.43, .52, .14, .17, 'neon')],
    233: [(.12, .71, .2, .18, 'dim'), (.59, .71, .2, .18, 'dim'), (.37, .76, .16, .21, 'glass'), (.38, .43, .15, .18, 'neon')],
    234: [(.07, .37, .22, .1, 'dim'), (.72, .37, .22, .1, 'dim'), (.4, .37, .2, .27, 'dim'), (.07, .56, .22, .1, 'dim'), (.72, .56, .22, .1, 'dim'),
          (.06, .8, .24, .15, 'dim'), (.7, .8, .24, .15, 'dim'), (.36, .84, .28, .14, 'dim'), (.39, .65, .22, .1, 'neon')],
    235: [(.06, .7, .1, .15, 'glass'), (.47, .7, .1, .15, 'glass'), (.24, .72, .14, .25, 'glass'), (.25, .56, .13, .12, 'neon'), (.6, .03, .4, .92, 'house')],
    236: [(0, 0, .64, .14, 'white')], 237: [(0, 0, .34, .14, 'white'), (.66, 0, .34, .14, 'white')],
    240: [(.12, .2, .76, .55, 'screen')], 242: [(.08, .2, .72, .4, 'screen')], 247: [(0, 0, 1, .5, 'neon')],
    260: [(0.239, 0.449, 0.18, 0.132, 'glass'), (0.113, 0.705, 0.203, 0.132, 'glass'), (0.698, 0.687, 0.203, 0.123, 'glass'), (0.527, 0.705, 0.063, 0.088, 'dim')],
    261: [(0.098, 0.528, 0.217, 0.114, 'glass'), (0.682, 0.528, 0.217, 0.114, 'glass'), (0.098, 0.785, 0.217, 0.114, 'glass'), (0.682, 0.785, 0.217, 0.114, 'glass'), (0.388, 0.809, 0.217, 0.171, 'glass'), (0.416, 0.508, 0.161, 0.187, 'neon')],
    262: [(0.164, 0.688, 0.238, 0.166, 'lab'), (0.594, 0.688, 0.238, 0.166, 'lab'), (0.427, 0.715, 0.154, 0.221, 'glass'), (0.42, 0.344, 0.161, 0.19, 'neon')],
    263: [(0.134, 0.424, 0.115, 0.101, 'glass'), (0.748, 0.424, 0.115, 0.101, 'glass'), (0.424, 0.348, 0.153, 0.215, 'glass'), (0.095, 0.715, 0.191, 0.158, 'glass'), (0.702, 0.715, 0.198, 0.158, 'glass'), (0.416, 0.722, 0.168, 0.209, 'glass'), (0.393, 0.304, 0.214, 0.108, 'neon')],
    264: [(0.094, 0.622, 0.209, 0.26, 'lab'), (0.697, 0.622, 0.202, 0.26, 'lab'), (0.404, 0.728, 0.195, 0.244, 'glass'), (0.383, 0.419, 0.238, 0.163, 'neon')],
    265: [(0.087, 0.712, 0.254, 0.185, 'lab'), (0.656, 0.712, 0.254, 0.185, 'lab'), (0.413, 0.727, 0.167, 0.238, 'glass'), (0.377, 0.442, 0.254, 0.146, 'neon')],
    266: [(0.305, 0.928, 0.184, 0.069, 'glass')],
    267: [(0.319, 0.126, 0.363, 0.083, 'lab'), (0.434, 0.368, 0.121, 0.058, 'glass'), (0.434, 0.548, 0.121, 0.058, 'glass'), (0.434, 0.73, 0.121, 0.058, 'glass'), (0.099, 0.879, 0.11, 0.058, 'glass'), (0.791, 0.879, 0.11, 0.058, 'glass'), (0.434, 0.906, 0.143, 0.068, 'glass')],
    268: [(0.068, 0.525, 0.281, 0.135, 'glass'), (0.661, 0.525, 0.281, 0.135, 'glass'), (0.068, 0.767, 0.281, 0.143, 'glass'), (0.661, 0.767, 0.281, 0.143, 'glass'), (0.39, 0.821, 0.219, 0.161, 'glass'), (0.432, 0.399, 0.144, 0.323, 'neon')],
    269: [(0.081, 0.363, 0.227, 0.239, 'glass'), (0.667, 0.363, 0.227, 0.239, 'glass'), (0.081, 0.687, 0.227, 0.229, 'glass'), (0.667, 0.687, 0.227, 0.229, 'glass'), (0.418, 0.353, 0.168, 0.219, 'glass'), (0.41, 0.801, 0.183, 0.169, 'glass'), (0.41, 0.562, 0.183, 0.159, 'neon')],
    270: [(0.081, 0.613, 0.154, 0.157, 'glass'), (0.753, 0.613, 0.139, 0.157, 'glass'), (0.39, 0.641, 0.193, 0.212, 'glass'), (0.382, 0.355, 0.201, 0.166, 'neon')],
    271: [(0.126, 0.655, 0.055, 0.094, 'amber'), (0.661, 0.655, 0.055, 0.094, 'amber'), (0.228, 0.757, 0.362, 0.213, 'lab')],
    272: [(0.114, 0.539, 0.195, 0.086, 'glass'), (0.695, 0.539, 0.195, 0.086, 'glass'), (0.114, 0.772, 0.195, 0.086, 'glass'), (0.386, 0.786, 0.224, 0.156, 'glass'), (0.695, 0.759, 0.195, 0.115, 'screen'), (0.427, 0.529, 0.145, 0.16, 'neon')],
    273: [(0.326, 0.012, 0.344, 0.304, 'dome'), (0.031, 0.418, 0.252, 0.193, 'glass'), (0.031, 0.688, 0.252, 0.174, 'glass'), (0.717, 0.418, 0.252, 0.193, 'glass'), (0.717, 0.688, 0.252, 0.174, 'glass'), (0.337, 0.466, 0.33, 0.217, 'lab'), (0.458, 0.669, 0.087, 0.101, 'neon'), (0.422, 0.775, 0.16, 0.13, 'glass')],
    274: [(0.249, 0.579, 0.107, 0.049, 'glass'), (0.642, 0.579, 0.107, 0.049, 'glass'), (0.133, 0.569, 0.076, 0.044, 'glass'), (0.789, 0.569, 0.076, 0.044, 'glass'), (0.404, 0.732, 0.193, 0.148, 'glass'), (0.447, 0.446, 0.107, 0.158, 'neon'), (0.23, 0.007, 0.062, 0.079, 'white'), (0.71, 0.007, 0.062, 0.079, 'white'), (0.226, 0.303, 0.052, 0.069, 'white'), (0.72, 0.303, 0.052, 0.069, 'white')],
    275: [(0.103, 0.46, 0.128, 0.076, 'glass'), (0.583, 0.46, 0.288, 0.076, 'glass'), (0.103, 0.735, 0.128, 0.133, 'glass'), (0.327, 0.749, 0.147, 0.227, 'glass'), (0.321, 0.431, 0.154, 0.199, 'neon'), (0.587, 0.664, 0.295, 0.294, 'lab')],
    276: [(0.191, 0.453, 0.525, 0.27, 'lab'), (0.748, 0.385, 0.094, 0.189, 'glass'), (0.867, 0.419, 0.101, 0.149, 'glass')],
    # Cerulean, Bill e Vermilion.
    300: [(.14, .16, .72, .28, 'dome'), (.42, .73, .17, .16, 'glass'), (.44, .49, .13, .18, 'neon'), (.04, .54, .08, .07, 'glass'), (.23, .54, .08, .07, 'glass'), (.71, .54, .08, .07, 'glass'), (.89, .54, .08, .07, 'glass')],
    301: [(.1, .67, .22, .2, 'lab'), (.69, .67, .22, .2, 'lab'), (.39, .68, .22, .26, 'glass'), (.37, .45, .26, .15, 'neon')],
    302: [(.13, .68, .24, .14, 'lab'), (.62, .68, .24, .14, 'lab'), (.46, .7, .09, .19, 'glass'), (.38, .37, .24, .15, 'neon')],
    303: [(.12, .44, .19, .1, 'glass'), (.69, .44, .19, .1, 'glass'), (.46, .42, .09, .1, 'glass'), (.12, .69, .19, .13, 'glass'), (.69, .69, .19, .13, 'glass')],
    304: [(.1, .36, .22, .12, 'glass'), (.68, .36, .22, .12, 'glass'), (.42, .38, .16, .1, 'glass'), (.1, .58, .22, .1, 'glass'), (.68, .58, .22, .1, 'glass'), (.42, .59, .16, .09, 'glass'), (.1, .8, .24, .11, 'glass'), (.66, .8, .24, .11, 'glass'), (.4, .82, .2, .16, 'glass')],
    305: [(.2, .4, .6, .29, 'lab'), (.2, .77, .15, .16, 'lab'), (.65, .77, .15, .16, 'lab'), (.05, .39, .09, .09, 'glass'), (.86, .39, .09, .09, 'glass'), (.05, .53, .09, .08, 'glass'), (.86, .53, .09, .08, 'glass'),
          (.05, .77, .11, .11, 'glass'), (.84, .77, .11, .11, 'glass'), (.42, .84, .16, .14, 'glass'), (.42, .67, .16, .11, 'neon')],
    306: [(.42, .79, .17, .18, 'glass'), (.46, .48, .1, .16, 'neon'), (.3, .7, .04, .09, 'amber'), (.68, .7, .04, .09, 'amber')],
    307: [(.16, .47, .16, .1, 'glass'), (.34, .47, .1, .06, 'glass'), (.53, .47, .14, .1, 'glass'), (.08, .8, .16, .11, 'glass'), (.52, .8, .16, .11, 'glass'), (.36, .8, .15, .17, 'glass'), (.34, .76, .08, .04, 'neon'), (.8, .59, .17, .32, 'neon')],
    320: [(.14, .44, .08, .46, 'amber'), (.78, .44, .08, .46, 'amber'), (.02, 0, .12, .12, 'amber'), (.87, 0, .12, .12, 'amber'), (.4, .36, .2, .3, 'neon'), (.23, .5, .12, .07, 'glass'), (.66, .5, .12, .07, 'glass'), (.23, .73, .12, .13, 'glass'), (.66, .73, .12, .13, 'glass'), (.4, .78, .2, .15, 'glass')],
    321: [(.12, .39, .15, .15, 'glass'), (.74, .39, .15, .15, 'glass'), (.38, .4, .24, .15, 'lab'), (.12, .73, .15, .14, 'glass'), (.74, .73, .15, .14, 'glass'), (.4, .83, .2, .14, 'glass'), (.41, .66, .18, .12, 'neon')],
    322: [(.2, .67, .2, .15, 'lab'), (.67, .67, .19, .15, 'lab'), (.43, .4, .18, .14, 'neon'), (.47, .72, .1, .1, 'glass'), (.76, .27, .1, .08, 'glass')],
    323: [(.15, .47, .14, .13, 'glass'), (.72, .47, .14, .13, 'glass'), (.17, .75, .12, .12, 'glass'), (.74, .75, .12, .12, 'glass'), (.47, .79, .07, .06, 'glass')],
    324: [(.1, .36, .2, .12, 'glass'), (.7, .36, .2, .12, 'glass'), (.41, .37, .18, .11, 'glass'), (.1, .56, .2, .1, 'glass'), (.7, .56, .2, .1, 'glass'), (.41, .54, .18, .1, 'glass'), (.07, .79, .23, .17, 'glass'), (.7, .79, .23, .17, 'glass'), (.38, .83, .24, .15, 'glass'), (.4, .65, .2, .1, 'neon')],
    325: [(.1, .47, .2, .15, 'glass'), (.36, .46, .28, .16, 'glass'), (.69, .47, .22, .15, 'glass'), (.1, .77, .2, .17, 'glass'), (.38, .8, .25, .16, 'glass'), (.69, .77, .2, .17, 'glass'), (.41, .61, .19, .16, 'neon'), (.7, .66, .18, .1, 'neon')],
    326: [(.1, .73, .09, .13, 'glass'), (.55, .73, .22, .15, 'lab'), (.33, .79, .09, .19, 'glass'), (.31, .59, .13, .1, 'neon')],
    327: [(.22, .42, .72, .3, 'dim'), (.24, .72, .7, .06, 'dim'), (.2, .3, .2, .14, 'glass')],
    317: [(.1, .1, .8, .5, 'neon')], 319: [(0, 0, 1, 1, 'aqua')],
    295: [(0, 0, 1, .72, 'neon')], 296: [(.1, .1, .8, .26, 'amber')], 298: [(0, 0, 1, 1, 'ring')],
    134: [(.15, 0, .7, .45, 'amber')],
    142: [(.04, .37, .92, .11, 'amber'), (.2, .57, .17, .12, 'amber'), (.63, .57, .17, .12, 'amber')],
}


def lit(mode, c):
    """Cor acesa de um pixel do desenho, ou None quando ele não emite luz."""
    r, g, b = c[:3]
    top = max(r, g, b)
    if mode in ('amber', 'dim'):
        if r > 165 and g > 95 and r - b > (125 if mode == 'amber' else 82) and g > r * .5:
            return min(255, r + 25), min(255, g + 12), b
    elif mode == 'neon':
        if top > 165 and top - min(r, g, b) > 55 or min(r, g, b) > 200:
            return min(255, r + 20), min(255, g + 20), min(255, b + 20)
    elif mode == 'lamp':
        if top > 70 and b > r * .8:
            return WARM
    elif mode == 'ring':
        if r > 215 and r - b > 95 and g > 110:
            return r, g, b
    elif mode == 'aqua':
        if r < 170 and g > 205 and b > 195:
            return min(255, r + 20), min(255, g + 20), min(255, b + 20)
    elif mode == 'white':
        if top > 130:
            return COOL
    elif mode == 'house':
        if top > 60:                    # estufa: luz verde-clara por igual, com as plantas à vista
            return min(255, round(r * .92 + 34)), min(255, round(g * .95 + 36)), round(b * .72 + 14)
    elif mode == 'lab':
        if top > 90:
            return min(255, round(r * 1.15 + 30)), min(255, round(g * 1.12 + 24)), min(255, b + 10)
    elif mode == 'screen':
        if top > 120:
            return min(255, r + 12), min(255, g + 16), min(255, b + 18)
    elif mode == 'dome':
        if top > 135 and b > r * 1.1:
            return min(255, round(r * .9 + 60)), min(255, g + 25), round(b * .8)
    elif b > r * 1.02 or mode == 'glass' and abs(r - b) < 14 and top < 150:
        k = .5 + .5 * min(1, top / 190)
        if mode == 'pale':
            return round(185 * k), round(205 * k), round(120 * k)
        return tuple(round(v * k) for v in WARM)
    return None


@lru_cache(48)
def emission(i, w):
    """Imagem só com as partes acesas e seu canto no desenho original."""
    from vale.world.vale import sprite
    art = sprite(i, w)
    out = p.Surface(art.get_size(), p.SRCALPHA)
    for fx, fy, fw, fh, mode in GLOW[i]:
        area = p.Rect(fx * art.width, fy * art.height, fw * art.width + 1, fh * art.height + 1).clip(out.get_rect())
        for y in range(area.top, area.bottom):
            for x in range(area.left, area.right):
                c = art.get_at((x, y))
                tone = lit(mode, c) if c.a > 120 else None
                if tone:
                    out.set_at((x, y), (*tone, 255))
    rect = out.get_bounding_rect()
    return out.subsurface(rect).copy(), V(rect.topleft)


def register(g, i, w, rect, foot):
    if i in GLOW and hasattr(g, 'vale_lights'):
        if i in PLAZA:              # quem pisa na praça fica na frente da luz do piso
            foot = V(foot.x, rect.top)
        g.vale_lights.append((i, w, V(rect.topleft), V(foot)))


def pools(scene, g):
    """Luz no chão e nas paredes, somada ao mapa antes de escurecer a cena."""
    k = scene.night
    from vale.world import depths, moon
    floor = depths.here(g.pos)
    if floor:
        depths.lights(scene, g, floor)
    elif scene.moon:
        moon.lights(scene, g)
    if scene.moon:
        return
    if k < .02:
        return
    for i, w, top, foot in getattr(g, 'vale_lights', ()):
        if i in LAMPS:
            tone, reach = LAMPS[i][:2]
            flicker = .95 + .05 * sin(g.t * 6 + (foot.x + g.cam.x) * .1) if i == LAMP else 1
            scene.add(foot - V(0, 22), reach, tone, k * flicker)
        elif i in PLAZA:
            scene.add(top + V(w * .5, w * .4), round(w * .72), PLAZA[i], k, casts=False)
        elif i in SMALL:
            scene.add(foot - V(0, 30), 84, SMALL[i], k, casts=False)
        else:
            im, off = emission(i, w)
            at = top + off + V(im.width / 2, im.height * .7)
            scene.add(at, round(w * .62), (150, 101, 45), k, casts=False)
            scene.add(foot - V(0, 8), 118, (150, 96, 40), k, casts=False)


@lru_cache(60)
def beam(step):
    """Facho do farol numa direção, visto de cima: mais curto para o fundo e para a frente."""
    a = p.Surface((300, 130))
    turn = V(1, 0).rotate(step * 6)
    for n in range(14):
        reach, wide = 148 * (1 - n * .055), 15 - n
        tip = V(turn.x * reach, turn.y * reach * .42)
        side = V(-turn.y, turn.x * .42)
        c = 4 + n
        p.draw.polygon(a, (c * 2, round(c * 1.7), c), [V(150, 65), V(150, 65) + tip + side * wide * 1.5, V(150, 65) + tip - side * wide * 1.5])
    return p.transform.smoothscale(a, (900, 390))


def windows(s, scene, g, drawn):
    """Acende vidros e letreiros, recortados pelo que está na frente."""
    k = scene.night
    from vale.world import depths, moon
    floor = depths.here(g.pos)
    if floor:
        depths.glow(s, g, floor)
    elif scene.moon:
        moon.glow(s, scene, g)
    if scene.moon:
        return
    if k < .04:
        return
    for i, w, top, foot in getattr(g, 'vale_lights', ()):
        im, off = emission(i, w)
        rect = im.get_rect(topleft=(round(top.x + off.x), round(top.y + off.y)))
        if not rect.colliderect(s.get_rect()):
            continue
        ahead = [(a, dest) for y, a, dest in drawn
                 if y > foot.y - 4.9 and rect.colliderect(a.get_rect(topleft=dest))]
        if ahead:
            im = im.copy()
            cover = p.Surface(im.get_size(), p.SRCALPHA)
            for a, dest in ahead:
                cover.blit(a, (dest[0] - rect.x, dest[1] - rect.y))
            cover.fill((0, 0, 0, 255), special_flags=p.BLEND_RGBA_MULT)
            im.blit(cover, (0, 0), special_flags=p.BLEND_RGBA_SUB)
        im.set_alpha(round(235 * k))
        s.blit(im, rect)
        im.set_alpha(None)
        if i == LIGHTHOUSE:
            lens = top + V(w * .5, w * .43)
            for a in (0, 180):
                ray = beam(round(g.t * 26 + a) % 360 // 6)
                s.blit(ray, lens - V(ray.get_size()) / 2, special_flags=p.BLEND_RGB_ADD)
            light(s, lens, 70, (170, 140, 80), k * .8)
        if i in LAMPS:
            _, _, halo, core = LAMPS[i]
            for x in ((.5,) if i != 237 else (.13, .87)):
                spot = V(rect.x + x * rect.width, rect.centery)
                light(s, spot, 60, halo, k * .8)
                light(s, spot, 22, core, k * .8)


@lru_cache(256)
def swarm(i, j):
    """Vaga-lumes de um quadro de 256 px, sempre sobre grama."""
    from vale.world import vale
    r = Random(i * 7919 + j)
    spots = [V(i * 256 + r.random() * 256, j * 256 + r.random() * 256) for _ in range(5)]
    world = vale.world()
    return [(q, r.random() * 9) for q in spots
            if not vale.area(q) and world.tiles.get(vale.cell(q)) and world.material(q) == 0]


def fireflies(s, scene, g):
    from vale.world import vale
    k = scene.night * (1 - scene.cover)
    if k < .15 or not vale.here(g.pos) or vale.area(g.pos):
        return
    x, y = round(g.cam.x), round(g.cam.y)
    for i in range(x // 256, (x + s.width) // 256 + 1):
        for j in range(y // 256, (y + s.height) // 256 + 1):
            for q, seed in swarm(i, j):
                t = g.t + seed
                pulse = max(0, sin(t * 1.3 + seed * 3)) ** 2 * k
                if pulse < .08:
                    continue
                pt = q - g.cam + V(26 * sin(t * .5) + 8 * sin(t * 1.7), 13 * sin(t * .8 + seed) - 18)
                light(s, pt, 20, (105, 150, 30), pulse)
                p.draw.circle(s, '#f4ff9c', pt, 2 if pulse > .5 else 1)


GRASS = (76, 77, 78, 79)


def rustle(g, art, foot):
    """Inclina a planta baixa perto de quem passa, com a base presa ao chão."""
    push = 0
    for who, motion in ((g.pos, g.hero), (g.pet, g.companion)):
        gap = foot - (who - g.cam)
        near = 1 - V(gap.x, gap.y * 1.5).length() / 46
        if near > 0:
            sway = sin(g.t * 15 + foot.x + g.cam.x) * .6 if motion.walking else 0
            push += near * ((1 if gap.x >= 0 else -1) + sway)
    if abs(push) < .06:
        return art, 0
    reach = 9
    w, h = art.get_size()

    def change(im, k):
        bent = p.Surface((round((w + 2 * reach) * k), round(h * k)), p.SRCALPHA)
        for row in range(0, im.height, 3):
            lean = max(-reach, min(reach, push * 8 * (1 - row / im.height)))
            bent.blit(im, (round((reach + lean) * k), row), (0, row, im.width, 3))
        return bent

    return along(change(art, 1), art, change), reach


def footing(pos):
    """Tipo de piso sob os pés: grass, dirt, stone ou None fora do Vale."""
    from vale.world import vale
    if not vale.here(pos):
        return None
    inner = vale.area(pos)
    if inner:
        return inner.floor
    return ('grass', 'dirt', 'stone', 'dirt', 'stone')[min(4, vale.world().material(pos))]
