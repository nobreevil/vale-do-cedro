"""Combos e Reações Elementais estilo Action RPG para elevar o combate acima do PXG.

Reações suportadas:
- Molhado (Água / Chuva) + Elétrico -> CHOQUE EM CADEIA (+35% dano + salta para até 3 alvos próximos!)
- Congelado (freeze) + Rocha / Lutador / Terra / Normal pesado -> ESTILHAÇAR (+65% dano, quebra o gelo!)
- Veneno (poison) + Fogo -> EXPLOSÃO TÓXICA (+50% dano em área + aplica Queimadura!)
- Queimadura / Fogo + Água (ou Água + Fogo) -> VAPORIZAR (+35% dano + nuvem de vapor!)
- Sono / Confusão + Psíquico / Fantasma -> SOBRECARGA (+40% dano mental!)
"""
from dataclasses import dataclass, field
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

PRIMER_TTL = 6.0


@dataclass
class ReactionFX:
    kind: str               # 'chain' | 'shatter' | 'toxic' | 'vapor' | 'overload'
    center: V
    born: float
    duration: float = 0.72
    color: str = 'ffe65e'
    links: list[tuple[V, V]] = field(default_factory=list)


@dataclass(frozen=True)
class ReactionResult:
    kind: str
    label: str
    color: str
    bonus_dmg: int
    splash_hits: tuple = ()     # ((WildSpawn, dmg), ...)


def record_primer(g, target_key, element: str, now: float):
    """Guarda o último elemento aplicado no alvo por `PRIMER_TTL` segundos."""
    if not element or element in ('normal', 'neutral'):
        return
    if not hasattr(g, 'primers'):
        g.primers = {}
    g.primers[target_key] = (element, now + PRIMER_TTL)


def active_primer(g, target_key, now: float) -> str | None:
    primers = getattr(g, 'primers', None)
    if not primers or target_key not in primers:
        return None
    elem, exp = primers[target_key]
    if now > exp:
        primers.pop(target_key, None)
        return None
    return elem


def _nearby_wilds(g, origin: V, radius: float, exclude=None, limit: int = 3):
    if not hasattr(g, 'spawns'):
        return []
    found = []
    for sp in g.spawns.spawns:
        if not sp.alive or sp is exclude:
            continue
        d = sp.pos.distance_to(origin)
        if d <= radius:
            found.append((d, sp))
    found.sort(key=lambda pair: pair[0])
    return [sp for _, sp in found[:limit]]


def evaluate(g, move_element: str, base_dmg: int, *, target_key='foe', target_pos: V | None = None,
             target_spawn=None, move_power: int = 20) -> ReactionResult | None:
    """Verifica se o golpe atual dispara uma Reação Elemental e aplica dano bônus + VFX."""
    if not getattr(g, 'tactical', False) or base_dmg <= 0:
        return None
    now = g.t
    pos = V(target_pos if target_pos is not None else g.foe)
    st = g.statuses.get(target_key, now) if hasattr(g, 'statuses') else None
    st_kind = st.kind if st is not None else None
    primer = active_primer(g, target_key, now)
    raining = (not getattr(g, 'sheltered', False)) and getattr(g, 'weather', None) is not None and g.weather.rain >= 0.32
    wet = (primer == 'water') or raining

    if not hasattr(g, 'reaction_fx'):
        g.reaction_fx = []

    # 1. CHOQUE EM CADEIA: Molhado/Água/Chuva + Elétrico
    if move_element == 'electric' and wet:
        bonus = max(4, round(base_dmg * 0.35))
        splash = []
        links = []
        prev = pos
        for sp in _nearby_wilds(g, pos, 215.0, exclude=target_spawn, limit=3):
            sdmg = max(4, round(base_dmg * 0.55))
            sp.hp = max(0, sp.hp - sdmg)
            splash.append((sp, sdmg))
            links.append((prev.copy(), sp.pos.copy()))
            prev = sp.pos
            if hasattr(g, 'popup'):
                g.popup(sp.pos + V(0, -sp.actor.rig.tag - 10), f'-{sdmg}⚡', 'ffe45c', 18, 0.9)
        if not links:
            links = [(pos + V(-32, -28), pos + V(32, -16)), (pos + V(-20, -48), pos + V(24, -6))]
        if hasattr(g, 'primers'):
            g.primers.pop(target_key, None)
        g.reaction_fx.append(ReactionFX('chain', pos, now, 0.65, 'ffe45c', links))
        return ReactionResult('chain', 'CHOQUE EM CADEIA!', 'ffe45c', bonus, tuple(splash))

    # 2. ESTILHAÇAR: Congelado + Rocha / Lutador / Terra / Normal pesado (>=24)
    if st_kind == 'freeze' and (move_element in ('rock', 'fighting', 'ground') or (move_element == 'normal' and move_power >= 24)):
        bonus = max(8, round(base_dmg * 0.65))
        g.statuses.clear(target_key)
        g.reaction_fx.append(ReactionFX('shatter', pos, now, 0.72, '94f3ff'))
        return ReactionResult('shatter', 'ESTILHAÇAR!', '94f3ff', bonus)

    # 3. EXPLOSÃO TÓXICA: Veneno + Fogo
    if (st_kind == 'poison' or primer == 'poison') and move_element == 'fire':
        bonus = max(6, round(base_dmg * 0.50))
        splash = []
        for sp in _nearby_wilds(g, pos, 165.0, exclude=target_spawn, limit=4):
            sdmg = max(5, round(base_dmg * 0.45))
            sp.hp = max(0, sp.hp - sdmg)
            splash.append((sp, sdmg))
            if hasattr(g, 'popup'):
                g.popup(sp.pos + V(0, -sp.actor.rig.tag - 10), f'-{sdmg}', 'ff7a54', 18, 0.9)
        if st_kind == 'poison':
            g.statuses.apply(target_key, 'burn', now)
        if hasattr(g, 'primers'):
            g.primers.pop(target_key, None)
        g.reaction_fx.append(ReactionFX('toxic', pos, now, 0.75, 'e06eff'))
        return ReactionResult('toxic', 'EXPLOSÃO TÓXICA!', 'e06eff', bonus, tuple(splash))

    # 4. VAPORIZAR: Queimadura/Fogo + Água, ou Molhado + Fogo
    if (move_element == 'water' and (st_kind == 'burn' or primer == 'fire')) or (move_element == 'fire' and wet):
        bonus = max(5, round(base_dmg * 0.35))
        if hasattr(g, 'primers'):
            g.primers.pop(target_key, None)
        g.reaction_fx.append(ReactionFX('vapor', pos, now, 0.7, 'd9f5ff'))
        return ReactionResult('vapor', 'VAPORIZAR!', 'd9f5ff', bonus)

    # 5. SOBRECARGA PSÍQUICA: Sono/Confusão + Psíquico/Fantasma
    if st_kind in ('sleep', 'confusion') and move_element in ('psychic', 'ghost'):
        bonus = max(6, round(base_dmg * 0.40))
        g.reaction_fx.append(ReactionFX('overload', pos, now, 0.68, 'd994ff'))
        return ReactionResult('overload', 'SOBRECARGA!', 'd994ff', bonus)

    # Caso não disparou reação, registra o elemento como primer para o próximo golpe
    record_primer(g, target_key, move_element, now)
    return None


