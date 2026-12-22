"""PXG-style fishing system with Fishing Level unlocks, Baits, animated bobber & timing bar."""
from math import cos, pi, sin
from random import Random
import pygame as p
from vale.engine.stage import shrink
from pygame import Vector2 as V
from vale.gameplay.capture import chain_bonuses
from vale.gameplay.field import water
from vale.gameplay.pokemon import SHINY_WILD
from vale.gameplay.spawns import WildSpawn

# Bait catalog: id -> config (simple is infinite; special/supreme sold at Poké Mart)
BAIT_IDS = ('simple', 'special', 'supreme')
BAITS = {
    'simple': {
        'name': 'Isca Simples',
        'short': 'Simples',
        'price': 0,
        'min_lv': 1,
        'lv_bonus': 0,
        'rare_mult': 1.0,
        'shiny_mult': 1.0,
        'wait_range': (2.0, 3.2),
        'color': '9fb4c7',
        'desc': 'Infinita • Nv. efetivo +0',
    },
    'special': {
        'name': 'Isca Especial',
        'short': 'Especial',
        'price': 120,
        'min_lv': 1,
        'lv_bonus': 2,
        'rare_mult': 1.8,
        'shiny_mult': 1.25,
        'wait_range': (1.4, 2.3),
        'color': '55d8ff',
        'desc': 'Raros 1,8× • Nv. +2 • Shiny 1,25×',
    },
    'supreme': {
        'name': 'Isca Suprema',
        'short': 'Suprema',
        'price': 350,
        'min_lv': 5,
        'lv_bonus': 4,
        'rare_mult': 3.0,
        'shiny_mult': 1.5,
        'wait_range': (1.0, 1.7),
        'color': 'ffbe4d',
        'desc': 'Raros 3,0× • Nv. +4 • Shiny 1,5×',
    },
}

# Weighted Kanto aquatic encounter table:
# (species, weight, (min_lv, max_lv), min_fish_lv, hard_min_lv, xp_reward)
WATER_POOL = (
    ('magikarp', 30, (5, 10), 1, 1, 18),
    ('poliwag', 16, (7, 12), 1, 1, 18),
    ('goldeen', 14, (8, 13), 1, 1, 18),
    ('tentacool', 12, (9, 14), 1, 1, 20),
    ('krabby', 11, (11, 16), 5, 3, 24),
    ('horsea', 10, (12, 16), 5, 3, 24),
    ('staryu', 8, (13, 17), 5, 3, 26),
    ('psyduck', 7, (12, 16), 5, 3, 24),
    ('slowpoke', 6, (14, 19), 10, 8, 30),
    ('shellder', 6, (13, 18), 10, 8, 30),
    ('lapras', 2, (19, 23), 15, 12, 42),
    ('gyarados', 2, (21, 26), 15, 12, 42),
)

BITE_DURATION = 2.2
SWEET_MIN = 0.28
SWEET_MAX = 0.72
_FISH_SEQ = 0


def fishing_need(lv: int) -> int:
    """Fishing XP required to advance from `lv` to `lv + 1`."""
    return 40 + (max(1, int(lv)) - 1) * 20


def bait_icon(bait_id: str, size: int = 24) -> p.Surface:
    """Draw a crisp pixel-styled fishing lure icon for Poké Mart / HUD."""
    s = p.Surface((32, 32), p.SRCALPHA)
    col = p.Color('#' + BAITS.get(bait_id, BAITS['simple'])['color'])
    # Hook shank & curve
    p.draw.line(s, p.Color('#d8e6f2'), (16, 4), (16, 20), 2)
    p.draw.arc(s, p.Color('#d8e6f2'), (10, 15, 12, 12), 3.14, 6.28, 2)
    p.draw.line(s, p.Color('#d8e6f2'), (10, 21), (12, 18), 2)
    # Colored lure body
    p.draw.ellipse(s, p.Color('#1d2430'), (10, 7, 12, 12))
    p.draw.ellipse(s, col, (11, 8, 10, 10))
    p.draw.circle(s, p.Color('#ffffff'), (14, 11), 2)
    if bait_id == 'supreme':
        p.draw.circle(s, p.Color('#fff5a6'), (22, 9), 2)
    if size != 32:
        return shrink(s, (size, size))
    return s


def unlocked_pool(fish_lv: int, bait_id: str = 'simple') -> list[tuple]:
    """Return aquatic species unlocked for the given fishing level and bait.

    `hard_min_lv` prevents beginners from ever fishing Gyarados or Lapras early,
    even with Isca Suprema.
    """
    lv = max(1, int(fish_lv))
    bait = BAITS.get(bait_id, BAITS['simple'])
    eff_lv = lv + int(bait['lv_bonus'])
    out = [
        row for row in WATER_POOL
        if lv >= row[4] and eff_lv >= row[3]
    ]
    return out or [WATER_POOL[0]]


