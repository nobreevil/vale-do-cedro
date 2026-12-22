"""Tactical combat engine: 18-type chart, STAB, stat scaling, statuses, telegraphs, popups & auto-attack."""
from dataclasses import dataclass, field
from math import sin, pi
from random import Random
import pygame as pg
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.engine.forest import C, blank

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


def effectiveness_label(mult: float) -> tuple[str, str] | None:
    if mult == 0.0:
        return ('SEM EFEITO', '9da9b8')
    if mult >= 1.5:
        return ('SUPER EFETIVO!', '7aff92')
    if mult < 1.0:
        return ('POUCO EFETIVO', '88b8e0')
    return None


def move_category(move) -> str:
    """Look up physical/special/status category for a Move from data/moves.json."""
    cat = get_catalog().moves
    for mdata in cat.values():
        if mdata['name'] == move.name:
            return mdata.get('category', 'special')
    return 'special'


def move_status_chance(move_name: str) -> tuple[str, float] | None:
    return MOVE_STATUS_CHANCE.get(move_name)


def matchup(move, defender_form: str) -> float | None:
    """Vantagem de tipo de um golpe de dano contra o alvo. None para golpes de efeito."""
    if move.power <= 0:
        return None
    return type_multiplier(move.element, get_catalog().species.get(defender_form, {}).get('types', ('normal',)))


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
) -> DamageResult:
    """Compute tactical Pokémon damage with 18-type chart, STAB, level/IV/nature scaling and crits."""
    species = get_catalog().species
    atk_types = species.get(attacker_form, {}).get('types', ('normal',))
    def_types = species.get(defender_form, {}).get('types', ('normal',))

    eff = type_multiplier(element, def_types)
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
    crit = bool(force_crit) if force_crit is not None else ((rng or Random()).random() < 0.0625)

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
    if torrent and element == 'water':
        dmg *= 1.5
    if intimidate:
        dmg *= 0.8
    if attacker_burned and category == 'physical':
        dmg *= 0.75
    if crit:
        dmg *= 1.5

    return DamageResult(max(1, int(round(dmg))), eff, stab, crit, element)


@dataclass
class StatusEffect:
    kind: str
    started: float
    expires: float
    next_tick: float = 0.0
    ticks: int = 0

    @property
    def label(self) -> str:
        return STATUS_META[self.kind][0]

    @property
    def color(self) -> str:
        return STATUS_META[self.kind][1]


class StatusTracker:
    def __init__(self):
        self._active: dict[object, StatusEffect] = {}

    def apply(self, key: object, kind: str, now: float, duration: float | None = None) -> StatusEffect:
        _, _, def_dur, interval = STATUS_META[kind]
        dur = def_dur if duration is None else float(duration)
        nxt = (now + interval) if interval > 0 else 0.0
        eff = StatusEffect(kind=kind, started=now, expires=now + dur, next_tick=nxt, ticks=0)
        self._active[key] = eff
        return eff

    def get(self, key: object, now: float) -> StatusEffect | None:
        eff = self._active.get(key)
        if eff is None:
            return None
        if now >= eff.expires:
            self._active.pop(key, None)
            return None
        return eff

    def has(self, key: object, kind: str, now: float) -> bool:
        eff = self.get(key, now)
        return eff is not None and eff.kind == kind

    def clear(self, key: object):
        self._active.pop(key, None)

    def clear_all(self):
        self._active.clear()

    def step(self, now: float) -> list[tuple[object, str, int]]:
        """Expire finished statuses and emit (target_key, kind, dot_damage) ticks."""
        events = []
        for key in list(self._active.keys()):
            eff = self._active[key]
            if now >= eff.expires:
                self._active.pop(key, None)
                continue
            interval = STATUS_META[eff.kind][3]
            if interval > 0 and now >= eff.next_tick:
                eff.ticks += 1
                eff.next_tick += interval
                if eff.kind == 'burn':
                    events.append((key, eff.kind, 6))
                elif eff.kind == 'poison':
                    events.append((key, eff.kind, 5 + 2 * eff.ticks))
        return events


@dataclass
class Telegraph:
    center: V
    radius: float
    start: float
    impact: float
    move_name: str
    color: str = 'ff4c65'
    resolved: bool = False

    def outside(self, pos) -> bool:
        return pos.distance_to(self.center) > self.radius


@dataclass
class CombatPopup:
    pos: V
    text: str
    color: str
    born: float
    duration: float = 0.95
    size: int = 19
    rise: float = 48.0

    def scale(self, now: float) -> int:
        """Tamanho da letra: os números grandes entram com um salto."""
        if self.size < 26:
            return self.size
        k = max(0.0, 1 - (now - self.born) / .16)
        return self.size + 2 * round(self.size * .3 * k)


@dataclass
class AutoShot:
    src: V
    dst: V
    born: float
    duration: float
    color: str
    dmg: int
    result: DamageResult
    resolved: bool = False


def draw_telegraph(s: pg.Surface, tg: Telegraph, cam: V, now: float):
    """Draw expanding 2.5D elliptical ground danger zone matching enemy attack impact timing."""
    if hasattr(tg, 'end'):
        from vale.ui.gym import lane
        lane(s, tg, cam, now)
        return
    dur = max(0.05, tg.impact - tg.start)
    k = max(0.0, min(1.0, (now - tg.start) / dur))
    rx = max(8, round(tg.radius))
    ry = max(5, round(tg.radius * 0.52))
    cx = round(tg.center.x - cam.x)
    cy = round(tg.center.y - cam.y)
    pad = 8
    surf = blank(rx * 2 + pad * 2, ry * 2 + pad * 2)
    scx, scy = rx + pad, ry + pad
    rgb = C(tg.color)

    # Outer warning border
    outer_rect = pg.Rect(scx - rx, scy - ry, rx * 2, ry * 2)
    pg.draw.ellipse(surf, (*rgb[:3], 42), outer_rect)
    pg.draw.ellipse(surf, (*rgb[:3], 185 + round(55 * abs(sin(now * 16)))), outer_rect, 2)

    # Inner filling disk expanding cleanly toward impact
    irx = max(2, round(rx * k))
    iry = max(2, round(ry * k))
    inner_rect = pg.Rect(scx - irx, scy - iry, irx * 2, iry * 2)
    pg.draw.ellipse(surf, (*rgb[:3], round(62 + 78 * k)), inner_rect)
    if k > 0.72:
        pg.draw.ellipse(surf, (255, 240, 210, 210), inner_rect, 1)

    s.blit(surf, (cx - scx, cy - scy))
