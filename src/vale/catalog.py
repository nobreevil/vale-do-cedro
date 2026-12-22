"""Single-source-of-truth data loader and validator backed by data/*.json."""
from dataclasses import dataclass
from functools import lru_cache
import json
from vale.paths import AUDIO_DIR, MAPS_DIR, data_path


@dataclass(frozen=True)
class Catalog:
    types: dict
    moves: dict
    species_doc: dict
    items: list
    maps: dict
    megas: dict

    def body(self, form) -> dict:
        """Ficha de uma espécie ou de uma forma Mega: tipos e atributos."""
        return self.species.get(form) or self.megas.get(form, {})

    @property
    def species(self) -> dict:
        return self.species_doc['species']

    @property
    def actors(self) -> dict:
        return self.species_doc['actors']

    @property
    def evolution_chains(self) -> dict:
        return self.species_doc['evolution_chains']

    @property
    def partner_lines(self) -> dict:
        return self.species_doc['partner_lines']

    @property
    def item_names(self) -> tuple:
        return tuple(item['name'] for item in self.items)

    @property
    def item_icons(self) -> tuple:
        return tuple(item['icon_id'] for item in self.items)

    @property
    def starting_pack(self) -> list:
        return [item['starting_qty'] for item in self.items]

    @property
    def journey_pack(self) -> list:
        """Bolsa de um Novo jogo."""
        return [item['journey_qty'] for item in self.items]


def _load_json(filename: str):
    path = data_path(filename)
    return json.loads(path.read_text(encoding='utf-8'))


# Golpes saem em sequência, sem esperar a animação do anterior. A recarga é que dá o ritmo.
RELOAD = 2.1


@lru_cache(1)
def get_catalog() -> Catalog:
    cat = Catalog(
        types=_load_json('types.json'),
        moves=_load_json('moves.json'),
        species_doc=_load_json('species.json'),
        items=_load_json('items.json'),
        maps=_load_json('maps.json'),
        megas=_load_json('megas.json'),
    )
    pack = _load_json("kanto.json")
    cat.moves.update(pack["moves"])
    for sid, entry in pack["species"].items():
        entry.pop("field_size", None)
        entry.pop("anchor", None)
        if sid not in cat.species:
            kinds = " / ".join(cat.types[t]["name"] for t in entry["types"])
            cat.species[sid] = dict(
                rig=dict(cat.species["bulbasaur"]["rig"]), habitats=[],
                primary_move=entry["learnset"][0]["move"],
                bio=f"Kanto   •   {kinds}", evolution_note=f"Estágio {entry['stage']}",
                evolves_to=None, evolves_at=None, catch_rate=45,
            )
            cat.partner_lines[sid] = dict(start=1, forms=[[1,sid]], lessons=[])
        sp = cat.species[sid]
        sp.update(entry)
        if 1 <= sp["dex_number"] <= len(CATCH):
            sp["catch_rate"] = CATCH[sp["dex_number"] - 1]
    for sid, metrics in _load_json("field_sizes.json").items():
        sp = cat.species[sid]
        span = metrics["span"]
        factor = span / max(metrics["width"],metrics["height"])
        w,h = (round(metrics[key]*factor) for key in ("width","height"))
        sp["size_class"] = ("pequeno" if span<60 else "médio" if span<100 else
                            "grande" if span<160 else "gigante")
        sp["field"] = dict(metrics, factor=factor)
        footprint = min(w,round(h*1.45))
        sp["rig"].update(shadow=[max(10,round(footprint*.37)),max(4,round(footprint*.105))],
                         anchor=metrics["anchor"],tag=metrics["anchor"])
    cat.species_doc["species"] = dict(sorted(cat.species.items(), key=lambda kv: kv[1]["dex_number"]))
    for zone in _load_json("habitats.json").values():
        for name, kind in zone.items():
            kinds = cat.species[name].setdefault("habitats", [])
            if kind not in kinds:
                kinds.append(kind)
    for mega in cat.megas.values():
        # Anda, respira e reage como a espécie; o tamanho sai da folha própria.
        mega["rig"] = dict(cat.species[mega["base"]]["rig"])
    validate_habitats(cat)
    for sp in cat.species.values():
        for skill in sp["learnset"]:
            skill["cooldown"] = round(skill["cooldown"] * RELOAD, 1)
    return cat


# Taxa de captura oficial, na ordem da Pokédex. Quanto maior, mais fácil.
CATCH = tuple(map(int, """
45 45 45 45 45 45 45 45 45 255 120 45 255 120 45
255 120 45 255 127 255 90 255 90 190 75 255 90 235 120
45 235 120 45 150 25 190 75 170 50 255 90 255 120 45
190 75 190 75 255 50 255 90 190 75 190 75 190 75 255
120 45 200 100 50 180 90 45 255 120 45 190 60 255 120
45 190 60 190 75 190 60 45 190 45 190 75 190 75 190
60 190 90 45 45 190 75 225 60 190 60 90 45 190 75
45 45 45 190 60 120 60 30 45 45 225 75 225 60 225
60 45 45 45 45 45 45 45 255 45 45 35 45 45 45
45 45 45 45 45 45 45 25 3 3 3 45 45 45 3
45
""".split()))


