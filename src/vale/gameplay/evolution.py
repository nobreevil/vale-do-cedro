"""Complete Kanto evolution chains, elemental evolution stones, and rare final-stage drops."""
from functools import lru_cache
import json
from random import Random
import pygame as p
from vale.engine.stage import shrink
from vale.catalog import get_catalog
from vale.paths import data_path

_RAW = json.loads(data_path('evolutions.json').read_text(encoding='utf-8'))

DROP_CHANCE: float = float(_RAW['drop_chance'])
SHINY_DROP_CHANCE: float = float(_RAW['shiny_drop_chance'])
STONES: dict[str, dict] = dict(_RAW['stones'])
STONE_IDS: tuple[str, ...] = tuple(STONES.keys())
LEVEL_EVOS: dict[str, dict] = dict(_RAW['level'])
STONE_EVOS: dict[str, dict[str, str]] = dict(_RAW['stone'])

# Map elemental type -> stone_id
TYPE_TO_STONE: dict[str, str] = {}
for _sid, _cfg in STONES.items():
    for _tp in _cfg['types']:
        TYPE_TO_STONE[_tp] = _sid


def resolve_level_form(base_form: str, level: int) -> str:
    """Walk level-up evolution chain from `base_form` up to `level`."""
    cur = base_form
    seen = {cur}
    while cur in LEVEL_EVOS:
        rule = LEVEL_EVOS[cur]
        if level >= int(rule['level']) and rule['to'] not in seen:
            cur = rule['to']
            seen.add(cur)
        else:
            break
    return cur


def stone_target(form: str, stone_id: str) -> str | None:
    """Return target species if `form` evolves using `stone_id`, else None."""
    return STONE_EVOS.get(form, {}).get(stone_id)


def required_stones(form: str) -> dict[str, str]:
    """Return {stone_id: target_species} for stone evolutions available to `form`."""
    return dict(STONE_EVOS.get(form, {}))


def is_final_evolution(species_id: str) -> bool:
    """True iff `species_id` has no further level or stone evolutions."""
    return (species_id not in LEVEL_EVOS) and (species_id not in STONE_EVOS)


def stone_for_species(species_id: str, rng: Random | None = None) -> str:
    """Choose the elemental evolution stone matching `species_id`'s types."""
    sp = get_catalog().species.get(species_id)
    types = sp['types'] if sp else ['normal']
    candidates = [TYPE_TO_STONE[t] for t in types if t in TYPE_TO_STONE]
    if not candidates:
        return 'moon_stone'
    if len(candidates) == 1 or rng is None:
        return candidates[0]
    return rng.choice(candidates)


def roll_stone_drop(species_id: str, shiny: bool = False, rng: Random | None = None, bonus_chance: float = 0.0) -> str | None:
    """Roll for an ultra-rare elemental stone drop (ONLY from final-evolution Pokémon)."""
    if not is_final_evolution(species_id):
        return None
    r = rng or Random()
    chance = (SHINY_DROP_CHANCE if shiny else DROP_CHANCE) + max(0.0, float(bonus_chance))
    if r.random() >= chance:
        return None
    return stone_for_species(species_id, r)


def evolution_hint(species_id: str) -> str:
    """Human-readable PT-BR evolution description for Pokédex / tooltips."""
    cat = get_catalog().species
    if species_id in LEVEL_EVOS:
        rule = LEVEL_EVOS[species_id]
        target = cat[rule['to']]['name']
        return f"Evolui para {target} no Nv. {rule['level']}."
    if species_id in STONE_EVOS:
        parts = [f"{STONES[st]['name']} -> {cat[to]['name']}" for st, to in STONE_EVOS[species_id].items()]
        return 'Evolui com ' + ' / '.join(parts) + '.'
    st = STONES[stone_for_species(species_id)]['name']
    return f"Forma final • Pode dropar {st} ({round(DROP_CHANCE * 100)}%)."


@lru_cache(64)
def stone_icon(stone_id: str, size: int = 24) -> p.Surface:
    """Crisp pixel-art faceted elemental evolution stone icon."""
    cfg = STONES.get(stone_id, STONES['moon_stone'])
    col = p.Color('#' + cfg['color'])
    acc = p.Color('#' + cfg['accent'])
    dark = p.Color(max(12, col.r // 3), max(12, col.g // 3), max(18, col.b // 3))

    # Draw at 32x32 and scale cleanly
    s = p.Surface((32, 32), p.SRCALPHA)
    # Soft outer halo
    p.draw.circle(s, (col.r, col.g, col.b, 56), (16, 16), 14)
    # Hexagonal gemstone silhouette
    outer = [(16, 3), (26, 10), (26, 22), (16, 29), (6, 22), (6, 10)]
    p.draw.polygon(s, dark, outer)
    inner = [(16, 5), (24, 11), (24, 21), (16, 27), (8, 21), (8, 11)]
    p.draw.polygon(s, col, inner)
    # Top-left bright facet
    p.draw.polygon(s, acc, [(16, 5), (24, 11), (16, 15), (8, 11)])
    # Center glowing elemental core
    p.draw.polygon(s, (255, 255, 255, 215), [(16, 10), (20, 16), (16, 21), (12, 16)])
    p.draw.polygon(s, acc, [(16, 12), (19, 16), (16, 19), (13, 16)])
    # Specular glint
    p.draw.rect(s, (255, 255, 255, 245), (12, 8, 3, 2))
    p.draw.polygon(s, (245, 250, 255, 190), inner, 1)

    if size != 32:
        return shrink(s, (size, size))
    return s
