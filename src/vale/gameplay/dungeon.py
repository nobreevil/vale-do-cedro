"""Zonas Dimensionais (Dungeons Instanciadas) com 3 salas, tempo, Chefes de 3 Fases e Baú de Recompensa.

Mecânicas do Chefe de 3 Fases:
- Fase 1 (100%–65% HP): Cone Frontal telegrafado no chão.
- Fase 2 (65%–30% HP): Invoca 2 lacaios (adds) + Anel Seguro (perigo fora do anel interno).
- Fase 3 (<30% HP): Fúria Dimensional com Faixas Paralelas + Janela de Contra-Ataque (+50% dano por 3,5s)!
"""
from dataclasses import dataclass
from math import atan2, cos, pi, sin
import pygame as pg
from pygame import Vector2 as V
from vale.gameplay import boss as boss_mod, economy, evolution, gear, tms
from vale.gameplay.spawns import WildSpawn

_DZ_SEQ = 0


@dataclass(frozen=True)
class ZoneSpec:
    id: str
    name: str
    theme: str
    color: str
    rec_lv: str
    time_limit: float
    rooms: tuple            # ((species, lv), ...) para salas 1 e 2
    boss_species: str
    boss_lv: int
    reward_coins: int
    reward_stone: str
    reward_tm: str
    reward_held: str
    desc: str


ZONES: tuple[ZoneSpec, ...] = (
    ZoneSpec(
        'abyss', 'Fenda Abissal', 'Água / Gelo', '5cc9ff', 'Nv. 18–26', 180.0,
        ((('staryu', 18), ('horsea', 19)), (('cloyster', 22), ('dewgong', 23))),
        'gyarados', 26, 900, 'water_stone', 'tm_ice_beam', 'mystic_water',
        'Correntes glaciais e Gyarados Abissal de 3 fases.',
    ),
    ZoneSpec(
        'forge', 'Forja Vulcânica', 'Fogo / Rocha', 'ff8248', 'Nv. 24–32', 180.0,
        ((('growlithe', 24), ('ponyta', 25)), (('graveler', 27), ('magmar', 28))),
        'charizard', 32, 1200, 'fire_stone', 'tm_flamethrower', 'charcoal',
        'Rochas incandescentes e Charizard Vulcânico de 3 fases.',
    ),
    ZoneSpec(
        'spire', 'Torre Espectral', 'Fantasma / Psíquico', 'c580ff', 'Nv. 28–36', 210.0,
        ((('haunter', 28), ('kadabra', 29)), (('weezing', 31), ('alakazam', 32))),
        'gengar', 36, 1500, 'darkness_stone', 'tm_shadow_ball', 'spell_tag',
        'Névoa sombria e Gengar Dimensional de 3 fases.',
    ),
)
ZONES_BY_ID = {z.id: z for z in ZONES}


@dataclass
class PhaseHazard:
    shape: str          # 'cone' | 'ring' | 'lane'
    origin: V
    angle: float        # direção do cone ou das faixas
    radius: float
    inner_radius: float
    start: float
    impact: float
    label: str
    color: str
    damage: int
    resolved: bool = False

    def hits(self, pt: V) -> bool:
        d = pt - self.origin
        dist = d.length()
        if self.shape == 'cone':
            if dist > self.radius:
                return False
            if dist < 12:
                return True
            ang = atan2(d.y, d.x)
            diff = abs((ang - self.angle + pi) % (2 * pi) - pi)
            return diff <= 0.55
        if self.shape == 'ring':
            # Anel seguro no centro (dist < inner_radius) ou longe (> radius)
            return self.inner_radius <= dist <= self.radius
        if self.shape == 'lane':
            # Duas faixas paralelas ao longo de `angle`
            ca, sa = cos(-self.angle), sin(-self.angle)
            lx = d.x * ca - d.y * sa
            ly = d.x * sa + d.y * ca
            return -self.radius <= lx <= self.radius and (abs(ly) <= 34 or abs(abs(ly) - 96) <= 28)
        return False