def validate_habitats(cat):
    for m in cat.maps.values():
        for sp in m.get("extra_spawns", []) + ([m["primary"]] if "primary" in m else []):
            zone = m.get("habitats", {}).get(sp.get("habitat"))
            accepted = cat.species.get(sp["species"], {}).get("habitats", [])
            if not zone or zone["kind"] not in accepted:
                raise ValueError(f"Habitat incompatível em {sp['id']}")
            x0, y0, x1, y1 = zone["bounds"]
            if not sp["route"] or any(not (x0 <= x <= x1 and y0 <= y <= y1)
                                      for x,y in sp["route"]):
                raise ValueError(f"Rota fora do habitat em {sp['id']}")


def type_ui_table() -> dict:
    """Return UI mapping {type_id: (PT-BR name, badge_hex)} preserving interface.TYPES."""
    cat = get_catalog()
    return {k: (v['name'], v['badge_color']) for k, v in cat.types.items()}


def type_bar_colors() -> dict:
    """Return move bar colors {type_id: bar_hex} preserving skills.COLORS."""
    cat = get_catalog()
    return {k: v['bar_color'] for k, v in cat.types.items()}


def dex_table() -> dict:
    """Return {species_id: (dex_number, element, height, weight, bio, evo_note)}."""
    cat = get_catalog()
    return {
        sid: (
            sp['dex_number'],
            sp['types'][0],
            sp['height'],
            sp['weight'],
            sp['bio'],
            sp['evolution_note'],
        )
        for sid, sp in cat.species.items()
    }


def rig_params(name: str) -> dict:
    """Return rig parameters dict for any species or non-Pokémon actor."""
    cat = get_catalog()
    if name in cat.species:
        return cat.species[name]['rig']
    if name in cat.actors:
        return cat.actors[name]
    if name in cat.megas:
        return cat.megas[name]['rig']
    raise KeyError(f'Unknown actor/species rig: {name}')


def validate_catalog(cat: Catalog | None = None) -> dict:
    """Validate referential integrity across all JSON files and asset files."""
    cat = cat or get_catalog()
    errors = []

    if len(cat.types) != 18:
        errors.append(f'Expected 18 types, found {len(cat.types)}')

    for tid, tdata in cat.types.items():
        eff = tdata.get('effectiveness', {})
        for bucket in ('super_effective', 'not_very_effective', 'no_effect'):
            for target in eff.get(bucket, []):
                if target not in cat.types:
                    errors.append(f'Type {tid}.{bucket} references unknown type {target}')

    for mid, mdata in cat.moves.items():
        elem = mdata['element']
        if elem != 'neutral' and elem not in cat.types:
            errors.append(f'Move {mid} uses unknown element {elem}')
        wav = AUDIO_DIR / f"{mdata['sound']}.wav"
        if not wav.exists():
            errors.append(f'Move {mid} missing audio file {wav}')

    for sid, sp in cat.species.items():
        for tp in sp['types']:
            if tp not in cat.types:
                errors.append(f'Species {sid} uses unknown type {tp}')
        prim = sp.get('primary_move')
        if prim is not None and prim not in cat.moves:
            errors.append(f'Species {sid} primary_move {prim} missing from moves.json')
        evo = sp.get('evolves_to')
        if evo is not None and evo not in cat.species:
            errors.append(f'Species {sid} evolves_to unknown species {evo}')
        for entry in sp['learnset']:
            if entry['move'] not in cat.moves:
                errors.append(f"Species {sid} learnset references unknown move {entry['move']}")
        if 'rig' not in sp:
            errors.append(f'Species {sid} missing rig definition')

    held = {q['effect'].get('mega') for q in cat.items if q.get('category') == 'held'}
    for mid, mega in cat.megas.items():
        if mega['base'] not in cat.species or not set(mega['types']) <= set(cat.types) or mid not in held:
            errors.append(f'Mega {mid} has an unknown base, type or no stone')

    for aname, adata in cat.actors.items():
        for req in ('speed', 'stride', 'anchor', 'shadow', 'tag', 'temperament'):
            if req not in adata:
                errors.append(f'Actor {aname} missing rig field {req}')

    for cname, chain in cat.evolution_chains.items():
        for lvl, form in chain:
            if form not in cat.species:
                errors.append(f'Evolution chain {cname} references unknown species {form}')

    for lkey, ldata in cat.partner_lines.items():
        if 'chain' in ldata:
            if ldata['chain'] not in cat.evolution_chains:
                errors.append(f"Partner line {lkey} references unknown chain {ldata['chain']}")
        else:
            for lvl, form in ldata.get('forms', []):
                if form not in cat.species:
                    errors.append(f'Partner line {lkey} references unknown species {form}')

    if len(cat.items) < 5:
        errors.append(f'Expected at least 5 items, found {len(cat.items)}')

    for map_id, mdata in cat.maps.items():
        img = MAPS_DIR / mdata['image']
        if not img.exists():
            errors.append(f'Map {map_id} missing image file {img}')
        for sp in mdata.get('extra_spawns', []):
            if sp.get('species') not in cat.species:
                errors.append(f"Map {map_id} extra_spawn {sp.get('id')} references unknown species {sp.get('species')}")

    if errors:
        raise ValueError('Catalog validation failed:\n- ' + '\n- '.join(errors))

    return {
        'types': len(cat.types),
        'moves': len(cat.moves),
        'species': len(cat.species),
        'actors': len(cat.actors),
        'items': len(cat.items),
        'maps': len(cat.maps),
    }