def newly_unlocked(old_lv: int, new_lv: int) -> list[str]:
    """Species unlocked purely by leveling fishing from `old_lv` to `new_lv`."""
    before = {r[0] for r in unlocked_pool(old_lv, 'simple')}
    after = {r[0] for r in unlocked_pool(new_lv, 'simple')}
    return [r[0].capitalize() for r in WATER_POOL if r[0] in (after - before)]


def add_fishing_xp(progress, amount: int) -> tuple[int, list[str]]:
    """Award fishing XP on the save and return (levels_gained, new_species_names)."""
    old_lv = max(1, int(getattr(progress, 'fishing_lv', 1)))
    progress.fishing_lv = old_lv
    progress.fishing_xp = max(0, int(getattr(progress, 'fishing_xp', 0))) + max(0, int(amount))
    while progress.fishing_xp >= fishing_need(progress.fishing_lv):
        progress.fishing_xp -= fishing_need(progress.fishing_lv)
        progress.fishing_lv += 1
    progress.save()
    gained = progress.fishing_lv - old_lv
    return gained, (newly_unlocked(old_lv, progress.fishing_lv) if gained > 0 else [])


def buy_bait(progress, bait_id: str, qty: int = 1) -> tuple[bool, str]:
    from vale.gameplay import economy
    if bait_id not in ('special', 'supreme') or qty <= 0:
        return False, 'Isca indisponível.'
    cfg = BAITS[bait_id]
    total = int(cfg['price']) * int(qty)
    if economy.coins(progress) < total:
        return False, f'Precisa de {total} moedas.'
    progress.pack[economy.COIN_IDX] -= total
    progress.baits[bait_id] = progress.bait_count(bait_id) + int(qty)
    progress.save()
    return True, f"Comprou {qty}× {cfg['name']} (-{total} moedas)"


def nearest_water(pos: V, max_dist: float = 148.0) -> V | None:
    """Scan outward from `pos` for the closest valid water point on the Salto / Cachoeira."""
    for dist in range(32, int(max_dist) + 1, 12):
        for deg in range(0, 360, 20):
            rad = deg * pi / 180.0
            q = pos + V(cos(rad) * dist, sin(rad) * dist)
            if water(q):
                return q
    return None


RIVER = {
    "Ponte": {"magikarp", "goldeen", "poliwag", "psyduck", "slowpoke"},
    "Poço fundo": {"magikarp", "goldeen", "poliwag", "psyduck", "gyarados"},
}


def fishing_spot(point):
    from vale.world import vale
    if vale.here(point):return "Ponte" if vale.cell(point)[1]<=18 else "Poço fundo"
    return "Ponte" if point.y < 665 else "Poço fundo"


