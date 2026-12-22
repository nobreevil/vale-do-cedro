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
WARM = (255, 190, 92)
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
    210: [(.25, .37, .5, .13, 'amber'), (.1, .5, .8, .16, 'amber'), (.26, .75, .48, .13, 'amber')],
    211: [(.1, .68, .12, .15, 'amber'), (.34, .51, .12, .12, 'amber'), (.67, .72, .2, .12, 'amber')],
    212: [(.2, .67, .12, .16, 'amber'), (.68, .67, .12, .16, 'amber'), (.31, .67, .08, .14, 'amber'),
          (.62, .67, .08, .14, 'amber')],
    213: [(.13, .6, .21, .14, 'amber'), (.67, .6, .2, .14, 'amber')],
    214: [(.15, .32, .13, .12, 'amber'), (.74, .32, .12, .12, 'amber'), (.42, .37, .17, .1, 'amber'),
          (.14, .7, .13, .12, 'amber'), (.74, .7, .12, .12, 'amber'), (.27, .7, .08, .12, 'amber'),
          (.65, .7, .08, .12, 'amber')],
    215: [(.33, .36, .12, .15, 'amber'), (.25, .72, .06, .14, 'amber'), (.47, .72, .06, .14, 'amber'),
          (.58, .26, .37, .6, 'pale')],
    216: [(.28, .6, .06, .26, 'dim'), (.66, .6, .06, .26, 'dim'), (.42, .6, .16, .12, 'dim')],
    217: [(.55, .42, .2, .15, 'amber'), (.84, .54, .08, .16, 'amber'), (.46, .66, .06, .13, 'amber'),
          (.74, .66, .06, .13, 'amber')],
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
    elif mode == 'dome':
        if top > 135 and b > r * 1.1:
            return round(r * .9 + 60), min(255, g + 25), round(b * .8)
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
        g.vale_lights.append((i, w, V(rect.topleft), V(foot)))


def pools(scene, g):
    """Luz no chão e nas paredes, somada ao mapa antes de escurecer a cena."""
    k = scene.night
    if scene.moon:
        from vale.world import moon
        moon.lights(scene, g)
        return
    if k < .02:
        return
    for i, w, top, foot in getattr(g, 'vale_lights', ()):
        if i == LAMP:
            flicker = .95 + .05 * sin(g.t * 6 + (foot.x + g.cam.x) * .1)
            scene.add(foot - V(0, 22), 178, (232, 148, 58), k * flicker)
        else:
            im, off = emission(i, w)
            at = top + off + V(im.width / 2, im.height * .7)
            scene.add(at, round(w * .62), (150, 101, 45), k, casts=False)
            scene.add(foot - V(0, 8), 118, (150, 96, 40), k, casts=False)


def windows(s, scene, g, drawn):
    """Acende vidros e letreiros, recortados pelo que está na frente."""
    k = scene.night
    if scene.moon:
        from vale.world import moon
        moon.glow(s, scene, g)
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
        if i == LAMP:
            light(s, V(rect.center), 60, (190, 104, 32), k * .8)
            light(s, V(rect.center), 22, (225, 160, 70), k * .8)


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