class DimensionalRun:
    """Instância ativa de uma Zona Dimensional (3 salas, cronômetro, chefe de 3 fases e baú)."""

    def __init__(self, g, spec: ZoneSpec):
        self.spec = spec
        self.room = 1                   # 1, 2, 3 (Chefe)
        self.started = g.t
        self.deadline = g.t + spec.time_limit
        self.origin = V(g.pos)
        self.active_spawns: list[WildSpawn] = []
        self.boss_spawn: WildSpawn | None = None
        self.boss_phase = 1             # 1, 2, 3
        self.next_hazard = g.t + 2.4
        self.hazards: list[PhaseHazard] = []
        self.vulnerable_until = 0.0
        self.completed = False
        self.failed = False
        self.reward_summary = ''
        self._spawn_room(g, 1)

    @property
    def is_vulnerable(self) -> bool:
        return self.boss_spawn is not None and self.boss_spawn.alive and self.vulnerable_until > 0

    def time_left(self, now: float) -> float:
        return max(0.0, self.deadline - now)

    def _make_spawn(self, g, species: str, level: int, pos: V, is_boss: bool = False) -> WildSpawn:
        global _DZ_SEQ
        _DZ_SEQ += 1
        spec = {
            'id': f'dz_{_DZ_SEQ}_{species}',
            'species': species,
            'level_range': [level, level],
            'route': [(pos.x, pos.y), (pos.x + 28, pos.y + 12)],
            'aggro': True,
            'respawn': 9999.0,
        }
        sp = WildSpawn(spec, 900 + (_DZ_SEQ % 95), g.roll)
        sp.dz_member = True
        sp.respawn_delay = 9999.0
        if is_boss:
            sp.is_boss = True
            sp.boss_stone = self.spec.reward_stone
            sp.boss_color = self.spec.color
            sp.max_hp = max(240, round(sp.max_hp * 2.1))
            sp.hp = sp.max_hp
        g.spawns.spawns.append(sp)
        self.active_spawns.append(sp)
        return sp

    def _spawn_room(self, g, room_num: int):
        self.room = room_num
        self.hazards.clear()
        self.boss_spawn = None
        self.boss_phase = 1
        base = V(g.pos)
        if room_num <= 2:
            pack = self.spec.rooms[room_num - 1]
            for idx, (sp_name, lv) in enumerate(pack):
                offset = V(165 + idx * 45, -36 + idx * 72)
                self._make_spawn(g, sp_name, lv, base + offset, is_boss=False)
            g.spawns.focus(g, self.active_spawns[-len(pack)])
            g.target_locked = True
            g.msg(f'{self.spec.name}   •   Sala {room_num}/3! Derrote os guardiões.')
            g.audio('open')
        else:
            b = self._make_spawn(g, self.spec.boss_species, self.spec.boss_lv, base + V(190, -10), is_boss=True)
            self.boss_spawn = b
            self.next_hazard = g.t + 2.2
            g.spawns.focus(g, b)
            g.target_locked = True
            g.popup(b.pos + V(0, -118), f'CHEFE: {b.species.upper()}!', self.spec.color, 23, 1.8)
            g.msg(f'Sala 3/3 — Chefe {b.species.capitalize()} (3 Fases)! Desvie dos avisos no chão!')
            g.audio('won')

    def _launch_phase_hazard(self, g, now: float):
        b = self.boss_spawn
        if b is None or not b.alive:
            return
        aim = g.pet - b.pos
        ang = atan2(aim.y, aim.x) if aim.length() > 1 else 0.0
        if self.boss_phase == 1:
            hz = PhaseHazard('cone', b.pos.copy(), ang, 210.0, 0.0, now, now + 1.35,
                             'CONE FRONTAL', 'ff6e48', 24)
            self.next_hazard = now + 4.4
        elif self.boss_phase == 2:
            hz = PhaseHazard('ring', b.pos.copy(), 0.0, 235.0, 92.0, now, now + 1.5,
                             'ANEL DE CHOQUE', 'ff4c65', 30)
            self.next_hazard = now + 4.8
        else:
            hz = PhaseHazard('lane', b.pos.copy(), ang, 255.0, 0.0, now, now + 1.45,
                             'FAIXAS DIMENSIONAIS', 'd58aff', 36)
            self.next_hazard = now + 5.2
        self.hazards.append(hz)
        g.audio('lock')
        g.popup(b.pos + V(0, -104), hz.label + '!', hz.color, 18, 1.1)

    def _grant_chest(self, g):
        pr = g.progress
        pr.pack[economy.COIN_IDX] += self.spec.reward_coins
        pr.add_stone(self.spec.reward_stone, 1)
        got = [f'+{self.spec.reward_coins} m', f"+1 {evolution.STONES[self.spec.reward_stone]['name']}"]
        if g.roll.random() < 0.65:
            pr.add_tm(self.spec.reward_tm, 1)
            got.append(f"+1 {tms.TMS[self.spec.reward_tm].code}")
        else:
            slot_i = gear.slots().get(self.spec.reward_held)
            if slot_i is not None:
                pr.pack[slot_i] += 1
                got.append(f"+1 {gear.name(self.spec.reward_held)}")
        pr.save()
        self.reward_summary = ' • '.join(got)
        g.popup(g.pos + V(0, -105), 'BAÚ DIMENSIONAL!', 'ffe066', 24, 2.0)
        g.msg(f'Zona Concluída! Baú: {self.reward_summary}')
        g.audio('won')

    def cleanup(self, g):
        for sp in self.active_spawns:
            if sp in g.spawns.spawns:
                g.spawns.spawns.remove(sp)
            if g.spawns.selected is sp:
                g.spawns.release(g, mark_defeated=False)
        self.active_spawns.clear()
        self.hazards.clear()

    def step(self, g, now: float):
        if self.completed or self.failed:
            return
        if now >= self.deadline:
            self.failed = True
            self.cleanup(g)
            g.msg(f'{self.spec.name}: tempo esgotado! Você voltou em segurança.')
            g.audio('dismiss')
            return

        # Atualiza transições de fase do Chefe (Sala 3)
        b = self.boss_spawn
        if b is not None and b.alive:
            cur_hp = g.hp if g.spawns.selected is b else b.hp
            ratio = cur_hp / max(1, b.max_hp)
            if self.boss_phase == 1 and ratio <= 0.65:
                self.boss_phase = 2
                g.popup(b.pos + V(0, -118), 'FASE 2 — REFORÇOS!', 'ff6e48', 22, 1.6)
                g.msg('Fase 2! O chefe invocou 2 guardiões e prepara o Anel de Choque!')
                g.audio('won')
                add_sp = self.spec.rooms[0][0][0]
                for idx in (-1, 1):
                    self._make_spawn(g, add_sp, max(12, self.spec.boss_lv - 6), b.pos + V(idx * 74, 58), is_boss=False)
                self.next_hazard = now + 1.4
            elif self.boss_phase == 2 and ratio <= 0.30:
                self.boss_phase = 3
                g.popup(b.pos + V(0, -118), 'FASE 3 — FÚRIA!', 'd58aff', 23, 1.7)
                g.msg('Fase 3! Fúria Dimensional — desvie das Faixas para abrir janela de +50% dano!')
                g.audio('won')
                self.next_hazard = now + 1.2

            if now >= self.next_hazard:
                self._launch_phase_hazard(g, now)

        # Resolve perigos telegrafados no chão
        alive_hz = []
        for hz in self.hazards:
            if hz.resolved:
                continue
            if now >= hz.impact:
                hz.resolved = True
                if g.life > 0 and g.t >= getattr(g, 'dodge_invuln', 0.0) and hz.hits(g.pet):
                    dmg = round(hz.damage * (0.5 if g.t < getattr(g, 'guard_until', 0.0) else 1.0))
                    g.life = max(0, g.life - dmg)
                    g.popup(g.pet + V(0, -84), f'-{dmg} ({hz.label})', 'ff5e7c', 20, 1.1)
                else:
                    if not (getattr(g, 'synchro', None) and g.synchro.on_perfect_dodge(g)):
                        g.popup(g.pet + V(0, -84), 'ESQUIVOU!', '66f6ff', 19, 0.95)
                        g.audio('clinic2')
                # Na Fase 3, após o ataque especial o chefe fica vulnerável (+50% dano) por 3,5s!
                if self.boss_phase == 3 and b is not None and b.alive:
                    self.vulnerable_until = now + 3.5
                    g.popup(b.pos + V(0, -110), 'VULNERÁVEL! +50%', '7aff92', 20, 1.5)
            else:
                alive_hz.append(hz)
        self.hazards = alive_hz

        # Verifica conclusão da sala atual
        room_alive = [sp for sp in self.active_spawns if sp.alive]
        if not room_alive:
            if self.room < 3:
                self._spawn_room(g, self.room + 1)
            else:
                self.completed = True
                self._grant_chest(g)
                self.cleanup(g)


