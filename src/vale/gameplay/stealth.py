"""Etapa 3: Caçada Tática, Furtividade, Iscas de Terreno, Armadilhas & Rastreamento.

- Furtividade (`Ctrl dir.` / botão HUD): Kaio agacha (0,58× vel.), reduz drasticamente o anel de
  ruído e pode se aproximar de Pokémon ariscos sem assustá-los.
- Alerta visual (`?` desconfiado / `!` alertado): espécies ariscas (e Shinys) fogem se você
  correr para cima delas sem furtividade!
- Captura Furtiva / Back-Strike (`E`): em furtividade (ou contra alvo distraído/preso), lança
  Pokébola direto em selvagem vivo com bônus de +35% pelas costas (sem precisar nocautear!).
- Iscas e Armadilhas (`Shift dir.` / clique no HUD):
  - Isca de Fruta (usa Fruta da mochila): atrai e distrai selvagens próximos para comerem.
  - Rede Elétrica: prende o selvagem no lugar (paralisa/atordoa 5s) impedindo fuga.
  - Bomba Sonífera: nuvem sonífera em área (sono 6s).
- Rastreamento de Pegadas (`/` / botão HUD): revela rastro elemental luminoso levando a uma
  presa rara, Alfa ou Shiny escondida na região.
"""
from dataclasses import dataclass, field
from math import atan2, cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.forest import C
from vale.gameplay.synchro import ELEMENT_HEX

STEALTH_SPEED_MULT = 0.58
NOISE_CROUCH = 58.0
NOISE_WALK = 148.0
NOISE_SPRINT = 235.0
BACKSTRIKE_RANGE = 220.0
BACKSTRIKE_BONUS = 0.35
DISTRACTED_BONUS = 0.28
TRAPPED_BONUS = 0.32

LURE_ATTRACT_RADIUS = 245.0
LURE_EAT_RADIUS = 38.0
LURE_TTL = 18.0

NET_TRIGGER_RADIUS = 46.0
NET_TTL = 26.0
NET_HOLD_SECS = 5.0

SMOKE_RADIUS = 112.0
SMOKE_SLEEP_SECS = 6.0
SMOKE_TTL = 2.4

SKITTISH_SPECIES = frozenset({
    'pikachu', 'eevee', 'abra', 'kadabra', 'vulpix', 'meowth', 'jigglypuff',
    'clefairy', 'ponyta', 'dratini', 'chansey', 'pidgey', 'spearow', 'psyduck',
    'horsea', 'staryu', 'magikarp', 'oddish', 'bellsprout', 'caterpie', 'weedle',
    'rattata', 'nidoran_f', 'nidoran_m', 'poliwag', 'tentacool', 'seel',
})

RARE_PREY_POOL = (
    ('eevee', 18), ('pikachu', 20), ('dratini', 22), ('abra', 19),
    ('vulpix', 20), ('growlithe', 21), ('scyther', 24), ('electabuzz', 25),
    ('magmar', 25), ('lapras', 26), ('snorlax', 28),
)

TOOLS = (
    ('berry', 'Isca Fruta', 'ff7a90', 'Atrai e distrai selvagens'),
    ('net', 'Rede Elét.', 'ffe45c', 'Prende e paralisa 5s'),
    ('smoke', 'Bomba Sono', 'c973ff', 'Adormece em área 6s'),
)
TOOL_IDS = tuple(t[0] for t in TOOLS)
TRAP_PRICES = {'net': 250, 'smoke': 320}


@dataclass
class FieldLure:
    pos: V
    born: float
    ttl: float = LURE_TTL
    bites: int = 0
    max_bites: int = 3


@dataclass
class FieldTrap:
    kind: str           # 'net' | 'smoke'
    pos: V
    born: float
    ttl: float
    triggered: bool = False
    trigger_at: float = 0.0
    radius: float = NET_TRIGGER_RADIUS


@dataclass
class TrackTrail:
    points: list[V]
    target_pos: V
    species: str
    element: str
    shiny: bool
    is_alpha: bool
    born: float
    ttl: float = 48.0
    revealed: bool = False
    spawn_ref: object = None


