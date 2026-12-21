"""PXG-style fishing system for the Salto / Cachoeira waters with animated bobber & timing bar."""
from math import cos, pi, sin
from random import Random
import pygame as p
from pygame import Vector2 as V
from vale.gameplay.capture import chain_bonuses
from vale.gameplay.field import water
from vale.gameplay.spawns import WildSpawn

# Weighted Kanto aquatic encounter table: (species, weight, (min_lv, max_lv))
WATER_POOL = (
    ('magikarp', 24, (5, 11)),
    ('poliwag', 14, (8, 13)),
    ('goldeen', 12, (9, 14)),
    ('tentacool', 10, (10, 15)),
    ('krabby', 10, (10, 15)),
    ('horsea', 8, (11, 16)),
    ('staryu', 7, (12, 17)),
    ('psyduck', 6, (11, 16)),
    ('slowpoke', 4, (13, 18)),
    ('shellder', 4, (12, 17)),
    ('lapras', 1, (18, 22)),
    ('gyarados', 1, (20, 25)),
)

BITE_DURATION = 2.2
SWEET_MIN = 0.28
SWEET_MAX = 0.72
_FISH_SEQ = 0


def nearest_water(pos: V, max_dist: float = 148.0) -> V | None:
    """Scan outward from `pos` for the closest valid water point on the Salto / Cachoeira."""
    for dist in range(32, int(max_dist) + 1, 12):
        for deg in range(0, 360, 20):
            rad = deg * pi / 180.0
            q = pos + V(cos(rad) * dist, sin(rad) * dist)
            if water(q):
                return q
    return None


def pick_catch(rng: Random) -> tuple[str, tuple[int, int]]:
    total = sum(w for _, w, _ in WATER_POOL)
    roll = rng.uniform(0, total)
    acc = 0.0
    for sp, w, lv_rng in WATER_POOL:
        acc += w
        if roll <= acc:
            return sp, lv_rng
    return WATER_POOL[0][0], WATER_POOL[0][2]


def _bar_marker(elapsed: float) -> float:
    """Smooth oscillating timing cursor in [0, 1]."""
    return 0.5 + 0.5 * sin(elapsed * 4.8 - pi / 2)


