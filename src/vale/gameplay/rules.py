"""Contas do combate, sem pygame: tipos, dano, efeitos de status e captura.

O jogo e o servidor do mundo online usam as mesmas. `tactics.py` e `capture.py`
repassam estes nomes, então o resto do jogo não precisa saber deste módulo.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
from random import Random
from types import SimpleNamespace

from vale.catalog import get_catalog
from vale.gameplay import gear
from vale.gameplay.pokemon import PokemonInstance
from vale.paths import data_path

# Status metadata: key -> (PT-BR short label, hex color, default duration, tick interval)
STATUS_META = {
    'sleep': ('SONO', '8ad6ff', 3.5, 0.0),
    'confusion': ('CONFUSO', 'ffe070', 5.0, 0.0),
    'burn': ('QUEIM.', 'ff7e4a', 6.0, 1.5),
    'paralysis': ('PARAL.', 'ffe45c', 6.0, 0.0),
    'poison': ('VENENO', 'c86eff', 6.5, 1.5),
    'freeze': ('CONGEL.', '78ecff', 3.5, 0.0),
    'stun': ('ATORDO.', 'ffd95e', 2.5, 0.0),
    'heal_buff': ('CURA', '6ef5a4', 2.0, 0.0),
}

MOVE_STATUS_CHANCE = {
    'Confusion': ('confusion', 0.35),
    'Psybeam': ('confusion', 0.25),
    'Water Pulse': ('confusion', 0.30),
    'Poison Sting': ('poison', 0.30),
    'Sludge Bomb': ('poison', 0.30),
    'Thunderbolt': ('paralysis', 0.15),
    'Thunder': ('paralysis', 0.30),
    'Body Slam': ('paralysis', 0.25),
    'Ember': ('burn', 0.15),
    'Flamethrower': ('burn', 0.15),
    'Fire Blast': ('burn', 0.20),
    'Pulso d’Água': ('confusion', 0.30),
    'Bite': ('paralysis', 0.20),
    'Ice Beam': ('freeze', 0.20),
    'Blizzard': ('freeze', 0.22),
    'Aurora Beam': ('freeze', 0.15),
    'Headbutt': ('stun', 0.25),
    'Zen Headbutt': ('stun', 0.25),
    'Skull Bash': ('stun', 0.25),
    'Stomp': ('stun', 0.25),
    'Hypnosis': ('sleep', 1.00),
}

# Capture chance bonuses granted by status conditions (official / PXG style)
STATUS_CAPTURE_BONUS = {
    'sleep': 0.15,
    'freeze': 0.15,
    'paralysis': 0.08,
    'burn': 0.08,
    'poison': 0.08,
    'stun': 0.08,
    'confusion': 0.08,
}


def status_capture_bonus(status_kind: str | None) -> float:
    return STATUS_CAPTURE_BONUS.get(status_kind or '', 0.0)


def type_multiplier(move_element: str, defender_types) -> float:
    """Compute multiplicative effectiveness across 1 or 2 defender types from data/types.json."""
    if not move_element or move_element == 'neutral':
        return 1.0
    t_table = get_catalog().types
    entry = t_table.get(move_element)
    if not entry:
        return 1.0
    eff = entry.get('effectiveness', {})
    mult = 1.0
    for dt in defender_types:
        if dt in eff.get('no_effect', ()):
            return 0.0
        if dt in eff.get('super_effective', ()):
            mult *= 2.0
        elif dt in eff.get('not_very_effective', ()):
            mult *= 0.5
    return mult


def move_status_chance(move_name: str) -> tuple[str, float] | None:
    return MOVE_STATUS_CHANCE.get(move_name)


def level_factor(attacker: int, defender: int, wild: bool = False) -> float:
    """Peso da diferença de nível. Até 3 níveis nada muda.

    O selvagem mais forte ganha menos do que o parceiro ganharia, para que uma
    área nova continue perigosa sem derrubar a equipe com um golpe só.
    """
    gap = attacker - defender
    extra = max(0, abs(gap) - 3)
    if gap > 0:
        return min(1.35, 1.03 ** extra) if wild else min(3.0, 1.08 ** extra)
    return max(.4, .93 ** extra) if wild else max(.7, .97 ** extra)


@dataclass(frozen=True)
class DamageResult:
    amount: int
    effectiveness: float
    stab: bool
    crit: bool
    element: str


def compute_damage(
    power: int,
    element: str,
    category: str,
    attacker_form: str,
    attacker_level: int,
    attacker_stats: dict[str, int],
    defender_form: str,
    defender_stats: dict[str, int],
    *,
    weather_rain: float = 0.0,
    torrent: bool = False,
    intimidate: bool = False,
    attacker_burned: bool = False,
    rng: Random | None = None,
    force_crit: bool | None = None,
    defender_level: int | None = None,
    wild: bool = False,
    held: str | tuple | None = None,
    foe_held: str | tuple | None = None,
    boost: float = 1.0,
    attacker_hp_ratio: float = 1.0,
    defender_hp_ratio: float = 1.0,
    attacker_status: bool = False,
) -> DamageResult:
    """Compute tactical Pokémon damage with 18-type chart, STAB, Abilities, Dual Held, level/IV/nature scaling and crits.

    `boost` é a vocação do treinador (career.power ou career.guard)."""
    from vale.gameplay.abilities import ability_of
    body = get_catalog().body
    atk_types = body(attacker_form).get('types', ('normal',))
    def_types = body(defender_form).get('types', ('normal',))
    atk_ab = ability_of(attacker_form).key
    def_ab = ability_of(defender_form).key

    eff = type_multiplier(element, def_types)
    if def_ab == 'levitate' and element == 'ground':
        eff = 0.0
    if eff == 0.0:
        return DamageResult(0, 0.0, element in atk_types, False, element)

    if category == 'physical':
        a_stat = attacker_stats.get('atk', 50)
        d_stat = defender_stats.get('def', 50)
    else:
        a_stat = attacker_stats.get('sp_atk', 50)
        d_stat = defender_stats.get('sp_def', 50)

    stat_ratio = max(0.55, min(1.85, a_stat / max(1, d_stat)))
    level_scale = 0.72 + 0.012 * max(1, int(attacker_level))
    stab = bool(element and element != 'neutral' and element in atk_types)
    crit_odds = gear.of(held, 'crit', gear.CRIT) + (0.08 if atk_ab == 'compound_eyes' else 0.0)
    crit = bool(force_crit) if force_crit is not None else ((rng or Random()).random() < crit_odds)

    dmg = float(max(1, abs(power))) * stat_ratio * level_scale * eff
    if defender_level is not None:
        dmg *= level_factor(int(attacker_level), int(defender_level), wild)
    if stab:
        dmg *= 1.25
    if weather_rain >= 0.32:
        if element == 'water':
            dmg *= 1.25
        elif element == 'fire':
            dmg *= 0.75
    if (torrent or (atk_ab == 'torrent' and attacker_hp_ratio <= 0.34)) and element == 'water':
        dmg *= 1.5
    if atk_ab == 'blaze' and attacker_hp_ratio <= 0.34 and element == 'fire':
        dmg *= 1.5
    if atk_ab == 'overgrow' and attacker_hp_ratio <= 0.34 and element == 'grass':
        dmg *= 1.5
    if atk_ab == 'flash_fire' and element == 'fire':
        dmg *= 1.15
    if intimidate or (def_ab == 'intimidate' and category == 'physical'):
        dmg *= 0.8
    if atk_ab == 'guts' and (attacker_burned or attacker_status) and category == 'physical':
        dmg *= 1.3
    elif attacker_burned and category == 'physical':
        dmg *= 0.75
    if def_ab == 'thick_fat' and element in ('fire', 'ice'):
        dmg *= 0.65
    if def_ab == 'water_absorb' and element == 'water':
        dmg *= 0.5
    elif def_ab == 'volt_absorb' and element == 'electric':
        dmg *= 0.5
    elif def_ab == 'flash_fire' and element == 'fire':
        dmg *= 0.5
    if def_ab == 'sturdy' and defender_hp_ratio >= 0.80:
        dmg *= 0.85
    if crit:
        dmg *= 1.75 if atk_ab == 'sniper' else 1.5
    dmg *= gear.power(held, element, category) * gear.of(foe_held, 'guard') * boost

    return DamageResult(max(1, int(round(dmg))), eff, stab, crit, element)


# ----- golpes pelo identificador de data/moves.json -------------------------
INFLICTS = {
    'Poison Powder': 'poison', 'Toxic Aura': 'poison', 'Thunder Wave': 'paralysis',
    'Sing': 'sleep', 'Sleep Powder': 'sleep', 'Hypnosis': 'sleep',
    'Psychokinesis Aura': 'confusion',
}
DELAYS = ('String Shot', 'Sand Attack')
GUARDS = ('Harden', 'Barrier')
WINDUP = .85        # aviso mínimo no chão antes de qualquer impacto
PET_TIME = dict(sleep=2.0, freeze=1.8, stun=1.2, paralysis=4.0, confusion=4.0, burn=3.2, poison=3.2)
IMMUNE = 5.0


# Ritmo da luta. O jogo e o servidor usam os mesmos números.
SLIP = 2.8                  # recarga da esquiva
AUTO, AUTO_POWER = 1.2, 5   # ataque básico do parceiro: intervalo e força
JAB, JAB_POWER = 1.5, 3     # ataque básico dos selvagens


def wild_top(level, iv=15, shiny=False):
    """Vida de um selvagem. Dá troca de golpes, mas cai rápido o bastante para caçar vários de uma vez."""
    return round((62 + 3.4 * level) * (1 + .005 * (iv - 15)) * (SHINY_BULK if shiny else 1))


def chain(release, impact, contact):
    """Tempo entre um golpe e o próximo. Investidas precisam chegar antes de a seguinte sair."""
    return impact + .06 if contact else max(.3, release + .05)


def book(form):
    """Golpes de uma forma: identificador -> (nível, alcance, recarga)."""
    sp = get_catalog().species.get(form)
    return {q['move']: (q['level'], q['reach'], q['cooldown']) for q in sp['learnset']} if sp else {}


def size_of(move):
    """Raio do aviso no chão, a partir da ficha do golpe."""
    return 92 if move.get('large') else 66 if move.get('contact') else 74


@lru_cache(None)
def lines():
    cat = get_catalog()
    return {k: SimpleNamespace(start=q['start'], forms=tuple(map(tuple, cat.evolution_chains[q['chain']] if 'chain' in q else q['forms'])),
                               lessons=tuple(map(tuple, q['lessons']))) for k, q in cat.partner_lines.items()}


@lru_cache(None)
def later(form):
    """A forma e todas as evoluções dela."""
    raw = json.loads(data_path('evolutions.json').read_text(encoding='utf-8'))
    out, todo = {form}, [form]
    while todo:
        now = todo.pop()
        for q in [raw['level'].get(now, {}).get('to'), *raw['stone'].get(now, {}).values()]:
            if q and q not in out:
                out.add(q)
                todo.append(q)
    return frozenset(out)


class Fighter:
    """Um Pokémon guardado no servidor, pronto para lutar. `cap` limita o nível."""

    def __init__(self, raw, cap=None):
        inst = PokemonInstance.from_dict(raw)
        self.uid, self.shiny = inst.uid, inst.shiny
        self.held = gear.both(inst)
        self.real, _, _, self.form, _, top = inst.compute(lines())
        self.level = min(self.real, cap or self.real)
        self.top = top if self.level == self.real else inst.vitality(self.level)
        self.tempo = inst.tempo()
        self.inst = inst
        self.change(None)
        self.hp = self.top

    def change(self, mega):
        """Vira a forma Mega, ou volta ao normal com None. Golpes e vida continuam os mesmos."""
        self.body = mega or self.form
        self.stats = self.inst.stat_block(self.level, self.body)

    def knows(self, move, form=None, slack=0):
        """(nível, alcance, recarga) se este Pokémon já tem o golpe (incluindo TMs ensinadas)."""
        from vale.gameplay.tms import TM_BY_MOVE
        if move in (self.inst.tms or {}).values():
            tm = TM_BY_MOVE.get(move)
            if tm:
                return (1, tm.reach, tm.cooldown)
        q = book(form if form in later(self.form) else self.form).get(move)
        return q if q and q[0] <= self.real + slack else None


def wild_body(traits):
    return PokemonInstance('_wild', 'squirtle', 0, traits['ivs'], traits['nature'], traits['shiny'])


def wild_stats(species, traits):
    return wild_body(traits).stat_block(traits['level'], species)


# ----- Mega Evolução ----------------------------------------------------------
MEGA_TIME = 30.             # duração em luta
MEGA_REST = 90.             # espera depois que ela termina, a mesma para toda a equipe


def mega_for(held, form):
    """Forma Mega que esta pedra dá a esta espécie, ou None."""
    mega = gear.of(held, 'mega', None)
    return mega if mega and get_catalog().megas[mega]['base'] == form else None


def mega_mark(mega):
    """Número da forma na rede: 0 sem Mega, 1 a 13 na ordem de data/megas.json."""
    return list(get_catalog().megas).index(mega) + 1 if mega else 0


def mega_of(mark, form):
    """Forma pelo número, ou None se não é desta espécie."""
    names = list(get_catalog().megas)
    mega = names[mark - 1] if 0 < mark <= len(names) else None
    return mega if mega and get_catalog().megas[mega]['base'] == form else None


# ----- captura ----------------------------------------------------------------
BALL_CATCH_RATE = {
    'pokeball': 1.0,
    'greatball': 1.5,
    'ultraball': 2.0,
    'safariball': 1.5,
    'masterball': 999.0,
}


SHINY_BULK = 2.5            # vida de um Shiny selvagem
SHINY_CATCH = .08           # a chance normal vale só esta parte
SHINY_REST = .1             # vida que ele recupera ao escapar da Pokébola, só nos roteiros antigos
SHINY_BALLS = 5             # Pokébolas que o corpo de um Shiny aceita. Os outros aceitam uma
BODY_TIME, BODY_SHINY = 22., 45.    # quanto o corpo fica no chão
BODY_OWNER = 8.             # online: só quem ajudou lança durante este tempo


# Tempos do lance, iguais no jogo e no servidor. Quanto mais raro, maior o suspense entre os balanços.
BALL_FLY, BALL_SUCK, BALL_LAND, BALL_ROCK = .36, .34, .12, .34
BALL_REST, BALL_SHOW = (.14, .34, .56), (.75, 1.1, 1.7)
RARE_RATE = 45              # taxa oficial de captura que já conta como rara


def prize_tier(species, shiny=False):
    """Peso da captura: 0 comum, 1 raro, 2 Shiny."""
    return 2 if shiny else int(get_catalog().species[species].get('catch_rate', 120) <= RARE_RATE)


def ball_time(species, shiny, won):
    """Do lance até o fim do resultado."""
    tier = prize_tier(species, shiny)
    return BALL_FLY + BALL_SUCK + BALL_LAND + (BALL_ROCK + BALL_REST[tier]) * (3 if won else 2) + (BALL_SHOW[tier] if won else BALL_SHOW[0])


def body_chance(ball, species, berry=False, status=None, shiny=False, skill=1.):
    """Chance da Pokébola no corpo. Depende da espécie, pela taxa de captura do catálogo."""
    if ball == 'masterball':
        return 1.0
    rate = get_catalog().species[species].get('catch_rate', 120) / 255
    chance = (.08 + .47 * rate ** .7) * BALL_CATCH_RATE[ball]
    if berry:
        chance += .15
    if status:
        chance += status_capture_bonus(status) / 2
    return min(.95, chance * skill) * (SHINY_CATCH if shiny else 1)


def catch_chance(ball: str, hp_pct: float, berry: bool = False, status: str | None = None, shiny: bool = False) -> float:
    """Return capture probability in [0, 1] for the given ball, target HP%, Berry buff, and status."""
    if ball == 'masterball':
        return 1.0
    if shiny:
        return SHINY_CATCH * catch_chance(ball, hp_pct, berry, status)
    base = 0.85 - 0.01 * hp_pct
    chance = base if ball == 'pokeball' else base * BALL_CATCH_RATE[ball]
    if berry:
        chance += 0.20
    if status:
        chance += status_capture_bonus(status)
    return chance if (ball == 'pokeball' and not berry and not status) else min(0.98, max(0.05, chance))
