"""Tactical combat engine: 18-type chart, STAB, stat scaling, statuses, telegraphs, popups & auto-attack."""
from dataclasses import dataclass, field
from math import sin, pi
import pygame as pg
from pygame import Vector2 as V
from vale.catalog import get_catalog
from vale.engine.forest import C, blank
from vale.gameplay.rules import (MOVE_STATUS_CHANCE, STATUS_CAPTURE_BONUS, STATUS_META, DamageResult, compute_damage, level_factor,
                                 move_status_chance, status_capture_bonus, type_multiplier)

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


def matchup(move, defender_form: str) -> float | None:
    """Vantagem de tipo de um golpe de dano contra o alvo. None para golpes de efeito."""
    if move.power <= 0:
        return None
    return type_multiplier(move.element, get_catalog().species.get(defender_form, {}).get('types', ('normal',)))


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
    mark: object = None         # selvagem que atira ou recebe, None para o encontro principal
    element: str = 'normal'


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