def draw_hazards(surface, dz: DimensionalRun, cam: V, now: float):
    """Renderiza cones frontais, anéis seguros e faixas paralelas no chão."""
    for hz in dz.hazards:
        if hz.resolved:
            continue
        k = max(0.0, min(1.0, (now - hz.start) / max(0.05, hz.impact - hz.start)))
        pt = hz.origin - cam
        col = pg.Color('#' + hz.color)
        a_fill = round(52 + 88 * k)
        a_edge = round(160 + 90 * k)
        if hz.shape == 'cone':
            r = round(hz.radius)
            s = pg.Surface((r * 2 + 8, r * 2 + 8), pg.SRCALPHA)
            c = V(r + 4, r + 4)
            pts = [c]
            for j in range(13):
                ang = hz.angle - 0.55 + (1.10 * j / 12)
                pts.append(c + V(cos(ang) * r, sin(ang) * r * 0.65))
            pg.draw.polygon(s, (col.r, col.g, col.b, a_fill), pts)
            pg.draw.polygon(s, (col.r, col.g, col.b, a_edge), pts, 3)
            # Pulso de enchimento
            pts_in = [c] + [c.lerp(p, k) for p in pts[1:]]
            pg.draw.polygon(s, (255, 240, 180, round(85 * k)), pts_in)
            surface.blit(s, s.get_rect(center=(round(pt.x), round(pt.y))))
        elif hz.shape == 'ring':
            r = round(hz.radius)
            ir = round(hz.inner_radius)
            s = pg.Surface((r * 2 + 8, round(r * 1.3) + 8), pg.SRCALPHA)
            cx, cy = r + 4, round(r * 0.65) + 4
            outer = pg.Rect(0, 0, r * 2, round(r * 1.3))
            outer.center = (cx, cy)
            inner = pg.Rect(0, 0, ir * 2, round(ir * 1.3))
            inner.center = (cx, cy)
            pg.draw.ellipse(s, (col.r, col.g, col.b, a_fill), outer)
            pg.draw.ellipse(s, (col.r, col.g, col.b, a_edge), outer, 3)
            # Miolo seguro em verde translúcido
            pg.draw.ellipse(s, (52, 211, 153, 85), inner)
            pg.draw.ellipse(s, (110, 245, 164, 210), inner, 2)
            surface.blit(s, s.get_rect(center=(round(pt.x), round(pt.y))))
        elif hz.shape == 'lane':
            r = round(hz.radius)
            s = pg.Surface((r * 2 + 40, r * 2 + 40), pg.SRCALPHA)
            c = V(r + 20, r + 20)
            fwd = V(cos(hz.angle), sin(hz.angle))
            side = V(-fwd.y, fwd.x)
            for off, half_w in ((0, 32), (-96, 26), (96, 26)):
                p1 = c - fwd * r + side * (off - half_w)
                p2 = c + fwd * r + side * (off - half_w)
                p3 = c + fwd * r + side * (off + half_w)
                p4 = c - fwd * r + side * (off + half_w)
                pg.draw.polygon(s, (col.r, col.g, col.b, a_fill), (p1, p2, p3, p4))
                pg.draw.polygon(s, (col.r, col.g, col.b, a_edge), (p1, p2, p3, p4), 2)
            surface.blit(s, s.get_rect(center=(round(pt.x), round(pt.y))))
