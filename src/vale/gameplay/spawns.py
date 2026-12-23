"""Multi-enemy wild spawn manager with targeting ('T' or click) and automatic respawn."""
from random import Random
from time import time
from types import SimpleNamespace
from pygame import Vector2 as V
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.gameplay.pokemon import SHINY_WILD, roll_wild_traits
from vale.gameplay.wildlife import Wildlife
from vale.gameplay import flow, mob, roam, rules
from vale.gameplay.instinct import TEMPERS, provoke, territory


SIGHT = 620             # distância em que Kaio percebe um Shiny


class WildSpawn:
    def __init__(self, spec: dict, seed: int, rng: Random):
        self.id = spec['id']
        self.species = spec['species']
        self.level_range = tuple(spec.get('level_range', [14, 18]))
        self.route_pts = [V(*pt) for pt in spec['route']]
        self.home = self.route_pts[0].copy()
        self.temper = spec.get('temper', 'agressivo' if spec.get('aggro') else 'arisco')
        self.aggro = TEMPERS[self.temper].notice > 0
        self.respawn_delay = float(spec.get('respawn', 18.0))
        self.seed = seed
        self.alive = True
        self.respawn_at = None
        self.engaged = False    # luta fora do alvo principal, ver mob.py
        self.fight = None
        self.struck = -10
        self.dance = None       # lugar na roda do Monte Lua, ver world/moon.py
        self.away = False
        self.titan = False      # chefe do mundo online, ver net/events.py
        # Mundo online (vale.net.hunt): número na lista do servidor e quem conduz.
        self.net, self.gen, self.remote = None, 0, False
        self.flags = self.held = 0
        self.samples, self.debt = [], []
        self.truth, self.mine, self.asked, self.landed = 0, -99., -9., False
        self.spawn(rng, 0.0, 0)     # um Shiny só vem de quem volta ao mapa

    def spawn(self, rng: Random, now: float = 0.0, odds: float = SHINY_WILD):
        self.traits = roll_wild_traits(rng, self.level_range, shiny_chance=odds)
        self.level = self.traits['level']
        self.shiny = self.traits['shiny']
        self.heralded = False
        self.back_at = now if odds else -9.     # aparição suave de quem volta ao mapa
        self.max_hp = rules.wild_top(self.level, self.traits['ivs']['hp'], self.shiny)
        self.hp = self.max_hp
        self.pos = self.home.copy()
        self.route = [pt.copy() for pt in self.route_pts]
        self.waypoint = 0
        self.wait = now + 1.5
        self.actor = Motion(RIGS[self.species], 1, seed=self.seed)
        self.ai = Wildlife(self.home, territory(self.temper))
        self.alive = True
        self.respawn_at = None
        self.engaged = False
        self.fight = None


