"""Multi-enemy wild spawn manager with targeting ('T' or click) and automatic respawn."""
from random import Random
from pygame import Vector2 as V
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.gameplay.pokemon import roll_wild_traits
from vale.gameplay.wildlife import Territory, Wildlife


class WildSpawn:
    def __init__(self, spec: dict, seed: int, rng: Random):
        self.id = spec['id']
        self.species = spec['species']
        self.level_range = tuple(spec.get('level_range', [14, 18]))
        self.route_pts = [V(*pt) for pt in spec['route']]
        self.home = self.route_pts[0].copy()
        self.aggro = bool(spec.get('aggro', False))
        self.respawn_delay = float(spec.get('respawn', 18.0))
        self.seed = seed
        self.alive = True
        self.respawn_at = None
        self.spawn(rng, now=0.0)

    def spawn(self, rng: Random, now: float = 0.0):
        self.traits = roll_wild_traits(rng, self.level_range, shiny_chance=0.05)
        self.level = self.traits['level']
        self.shiny = self.traits['shiny']
        self.max_hp = 60 + self.level * 3
        self.hp = self.max_hp
        self.pos = self.home.copy()
        self.route = [pt.copy() for pt in self.route_pts]
        self.waypoint = 0
        self.wait = now + 1.5
        self.actor = Motion(RIGS[self.species], 1, seed=self.seed)
        notice = 145 if self.aggro else 0
        self.ai = Wildlife(self.home, Territory(notice=notice, radius=210, reach=255))
        self.alive = True
        self.respawn_at = None