class Fishing:
    def __init__(self):
        self.phase = 'idle'  # 'idle' | 'waiting' | 'bite'
        self.bobber: V | None = None
        self.started = 0.0
        self.bite_at = 0.0
        self.bite_started = 0.0
        self.expires = 0.0

    @property
    def active(self) -> bool:
        return self.phase != 'idle'

    def cancel(self, g=None, msg: str = ''):
        self.phase = 'idle'
        self.bobber = None
        if g is not None and msg:
            g.msg(msg)

    def marker(self, now: float) -> float:
        if self.phase != 'bite':
            return 0.0
        return _bar_marker(max(0.0, now - self.bite_started))

    def in_sweet_spot(self, now: float) -> bool:
        pos = self.marker(now)
        return self.phase == 'bite' and SWEET_MIN <= pos <= SWEET_MAX

    def toggle(self, g) -> bool:
        """Start casting, reel in on bite, or cancel while waiting."""
        if self.phase == 'bite':
            return self.reel(g)
        if self.phase == 'waiting':
            self.cancel(g, 'Linha recolhida.')
            g.audio('dismiss')
            return True
        spot = nearest_water(g.pos)
        if spot is None:
            g.msg('Aproxime-se da água para pescar (Cachoeira)')
            g.audio('dismiss')
            return False
        self.phase = 'waiting'
        self.bobber = spot
        self.started = g.t
        self.bite_at = g.t + g.roll.uniform(1.6, 3.0)
        g.hero.look(spot - g.pos)
        g.hero.walking = False
        g.goal = None
        g.audio('toss')
        g.msg('Linha lançada! Aguarde o "!" e aperte K / Espaço')
        return True

    def step(self, g, now: float):
        if self.phase == 'waiting' and now >= self.bite_at:
            self.phase = 'bite'
            self.bite_started = now
            self.expires = now + BITE_DURATION
            g.audio('lock')
            if self.bobber is not None:
                g.popup(self.bobber + V(0, -34), '!', 'ffe054', 28, 0.9)
        elif self.phase == 'bite' and now >= self.expires:
            self.cancel(g, 'O Pokémon escapou da isca!')
            g.audio('dismiss')

    def reel(self, g) -> bool:
        if self.phase != 'bite':
            return False
        if not self.in_sweet_spot(g.t):
            self.cancel(g, 'Puxou cedo/tarde demais! Tente novamente.')
            g.audio('dismiss')
            return False
        global _FISH_SEQ
        _FISH_SEQ += 1
        species, lv_range = pick_catch(g.roll)
        # Land the hooked Pokémon right beside Kaio on walkable ground
        land = V(g.pos)
        dir_to_water = (self.bobber - g.pos) if self.bobber is not None else V(1, 0)
        if dir_to_water.length() > 1:
            dir_to_water = dir_to_water.normalize()
        cand = g.pos + dir_to_water * 68
        land = cand if not water(cand) else g.pos + V(0, 62)
        spec = {
            'id': f'fish_{_FISH_SEQ}_{species}',
            'species': species,
            'level_range': list(lv_range),
            'route': [(land.x, land.y), (land.x + 28, land.y + 12)],
            'aggro': False,
            'respawn': 9999.0,
        }
        sp = WildSpawn(spec, 500 + (_FISH_SEQ % 400), g.roll)
        sp.fished = True
        sp.respawn_delay = 9999.0
        # Apply Catch Chain Shiny bonus
        chain = int(getattr(g, 'catch_chain', 0))
        shiny_odds = 0.05 + chain_bonuses(chain)['shiny_bonus']
        if not sp.shiny and g.roll.random() < shiny_odds:
            sp.shiny = True
            sp.traits['shiny'] = True
        g.spawns.spawns.append(sp)
        g.spawns.focus(g, sp)
        g.target_locked = True
        g.earn(12)
        tag = ' Shiny!' if sp.shiny else '!'
        g.popup(land + V(0, -82), f'Fisgou {species.capitalize()}{tag}', '7ee6ff' if not sp.shiny else 'ffe680', 21, 1.45)
        g.msg(f'Fisgou {species.capitalize()} Nv.{sp.level}{tag}   •   +12 XP')
        g.audio('won' if sp.shiny else 'open')
        self.cancel()
        return True

    def draw(self, surface, g, cam: V, now: float):
        if self.phase == 'idle' or self.bobber is None:
            return
        hand = g.pos - cam + V(12 if self.bobber.x >= g.pos.x else -12, -40)
        tip = hand + V(22 if self.bobber.x >= g.pos.x else -22, -26)
        bob = self.bobber - cam
        # Fishing rod shaft
        p.draw.line(surface, p.Color('#6b3f1e'), hand, tip, 3)
        p.draw.line(surface, p.Color('#c89256'), hand, tip, 1)
        # Sagging fishing line
        mid = tip.lerp(bob, 0.5) + V(0, 14 if self.phase == 'waiting' else 3)
        pts = [tip, mid, bob]
        p.draw.lines(surface, p.Color('#e9f5ff'), False, pts, 1)
        # Ripples in water around bobber
        for j in range(2):
            k = ((now - self.started) * (2.2 if self.phase == 'bite' else 0.9) + j * 0.5) % 1.0
            rx = round(10 + (30 if self.phase == 'bite' else 20) * k)
            ry = max(3, round(rx * 0.36))
            rect = p.Rect(0, 0, rx * 2, ry * 2)
            rect.center = (round(bob.x), round(bob.y))
            p.draw.ellipse(surface, p.Color('#c4f5ff'), rect, 2 if self.phase == 'bite' else 1)
        # Red/white bobber float
        dip = round(5 * sin(now * 24)) if self.phase == 'bite' else round(2 * sin(now * 4.2))
        by = round(bob.y + dip)
        p.draw.circle(surface, p.Color('#22181c'), (round(bob.x), by), 6)
        p.draw.circle(surface, p.Color('#f04545'), (round(bob.x), by - 1), 5)
        p.draw.circle(surface, p.Color('#ffffff'), (round(bob.x), by + 2), 4)
        # Timing bar when a Pokémon bites!
        if self.phase == 'bite':
            bw, bh = 136, 16
            bx = round(bob.x - bw // 2)
            by_bar = round(bob.y - 46)
            p.draw.rect(surface, p.Color('#131b26'), (bx - 2, by_bar - 2, bw + 4, bh + 4), border_radius=8)
            p.draw.rect(surface, p.Color('#2a3b4f'), (bx, by_bar, bw, bh), border_radius=6)
            sx = bx + round(bw * SWEET_MIN)
            sw = round(bw * (SWEET_MAX - SWEET_MIN))
            p.draw.rect(surface, p.Color('#34d399'), (sx, by_bar + 2, sw, bh - 4), border_radius=4)
            mk = self.marker(now)
            mx = bx + round(bw * mk)
            p.draw.rect(surface, p.Color('#ffe15c'), (mx - 3, by_bar - 3, 6, bh + 6), border_radius=3)
            p.draw.rect(surface, p.Color('#22181c'), (mx - 3, by_bar - 3, 6, bh + 6), 1, border_radius=3)