def pick_catch(rng: Random, fish_lv: int = 1, bait_id: str = 'simple', spot=None) -> tuple[str, tuple[int, int], int]:
    """Select an unlocked aquatic species weighted by bait rare multiplier."""
    bait = BAITS.get(bait_id, BAITS['simple'])
    pool = unlocked_pool(fish_lv, bait_id)
    if spot:
        pool = [row for row in pool if row[0] in RIVER[spot]]
    rare_mult = float(bait['rare_mult'])
    weights = [w * (rare_mult if min_lv >= 5 else 1.0) for _, w, _, min_lv, _, _ in pool]
    total = sum(weights)
    roll = rng.uniform(0, total)
    acc = 0.0
    for row, w in zip(pool, weights):
        acc += w
        if roll <= acc:
            return row[0], row[2], row[5]
    row = pool[0]
    return row[0], row[2], row[5]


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
        self.active_bait = 'simple'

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

    def _resolve_bait(self, progress) -> str:
        sel = getattr(progress, 'selected_bait', 'simple')
        cfg = BAITS.get(sel, BAITS['simple'])
        lv = max(1, int(getattr(progress, 'fishing_lv', 1)))
        if sel == 'simple' or (progress.bait_count(sel) > 0 and lv >= cfg['min_lv']):
            return sel
        progress.selected_bait = 'simple'
        return 'simple'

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
        pr = g.progress
        bait_id = self._resolve_bait(pr)
        cfg = BAITS[bait_id]
        if bait_id != 'simple':
            pr.consume_bait(bait_id)
        self.active_bait = bait_id
        self.phase = 'waiting'
        self.bobber = spot
        self.started = g.t
        lo, hi = cfg['wait_range']
        self.bite_at = g.t + g.roll.uniform(lo, hi)
        g.hero.look(spot - g.pos)
        g.hero.walking = False
        g.goal = None
        g.audio('toss')
        g.msg(f"{fishing_spot(spot)} • {cfg['name']} • Aguarde o '!' e aperte K / Espaço")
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
        pr = g.progress
        fish_lv = max(1, int(getattr(pr, 'fishing_lv', 1)))
        bait_id = self.active_bait if self.active_bait in BAITS else 'simple'
        bait_cfg = BAITS[bait_id]
        species, lv_range, fish_xp = pick_catch(g.roll, fish_lv=fish_lv, bait_id=bait_id, spot=fishing_spot(self.bobber))
        # Land the hooked Pokémon right beside Kaio on walkable ground
        dir_to_water = (self.bobber - g.pos) if self.bobber is not None else V(1, 0)
        if dir_to_water.length() > 1:
            dir_to_water = dir_to_water.normalize()
        cand = g.pos + dir_to_water * 68
        from vale.game import walkable
        land = next((q for q in (cand, g.pos + V(85,0), g.pos - V(85,0),
                                 g.pos + V(0,65), g.pos - V(0,65))
                     if walkable(q) and not water(q)), g.pos)
        end = land + V(28, 0)
        if not walkable(end) or water(end):
            end = land
        spec = {
            'id': f'fish_{_FISH_SEQ}_{species}',
            'species': species,
            'level_range': list(lv_range),
            'route': [(land.x, land.y), tuple(end)],
            'aggro': False,
            'respawn': 9999.0,
        }
        sp = WildSpawn(spec, 500 + (_FISH_SEQ % 400), g.roll)
        sp.fished = True
        sp.respawn_delay = 9999.0
        # Apply Catch Chain + Bait Shiny bonus
        chain = int(getattr(g, 'catch_chain', 0))
        shiny_odds = SHINY_WILD * chain_bonuses(chain)['shiny_mult'] * bait_cfg['shiny_mult']
        if not sp.shiny and g.roll.random() < shiny_odds:
            sp.spawn(g.roll, g.t, 1)
            sp.heralded = True
        g.spawns.spawns.append(sp)
        g.spawns.focus(g, sp)
        g.target_locked = True
        g.earn(12)
        gained, unlocks = add_fishing_xp(pr, fish_xp + (12 if sp.shiny else 0))
        tag = ' Shiny!' if sp.shiny else '!'
        g.popup(land + V(0, -82), f'Fisgou {species.capitalize()}{tag}', '7ee6ff' if not sp.shiny else 'ffe680', 21, 1.45)
        unlocks = [n for n in unlocks if n.lower() in RIVER[fishing_spot(self.bobber)]]
        if gained > 0:
            ul_txt = f"  •  Liberou {', '.join(unlocks)}!" if unlocks else ''
            g.popup(g.pos + V(0, -96), f'PESCA NV. {pr.fishing_lv}!', 'ffd85a', 20, 1.6)
            g.msg(f'Pesca Nv.{pr.fishing_lv}!{ul_txt}')
            g.audio('won')
        else:
            g.msg(f'Fisgou {species.capitalize()} Nv.{sp.level}{tag}   •   +{fish_xp} XP Pesca')
            g.audio('won' if sp.shiny else 'open')
        # Fall back to simple bait if depleted
        if pr.selected_bait != 'simple' and pr.bait_count(pr.selected_bait) <= 0:
            pr.selected_bait = 'simple'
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
        p.draw.lines(surface, p.Color('#e9f5ff'), False, [tip, mid, bob], 1)
        # Ripples in water around bobber
        bait_col = p.Color('#' + BAITS.get(self.active_bait, BAITS['simple'])['color'])
        for j in range(2):
            k = ((now - self.started) * (2.2 if self.phase == 'bite' else 0.9) + j * 0.5) % 1.0
            rx = round(10 + (30 if self.phase == 'bite' else 20) * k)
            ry = max(3, round(rx * 0.36))
            rect = p.Rect(0, 0, rx * 2, ry * 2)
            rect.center = (round(bob.x), round(bob.y))
            p.draw.ellipse(surface, p.Color('#c4f5ff'), rect, 2 if self.phase == 'bite' else 1)
        # Colored bobber float matching active bait
        dip = round(5 * sin(now * 24)) if self.phase == 'bite' else round(2 * sin(now * 4.2))
        by = round(bob.y + dip)
        p.draw.circle(surface, p.Color('#22181c'), (round(bob.x), by), 6)
        p.draw.circle(surface, bait_col if self.active_bait != 'simple' else p.Color('#f04545'), (round(bob.x), by - 1), 5)
        p.draw.circle(surface, p.Color('#ffffff'), (round(bob.x), by + 2), 4)
        # Timing bar when a Pokémon bites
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
