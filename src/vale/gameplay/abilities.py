"""Passivas (Abilities) únicas por espécie de Kanto, sem pygame: o jogo e o servidor usam as mesmas."""
from dataclasses import dataclass
from vale.catalog import get_catalog


@dataclass(frozen=True)
class Ability:
    key: str
    name: str
    desc: str


ABILITIES: dict[str, Ability] = {
    'torrent': Ability('torrent', 'Torrente', '+50% dano Água com ≤33% HP.'),
    'blaze': Ability('blaze', 'Chama Intensa', '+50% dano Fogo com ≤33% HP.'),
    'overgrow': Ability('overgrow', 'Supercrescimento', '+50% dano Planta com ≤33% HP.'),
    'static': Ability('static', 'Estática', '20% de paralisar quem acerta golpe físico.'),
    'flame_body': Ability('flame_body', 'Corpo Flamejante', '20% de queimar quem acerta golpe físico.'),
    'poison_point': Ability('poison_point', 'Espinho Tóxico', '20% de envenenar quem acerta golpe físico.'),
    'intimidate': Ability('intimidate', 'Intimidação', 'Reduz dano físico recebido em 20%.'),
    'levitate': Ability('levitate', 'Levitação', 'Imune a golpes do tipo Terra.'),
    'water_absorb': Ability('water_absorb', 'Absorver Água', 'Sofre metade do dano Água e cura leve.'),
    'volt_absorb': Ability('volt_absorb', 'Absorver Volt', 'Sofre metade do dano Elétrico e cura leve.'),
    'flash_fire': Ability('flash_fire', 'Absorver Fogo', 'Sofre metade do dano Fogo e +15% dano Fogo.'),
    'thick_fat': Ability('thick_fat', 'Gordura Espessa', 'Sofre 35% menos dano de Fogo e Gelo.'),
    'guts': Ability('guts', 'Coragem', '+30% dano físico sob status e ignora redução de Queimadura.'),
    'swift_swim': Ability('swift_swim', 'Nado Rápido', '-18% nas recargas durante a chuva.'),
    'sturdy': Ability('sturdy', 'Robustez', 'Reduz em 15% o dano recebido com ≥80% HP.'),
    'inner_focus': Ability('inner_focus', 'Foco Interno', 'Imune a Atordoamento (Stun).'),
    'sniper': Ability('sniper', 'Franco-Atirador', 'Críticos causam 1,75× de dano (em vez de 1,5×).'),
    'compound_eyes': Ability('compound_eyes', 'Olhos Compostos', '+8% de chance de acerto crítico.'),
}

