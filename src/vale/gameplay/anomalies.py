"""Etapa 6: Anomalias & Formas do Vale (Variantes Elementais Únicas).

- 8 Variantes Anômalas do Vale com tipagem alterada, paleta e aura próprias, passiva exclusiva
  e Golpe Assinatura integrado ao livro de golpes do Pokémon!
- Surgem em Fendas Anômalas raras no mundo aberto (detectáveis pelo Rastreamento `/` da Etapa 3)
  e preservam sua forma anômala após captura, na equipe, no PC Box, na Ficha (`Y`), no Boost
  e no combate Synchro / Duo Sync.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.gameplay.combat import Move
from vale.gameplay.skills import Skill


@dataclass(frozen=True)
class AnomalySpec:
    id: str
    species: str
    title: str               # ex.: "Cristal", "Vulcânico"
    types: tuple[str, str]   # tipagem elemental alterada!
    color: str               # cor destaque / aura
    tint_rgb: tuple[int, int, int]
    tint_strength: float
    passive_name: str
    passive_desc: str
    dmg_mult: float
    hp_mult: float
    sig_name: str
    sig_element: str
    sig_power: int
    sig_cooldown: float
    sig_reach: int


ANOMALIES: tuple[AnomalySpec, ...] = (
    AnomalySpec(
        'pikachu_crystal', 'pikachu', 'Cristal', ('electric', 'ice'), '8ef5ff',
        (115, 225, 255), 0.42, 'Cristal Condutor', '+12% dano Elétrico e Gelo',
        1.12, 1.05, 'Raio Glacial', 'ice', 78, 5.2, 265,
    ),
    AnomalySpec(
        'charizard_volcanic', 'charizard', 'Vulcânico', ('fire', 'rock'), 'ff6e3d',
        (255, 88, 42), 0.38, 'Núcleo de Magma', '+14% dano Fogo e Rocha',
        1.14, 1.08, 'Erupção de Obsidiana', 'rock', 96, 6.2, 275,
    ),
    AnomalySpec(
        'blastoise_abyssal', 'blastoise', 'Abissal', ('water', 'dark'), '8f7aff',
        (105, 82, 215), 0.40, 'Pressão Abissal', '+12% dano Água e Sombrio',
        1.12, 1.10, 'Canhão do Abismo', 'dark', 94, 6.0, 275,
    ),
    AnomalySpec(
        'gyarados_spectral', 'gyarados', 'Espectral', ('water', 'ghost'), '6ef5e8',
        (82, 235, 220), 0.44, 'Espírito Abissal', '+14% dano Água e Fantasma',
        1.14, 1.06, 'Maré Espectral', 'ghost', 96, 6.0, 275,
    ),
    AnomalySpec(
        'snorlax_mossy', 'snorlax', 'Musgoso', ('normal', 'grass'), '6ef58a',
        (86, 215, 118), 0.40, 'Casca Viva', '+12% HP máx. e +10% dano',
        1.10, 1.12, 'Esmagamento de Raízes', 'grass', 90, 6.2, 235,
    ),
    AnomalySpec(
        'alakazam_astral', 'alakazam', 'Astral', ('psychic', 'fairy'), 'ff96eb',
        (240, 128, 235), 0.40, 'Mente Cósmica', '+14% dano Psíquico e Fada',
        1.14, 1.04, 'Colapso Estelar', 'fairy', 95, 5.8, 285,
    ),
    AnomalySpec(
        'gengar_lunar', 'gengar', 'Lunar', ('ghost', 'ice'), 'a6d4ff',
        (145, 198, 255), 0.42, 'Véu Lunar', '+12% dano Fantasma e Gelo',
        1.12, 1.06, 'Eclipse Glacial', 'ice', 94, 5.6, 275,
    ),
    AnomalySpec(
        'dragonite_storm', 'dragonite', 'Tempestade', ('dragon', 'electric'), 'ffe45c',
        (255, 215, 76), 0.36, 'Asas de Trovão', '+14% dano Dragão e Elétrico',
        1.14, 1.08, 'Fúria da Tempestade', 'electric', 98, 6.4, 285,
    ),
)

ANOMALY_BY_ID: dict[str, AnomalySpec] = {a.id: a for a in ANOMALIES}
ANOMALY_BY_SPECIES: dict[str, AnomalySpec] = {a.species: a for a in ANOMALIES}


def get_anomaly(variant_id: str | None) -> AnomalySpec | None:
    if not variant_id:
        return None
    return ANOMALY_BY_ID.get(variant_id)


def effective_types(species: str, variant_id: str | None) -> tuple[str, ...]:
    spec = get_anomaly(variant_id)
    if spec is not None:
        return spec.types
    from vale.catalog import get_catalog
    return tuple(get_catalog().species.get(species, {}).get('types', ('normal',)))


_SIG_SOUNDS: dict[str, str] = {
    'ice': 'm_psybeam',
    'rock': 'm_stomp',
    'dark': 'm_hydro_cannon',
    'ghost': 'm_confusion',
    'grass': 'm_skull_bash',
    'fairy': 'm_psychic',
    'electric': 'm_megahorn',
}


def signature_skill(variant_id: str | None) -> Skill | None:
    spec = get_anomaly(variant_id)
    if spec is None:
        return None
    snd = _SIG_SOUNDS.get(spec.sig_element, 'm_psybeam')
    mv = Move(spec.sig_name, spec.sig_power, 0.22, 0.56, 0.16, 0.39, snd, spec.sig_element)
    return Skill(mv, 1, spec.sig_reach, spec.sig_cooldown)


def display_title(base_name: str, variant_id: str | None) -> str:
    spec = get_anomaly(variant_id)
    return f'{base_name} {spec.title}' if spec is not None else base_name


# ---- Recoloração visual leve + Aura Anômala ---------------------------------

def recolor_anomaly(surf: pg.Surface, variant_id: str | None) -> pg.Surface:
    """Aplica paleta elemental da Variante do Vale preservando contornos escuros nítidos."""
    spec = get_anomaly(variant_id)
    if spec is None:
        return surf
    out = surf.copy()
    tr, tg, tb = spec.tint_rgb
    s = spec.tint_strength
    # Preserva outlines escuros e tinge os tons médios/claros com a paleta elemental da anomalia
    tint = pg.Surface(out.get_size(), pg.SRCALPHA)
    tint.fill((
        round(255 * (1 - s) + tr * s),
        round(255 * (1 - s) + tg * s),
        round(255 * (1 - s) + tb * s),
        255,
    ))
    out.blit(tint, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    # Brilho sutil especular da anomalia
    glow = pg.Surface(out.get_size(), pg.SRCALPHA)
    glow.fill((round(tr * 0.14), round(tg * 0.14), round(tb * 0.14), 0))
    out.blit(glow, (0, 0), special_flags=pg.BLEND_RGB_ADD)
    return out


def draw_anomaly_aura(surface: pg.Surface, pos_sc: V, height: float, variant_id: str | None, t: float):
    """Desenha fenda prismática giratória e cristais orbitando sob a Variante Anômala."""
    spec = get_anomaly(variant_id)
    if spec is None:
        return
    col = pg.Color('#' + spec.color)
    rx = max(24, round(height * 0.42))
    ry = max(10, round(rx * 0.42))
    pad = 16
    s = pg.Surface((rx * 2 + pad * 2, ry * 2 + pad * 2), pg.SRCALPHA)
    cx, cy = rx + pad, ry + pad
    pulse = 0.5 + 0.5 * sin(t * 5.2)
    pg.draw.ellipse(s, (col.r, col.g, col.b, round(48 + 30 * pulse)), (pad - 3, pad - 2, rx * 2 + 6, ry * 2 + 4))
    pg.draw.ellipse(s, (col.r, col.g, col.b, round(185 + 55 * pulse)), (pad, pad, rx * 2, ry * 2), 2)
    # 4 losangos cristalinos orbitando ao redor da anomalia
    for j in range(4):
        a = t * 2.6 + j * (pi / 2)
        ox = cx + cos(a) * (rx + 5)
        oy = cy + sin(a) * (ry + 3)
        pts = [(ox, oy - 4), (ox + 3, oy), (ox, oy + 4), (ox - 3, oy)]
        pg.draw.polygon(s, (255, 255, 255, 225) if j % 2 == 0 else (col.r, col.g, col.b, 235), pts)
    surface.blit(s, (round(pos_sc.x - cx), round(pos_sc.y - cy)))


def spawn_anomaly_rift(g, variant_id: str | None = None, offset: V | None = None):
    """Abre uma Fenda Anômala no mapa com uma Variante Elemental do Vale pronta para caçar/capturar."""
    from vale.game import walkable
    from vale.gameplay.spawns import WildSpawn
    from vale.gameplay.pokemon import roll_wild_traits

    spec = get_anomaly(variant_id) if variant_id else g.roll.choice(ANOMALIES)
    if spec is None:
        spec = ANOMALIES[0]

    if offset is not None:
        dest = g.pos + V(offset)
    else:
        dest = None
        for ang in (20, -25, 150, -150, 70, -70, 0, 180):
            cand = g.pos + V(215, 0).rotate(ang)
            if walkable(cand):
                dest = cand
                break
        if dest is None:
            dest = g.pos + V(150, 0)

    lv = max(18, min(48, g.progress.level + 2))
    ws_spec = {
        'id': f'anomaly_{int(g.t * 10)}_{spec.id}',
        'species': spec.species,
        'level_range': [lv, lv],
        'aggro': False,
        'route': [[dest.x, dest.y]],
    }
    ws = WildSpawn(ws_spec, int(g.t * 100) + 53, g.roll)
    ws.pos = dest.copy()
    ws.level = lv
    ws.shiny = False
    ws.variant = spec.id
    ws.traits = roll_wild_traits(g.roll, [lv, lv], shiny_chance=0.0)
    ws.traits['variant'] = spec.id
    ws.max_hp = ws.hp = round(140 * spec.hp_mult)
    g.spawns.spawns.append(ws)

    if g.effects:
        from vale.engine import juice
        juice.on_impact(g, dest, spec.types[1], power=110, crit=True, strong=True)
    g.popup(dest + V(0, -84), f'ANOMALIA: {spec.species.upper()} {spec.title.upper()}!', spec.color, 22, 1.8)
    g.msg(f'Fenda Anômala aberta! {spec.species.capitalize()} {spec.title} ({spec.types[0].capitalize()}/{spec.types[1].capitalize()}) apareceu!')
    g.audio('won')
    return ws
