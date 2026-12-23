"""Juice de Combate universal para todas as 150+ espécies:
- Hit-flash branco/elemental na silhueta ao receber dano (0,13 s)
- Rastros fantasma (afterimages) coloridos durante investidas corpo a corpo
- Explosões de partículas elementais na origem e no impacto (escaladas por crítico/super efetivo)
- Marcas temporárias no chão (queimado, gelo, cratera, poça elétrica, poça tóxica, runa psíquica)
"""
from dataclasses import dataclass
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

ELEMENT_COLORS = {
    'fire': ('ff7a3c', (255, 138, 66)),
    'water': ('5ad4ff', (90, 212, 255)),
    'ice': ('9ef6ff', (158, 246, 255)),
    'electric': ('ffe454', (255, 228, 84)),
    'grass': ('7ef288', (126, 242, 136)),
    'poison': ('c86eff', (200, 110, 255)),
    'ground': ('d9a86c', (217, 168, 108)),
    'rock': ('c8b594', (200, 181, 148)),
    'fighting': ('ff8f5c', (255, 143, 92)),
    'psychic': ('ff82e2', (255, 130, 226)),
    'ghost': ('a880ff', (168, 128, 255)),
    'dark': ('9e7cb8', (158, 124, 184)),
    'bug': ('b6e65c', (182, 230, 92)),
    'dragon': ('7a9eff', (122, 158, 255)),
    'flying': ('cfe8ff', (207, 232, 255)),
    'steel': ('c9dce8', (201, 220, 232)),
    'fairy': ('ffa6dc', (255, 166, 220)),
    'normal': ('fff0c8', (255, 240, 200)),
}

DECAL_TTL = 4.6
MAX_DECALS = 18
MAX_BURSTS = 24
MAX_GHOSTS = 16


@dataclass
class Decal:
    kind: str           # 'scorch' | 'frost' | 'crater' | 'shock' | 'toxic' | 'splash' | 'arcane'
    pos: V
    born: float
    radius: float
    ttl: float = DECAL_TTL


@dataclass
class Burst:
    element: str
    pos: V
    born: float
    duration: float
    count: int
    radius: float
    heavy: bool = False


@dataclass
class Afterimage:
    image: pg.Surface
    pos: V
    anchor: float
    born: float
    duration: float = 0.24


def decal_kind(element: str) -> str:
    if element == 'fire':
        return 'scorch'
    if element == 'ice':
        return 'frost'
    if element in ('ground', 'rock', 'fighting', 'normal', 'steel'):
        return 'crater'
    if element == 'electric':
        return 'shock'
    if element in ('poison', 'grass', 'bug'):
        return 'toxic'
    if element == 'water':
        return 'splash'
    return 'arcane'


def hit_flash(surface: pg.Surface, intensity: float) -> pg.Surface:
    """Devolve cópia da silhueta iluminada em branco quente no instante do impacto."""
    k = max(0.0, min(1.0, float(intensity)))
    if k <= 0.04:
        return surface
    out = surface.copy()
    v = round(230 * k)
    out.fill((v, round(v * 0.96), round(v * 0.88), 0), special_flags=pg.BLEND_RGBA_ADD)
    return out