class SpawnManager:
    def __init__(self, specs: list[dict], rng: Random):
        self.rng = rng
        self.spawns = [WildSpawn(spec, 90 + i, rng) for i, spec in enumerate(specs)]
        self.selected: WildSpawn | None = None
        self.saved = None

    def restore(self, g):
        if g.legacy or not g.progress.starter or not g.progress.path:
            return
        now = time()
        timers = g.progress.respawns
        for sp in self.spawns:
            remaining = min(sp.respawn_delay, timers.get(sp.id,0)-now)
            if remaining > 0:
                sp.alive=False
                sp.hp=0
                sp.respawn_at=g.t+remaining
            else:
                timers.pop(sp.id,None)
        key=g.primary_spec["id"]
        remaining=min(18,timers.get(key,0)-now)
        if remaining > 0:
            g.hp=0
            g.primary_respawn_at=g.t+remaining
        else:
            timers.pop(key,None)

    def defer_primary(self,g):
        g.primary_respawn_at=g.t+18
        if not g.legacy and g.progress.starter:
            g.progress.respawns[g.primary_spec["id"]]=time()+18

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
            old = self.selected
            self._sync_selected_back(g)
            if g.tactical and g.active and old.alive:
                # Trocar de alvo não tira o anterior da luta.
                mob.store(g, old)
                old.engaged = True
                mob.move_status(g, 'foe', old)
        elif self.selected is None:
            self._save_primary(g)
        if self.selected is not sp:
            g.counter = False
            g.telegraphs, g.foe_blows, g.foe_jab = [], [], 0
            g.statuses.clear('foe')
            if g.tactical and sp.engaged:
                mob.load(g, sp)
                mob.move_status(g, sp, 'foe')
            sp.engaged = False
            sp.fight = None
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

    def bury(self, g, sp):
        """Tira o derrotado ou capturado do mapa e agenda a volta."""
        sp.alive = sp.engaged = False
        sp.hp = 0
        sp.fight = None
        if getattr(sp, "fished", False) or getattr(sp, "is_boss", False) or getattr(sp, "trainer", None):
            self.spawns.remove(sp)
        else:
            if g.net and g.net.hunt.shared(sp):
                return          # o servidor decide a volta
            sp.respawn_at = g.t + sp.respawn_delay
            if g.progress.starter:
                g.progress.respawns[sp.id] = time() + sp.respawn_delay

    def release(self, g, mark_defeated: bool = False):
        sp = self.selected
        if sp is None:
            return
        if mark_defeated:
            self.bury(g, sp)
        else:
            self._sync_selected_back(g)
        self.selected = None
        g.target_locked = False
        if self.saved is not None:
            (
                g.wild, g.foe, g.hp, g.ai, g.route, g.waypoint, g.wait,
                g.primary_level, g.primary_max_hp, g.primary_traits,
            ) = self.saved
            self.saved = None
        g.active = False
        g.pending = 0
        g.counter = False
        g.foe_blows = []
        g.hit = g.pulse = -10
        g.impact_position = None

    def challenge(self, g, pt) -> bool:
        if g.attempt or g.caught or not g.life:
            return False
        from vale.world.east import inside
        if self.saved is not None and not g.duel and self.primary_state(g)[0]:
            actor, pos = self.saved[:2]
            if inside(pos)==inside(g.pos) and actor.rig.contains(pos,pt):
                if g.active and not flow.ready(g):
                    return True
                self.release(g)
                g.default_attack()
                return True
        live = [sp for sp in self.spawns if sp.alive and (not g.duel or sp in g.duel.foes) and inside(sp.pos)==inside(g.pos) and sp.actor.rig.contains(sp.pos,pt)]
        if not live:
            return False
        sp = min(live, key=lambda s: pt.distance_to(s.pos - V(0, 48)))
        if inside(g.pet)!=inside(sp.pos) or g.pos.distance_to(sp.pos) > 405 or g.pet.distance_to(sp.pos) > 310:
            g.msg('Chegue mais perto')
            return True
        if not flow.ready(g) and g.active:
            return True
        if self.selected is sp:
            g.default_attack()
            return True
        self.focus(g, sp)
        g.default_attack()
        return True

    def command(self, g, pt) -> bool:
        """Botão direito em um selvagem: o parceiro larga o posto e ataca esse alvo."""
        sp = min((q for q in self.targets(g, 480, 99) if self._under(g, q, pt)), key=lambda q: q['pos'].distance_to(pt), default=None)
        if sp is None:
            return False
        g.goal = None
        if not sp['selected']:
            self.lock(g, sp, announce=False)
        g.target_locked = True
        g.charge = self.selected if not g.active else None       # ele corre até o alvo e ataca, ver flow.assault
        return True

    @staticmethod
    def _under(g, entry, pt):
        actor = entry['obj'].actor if entry['obj'] else (g.wild if entry['selected'] else g.spawns.saved[0])
        return actor.rig.contains(entry['pos'], pt)

    def primary_state(self, g):
        """(alive, pos, hp, level, max_hp, shiny) of the primary trail encounter."""
        if self.selected is not None and self.saved is not None:
            pos, hp, lv, mx, traits = self.saved[1], self.saved[2], self.saved[7], self.saved[8], self.saved[9]
            caught = False
        else:
            pos, hp, lv, mx, traits = g.foe, g.hp, g.primary_level, g.primary_max_hp, g.primary_traits
            caught = g.caught
        alive = hp > 0 and not caught and getattr(g, 'primary_respawn_at', None) is None and not g.herd.selected
        return alive, pos, hp, lv, mx, bool(traits.get('shiny')) if isinstance(traits, dict) else False

    def targets(self, g, radius: float = 640.0, limit: int = 5) -> list[dict]:
        """Battle List entries (nearest first): wild Pokémon around Kaio that can be locked."""
        out = []
        alive, pos, hp, lv, mx, shiny = self.primary_state(g)
        if alive and not g.duel:
            out.append({'kind': 'primary', 'obj': None, 'species': g.primary_spec['species'], 'level': lv, 'hp': hp,
                        'max_hp': mx, 'shiny': shiny, 'pos': pos, 'dist': pos.distance_to(g.pos),
                        'selected': self.selected is None, 'aggro': g.primary_spec['aggro'], 'boss': False})
        for sp in self.spawns:
            spos = g.foe if sp is self.selected else sp.pos
            if sp is not self.selected and spos.distance_squared_to(g.pos) > radius ** 2:
                continue            # longe: nem vale a pena olhar o lugar
            if not sp.alive or g.duel and sp not in g.duel.foes:
                continue
            cur = g.hp if sp is self.selected else sp.hp
            out.append({'kind': 'spawn', 'obj': sp, 'species': sp.species, 'level': sp.level, 'hp': cur,
                        'max_hp': sp.max_hp, 'shiny': sp.shiny, 'pos': spos, 'dist': spos.distance_to(g.pos),
                        'selected': sp is self.selected, 'aggro': sp.aggro, 'engaged': sp.engaged or bool(sp.remote and sp.flags & 2),
                        'boss': bool(getattr(sp, 'is_boss', False))})
        from vale.world.east import inside
        here = inside(g.pos)
        out = [e for e in out if inside(e['pos']) == here and (e['dist'] <= radius or (e['selected'] and g.active))]
        out.sort(key=lambda e: e['dist'])
        return out[:limit]

    def lock(self, g, entry: dict, announce: bool = True) -> bool:
        if g.attempt or not g.life:
            return False
        if entry['kind'] == 'spawn':
            if self.selected is not entry['obj']:
                self.focus(g, entry['obj'])
        elif self.selected is not None:
            self.release(g, mark_defeated=False)
        g.target_locked = True
        g.audio("lock")
        if announce:
            sh = ' (Shiny)' if entry['shiny'] else ''
            g.msg(f"Alvo travado: {entry['species'].capitalize()}{sh} Nv. {entry['level']}")
        return True

    def cycle_target(self, g) -> bool:
        if g.attempt or g.caught or not g.life:
            return False
        cands = self.targets(g, limit=99)
        if not cands:
            return False
        idx = next((i for i, e in enumerate(cands) if e['selected']), -1)
        entry = cands[(idx + 1) % len(cands)]
        self.lock(g, entry, announce=False)
        g.target_locked = True
        sh = ' (Shiny)' if entry['shiny'] else ''
        g.msg(f"Alvo: {entry['species'].capitalize()}{sh} Nv. {entry['level']}")
        return True

    def patrol(self, g, dt, allowed, now):
        for sp in list(self.spawns):
            if not sp.alive:
                if sp.respawn_at is not None and now >= sp.respawn_at:
                    g.progress.respawns.pop(sp.id, None)
                    sp.spawn(self.rng, now)
                continue
            if getattr(sp, 'guest', False):     # parceiro de outro jogador, ver net/versus.py
                continue
            if sp.remote:
                g.net.hunt.follow(g, sp, dt)
                continue
            if sp is self.selected:
                # Active spawn is driven by g.ai in game.py; sync back hp/pos
                sp.hp = g.hp
                continue
            if sp.pos.distance_squared_to(g.pos)>1100**2:
                continue
            if mob.drive(g, sp, dt, allowed):
                continue
            if g.sleeping(sp.actor):
                sp.actor.walking = False
                sp.actor.react(dt, False, sp.hp / sp.max_hp)
                continue
            sp.actor.walking = False
            if sp.dance is None and roam.active(g, sp.pos):
                sp.wait = roam.step(g, sp.ai, sp.actor, sp.pos, dt, allowed, sp.wait, sp.route, sp.id)
            elif sp.dance is None and now >= sp.wait and sp.route:
                dest = sp.route[sp.waypoint]
                if not sp.actor.move(sp.pos, dest - sp.pos, dt, allowed, max(0.0, sp.pos.distance_to(dest))) or sp.pos.distance_to(dest) < 1.0:
                    sp.waypoint = (sp.waypoint + 1) % len(sp.route)
                    if sp.waypoint == 0:
                        sp.wait = now + 4.5
            sp.actor.react(dt, False, sp.hp / sp.max_hp)

    def herald(self, g):
        """Avisa uma vez quando um Shiny entra na vista de Kaio."""
        for q in self.targets(g, SIGHT, 99) if not g.room and not g.duel else ():
            if not q['shiny']:
                continue
            sp, traits = q['obj'], self.saved[9] if self.saved else g.primary_traits
            if not (sp.heralded if sp else getattr(g, 'heralded', None) is traits):
                if sp:
                    sp.heralded = True
                else:
                    g.heralded = traits
                g.audio('won')
                g.popup(q['pos'] - V(0, 96), 'SHINY!', 'ffe680', 28, 2.4)
                g.msg(f"Um {q['species'].capitalize()} Shiny apareceu! Ele é forte e difícil de capturar.")

    def step(self, g, dt: float, allowed):
        self.patrol(g, dt, allowed, g.t)
        if g.tactical:
            self.herald(g)
        if g.tactical:
            mob.spread(g, allowed)
            if not g.active:
                mob.follow(g)
        provoke(g, self)
        # Open-world respawn for primary Stantler (only outside legacy test mode)
        if (not g.legacy) and getattr(g, 'primary_respawn_at', None) is not None and g.t >= g.primary_respawn_at:
            self.respawn_primary(g)

    def respawn_primary(self, g):
        g.progress.respawns.pop(g.primary_spec["id"], None)
        traits = roll_wild_traits(self.rng, g.primary_spec["level_range"])
        top = round(100 * (rules.SHINY_BULK if traits["shiny"] else 1))
        if self.selected is not None and self.saved is not None:
            saved = list(self.saved)
            saved[0] = Motion(RIGS[g.primary_spec['species']], 3, seed=47)
            saved[1] = g.initial_route[-1].copy()
            saved[2] = top
            saved[3] = g.primary_ai(saved[1])
            saved[4] = g.initial_route.copy()
            saved[5] = 0
            saved[6] = g.t + 1.5
            saved[7] = traits['level']
            saved[8] = top
            saved[9] = traits
            self.saved = tuple(saved)
        else:
            g.foe = g.initial_route[-1].copy()
            g.wild = Motion(RIGS[g.primary_spec['species']], 3, seed=47)
            g.hp = 100
            g.ai = g.primary_ai(g.foe)
            g.route = g.initial_route.copy()
            g.waypoint = 0
            g.wait = g.t + 1.5
            g.primary_level = traits['level']
            g.primary_max_hp = top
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
            sp.spawn(self.rng, g.t, 0)
        g.primary_respawn_at = None

    def visible(self, g, reach=None):
        """Selvagens a desenhar. `reach` descarta quem está longe de Kaio: o mapa tem centenas."""
        if reach:
            x, y = g.pos
            for one in self.visible(g):
                if abs(one[1].x - x) < reach and abs(one[1].y - y) < reach:
                    yield one
            return
        # Locking a second target must not erase the first one from the clearing.
        if self.saved is not None:
            alive, pos, hp, level, maximum, shiny = self.primary_state(g)
            if alive:
                actor = self.saved[0]
                yield actor, pos, SimpleNamespace(
                    actor=actor, species=g.primary_spec["species"], hp=hp,
                    level=level, max_hp=maximum, shiny=shiny,
                )
        for sp in self.spawns:
            if sp.alive and sp is not self.selected:
                yield sp.actor, sp.pos, sp
