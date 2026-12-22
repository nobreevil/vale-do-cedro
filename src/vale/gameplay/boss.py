"""Alpha / Boss wild encounters: crowned stronger foes with boosted XP, coins, and stone drops."""
from math import sin
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.gameplay.spawns import WildSpawn

# Iconic Kanto Alpha bosses with matching elemental stone drop
BOSS_SPECS = (
    {'species': 'gyarados', 'level_range': (28, 32), 'stone': 'water_stone', 'color': '5cc9ff'},
    {'species': 'onix', 'level_range': (24, 28), 'stone': 'rock_stone', 'color': 'd2b48c'},
    {'species': 'charizard', 'level_range': (30, 34), 'stone': 'fire_stone', 'color': 'ff8248'},
    {'species': 'gengar', 'level_range': (29, 33), 'stone': 'darkness_stone', 'color': 'c580ff'},
    {'species': 'snorlax', 'level_range': (30, 34), 'stone': 'punch_stone', 'color': 'ffd96e'},
)

_BOSS_SEQ = 0


def active_boss(g) -> WildSpawn | None:
    if not hasattr(g, 'spawns'):
        return None
    for sp in g.spawns.spawns:
        if sp.alive and getattr(sp, 'is_boss', False):
            return sp
    return None


def track_alpha(g):
    """Keep the public tracker tied to a local den, even after leaving combat."""
    from vale.world import east
    from vale.gameplay.field import BANKS
    existing = active_boss(g)
    if existing:
        if east.inside(existing.pos) != east.inside(g.pos) or existing.pos.distance_to(g.pos) > 385:
            g.msg(f"Alfa {existing.species.capitalize()} ainda na área anterior.")
            return
        return spawn_alpha(g, existing.species)
    from vale.world import vale
    if vale.here(g.pos):
        for species,x,y in [('onix',78,10),('snorlax',18,29)]:
            if g.pos.distance_to(vale.point(x,y))<210:
                return spawn_alpha(g,species,vale.point(x,y))
    if east.inside(g.pos) and g.pos.distance_to((2880,-130)) <= 275:
        return spawn_alpha(g, "onix", V(2880,-130))
    if g.pos.distance_to((515,731)) <= 210:
        return spawn_alpha(g, "snorlax", V(515,731))
    for shore, water in BANKS:
        if g.pos.distance_to(shore) <= 115:
            return spawn_alpha(g, "gyarados", V(water))
    g.msg("Rastros de Alfa no pomar, nas margens de Surf e na pedreira.")


def spawn_alpha(g, species: str | None = None, pos: V | None = None) -> WildSpawn:
    """Spawn (or refocus if already active) a crowned Alpha wild boss near the player."""
    existing = active_boss(g)
    if existing is not None and (species is None or existing.species == species):
        g.spawns.focus(g, existing)
        g.target_locked = True
        g.msg(f'Alfa {existing.species.capitalize()} Nv.{existing.level} localizado!')
        g.audio('lock')
        return existing

    global _BOSS_SEQ
    _BOSS_SEQ += 1
    if species is None:
        cfg = g.roll.choice(BOSS_SPECS)
    else:
        cfg = next((b for b in BOSS_SPECS if b['species'] == species), BOSS_SPECS[0])

    home = V(pos) if pos is not None else V(g.pos) + V(175, -18)
    spec = {
        'id': f'alpha_{_BOSS_SEQ}_{cfg["species"]}',
        'species': cfg['species'],
        'level_range': list(cfg['level_range']),
        'route': [(home.x, home.y), (home.x + 36, home.y + 18)],
        'aggro': True,
        'respawn': 9999.0,
    }
    sp = WildSpawn(spec, 800 + (_BOSS_SEQ % 190), g.roll)
    sp.is_boss = True
    sp.boss_stone = cfg['stone']
    sp.boss_color = cfg['color']
    sp.max_hp = max(180, round(sp.max_hp * 1.65))
    sp.hp = sp.max_hp
    sp.respawn_delay = 9999.0
    g.spawns.spawns.append(sp)
    g.spawns.focus(g, sp)
    g.target_locked = True
    g.audio('won')
    g.popup(home + V(0, -112), f'ALFA {sp.species.upper()}!', 'ff5e6c', 22, 1.8)
    g.msg(f'Encontro Alfa!   {sp.species.capitalize()} Nv.{sp.level}   •   Drop de pedra aumentado!')
    return sp


MEGA_CHANCE = .03       # Mega Pedra de um Alfa, só fora do mundo online
MEGA_EVENT = .1         # do chefe do mundo, para quem mais ajudou; os outros têm um terço


def mega_drop(species: str, rng: Random) -> str | None:
    """Pedra da própria espécie quando ela existe, ou uma qualquer."""
    if rng.random() >= MEGA_CHANCE:
        return None
    return rng.choice(mega_stones(species))


def mega_stones(species):
    from vale.catalog import get_catalog
    from vale.gameplay import gear
    stones = {k: gear.of(k, 'mega', None) for k in gear.slots()}
    stones = {k: v for k, v in stones.items() if v}
    return [k for k, v in stones.items() if get_catalog().megas[v]['base'] == species] or list(stones)


def boss_stone_drop(boss_stone: str | None, shiny: bool = False, rng: Random | None = None) -> str | None:
    if not boss_stone:
        return None
    r = rng or Random()
    chance = 0.40 if shiny else 0.25
    return boss_stone if r.random() < chance else None


def draw_boss_aura(surface, pt: V, height: float, t: float):
    """Draw pulsing crimson-gold Alpha ground ring and floating 3-point crown above the boss."""
    pulse = 0.85 + 0.15 * sin(t * 5.2)
    rx = round(50 * pulse)
    ry = round(16 * pulse)
    ring_s = p.Surface((rx * 2 + 12, ry * 2 + 12), p.SRCALPHA)
    rc = (rx + 6, ry + 6)
    p.draw.ellipse(ring_s, (255, 72, 88, 92), (6, 6, rx * 2, ry * 2), 4)
    p.draw.ellipse(ring_s, (255, 214, 92, 165), (10, 8, rx * 2 - 8, ry * 2 - 4), 2)
    surface.blit(ring_s, ring_s.get_rect(center=(round(pt.x), round(pt.y))))
    # Floating golden 3-point crown
    cx = round(pt.x)
    cy = round(pt.y - height - 42 + 3 * sin(t * 4.4))
    pts = [
        (cx - 12, cy + 7),
        (cx - 13, cy - 4),
        (cx - 5, cy + 1),
        (cx, cy - 8),
        (cx + 5, cy + 1),
        (cx + 13, cy - 4),
        (cx + 12, cy + 7),
    ]
    p.draw.polygon(surface, p.Color('#ffd84d'), pts)
    p.draw.polygon(surface, p.Color('#3b2108'), pts, 2)
    for gx, col in ((cx - 6, '#ff5e6c'), (cx, '#6ef5ff'), (cx + 6, '#ff5e6c')):
        p.draw.circle(surface, p.Color(col), (gx, cy + 4), 2)