# Mapeamento explícito para famílias icônicas de Kanto (base + evoluções + Megas)
_SPECIES_ABILITY = {
    # Iniciais
    'squirtle': 'torrent', 'wartortle': 'torrent', 'blastoise': 'torrent', 'mega_blastoise': 'torrent',
    'charmander': 'blaze', 'charmeleon': 'blaze', 'charizard': 'blaze',
    'mega_charizard_x': 'blaze', 'mega_charizard_y': 'blaze',
    'bulbasaur': 'overgrow', 'ivysaur': 'overgrow', 'venusaur': 'overgrow', 'mega_venusaur': 'overgrow',
    # Elétricos
    'pikachu': 'static', 'raichu': 'static', 'voltorb': 'static', 'electrode': 'static', 'electabuzz': 'static', 'zapdos': 'static',
    'jolteon': 'volt_absorb', 'magnemite': 'sturdy', 'magneton': 'sturdy',
    # Fogo
    'vulpix': 'flash_fire', 'ninetales': 'flash_fire', 'growlithe': 'intimidate', 'arcanine': 'intimidate',
    'ponyta': 'flame_body', 'rapidash': 'flame_body', 'magmar': 'flame_body', 'flareon': 'flash_fire', 'moltres': 'flame_body',
    # Água / Gelo
    'poliwag': 'water_absorb', 'poliwhirl': 'water_absorb', 'poliwrath': 'water_absorb', 'vaporeon': 'water_absorb',
    'lapras': 'water_absorb', 'magikarp': 'swift_swim', 'gyarados': 'intimidate', 'mega_gyarados': 'intimidate',
    'horsea': 'sniper', 'seadra': 'sniper', 'goldeen': 'swift_swim', 'seaking': 'swift_swim',
    'staryu': 'swift_swim', 'starmie': 'swift_swim', 'psyduck': 'swift_swim', 'golduck': 'swift_swim',
    'seel': 'thick_fat', 'dewgong': 'thick_fat', 'shellder': 'sturdy', 'cloyster': 'sturdy', 'articuno': 'sturdy',
    # Fantasmas / Psíquicos / Veneno
    'gastly': 'levitate', 'haunter': 'levitate', 'gengar': 'levitate', 'mega_gengar': 'levitate',
    'koffing': 'levitate', 'weezing': 'levitate',
    'abra': 'inner_focus', 'kadabra': 'inner_focus', 'alakazam': 'inner_focus', 'mega_alakazam': 'inner_focus',
    'mewtwo': 'inner_focus', 'mew': 'inner_focus', 'dragonite': 'inner_focus', 'dratini': 'inner_focus', 'dragonair': 'inner_focus',
    'nidoran_f': 'poison_point', 'nidorina': 'poison_point', 'nidoqueen': 'poison_point',
    'nidoran_m': 'poison_point', 'nidorino': 'poison_point', 'nidoking': 'poison_point',
    'ekans': 'intimidate', 'arbok': 'intimidate', 'zubat': 'inner_focus', 'golbat': 'inner_focus',
    # Insetos / Lutadores / Rocha / Normal
    'caterpie': 'compound_eyes', 'butterfree': 'compound_eyes', 'venonat': 'compound_eyes', 'venomoth': 'compound_eyes',
    'weedle': 'poison_point', 'beedrill': 'sniper', 'mega_beedrill': 'sniper',
    'machop': 'guts', 'machoke': 'guts', 'machamp': 'guts', 'rattata': 'guts', 'raticate': 'guts',
    'mankey': 'guts', 'primeape': 'guts', 'hitmonlee': 'guts', 'hitmonchan': 'inner_focus',
    'pinsir': 'guts', 'mega_pinsir': 'guts', 'scyther': 'sniper',
    'geodude': 'sturdy', 'graveler': 'sturdy', 'golem': 'sturdy', 'onix': 'sturdy',
    'rhyhorn': 'sturdy', 'rhydon': 'sturdy', 'aerodactyl': 'inner_focus', 'mega_aerodactyl': 'inner_focus',
    'snorlax': 'thick_fat', 'stantler': 'intimidate', 'tauros': 'intimidate', 'kangaskhan': 'guts', 'mega_kangaskhan': 'guts',
}

_TYPE_FALLBACK = {
    'water': 'swift_swim',
    'fire': 'flame_body',
    'grass': 'overgrow',
    'electric': 'static',
    'poison': 'poison_point',
    'rock': 'sturdy',
    'ground': 'sturdy',
    'steel': 'sturdy',
    'fighting': 'guts',
    'bug': 'compound_eyes',
    'ghost': 'levitate',
    'psychic': 'inner_focus',
    'ice': 'thick_fat',
    'dragon': 'inner_focus',
    'flying': 'sniper',
    'dark': 'sniper',
    'fairy': 'thick_fat',
    'normal': 'guts',
}


def ability_of(form: str) -> Ability:
    """Retorna a Passiva (Ability) correspondente à espécie ou forma Mega."""
    key = _SPECIES_ABILITY.get(form)
    if key is None:
        types = get_catalog().body(form).get('types', ('normal',))
        key = _TYPE_FALLBACK.get(types[0], 'guts')
    return ABILITIES[key]


def contact_retaliation(defender_form: str) -> tuple[str, float] | None:
    """Status que a passiva do defensor pode aplicar ao receber golpe de contato."""
    ab = ability_of(defender_form).key
    if ab == 'static':
        return ('paralysis', 0.20)
    if ab == 'flame_body':
        return ('burn', 0.20)
    if ab == 'poison_point':
        return ('poison', 0.20)
    return None