class SpawnManager:
    def __init__(self, specs: list[dict], rng: Random):
        self.rng = rng
        self.spawns = [WildSpawn(spec, 90 + i, rng) for i, spec in enumerate(specs)]
        self.selected: WildSpawn | None = None
        self.saved = None

    def _save_primary(self, g):
        if self.saved is None:
            self.saved = (
                g.wild, g.foe, g.hp, g.ai, g.route, g.waypoint, g.wait,
                g.primary_level, g.primary_max_hp, g.primary_traits,
            )

    def focus(self, g, sp: WildSpawn):
        if g.herd.selected:
            # Release herd encounter cleanly before switching to an extra spawn
            g.wild, g.foe, g.ai, g.route, g.waypoint, g.wait = g.herd.saved
            g.herd.selected = g.herd.saved = None
            g.hp = g.primary_max_hp
        if self.selected is not None and self.selected is not sp:
            self._sync_selected_back(g)
        elif self.selected is None:
            self._save_primary(g)
        self.selected = sp
        g.wild = sp.actor
        g.foe = sp.pos
        g.hp = sp.hp
        g.ai = sp.ai
        g.route = sp.route
        g.waypoint = sp.waypoint
        g.wait = sp.wait

    def _sync_selected_back(self, g):
        sp = self.selected
        if sp is not None and sp.alive:
            sp.pos = g.foe
            sp.hp = g.hp
            sp.ai = g.ai
            sp.route = g.route
            sp.waypoint = g.waypoint
            sp.wait = g.wait

    def release(self, g, mark_defeated: bool = False):
        sp = self.selected
        if sp is None:
            return
        if mark_defeated:
            sp.alive = False
            sp.hp = 0
            sp.respawn_at = g.t + sp.respawn_delay
        else:
            self._sync_selected_back(g)
        self.selected = None
        if self.saved is not None:
            (
                g.wild, g.foe, g.hp, g.ai, g.route, g.waypoint, g.wait,
                g.primary_level, g.primary_max_hp, g.primary_traits,
            ) = self.saved
            self.saved = None
        g.active = False
        g.pending = 0
        g.counter = False
        g.hit = g.pulse = -10
        g.impact_position = None

    def challenge(self, g, pt) -> bool:
        if g.attempt or g.caught or not g.life:
            return False
        live = [sp for sp in self.spawns if sp.alive]
        if not live:
            return False
        sp = min(live, key=lambda s: pt.distance_to(s.pos - V(0, 48)))
        if pt.distance_to(sp.pos - V(0, 48)) > 68:
            return False
        if g.pos.distance_to(sp.pos) > 405 or g.pet.distance_to(sp.pos) > 310:
            g.msg('Chegue mais perto')
            return True
        if g.t - g.hit < g.move.duration and g.active:
            return True
        if self.selected is sp:
            g.default_attack()
            return True
        self.focus(g, sp)
        g.default_attack()
        return True

    def cycle_target(self, g) -> bool:
        if g.attempt or g.caught or not g.life:
            return False
        # Build ordered list of live candidate targets near player
        cands: list[tuple[str, object, float]] = []
        primary_hp = self.saved[2] if (self.selected and self.saved) else g.hp
        primary_pos = self.saved[1] if (self.selected and self.saved) else g.foe
        if (not g.herd.selected) and primary_hp > 0:
            cands.append(('primary', None, primary_pos.distance_to(g.pos)))
        for sp in self.spawns:
            if sp.alive:
                cands.append(('spawn', sp, sp.pos.distance_to(g.pos)))
        if not cands:
            return False
        cands.sort(key=lambda item: item[2])
        cur_id = ('spawn', self.selected) if self.selected else ('primary', None)
        ids = [(k, obj) for k, obj, _ in cands]
        idx = ids.index(cur_id) if cur_id in ids else -1
        kind, obj = ids[(idx + 1) % len(ids)]
        if kind == 'spawn':
            self.focus(g, obj)
            sh = ' (Shiny)' if obj.shiny else ''
            g.msg(f'Alvo: {obj.species.capitalize()}{sh} Nv. {obj.level}')
        else:
            self.release(g, mark_defeated=False)
            g.msg(f'Alvo: Stantler Nv. {g.primary_level}')
        return True

    def step(self, g, dt: float, allowed):
        for sp in self.spawns:
            if not sp.alive:
                if sp.respawn_at is not None and g.t >= sp.respawn_at:
                    sp.spawn(self.rng, g.t)
                continue
            if sp is self.selected:
                # Active spawn is driven by g.ai in game.py; sync back hp/pos
                sp.hp = g.hp
                continue
            if g.sleeping(sp.actor):
                sp.actor.walking = False
                sp.actor.react(dt, False, sp.hp / sp.max_hp)
                continue
            sp.actor.walking = False
            if g.t >= sp.wait and sp.route:
                dest = sp.route[sp.waypoint]
                if not sp.actor.move(sp.pos, dest - sp.pos, dt, allowed, max(0.0, sp.pos.distance_to(dest))) or sp.pos.distance_to(dest) < 1.0:
                    sp.waypoint = (sp.waypoint + 1) % len(sp.route)
                    if sp.waypoint == 0:
                        sp.wait = g.t + 4.5
            sp.actor.react(dt, False, sp.hp / sp.max_hp)

        # Open-world respawn for primary Stantler (only outside legacy test mode)
        if (not g.legacy) and getattr(g, 'primary_respawn_at', None) is not None and g.t >= g.primary_respawn_at:
            self.respawn_primary(g)

    def respawn_primary(self, g):
        traits = roll_wild_traits(self.rng, (14, 18), shiny_chance=0.05)
        from vale.gameplay.wildlife import Wildlife
        if self.selected is not None and self.saved is not None:
            saved = list(self.saved)
            saved[0] = Motion(RIGS['stantler'], 3, seed=47)
            saved[1] = g.initial_route[-1].copy()
            saved[2] = 100
            saved[3] = Wildlife(saved[1])
            saved[4] = g.initial_route.copy()
            saved[5] = 0
            saved[6] = g.t + 1.5
            saved[7] = traits['level']
            saved[8] = 100
            saved[9] = traits
            self.saved = tuple(saved)
        else:
            g.foe = g.initial_route[-1].copy()
            g.wild = Motion(RIGS['stantler'], 3, seed=47)
            g.hp = 100
            g.ai = Wildlife(g.foe)
            g.route = g.initial_route.copy()
            g.waypoint = 0
            g.wait = g.t + 1.5
            g.primary_level = traits['level']
            g.primary_max_hp = 100
            g.primary_traits = traits
            g.caught = False
            g.active = False
            g.pending = 0
            g.counter = False
        g.primary_respawn_at = None

    def reset_all(self, g):
        self.selected = None
        self.saved = None
        for sp in self.spawns:
            sp.spawn(self.rng, g.t)
        g.primary_respawn_at = None

    def visible(self):
        for sp in self.spawns:
            if sp.alive and sp is not self.selected:
                yield sp.actor, sp.pos, sp