def spawn_afterimage(g, image: pg.Surface, world_pos: V, anchor: float, element: str, now: float):
    """Registra uma silhueta fantasma tingida pelo elemento durante investidas físicas."""
    if not getattr(g, 'effects', True):
        return
    ghosts = getattr(g, 'juice_ghosts', None)
    if ghosts is None:
        g.juice_ghosts = ghosts = []
    # Evita empilhar fantasmas no mesmo frame
    if ghosts and now - ghosts[-1].born < 0.045:
        return
    rgb = ELEMENT_COLORS.get(element, ELEMENT_COLORS['normal'])[1]
    tinted = image.copy()
    tinted.fill((*rgb, 255), special_flags=pg.BLEND_RGBA_MULT)
    tinted.fill((rgb[0] // 2, rgb[1] // 2, rgb[2] // 2, 0), special_flags=pg.BLEND_RGBA_ADD)
    ghosts.append(Afterimage(tinted, V(world_pos), float(anchor), now))
    if len(ghosts) > MAX_GHOSTS:
        del ghosts[:-MAX_GHOSTS]


def on_impact(g, pos: V, element: str, *, power: int = 20, crit: bool = False, strong: bool = False):
    """Registra marca no chão e explosão elemental de partículas no ponto de impacto."""
    if not getattr(g, 'effects', True):
        return
    now = g.t
    heavy = crit or strong or power >= 30
    decals = getattr(g, 'juice_decals', None)
    if decals is None:
        g.juice_decals = decals = []
    rad = (46.0 if heavy else 34.0) + min(14.0, power * 0.25)
    decals.append(Decal(decal_kind(element), V(pos), now, rad))
    if len(decals) > MAX_DECALS:
        del decals[:-MAX_DECALS]

    bursts = getattr(g, 'juice_bursts', None)
    if bursts is None:
        g.juice_bursts = bursts = []
    bursts.append(Burst(element, V(pos), now, 0.48 if heavy else 0.36, 14 if heavy else 9, 68.0 if heavy else 48.0, heavy))
    if len(bursts) > MAX_BURSTS:
        del bursts[:-MAX_BURSTS]


def on_cast(g, pos: V, element: str):
    """Pequeno flash de partículas na origem quando o Pokémon solta o golpe."""
    if not getattr(g, 'effects', True):
        return
    bursts = getattr(g, 'juice_bursts', None)
    if bursts is None:
        g.juice_bursts = bursts = []
    bursts.append(Burst(element, V(pos), g.t, 0.26, 6, 26.0, False))
    if len(bursts) > MAX_BURSTS:
        del bursts[:-MAX_BURSTS]


def draw_decals(surface: pg.Surface, g, cam: V, now: float):
    """Desenha marcas temporárias no chão (gelo, queimado, cratera, poça elétrica, etc.)."""
    decals = getattr(g, 'juice_decals', None)
    if not decals:
        return
    alive = []
    for d in decals:
        age = now - d.born
        if age < 0 or age >= d.ttl:
            continue
        alive.append(d)
        fade_out = min(1.0, (d.ttl - age) / 1.1)
        pt = d.pos - cam
        if not surface.get_rect().inflate(120, 120).collidepoint(pt):
            continue
        rx = max(14, round(d.radius))
        ry = max(8, round(d.radius * 0.44))
        s = pg.Surface((rx * 2 + 12, ry * 2 + 12), pg.SRCALPHA)
        cx, cy = rx + 6, ry + 6
        rect = pg.Rect(6, 6, rx * 2, ry * 2)
        if d.kind == 'scorch':
            pg.draw.ellipse(s, (22, 14, 12, round(135 * fade_out)), rect)
            pg.draw.ellipse(s, (255, 118, 42, round(115 * fade_out)), rect.inflate(-6, -4), 2)
        elif d.kind == 'frost':
            pg.draw.ellipse(s, (150, 236, 255, round(105 * fade_out)), rect)
            pg.draw.ellipse(s, (230, 252, 255, round(155 * fade_out)), rect, 2)
            for j in range(6):
                a = j * pi / 3 + 0.2
                pg.draw.line(s, (235, 254, 255, round(140 * fade_out)), (cx, cy),
                             (cx + cos(a) * rx * 0.85, cy + sin(a) * ry * 0.85), 1)
        elif d.kind == 'crater':
            pg.draw.ellipse(s, (38, 28, 18, round(110 * fade_out)), rect)
            pg.draw.ellipse(s, (176, 148, 112, round(120 * fade_out)), rect, 2)
            for j in range(5):
                a = j * 1.25 + 0.3
                pg.draw.line(s, (24, 18, 12, round(130 * fade_out)), (cx, cy),
                             (cx + cos(a) * rx * 0.9, cy + sin(a) * ry * 0.9), 2)
        elif d.kind == 'shock':
            pg.draw.ellipse(s, (45, 76, 110, round(95 * fade_out)), rect)
            pg.draw.ellipse(s, (255, 230, 84, round(155 * fade_out)), rect, 2)
            j_ang = now * 9.0
            p1 = (cx + cos(j_ang) * rx * 0.5, cy + sin(j_ang) * ry * 0.5)
            p2 = (cx - cos(j_ang) * rx * 0.5, cy - sin(j_ang) * ry * 0.5)
            pg.draw.line(s, (255, 250, 170, round(185 * fade_out)), p1, p2, 2)
        elif d.kind == 'toxic':
            pg.draw.ellipse(s, (132, 46, 176, round(100 * fade_out)), rect)
            pg.draw.ellipse(s, (206, 118, 255, round(145 * fade_out)), rect, 2)
        elif d.kind == 'splash':
            pg.draw.ellipse(s, (56, 168, 224, round(85 * fade_out)), rect)
            pg.draw.ellipse(s, (186, 244, 255, round(125 * fade_out)), rect, 1)
        else:
            pg.draw.ellipse(s, (112, 62, 184, round(90 * fade_out)), rect)
            pg.draw.ellipse(s, (226, 152, 255, round(145 * fade_out)), rect, 2)
        surface.blit(s, s.get_rect(center=(round(pt.x), round(pt.y))))
    g.juice_decals = alive


def draw_ghosts(surface: pg.Surface, g, cam: V, now: float):
    """Desenha rastros fantasma coloridos atrás do atacante durante investidas."""
    ghosts = getattr(g, 'juice_ghosts', None)
    if not ghosts:
        return
    alive = []
    for gh in ghosts:
        age = now - gh.born
        if age < 0 or age >= gh.duration:
            continue
        alive.append(gh)
        k = 1.0 - age / gh.duration
        im = gh.image.copy()
        im.set_alpha(round(130 * k))
        pt = gh.pos - cam
        surface.blit(im, (round(pt.x - im.get_width() / 2), round(pt.y - gh.anchor)))
    g.juice_ghosts = alive


def draw_bursts(surface: pg.Surface, g, cam: V, now: float):
    """Desenha partículas elementais de origem e impacto acima dos atores."""
    bursts = getattr(g, 'juice_bursts', None)
    if not bursts:
        return
    alive = []
    for b in bursts:
        age = now - b.born
        if age < 0 or age >= b.duration:
            continue
        alive.append(b)
        k = age / b.duration
        inv = 1.0 - k
        pt = b.pos - cam - V(0, 34)
        rgb = ELEMENT_COLORS.get(b.element, ELEMENT_COLORS['normal'])[1]
        if b.heavy and k < 0.65:
            r = max(6, round(b.radius * k * 1.1))
            ring_s = pg.Surface((r * 2 + 6, r * 2 + 6), pg.SRCALPHA)
            pg.draw.circle(ring_s, (*rgb, round(190 * inv)), (r + 3, r + 3), r, 3)
            surface.blit(ring_s, ring_s.get_rect(center=(round(pt.x), round(pt.y))))
        for j in range(b.count):
            ang = j * (2 * pi / b.count) + (0.37 if b.heavy else 0.11)
            dist = (10 + b.radius * (k ** 0.7)) * (0.72 + 0.28 * ((j * 37) % 10) / 10.0)
            q = pt + V(cos(ang) * dist, sin(ang) * dist * 0.72 - 14 * k)
            sz = max(2, round((7 if b.heavy else 5) * inv))
            if b.element in ('electric', 'ice', 'psychic'):
                pts = [(q.x, q.y - sz), (q.x + sz, q.y), (q.x, q.y + sz), (q.x - sz, q.y)]
                pg.draw.polygon(surface, rgb, pts)
                pg.draw.polygon(surface, (255, 255, 255), pts, 1)
            else:
                pg.draw.circle(surface, rgb, (round(q.x), round(q.y)), sz)
                if sz >= 3:
                    pg.draw.circle(surface, (255, 255, 255), (round(q.x), round(q.y)), max(1, sz // 2))
    g.juice_bursts = alive