def draw_fx(surface, g, cam: V, now: float):
    """Desenha arcos elétricos, estilhaços de gelo, explosões tóxicas e vapor."""
    items = getattr(g, 'reaction_fx', None)
    if not items:
        return
    alive = []
    for fx in items:
        age = now - fx.born
        if age < 0 or age >= fx.duration:
            continue
        alive.append(fx)
        k = age / fx.duration
        pt = fx.center - cam
        col = pg.Color('#' + fx.color)
        if fx.kind == 'chain':
            for a, b in fx.links:
                pa, pb = a - cam - V(0, 34), b - cam - V(0, 34)
                pts = [pa]
                for j in range(1, 5):
                    u = j / 5
                    mid = pa.lerp(pb, u) + V(0, (12 if j % 2 else -12) * (1 - k))
                    pts.append(mid)
                pts.append(pb)
                pg.draw.lines(surface, col, False, pts, max(1, round(5 * (1 - k))))
                pg.draw.lines(surface, pg.Color('#ffffff'), False, pts, max(1, round(2 * (1 - k))))
        elif fx.kind == 'shatter':
            for j in range(10):
                ang = j * (2 * pi / 10) + 0.25
                dist = 14 + 78 * k
                q = pt + V(cos(ang) * dist, sin(ang) * dist * 0.55 - 32 * (1 - k))
                sz = max(2, round(8 * (1 - k)))
                tri = [(q.x, q.y - sz), (q.x + sz, q.y + sz), (q.x - sz, q.y + sz * 0.6)]
                pg.draw.polygon(surface, col, tri)
                pg.draw.polygon(surface, pg.Color('#ffffff'), tri, 1)
        elif fx.kind == 'toxic':
            r = max(12, round(155 * k))
            ring_s = pg.Surface((r * 2 + 8, r + 8), pg.SRCALPHA)
            a = max(0, round(210 * (1 - k)))
            pg.draw.ellipse(ring_s, (224, 110, 255, a), (4, 4, r * 2, r), 5)
            pg.draw.ellipse(ring_s, (255, 126, 74, a), (10, 8, max(4, r * 2 - 12), max(4, r - 8)), 3)
            surface.blit(ring_s, ring_s.get_rect(center=(round(pt.x), round(pt.y - 12))))
        elif fx.kind == 'vapor':
            for j in range(7):
                ang = j * (2 * pi / 7)
                q = pt + V(cos(ang) * 34 * k, -18 - 44 * k + sin(ang) * 14 * k)
                rad = max(3, round(15 * (1 - k * 0.5)))
                puff = pg.Surface((rad * 2 + 2, rad * 2 + 2), pg.SRCALPHA)
                pg.draw.circle(puff, (225, 246, 255, max(0, round(170 * (1 - k)))), (rad + 1, rad + 1), rad)
                surface.blit(puff, puff.get_rect(center=(round(q.x), round(q.y))))
        elif fx.kind == 'overload':
            r = max(10, round(110 * k))
            ring_s = pg.Surface((r * 2 + 6, r * 2 + 6), pg.SRCALPHA)
            pg.draw.circle(ring_s, (217, 148, 255, max(0, round(220 * (1 - k)))), (r + 3, r + 3), r, 4)
            surface.blit(ring_s, ring_s.get_rect(center=(round(pt.x), round(pt.y - 30))))
    g.reaction_fx = alive