class StealthHunt:
    """Controlador da Etapa 3: Furtividade, Iscas, Armadilhas e Rastreamento."""

    def __init__(self):
        self.crouching: bool = False
        self.tool_idx: int = 0
        self.lures: list[FieldLure] = []
        self.traps: list[FieldTrap] = []
        self.trail: TrackTrail | None = None
        # Estados leves por id(spawn) para não sujar a estrutura de WildSpawn
        self.alerts: dict[int, float] = {}        # 0.0 .. 1.2
        self.flee_until: dict[int, float] = {}    # timestamp até quando foge
        self.trapped_until: dict[int, float] = {} # timestamp preso na Rede Elétrica
        self.slept_until: dict[int, float] = {}   # timestamp dormindo pela Bomba Sonífera
        self.distracted_by: dict[int, float] = {} # timestamp comendo isca
        self.backstrike_bonus: float = 0.0        # bônus temporário consumido no próximo throw()
        self.backstrike_label: str = ''
        self.last_track_at: float = -30.0
        self.backstrikes: int = 0

    # ---- inventário de armadilhas ------------------------------------------

    def _trap_bag(self, g) -> dict[str, int]:
        bag = getattr(g.progress, 'traps', None)
        if not isinstance(bag, dict):
            bag = {'net': 2, 'smoke': 2}
            g.progress.traps = bag
        bag.setdefault('net', 2)
        bag.setdefault('smoke', 2)
        return bag

    def tool_id(self) -> str:
        return TOOL_IDS[self.tool_idx % len(TOOL_IDS)]

    def tool_count(self, g, tid: str) -> int:
        if tid == 'berry':
            from vale.gameplay.economy import BERRY_IDX
            return int(g.progress.pack[BERRY_IDX])
        return max(0, int(self._trap_bag(g).get(tid, 0)))

    def cycle_tool(self, g) -> str:
        self.tool_idx = (self.tool_idx + 1) % len(TOOLS)
        tid, name, _, desc = TOOLS[self.tool_idx]
        cnt = self.tool_count(g, tid)
        g.msg(f'Ferramenta de Caça: {name} ({cnt}) • {desc}')
        g.audio('tick')
        return tid

    # ---- agachar / furtividade ---------------------------------------------

    def toggle_crouch(self, g) -> bool:
        if getattr(g, 'legacy', False) or g.area or g.room or g.field.busy or g.field.mode:
            self.crouching = False
            return False
        if getattr(g, 'synchro', None) and g.synchro.active:
            g.msg('Saia do Modo Synchro para agachar com Kaio.')
            g.audio('dismiss')
            return False
        self.crouching = not self.crouching
        if self.crouching:
            g.msg('Modo Furtivo ativo • Ruído reduzido • E perto de selvagem = Captura Furtiva!')
            g.audio('tick')
        else:
            g.msg('Modo Furtivo desativado.')
            g.audio('tick')
        return self.crouching

    def noise_radius(self, g) -> float:
        if self.crouching:
            return NOISE_CROUCH
        if getattr(g, 'sprint', False) and g.hero.walking:
            return NOISE_SPRINT
        return NOISE_WALK if g.hero.walking else NOISE_CROUCH * 1.15

    def speed_mult(self) -> float:
        return STEALTH_SPEED_MULT if self.crouching else 1.0

    # ---- arremessar isca ou armadilha --------------------------------------

    def _throw_pos(self, g, dist: float = 92.0) -> V:
        from vale.game import walkable
        base = g.pos
        # Mira pelo cursor se estiver dentro da área de jogo, senão direção do Kaio
        cur = V(getattr(g, 'cursor', V(-1, -1)))
        if cur.x >= 0 and cur.y >= 0:
            wcur = g.cam + g.pointer
            d = wcur - base
        else:
            d = V(1, 0)
        if d.length_squared() < 16.0:
            d = V(1, 0)
        d = d.normalize()
        for frac in (1.0, 0.72, 0.45):
            cand = base + d * (dist * frac)
            if walkable(cand):
                return cand
        return base.copy()

    def use_tool(self, g, tool_id: str | None = None, target_pos: V | None = None) -> bool:
        if getattr(g, 'legacy', False) or g.area or g.room or g.paused or g.attempt:
            return False
        tid = tool_id or self.tool_id()
        if self.tool_count(g, tid) <= 0:
            name = dict((t[0], t[1]) for t in TOOLS).get(tid, tid)
            g.msg(f'Sem {name}! Compre no Poké Mart ou troque a ferramenta.')
            g.audio('dismiss')
            return False

        pos = V(target_pos) if target_pos is not None else self._throw_pos(g)

        if tid == 'berry':
            from vale.gameplay.economy import BERRY_IDX
            g.progress.pack[BERRY_IDX] -= 1
            g.progress.save()
            self.lures.append(FieldLure(pos=pos, born=g.t))
            g.popup(pos + V(0, -28), 'ISCA DE FRUTA!', 'ff7a90', 17, 1.0)
            g.msg('Isca de Fruta lançada! Selvagens próximos serão atraídos.')
            g.audio('toss')
            return True

        bag = self._trap_bag(g)
        bag[tid] = max(0, bag.get(tid, 0) - 1)
        g.progress.save()

        if tid == 'net':
            self.traps.append(FieldTrap('net', pos=pos, born=g.t, ttl=NET_TTL, radius=NET_TRIGGER_RADIUS))
            g.popup(pos + V(0, -28), 'REDE ELÉTRICA ARMADA', 'ffe45c', 17, 1.05)
            g.msg('Rede Elétrica armada no chão!')
            g.audio('lock')
            return True

        if tid == 'smoke':
            trap = FieldTrap('smoke', pos=pos, born=g.t, ttl=SMOKE_TTL, triggered=True, trigger_at=g.t, radius=SMOKE_RADIUS)
            self.traps.append(trap)
            slept = self._detonate_smoke(g, pos)
            if g.effects:
                from vale.engine import juice
                juice.on_impact(g, pos, 'poison', power=70, crit=False, strong=False)
            g.popup(pos + V(0, -34), f'BOMBA SONÍFERA! ({slept})', 'c973ff', 19, 1.2)
            g.msg(f'Bomba Sonífera detonada! {slept} selvagem(ns) adormecido(s).')
            g.audio('hypnosis')
            return True

        return False

    def _detonate_smoke(self, g, center: V) -> int:
        count = 0
        for sp in getattr(g.spawns, 'spawns', ()):
            if not sp.alive or getattr(sp, 'titan', False):
                continue
            if sp.pos.distance_to(center) <= SMOKE_RADIUS:
                sid = id(sp)
                self.slept_until[sid] = max(self.slept_until.get(sid, 0.0), g.t + SMOKE_SLEEP_SECS)
                self.flee_until.pop(sid, None)
                self.alerts[sid] = 0.0
                if sp is g.spawns.selected:
                    g.inflict('sleep', SMOKE_SLEEP_SECS, 'Bomba Sonífera')
                g.popup(sp.pos + V(0, -sp.actor.rig.tag - 18), 'ZZZ... DORMIU!', 'c973ff', 17, 1.1)
                count += 1
        return count

    # ---- rastreamento de pegadas / presa rara ------------------------------

    def start_tracking(self, g) -> bool:
        if getattr(g, 'legacy', False) or g.area or g.room or g.duel or g.paused:
            return False
        from vale.game import walkable
        from vale.gameplay.spawns import WildSpawn
        from vale.gameplay.pokemon import roll_wild_traits

        # 1. Procura primeiro uma Anomalia, Shiny ou Alfa vivo na região (prioridade: Anomalia > Shiny > Alfa > Arisco)
        cands = []
        for sp in getattr(g.spawns, 'spawns', ()):
            if not sp.alive or getattr(sp, 'titan', False):
                continue
            d = sp.pos.distance_to(g.pos)
            has_var = bool(getattr(sp, 'variant', None))
            if 90.0 <= d <= 900.0 and (has_var or sp.shiny or getattr(sp, 'is_boss', False) or sp.species in SKITTISH_SPECIES):
                cands.append((not has_var, not sp.shiny, not getattr(sp, 'is_boss', False), d, sp))
        chosen = min(cands, key=lambda r: r[:4])[4] if cands else None

        # 2. Se não houver presa especial próxima, 30% de chance de abrir Fenda Anômala ou criar presa rara escondida
        if chosen is None and g.roll.random() < 0.30:
            from vale.gameplay import anomalies
            chosen = anomalies.spawn_anomaly_rift(g)
        elif chosen is None:
            sp_name, base_lv = g.roll.choice(RARE_PREY_POOL)
            lv = max(base_lv, min(42, g.progress.level + g.roll.randint(-2, 3)))
            dest = None
            for ang in (25, -35, 145, -145, 75, -75, 0, 180):
                cand = g.pos + V(280, 0).rotate(ang)
                if walkable(cand):
                    dest = cand
                    break
            if dest is None:
                dest = g.pos + V(180, 0)
            is_shiny = g.roll.random() < 0.25
            spec = {
                'id': f'tracked_{int(g.t * 10)}_{sp_name}',
                'species': sp_name,
                'level_range': [lv, lv],
                'aggro': False,
                'route': [[dest.x, dest.y]],
            }
            ws = WildSpawn(spec, int(g.t * 100) + 19, g.roll)
            ws.pos = dest.copy()
            ws.shiny = is_shiny
            ws.traits = roll_wild_traits(g.roll, [lv, lv], shiny_chance=1.0 if is_shiny else 0.0)
            ws.level = lv
            ws.max_hp = ws.hp = round(100 * (1.25 if is_shiny else 1.0))
            ws.is_boss = not is_shiny and (g.roll.random() < 0.35)
            g.spawns.spawns.append(ws)
            chosen = ws

        # Constrói trilha curva de pegadas do Kaio até a presa
        p0 = g.pos.copy()
        p2 = chosen.pos.copy()
        perp = (p2 - p0).rotate(90)
        if perp.length_squared() > 1:
            perp = perp.normalize() * 44.0
        mid = (p0 + p2) * 0.5 + perp
        pts = []
        steps = max(7, min(16, int(p0.distance_to(p2) // 28)))
        for j in range(1, steps):
            u = j / steps
            q = p0 * ((1 - u) ** 2) + mid * (2 * (1 - u) * u) + p2 * (u ** 2)
            pts.append(q)

        elem = (get_catalog().body(chosen.species).get('types') or ('normal',))[0]
        self.trail = TrackTrail(
            points=pts,
            target_pos=chosen.pos.copy(),
            species=chosen.species,
            element=elem,
            shiny=bool(chosen.shiny),
            is_alpha=bool(getattr(chosen, 'is_boss', False)),
            born=g.t,
            spawn_ref=chosen,
        )
        self.last_track_at = g.t
        tag = 'Shiny ' if chosen.shiny else ('Alfa ' if getattr(chosen, 'is_boss', False) else 'Raro ')
        g.popup(g.pos + V(0, -76), f'RASTRO: {tag}{chosen.species.upper()}!', ELEMENT_HEX.get(elem, '7ef3ff'), 19, 1.3)
        g.msg(f'Pegadas elementais detectadas! Siga o rastro até {tag}{chosen.species.capitalize()} (agache para não assustar!).')
        g.audio('lock')
        return True

    # ---- captura furtiva / back-strike -------------------------------------

    def try_stealth_capture(self, g) -> bool:
        """Tenta capturar um selvagem vivo diretamente em furtividade / distraído / preso."""
        if getattr(g, 'legacy', False) or g.area or g.room or g.duel or g.attempt or g.life <= 0:
            return False

        # Encontra selvagem vivo mais próximo elegível para captura tática
        best = None
        best_dist = BACKSTRIKE_RANGE + 1.0
        for sp in getattr(g.spawns, 'spawns', ()):
            if not sp.alive or getattr(sp, 'titan', False) or getattr(sp, 'guest', False):
                continue
            d = sp.pos.distance_to(g.pos)
            if d > BACKSTRIKE_RANGE:
                continue
            sid = id(sp)
            trapped = g.t < self.trapped_until.get(sid, 0.0)
            slept = g.t < self.slept_until.get(sid, 0.0)
            distracted = g.t < self.distracted_by.get(sid, 0.0)
            alert = self.alerts.get(sid, 0.0)
            # Elegível se: agachado e alvo não alertado, OU alvo preso/dormindo/distraído
            if (self.crouching and alert < 0.85) or trapped or slept or distracted:
                if d < best_dist:
                    best_dist = d
                    best = (sp, trapped, slept, distracted)

        if best is None:
            return False

        sp, trapped, slept, distracted = best
        ball = g.progress.selected_ball
        if g.progress.ball_count(ball) <= 0:
            avail = g.progress.available_balls()
            if not avail:
                g.msg('Sem Pokébolas! Compre no Poké Mart.')
                g.audio('dismiss')
                return True
            ball = avail[0]
            g.progress.select_ball(ball)

        # Trava no alvo e calcula bônus de Captura Furtiva / Back-Strike
        if g.spawns.selected is not sp:
            g.spawns.focus(g, sp)
        g.target_locked = True
        g.foe = sp.pos.copy()

        # Verifica se Kaio está atrás do selvagem (Back-Strike!) ou se alvo está distraído/preso
        facing_vec = V(0, 1)
        f_idx = getattr(sp.actor, 'facing', 2)
        facing_vec = {0: V(0, -1), 1: V(1, 0), 2: V(0, 1), 3: V(-1, 0)}.get(f_idx, V(0, 1))
        to_kaio = (g.pos - sp.pos)
        is_back = to_kaio.length_squared() > 1 and to_kaio.normalize().dot(facing_vec) < -0.15

        if trapped:
            bonus, lbl, col = TRAPPED_BONUS, 'PRESO NA REDE! +32%', 'ffe45c'
        elif slept:
            bonus, lbl, col = TRAPPED_BONUS, 'SONO PROFUNDO! +32%', 'c973ff'
        elif distracted:
            bonus, lbl, col = DISTRACTED_BONUS, 'DISTRAÍDO PELA ISCA! +28%', 'ff7a90'
        elif is_back:
            bonus, lbl, col = BACKSTRIKE_BONUS, 'BACK-STRIKE! +35%', '6ef5a4'
        else:
            bonus, lbl, col = 0.24, 'CAPTURA FURTIVA! +24%', '6ef5a4'

        self.backstrike_bonus = bonus
        self.backstrike_label = lbl
        self.backstrikes += 1
        g.popup(sp.pos + V(0, -sp.actor.rig.tag - 30), lbl, col, 20, 1.35)
        g.throw(ball)
        return True

    def consume_capture_bonus(self) -> float:
        b = self.backstrike_bonus
        self.backstrike_bonus = 0.0
        self.backstrike_label = ''
        return b

    # ---- simulação por quadro ----------------------------------------------

    def step(self, g, dt: float, walkable_fn):
        if getattr(g, 'legacy', False) or g.area or g.room:
            return
        now = g.t

        # 1. Limpa iscas e armadilhas expiradas
        self.lures = [lr for lr in self.lures if now - lr.born < lr.ttl and lr.bites < lr.max_bites]
        self.traps = [
            tr for tr in self.traps
            if (not tr.triggered and now - tr.born < tr.ttl)
            or (tr.triggered and now - tr.trigger_at < (1.6 if tr.kind == 'net' else tr.ttl))
        ]

        # 2. Atualiza rastro de pegadas
        if self.trail is not None:
            tr = self.trail
            sp = tr.spawn_ref
            if now - tr.born > tr.ttl or (sp is not None and not sp.alive):
                self.trail = None
            else:
                if sp is not None:
                    tr.target_pos = sp.pos.copy()
                if not tr.revealed and g.pos.distance_to(tr.target_pos) < 155.0:
                    tr.revealed = True
                    g.popup(tr.target_pos + V(0, -86), f'PRESA ENCONTRADA: {tr.species.upper()}!', 'ffe066', 21, 1.6)
                    g.audio('won')

        # 3. Avalia alerta, iscas, armadilhas e fuga de cada selvagem vivo próximo
        noise_r = self.noise_radius(g)
        for sp in list(getattr(g.spawns, 'spawns', ())):
            if not sp.alive or getattr(sp, 'titan', False) or getattr(sp, 'guest', False):
                continue
            dist_hero = sp.pos.distance_to(g.pos)
            if dist_hero > 620.0:
                continue
            sid = id(sp)

            # Preso em Rede Elétrica ou Dormindo pela Bomba Sonífera
            if now < self.trapped_until.get(sid, 0.0) or now < self.slept_until.get(sid, 0.0):
                sp.actor.walking = False
                self.alerts[sid] = 0.0
                continue

            # Disparo de Rede Elétrica no chão
            hit_net = False
            for tr in self.traps:
                if tr.kind == 'net' and not tr.triggered and sp.pos.distance_to(tr.pos) <= tr.radius:
                    tr.triggered = True
                    tr.trigger_at = now
                    self.trapped_until[sid] = now + NET_HOLD_SECS
                    self.flee_until.pop(sid, None)
                    self.alerts[sid] = 0.0
                    if sp is g.spawns.selected:
                        g.inflict('paralysis', NET_HOLD_SECS, 'Rede Elétrica')
                    g.popup(sp.pos + V(0, -sp.actor.rig.tag - 22), 'PRESO NA REDE! 5s', 'ffe45c', 19, 1.25)
                    g.audio('lock')
                    hit_net = True
                    break
            if hit_net:
                continue

            # Atração por Isca de Fruta no chão (sobrescreve patrulha quando fora de combate)
            if not (g.active and sp is g.spawns.selected):
                near_lure = next((lr for lr in self.lures if sp.pos.distance_to(lr.pos) <= LURE_ATTRACT_RADIUS), None)
                if near_lure is not None:
                    d_lure = sp.pos.distance_to(near_lure.pos)
                    if d_lure > LURE_EAT_RADIUS:
                        sp.actor.move(sp.pos, near_lure.pos - sp.pos, dt * 0.95, walkable_fn, d_lure - 24.0)
                    else:
                        sp.actor.walking = False
                        if now >= self.distracted_by.get(sid, 0.0):
                            near_lure.bites += 1
                        self.distracted_by[sid] = now + 2.5
                    self.alerts[sid] = max(0.0, self.alerts.get(sid, 0.0) - dt * 0.8)
                    continue

            # Cálculo de Alerta (`?` / `!`) baseado no anel de ruído do Kaio
            alert = self.alerts.get(sid, 0.0)
            if dist_hero <= noise_r:
                rate = (1.35 if getattr(g, 'sprint', False) else 0.78) * (1.25 - 0.65 * (dist_hero / max(1.0, noise_r)))
                if self.crouching:
                    rate *= 0.25
                alert = min(1.2, alert + rate * dt)
            else:
                alert = max(0.0, alert - 0.45 * dt)
            self.alerts[sid] = alert

            # Espécies ariscas (ou Shinys) alertadas fogem do Kaio se não estiverem em combate!
            is_skittish = (sp.species in SKITTISH_SPECIES) or bool(sp.shiny)
            if is_skittish and alert >= 1.0 and not (g.active and sp is g.spawns.selected):
                if now >= self.flee_until.get(sid, 0.0):
                    self.flee_until[sid] = now + 3.2
                    g.popup(sp.pos + V(0, -sp.actor.rig.tag - 22), 'ASSUSTOU! FUGINDO!', 'ff8f66', 17, 1.05)
            if now < self.flee_until.get(sid, 0.0) and not (g.active and sp is g.spawns.selected):
                away = sp.pos - g.pos
                if away.length_squared() < 1:
                    away = V(1, 0)
                moved = sp.actor.move(sp.pos, away, dt * 1.45, walkable_fn)
                if not moved:
                    for ang in (45, -45, 90, -90):
                        if sp.actor.move(sp.pos, away.rotate(ang), dt * 1.45, walkable_fn):
                            break

    # ---- renderização no mundo ---------------------------------------------

    def draw_world_ground(self, surface, g, cam: V, now: float):
        """Desenha anel de ruído furtivo, pegadas elementais de rastreamento, iscas e armadilhas."""
        if getattr(g, 'legacy', False) or g.area or g.room:
            return

        # 1. Anel de ruído sob o Kaio quando agachado (furtivo)
        if self.crouching:
            h = g.pos - cam
            r = round(NOISE_CROUCH)
            ry = round(r * 0.48)
            pulse = 0.5 + 0.5 * sin(now * 4.5)
            ns = pg.Surface((r * 2 + 12, ry * 2 + 12), pg.SRCALPHA)
            pg.draw.ellipse(ns, (92, 238, 172, round(24 + 14 * pulse)), (6, 6, r * 2, ry * 2))
            pg.draw.ellipse(ns, (110, 245, 180, round(135 + 45 * pulse)), (6, 6, r * 2, ry * 2), 2)
            surface.blit(ns, (round(h.x - r - 6), round(h.y - ry - 6)))

        # 2. Trilha de pegadas / partículas elementais de Rastreamento
        if self.trail is not None:
            tr = self.trail
            col = pg.Color('#' + ELEMENT_HEX.get(tr.element, '7ef3ff'))
            for idx, pt in enumerate(tr.points):
                sc = pt - cam
                wave = 0.25 + 0.75 * (0.5 + 0.5 * sin(now * 5.0 - idx * 0.6))
                r_dot = 7 if idx % 2 == 0 else 5
                ps = pg.Surface((r_dot * 4, r_dot * 3), pg.SRCALPHA)
                cx, cy = r_dot * 2, int(r_dot * 1.5)
                pg.draw.ellipse(ps, (col.r, col.g, col.b, round(120 * wave)), (cx - r_dot, cy - r_dot // 2, r_dot * 2, r_dot))
                pg.draw.ellipse(ps, (255, 255, 255, round(185 * wave)), (cx - r_dot // 2, cy - r_dot // 4, r_dot, max(2, r_dot // 2)))
                surface.blit(ps, (round(sc.x - cx), round(sc.y - cy)))
            # Anel pulsante no destino rastreado
            tsc = tr.target_pos - cam
            k = (now * 1.3) % 1.0
            rr = round(16 + 34 * k)
            ts = pg.Surface((rr * 2 + 8, rr + 8), pg.SRCALPHA)
            pg.draw.ellipse(ts, (col.r, col.g, col.b, round(210 * (1.0 - k))), (4, 4, rr * 2, rr), 2)
            surface.blit(ts, (round(tsc.x - rr - 4), round(tsc.y - rr // 2 - 4)))

        # 3. Iscas de Fruta no chão
        for lr in self.lures:
            sc = lr.pos - cam
            pulse = (now * 1.4) % 1.0
            rr = round(10 + 26 * pulse)
            ls = pg.Surface((rr * 2 + 8, rr + 8), pg.SRCALPHA)
            pg.draw.ellipse(ls, (255, 130, 155, round(155 * (1.0 - pulse))), (4, 4, rr * 2, rr), 2)
            surface.blit(ls, (round(sc.x - rr - 4), round(sc.y - rr // 2 - 4)))
            # Frutinha vermelha + folhinha verde
            pg.draw.circle(surface, C('ff5478'), (round(sc.x), round(sc.y - 4)), 6)
            pg.draw.circle(surface, C('ff9eb5'), (round(sc.x - 2), round(sc.y - 6)), 2)
            pg.draw.ellipse(surface, C('6ef07c'), (round(sc.x), round(sc.y - 12), 6, 4))

        # 4. Armadilhas no chão (Rede Elétrica / Nuvem da Bomba Sonífera)
        for tr in self.traps:
            sc = tr.pos - cam
            if tr.kind == 'net':
                r = round(tr.radius * 0.72)
                ry = round(r * 0.5)
                ns = pg.Surface((r * 2 + 12, ry * 2 + 12), pg.SRCALPHA)
                cx, cy = r + 6, ry + 6
                a = 220 if tr.triggered else 155
                pg.draw.ellipse(ns, (255, 228, 92, 48 if tr.triggered else 26), (6, 6, r * 2, ry * 2))
                pg.draw.ellipse(ns, (255, 228, 92, a), (6, 6, r * 2, ry * 2), 2)
                # Malha cruzada elétrica
                pg.draw.line(ns, (255, 240, 150, a), (cx - r + 6, cy), (cx + r - 6, cy), 1)
                pg.draw.line(ns, (255, 240, 150, a), (cx, cy - ry + 3), (cx, cy + ry - 3), 1)
                surface.blit(ns, (round(sc.x - cx), round(sc.y - cy)))
            elif tr.kind == 'smoke':
                k = max(0.0, min(1.0, (now - tr.trigger_at) / max(0.1, tr.ttl)))
                fade = 1.0 - k
                rad = round(tr.radius * (0.55 + 0.45 * k))
                ry = round(rad * 0.55)
                ss = pg.Surface((rad * 2 + 16, ry * 2 + 16), pg.SRCALPHA)
                pg.draw.ellipse(ss, (195, 115, 255, round(92 * fade)), (8, 8, rad * 2, ry * 2))
                pg.draw.ellipse(ss, (235, 185, 255, round(170 * fade)), (8, 8, rad * 2, ry * 2), 2)
                surface.blit(ss, (round(sc.x - rad - 8), round(sc.y - ry - 8)))

    def draw_world_over(self, surface, g, cam: V, now: float):
        """Desenha ícones de alerta (`?` / `!`), coração (distraído) e rede/sono sobre selvagens."""
        if getattr(g, 'legacy', False) or g.area or g.room:
            return
        from vale.ui import interface as ux

        for sp in getattr(g.spawns, 'spawns', ()):
            if not sp.alive or getattr(sp, 'titan', False):
                continue
            sc = sp.pos - cam
            if not (-60 < sc.x < surface.get_width() + 60 and -40 < sc.y < surface.get_height() + 80):
                continue
            sid = id(sp)
            top_y = round(sc.y - sp.actor.rig.tag - 22)

            if now < self.trapped_until.get(sid, 0.0):
                ux.label(surface, round(sc.x), top_y, 'PRESO', 13, 'ffe45c', 'center', True)
            elif now < self.slept_until.get(sid, 0.0):
                ux.label(surface, round(sc.x), top_y, 'ZZZ', 14, 'd89eff', 'center', True)
            elif now < self.distracted_by.get(sid, 0.0):
                ux.label(surface, round(sc.x), top_y, '♥ ISCA', 13, 'ff7a90', 'center', True)
            else:
                al = self.alerts.get(sid, 0.0)
                if al >= 1.0:
                    ux.label(surface, round(sc.x), top_y, '!', 20, 'ff5c5c', 'center', True)
                elif al >= 0.35:
                    ux.label(surface, round(sc.x), top_y, '?', 18, 'ffd866', 'center', True)


# ---- HUD da Caçada Tática (1100 × 660 lógico) -------------------------------

def hud_rects(g) -> dict[str, pg.Rect]:
    """3 primeiros botões da barra única de utilidades (y=552, abaixo do Registro)."""
    y = 552
    return {
        'stealth': pg.Rect(14, y, 62, 22),
        'tool': pg.Rect(80, y, 58, 22),
        'track': pg.Rect(142, y, 62, 22),
    }


def draw_hud(s, g):
    if getattr(g, 'legacy', False) or g.area or g.room or g.attempt or g.bag or g.hidden or not g.book_mode:
        return
    from vale.ui import interface as ux

    st = g.stealth
    rects = hud_rects(g)

    # 1. Furtividade (Agachar)
    r_st = rects['stealth']
    hov_st = r_st.collidepoint(g.cursor)
    ux.box(s, r_st.x, r_st.y, r_st.w, r_st.h, 218 if (st.crouching or hov_st) else 188)
    if st.crouching or hov_st:
        pg.draw.rect(s, C(ux.JADE if st.crouching else ux.GOLD), r_st, 1)
    ux.label(s, r_st.centerx, r_st.centery, 'Furtivo' if st.crouching else 'Agachar', 11,
             ux.JADE if st.crouching else ux.SOFT, 'center', st.crouching)

    # 2. Isca / Armadilha ativa + contador
    r_tl = rects['tool']
    hov_tl = r_tl.collidepoint(g.cursor)
    tid, tname, tcol, _ = TOOLS[st.tool_idx % len(TOOLS)]
    cnt = st.tool_count(g, tid)
    short = {'berry': 'Isca', 'net': 'Rede', 'smoke': 'Sono'}[tid]
    ux.box(s, r_tl.x, r_tl.y, r_tl.w, r_tl.h, 210 if hov_tl else 188)
    if hov_tl:
        pg.draw.rect(s, C(tcol), r_tl, 1)
    ux.label(s, r_tl.centerx, r_tl.centery, f'{short} {cnt}', 11, tcol if cnt > 0 else ux.MUTED, 'center', cnt > 0)

    # 3. Rastrear Pegadas
    r_tr = rects['track']
    active_tr = st.trail is not None
    hov_tr = r_tr.collidepoint(g.cursor)
    ux.box(s, r_tr.x, r_tr.y, r_tr.w, r_tr.h, 218 if (active_tr or hov_tr) else 188)
    if active_tr or hov_tr:
        pg.draw.rect(s, C('7ef3ff' if active_tr else ux.GOLD), r_tr, 1)
    ux.label(s, r_tr.centerx, r_tr.centery, 'Rastro!' if active_tr else 'Rastrear', 11,
             '7ef3ff' if active_tr else ux.SOFT, 'center', active_tr)
