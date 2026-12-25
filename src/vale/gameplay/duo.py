"""Modo Dupla + Ultimates Combinados ("Duo Sync") — Etapa 2.

- Encha a barra de Sincronia (0–100%) lutando, ativando reações elementais ou Esquivas Perfeitas.
- Com >= 50% de Sincronia, pressione `Caps` (`F12` ou clique no painel DUO SYNC) para invocar um
  2º Pokémon da equipe simultaneamente no campo com IA de flanqueamento e disparos elementais
  que preparam reações (`synergy.py`) para o parceiro principal detonar!
- Com a Dupla ativa e >= 45% de Sincronia, pressione novamente para disparar o
  ULTIMATE COMBINADO exclusivo da dupla de tipos em campo!
"""
from dataclasses import dataclass
from math import atan2, cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.actors.actors import RIGS
from vale.catalog import get_catalog
from vale.engine.forest import C
from vale.engine.motion import Motion
from vale.gameplay.synchro import ELEMENT_HEX

MAX_GAUGE = 100.0
SUMMON_MIN = 50.0
ULT_COST = 45.0
ULT_COOLDOWN = 6.0
DRAIN_PER_SEC = 5.2
ASSIST_INTERVAL = 1.35
ASSIST_RANGE = 275.0
ULT_DURATION = 1.45
ULT_IMPACT_AT = 0.44
ULT_RADIUS = 255.0


@dataclass(frozen=True)
class SyncUlt:
    id: str
    name: str
    color_a: str
    color_b: str
    style: str          # 'vortex' | 'storm' | 'nova' | 'rift' | 'prism' | 'meteor' | 'quake' | 'beam'
    element: str        # elemento principal do golpe para tabela de tipos e decalques
    power: int          # poder base combinado (alto, escala com os 2 Pokémon!)
    status: str | None  # status em área opcional ('burn', 'paralysis', 'freeze', 'poison', 'stun', 'confusion')
    bonus: str          # 'heal' | 'stamina' | 'shield' | 'chain' | 'none'
    tagline: str


ULT_BY_PAIR: dict[frozenset[str], SyncUlt] = {
    frozenset({'fire', 'water'}): SyncUlt(
        'steam_cyclone', 'Ciclone de Vapor Escaldante', 'ff7a3d', '4fd2ff', 'vortex',
        'water', 148, 'burn', 'heal', 'Vórtice escaldante +12% HP à dupla',
    ),
    frozenset({'electric', 'water'}): SyncUlt(
        'abyssal_storm', 'Tempestade Abissal', 'ffe45c', '4fd2ff', 'storm',
        'electric', 152, 'paralysis', 'chain', 'Raios em cadeia sobre água',
    ),
    frozenset({'fire', 'grass'}): SyncUlt(
        'solar_blaze', 'Incêndio Solar', 'ff7a3d', '6cf07a', 'nova',
        'fire', 150, 'burn', 'stamina', 'Explosão solar +Stamina Synchro',
    ),
    frozenset({'ghost', 'psychic'}): SyncUlt(
        'dimensional_collapse', 'Colapso Dimensional', 'b388ff', 'f57aff', 'rift',
        'ghost', 156, 'confusion', 'chain', 'Fenda arcana em área',
    ),
    frozenset({'ice', 'electric'}): SyncUlt(
        'magnetic_aurora', 'Aurora Magnética', '8ef5ff', 'ffe45c', 'prism',
        'ice', 150, 'freeze', 'stamina', 'Feixes prismáticos congelantes',
    ),
    frozenset({'water', 'ice'}): SyncUlt(
        'crystal_glacier', 'Glaciar Cristalino', '4fd2ff', '8ef5ff', 'nova',
        'ice', 146, 'freeze', 'shield', 'Congela área + Escudo 4s',
    ),
    frozenset({'poison', 'fire'}): SyncUlt(
        'toxic_eruption', 'Erupção Tóxica', 'c973ff', 'ff7a3d', 'nova',
        'poison', 152, 'poison', 'none', 'Detonação venenosa flamejante',
    ),
    frozenset({'poison', 'grass'}): SyncUlt(
        'venom_bloom', 'Florescer Venenoso', 'c973ff', '6cf07a', 'vortex',
        'grass', 146, 'poison', 'heal', 'Esporos tóxicos +12% HP',
    ),
    frozenset({'rock', 'fire'}): SyncUlt(
        'seismic_cataclysm', 'Cataclismo Sísmico', 'd9b87a', 'ff7a3d', 'quake',
        'rock', 154, 'stun', 'shield', 'Abalo vulcânico + Escudo 4s',
    ),
    frozenset({'ground', 'fire'}): SyncUlt(
        'magma_rift', 'Fenda Magmática', 'e0b065', 'ff7a3d', 'quake',
        'ground', 154, 'burn', 'none', 'Chão fissurado de magma',
    ),
    frozenset({'fighting', 'rock'}): SyncUlt(
        'titan_breaker', 'Impacto Titânico', 'ff9457', 'd9b87a', 'quake',
        'fighting', 155, 'stun', 'shield', 'Onda de choque atordoante',
    ),
    frozenset({'electric', 'flying'}): SyncUlt(
        'thunder_gale', 'Furacão Trovejante', 'ffe45c', '9fe6ff', 'storm',
        'electric', 150, 'paralysis', 'stamina', 'Vento elétrico +Stamina',
    ),
}


def resolve_ultimate(elem_a: str, elem_b: str) -> SyncUlt:
    """Resolve o Ultimate Combinado para qualquer par de tipos da dupla."""
    pair = frozenset({elem_a, elem_b})
    if pair in ULT_BY_PAIR:
        return ULT_BY_PAIR[pair]
    if 'dragon' in pair:
        other = elem_b if elem_a == 'dragon' else elem_a
        return SyncUlt(
            'ancestral_fury', 'Fúria Ancestral', '7e9eff', ELEMENT_HEX.get(other, 'ff7a3d'),
            'meteor', 'dragon', 158, 'burn' if other == 'fire' else 'stun', 'none',
            'Chuva de meteoros dracônicos',
        )
    if elem_a == elem_b:
        col = ELEMENT_HEX.get(elem_a, '7ef3ff')
        return SyncUlt(
            f'pure_{elem_a}', 'Ressonância Pura', col, 'fff2a6', 'beam',
            elem_a, 152, None, 'stamina', 'Sincronia elemental amplificada (+15%)',
        )
    return SyncUlt(
        'dual_resonance', 'Ressonância Dupla',
        ELEMENT_HEX.get(elem_a, '66f6ff'), ELEMENT_HEX.get(elem_b, 'ff9ee0'),
        'beam', elem_a, 144, None, 'stamina', 'Convergência energética da dupla',
    )


@dataclass
class DuoUltimateFx:
    spec: SyncUlt
    born: float
    origin_a: V
    origin_b: V
    center: V
    form_a: str
    form_b: str
    shiny_a: bool
    shiny_b: bool
    resolved: bool = False
    hits: int = 0
    total_dmg: int = 0


class DuoSystem:
    """Controlador do Modo Dupla (2 Pokémon simultâneos) e Ultimates Combinados."""

    def __init__(self):
        self.gauge: float = 0.0
        self.active: bool = False
        self.partner_key: str | None = None
        self.partner_form: str = ''
        self.partner_name: str = ''
        self.partner_shiny: bool = False
        self.partner_boost: int = 0
        self.partner_level: int = 1
        self.partner_hp: int = 0
        self.partner_max_hp: int = 1
        self.actor: Motion | None = None
        self.pos: V = V()
        self.attack_ready: float = 0.0
        self.ult_ready_at: float = 0.0
        self.summon_at: float = -10.0
        self.ult_fx: DuoUltimateFx | None = None
        self.ult_count: int = 0
        self._notified_50: bool = False

    # ---- utilitários de espécie e dupla ------------------------------------

    def _elem_of(self, form: str) -> str:
        body = get_catalog().body(form)
        return (body.get('types') or ('normal',))[0]

    def current_ultimate(self, g) -> SyncUlt:
        elem_a = self._elem_of(g.body_form)
        if self.active and self.partner_form:
            elem_b = self._elem_of(self.partner_form)
            return resolve_ultimate(elem_a, elem_b)
        nxt = self.pick_partner(g)
        if nxt is not None:
            from vale.gameplay import party
            prof, _, _ = party.stats(g, nxt)
            return resolve_ultimate(elem_a, self._elem_of(prof.form))
        return resolve_ultimate(elem_a, elem_a)

    def can_summon(self, g) -> tuple[bool, str]:
        if getattr(g, 'legacy', False):
            return False, 'Modo Dupla indisponível no modo clássico.'
        if g.area or g.room:
            return False, 'Modo Dupla só funciona em áreas abertas.'
        if g.versus:
            return False, 'Modo Dupla desativado em duelos PvP.'
        if g.attempt or g.paused or g.swapping or g.growing is not None or g.whiteout_age is not None or g.field.busy:
            return False, 'Aguarde o fim da ação atual.'
        if g.life <= 0 or g.exposed:
            return False, 'Seu parceiro principal precisa estar de pé.'
        if self.pick_partner(g) is None:
            return False, 'Capture ou cure um 2º Pokémon na equipe para o Modo Dupla!'
        if self.gauge < SUMMON_MIN:
            return False, f'Sincronia insuficiente ({int(self.gauge)}% / {int(SUMMON_MIN)}%)'
        return True, ''

    def can_ultimate(self, g) -> tuple[bool, str]:
        if not self.active or self.actor is None:
            return False, 'Invoque a Dupla primeiro.'
        if self.ult_fx is not None and g.t - self.ult_fx.born < ULT_DURATION:
            return False, 'Ultimate já em andamento!'
        if g.t < self.ult_ready_at:
            return False, f'Ultimate pronto em {self.ult_ready_at - g.t:.1f} s'
        if self.gauge < ULT_COST:
            return False, f'Sincronia insuficiente para Ultimate ({int(self.gauge)}% / {int(ULT_COST)}%)'
        return True, ''

    def pick_partner(self, g, preferred_key: str | None = None) -> str | None:
        from vale.gameplay import party
        order = party.roster(g)
        if preferred_key and preferred_key in order and preferred_key != g.progress.key:
            _, hp, _ = party.stats(g, preferred_key)
            if hp > 0:
                return preferred_key
        for k in order:
            if k == g.progress.key:
                continue
            _, hp, _ = party.stats(g, k)
            if hp > 0:
                return k
        return None

    # ---- carga de Sincronia ------------------------------------------------

    def charge(self, g, amount: float):
        if getattr(g, 'legacy', False) or amount <= 0:
            return
        before = self.gauge
        self.gauge = min(MAX_GAUGE, self.gauge + amount)
        if not self.active and before < SUMMON_MIN <= self.gauge and not self._notified_50:
            self._notified_50 = True
            if self.pick_partner(g) is not None:
                g.popup(g.pet + V(0, -g.companion.rig.tag - 32), 'DUO SYNC PRONTO!', 'ffd25a', 19, 1.15)

    # ---- invocação, saída e Ultimate Combinado -----------------------------

    def trigger(self, g, preferred_key: str | None = None) -> str:
        """Atalho unificado: invoca a Dupla se inativa, ou dispara o Ultimate Combinado se ativa."""
        if not self.active:
            return 'summoned' if self.summon(g, preferred_key) else 'blocked'
        ok, why = self.can_ultimate(g)
        if ok:
            return 'ultimate' if self.unleash_ultimate(g) else 'blocked'
        g.msg(why)
        g.audio('dismiss')
        return 'blocked'

    def summon(self, g, preferred_key: str | None = None) -> bool:
        ok, why = self.can_summon(g)
        if not ok:
            g.msg(why)
            g.audio('dismiss')
            return False
        key = self.pick_partner(g, preferred_key)
        if key is None:
            return False

        from vale.gameplay import party
        from vale.game import walkable
        prof, hp, _ = party.stats(g, key)
        inst = g.progress.instance(key)

        self.active = True
        self.partner_key = key
        self.partner_form = prof.form
        self.partner_name = prof.name()
        self.partner_shiny = bool(inst.shiny)
        self.partner_boost = int(getattr(inst, 'boost', 0))
        self.partner_level = prof.level
        self.partner_hp = hp
        self.partner_max_hp = max(1, prof.max_hp)
        self.actor = Motion(RIGS[prof.form], g.companion.facing, seed=71)
        self.summon_at = g.t
        self.attack_ready = g.t + 0.55

        # Posiciona no flanco livre próximo ao parceiro/Kaio
        base = g.pet
        offset = V(-62, 24)
        if (g.active or getattr(g, 'target_locked', False)) and g.hp > 0:
            to_foe = g.foe - g.pet
            if to_foe.length() > 8:
                offset = to_foe.normalize().rotate(80) * 76
        spawn_pos = base + offset
        if not walkable(spawn_pos):
            for ang in (0, 60, -60, 120, -120, 180):
                cand = base + V(66, 0).rotate(ang)
                if walkable(cand):
                    spawn_pos = cand
                    break
            else:
                spawn_pos = base.copy()
        self.pos = spawn_pos

        if g.effects:
            from vale.engine import juice
            juice.on_cast(g, self.pos, self._elem_of(self.partner_form))
        ult = self.current_ultimate(g)
        g.popup(self.pos + V(0, -self.actor.rig.tag - 24), f'MODO DUPLA • {self.partner_name.upper()}!', 'ffd25a', 20, 1.3)
        g.msg(f'Modo Dupla ativo! {g.progress.name()} + {self.partner_name} • Ultimate: {ult.name} (Caps)')
        g.audio('release')
        return True

    def dismiss(self, g, reason: str = ''):
        if not self.active:
            return
        if self.partner_key and self.partner_key in g.progress.instances:
            _, _, ready = (0, 0, g.reserve.get(self.partner_key, (self.partner_hp, 0.0))[1])
            g.reserve[self.partner_key] = (max(1, self.partner_hp), ready)
        self.active = False
        self.partner_key = None
        self.actor = None
        self._notified_50 = self.gauge >= SUMMON_MIN
        if reason:
            g.msg(reason)
            g.audio('tick')

    def on_partner_swap(self, g, new_key: str, old_key: str):
        """Se o jogador trocou o parceiro principal para quem já estava no Modo Dupla, inverte os papéis."""
        if not self.active or self.partner_key != new_key:
            return
        from vale.gameplay import party
        if old_key != new_key and party.stats(g, old_key)[1] > 0:
            prof, hp, _ = party.stats(g, old_key)
            inst = g.progress.instance(old_key)
            self.partner_key = old_key
            self.partner_form = prof.form
            self.partner_name = prof.name()
            self.partner_shiny = bool(inst.shiny)
            self.partner_boost = int(getattr(inst, 'boost', 0))
            self.partner_level = prof.level
            self.partner_hp = hp
            self.partner_max_hp = max(1, prof.max_hp)
            self.actor = Motion(RIGS[prof.form], self.actor.facing if self.actor else 1, seed=71)
        else:
            self.dismiss(g)

    def unleash_ultimate(self, g) -> bool:
        ok, why = self.can_ultimate(g)
        if not ok:
            g.msg(why)
            g.audio('dismiss')
            return False

        ult = self.current_ultimate(g)
        self.gauge = max(0.0, self.gauge - ULT_COST)
        self.ult_ready_at = g.t + ULT_COOLDOWN
        self.ult_count += 1

        # Define ponto de convergência: alvo travado/ativo ou à frente da mira
        if (g.active or getattr(g, 'target_locked', False)) and g.hp > 0 and not g.caught:
            center = g.foe.copy()
        else:
            aim = g.synchro.aim_dir(g) if getattr(g, 'synchro', None) and g.synchro.active else (g.foe - g.pet)
            d = aim.normalize() if aim.length_squared() > 1e-4 else V(1, 0)
            center = g.pet + d * 155.0

        g.companion.look(center - g.pet)
        if self.actor:
            self.actor.look(center - self.pos)

        self.ult_fx = DuoUltimateFx(
            spec=ult,
            born=g.t,
            origin_a=g.pet - V(0, g.companion.rig.tag * 0.5),
            origin_b=self.pos - V(0, (self.actor.rig.tag if self.actor else 48) * 0.5),
            center=center,
            form_a=g.body_form,
            form_b=self.partner_form,
            shiny_a=bool(g.progress.instance().shiny),
            shiny_b=self.partner_shiny,
        )

        if g.effects:
            from vale.engine import juice
            g.hitstop = max(g.hitstop, 0.055)
            juice.on_cast(g, g.pet, self._elem_of(g.body_form))
            juice.on_cast(g, self.pos, self._elem_of(self.partner_form))
        g.popup(center + V(0, -96), ult.name.upper() + '!', ult.color_a, 24, 1.55)
        g.msg(f'ULTIMATE COMBINADO: {ult.name}! ({ult.tagline})')
        g.audio('won')
        return True

    def _resolve_ultimate_impact(self, g, fx: DuoUltimateFx):
        """Aplica dano combinado em área, status, reações elementais e bônus tático do Ultimate."""
        from vale.gameplay import career, contracts, gear, synergy
        from vale.gameplay.pokemon import PokemonInstance, default_ivs
        from vale.gameplay.rules import compute_damage

        fx.resolved = True
        ult = fx.spec
        inst_a = g.progress.instance()
        inst_b = g.progress.instance(self.partner_key) if self.partner_key in g.progress.instances else inst_a
        stats_a = inst_a.stat_block(g.progress.level, g.body_form)
        stats_b = inst_b.stat_block(self.partner_level, self.partner_form)
        # Atributos fundidos: melhor ataque + 25% do parceiro!
        merged = {
            k: round(max(stats_a.get(k, 50), stats_b.get(k, 50)) + 0.25 * min(stats_a.get(k, 50), stats_b.get(k, 50)))
            for k in ('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed')
        }
        avg_lv = max(1, round(0.5 * (g.progress.level + self.partner_level)))
        pure_mult = 1.15 if ult.id.startswith('pure_') else 1.0
        rain = 0.0 if getattr(g, 'sheltered', False) else g.weather.rain

        hit_spawns = []
        for sp in list(getattr(g.spawns, 'spawns', ())):
            if sp.alive and sp.pos.distance_to(fx.center) <= ULT_RADIUS:
                hit_spawns.append(sp)

        hits = 0
        total_dmg = 0
        selected_hit = False

        # 1. Atinge todos os spawns vivos no raio do Ultimate
        for sp in hit_spawns:
            is_sel = (sp is g.spawns.selected)
            if is_sel:
                selected_hit = True
            vuln = 1.5 if (g.dz and g.dz.boss_spawn is sp and g.t < g.dz.vulnerable_until) else 1.0
            tmp = PokemonInstance('_wild', sp.species if sp.species in ('squirtle', 'stantler') else 'squirtle',
                                  0, sp.traits.get('ivs', default_ivs(15)), sp.traits.get('nature', 'Dócil'), sp.shiny)
            dst = tmp.stat_block(sp.level, sp.species)
            res = compute_damage(
                ult.power, ult.element, 'special', g.body_form, avg_lv, merged,
                sp.species, dst, weather_rain=rain, rng=g.roll,
                held=gear.both(inst_a), boost=career.power(g.progress.journal, ult.element) * pure_mult * vuln,
            )
            dmg = max(1, res.amount)
            hits += 1
            total_dmg += dmg
            if is_sel:
                g.active = True
                g.wound(dmg, ult.name)
                sp.hp = g.hp
                if ult.status and g.hp > 0:
                    g.inflict(ult.status, 4.0, ult.name)
                g.popup(sp.pos + V(0, -sp.actor.rig.tag - 24), f'-{dmg} SYNC!', ult.color_a, 28, 1.25)
                if g.tactical and g.hp > 0:
                    rx = synergy.evaluate(g, ult.element, dmg, target_key='foe', target_pos=sp.pos, target_spawn=sp, move_power=ult.power)
                    if rx is not None:
                        g.hp = max(0, g.hp - rx.bonus_dmg)
                        sp.hp = g.hp
                        g.popup(sp.pos + V(0, -sp.actor.rig.tag - 56), f'{rx.label} +{rx.bonus_dmg}', rx.color, 21, 1.35)
                if g.hp <= 0:
                    target = contracts.encounter(g)
                    g.down()
                    contracts.victory(g, target)
            else:
                sp.hp = max(0, sp.hp - dmg)
                sp.struck = g.t
                g.popup(sp.pos + V(0, -sp.actor.rig.tag - 20), f'-{dmg} SYNC!', ult.color_b, 24, 1.15)
                if ult.status and sp.hp > 0:
                    g.statuses.apply(f'mob_{id(sp)}', ult.status, g.t, 4.0)
                if sp.hp <= 0:
                    sp.alive = False
                    sp.engaged = False
                    g.earn(max(20, sp.level * 12))
            if g.effects:
                from vale.engine import juice
                juice.on_impact(g, sp.pos, ult.element, power=ult.power, crit=True, strong=res.effectiveness >= 1.5)

        # 2. Atinge também o alvo principal legado/direto caso não esteja na lista de spawns
        if not selected_hit and g.hp > 0 and not g.caught and g.foe.distance_to(fx.center) <= ULT_RADIUS:
            df, dl, dst = g._tactical_stats(False)
            res = compute_damage(
                ult.power, ult.element, 'special', g.body_form, avg_lv, merged,
                df, dst, weather_rain=rain, rng=g.roll,
                held=gear.both(inst_a), boost=career.power(g.progress.journal, ult.element) * pure_mult,
            )
            dmg = max(1, res.amount)
            hits += 1
            total_dmg += dmg
            g.active = True
            g.wound(dmg, ult.name)
            if ult.status and g.hp > 0:
                g.inflict(ult.status, 4.0, ult.name)
            g.popup(g.foe + V(0, -g.wild.rig.tag - 24), f'-{dmg} SYNC!', ult.color_a, 28, 1.25)
            if g.hp <= 0:
                target = contracts.encounter(g)
                g.down()
                contracts.victory(g, target)

        if g.effects:
            from vale.engine import juice
            juice.on_impact(g, fx.center, ult.element, power=150, crit=True, strong=True)
            g.hitstop = max(g.hitstop, 0.065)

        # 3. Bônus tático do Ultimate para a Dupla
        if ult.bonus == 'heal':
            gain = max(1, round(g.progress.max_hp * 0.12))
            g.life = min(g.progress.max_hp, g.life + gain)
            self.partner_hp = min(self.partner_max_hp, self.partner_hp + max(1, round(self.partner_max_hp * 0.12)))
            g.popup(g.pet + V(0, -76), f'+{gain} HP', '78ffaa', 18, 1.0)
        elif ult.bonus == 'stamina' and getattr(g, 'synchro', None) is not None:
            g.synchro.stamina = min(100.0, g.synchro.stamina + 40.0)
            g.popup(g.pet + V(0, -76), '+40 STAMINA', '66f6ff', 18, 1.0)
        elif ult.bonus == 'shield':
            g.guard_until = max(g.guard_until, g.t + 4.0)
            g.popup(g.pet + V(0, -76), 'ESCUDO 4s', '8ef5ff', 18, 1.0)

        fx.hits = hits
        fx.total_dmg = total_dmg

    # ---- simulação por quadro ----------------------------------------------

    def step(self, g, dt: float, walkable_fn):
        # 1. Atualiza VFX/impacto de Ultimate em andamento (mesmo se a dupla encerrou logo depois)
        if self.ult_fx is not None:
            age = g.t - self.ult_fx.born
            if not self.ult_fx.resolved and age >= ULT_IMPACT_AT:
                self._resolve_ultimate_impact(g, self.ult_fx)
            if age >= ULT_DURATION:
                self.ult_fx = None

        if not self.active:
            if g.active and g.hp > 0 and g.life > 0 and not g.caught:
                self.charge(g, 1.2 * dt)
            return

        # 2. Auto-encerra em situações incompatíveis
        if (g.area or g.room or g.versus or g.life <= 0 or g.exposed
                or g.whiteout_age is not None or g.field.busy or self.actor is None):
            self.dismiss(g)
            return

        # 3. Drenagem contínua da barra de Sincronia
        self.gauge = max(0.0, self.gauge - DRAIN_PER_SEC * dt)
        if self.gauge <= 0.0:
            self.dismiss(g, f'{self.partner_name} retornou à Pokébola (Sincronia esgotada).')
            return

        # 4. IA de posicionamento do 2º Pokémon (flanqueia o inimigo em combate ou formação em V fora!)
        engaged = bool(g.active and g.hp > 0 and not g.caught)
        if engaged:
            vec = g.pet - g.foe
            base_dir = vec.normalize() if vec.length_squared() > 16 else V(-1, 0)
            # Flanco oposto a ~125° do Parceiro 1
            flank = base_dir.rotate(125) * 124.0
            desired = g.foe + flank
            if not walkable_fn(desired):
                desired = g.foe + base_dir.rotate(-125) * 124.0
            if not walkable_fn(desired):
                desired = g.pet + V(-64, 20)
        else:
            # Formação em V ao lado de Kaio / Parceiro 1
            anchor = g.pet if getattr(g, 'synchro', None) and g.synchro.active else g.pos
            desired = anchor + V(-72, 26)

        delta = desired - self.pos
        rem = max(0.0, delta.length() - 18.0)
        if rem > 4.0:
            moved = self.actor.move(self.pos, delta, dt * 1.32, walkable_fn, rem)
            if not moved:
                self.actor.walking = False
        else:
            self.actor.walking = False
            look_v = (g.foe - self.pos) if engaged else (g.pos - self.pos)
            if look_v.length_squared() > 9.0:
                self.actor.look(look_v)

        # Teleporte de segurança se o 2º Pokémon ficar muito para trás
        if self.pos.distance_to(g.pet) > 460.0:
            self.pos = g.pet + V(-50, 20)

        self.actor.react(dt, engaged, self.partner_hp / max(1, self.partner_max_hp))

        # 5. Disparos de assistência do 2º Pokémon (prepara reações elementais em synergy.py!)
        if engaged and g.t >= self.attack_ready and self.pos.distance_to(g.foe) <= ASSIST_RANGE:
            self._fire_assist_shot(g)

    def _fire_assist_shot(self, g):
        from vale.gameplay import career, gear, rules, synergy
        from vale.gameplay.tactics import AutoShot, compute_damage

        self.attack_ready = g.t + ASSIST_INTERVAL
        elem = self._elem_of(self.partner_form)
        col = ELEMENT_HEX.get(elem, 'ffd25a')
        inst_b = g.progress.instance(self.partner_key) if self.partner_key in g.progress.instances else g.progress.instance()
        ast = inst_b.stat_block(self.partner_level, self.partner_form)
        df, _, dst = g._tactical_stats(False)
        res = compute_damage(
            rules.AUTO_POWER + 14, elem,
            'special' if elem in ('water', 'electric', 'fire', 'psychic', 'ice', 'ghost', 'grass') else 'physical',
            self.partner_form, self.partner_level, ast, df, dst,
            weather_rain=0.0 if getattr(g, 'sheltered', False) else g.weather.rain,
            rng=g.roll, held=gear.both(inst_b), boost=career.power(g.progress.journal, elem),
        )
        src = self.pos - V(0, self.actor.rig.tag * 0.55)
        dst_pt = g.foe - V(0, g.wild.rig.tag * 0.55)
        self.actor.look(g.foe - self.pos)
        g.auto_shots.append(AutoShot(src, dst_pt, g.t, 0.24, col, res.amount, res, mark=g.spawns.selected))
        # Prepara primer elemental no alvo para o Parceiro 1 detonar reações!
        synergy.record_primer(g, 'foe', elem, g.t)
        if g.effects:
            from vale.engine import juice
            juice.on_cast(g, self.pos, elem)

    # ---- renderização no mundo ---------------------------------------------

    def render_entry(self, g, now: float):
        """Retorna (pt, img, actor, shiny_tag, boost_lv) para Y-sorting nativo no render.py."""
        if not self.active or self.actor is None:
            return None
        pt = self.pos - g.cam
        im, _ = self.actor.pose(now)
        if self.partner_shiny:
            from vale.engine import shiny as shiny_fx
            im = shiny_fx.recolor_shiny(im, self.partner_form)
        return pt, im, self.actor, self.partner_shiny, self.partner_boost

    def draw_world_ground(self, surface, g, cam: V, now: float):
        """Anel Duo Sync sob o 2º Pokémon + feixes convergentes na carga do Ultimate."""
        if self.active and self.actor is not None:
            pt = self.pos - cam
            elem_col = pg.Color('#' + ELEMENT_HEX.get(self._elem_of(self.partner_form), 'ffd25a'))
            pulse = 0.5 + 0.5 * sin(now * 6.0)
            rx = max(22, round(self.actor.rig.shadow[0] * 0.68))
            ry = max(9, round(rx * 0.36))
            rs = pg.Surface((rx * 2 + 16, ry * 2 + 16), pg.SRCALPHA)
            pg.draw.ellipse(rs, (255, 210, 90, round(40 + 25 * pulse)), (6, 6, rx * 2 + 4, ry * 2 + 4))
            pg.draw.ellipse(rs, (elem_col.r, elem_col.g, elem_col.b, round(170 + 60 * pulse)), (8, 8, rx * 2, ry * 2), 2)
            surface.blit(rs, (round(pt.x - rx - 8), round(pt.y - ry - 8)))

            # Onda de invocação inicial (0.45s)
            age = now - self.summon_at
            if 0.0 <= age < 0.45:
                k = age / 0.45
                rr = round(18 + 56 * k)
                ws = pg.Surface((rr * 2 + 8, rr + 8), pg.SRCALPHA)
                pg.draw.ellipse(ws, (255, 224, 110, round(220 * (1 - k))), (4, 4, rr * 2, rr), 3)
                surface.blit(ws, (round(pt.x - rr - 4), round(pt.y - rr // 2 - 4)))

    def draw_world_over(self, surface, g, cam: V, now: float):
        """Renderiza o cataclismo cinematográfico do Ultimate Combinado."""
        fx = self.ult_fx
        if fx is None:
            return
        age = now - fx.born
        if age < 0 or age >= ULT_DURATION:
            return

        c = fx.center - cam
        oa = fx.origin_a - cam
        ob = fx.origin_b - cam
        ca = pg.Color('#' + fx.spec.color_a)
        cb = pg.Color('#' + fx.spec.color_b)
        sw, sh = surface.get_size()
        ov = pg.Surface((sw, sh), pg.SRCALPHA)

        if age < ULT_IMPACT_AT:
            # Fase 1: Convergência de dois feixes de energia dos 2 Pokémon até o alvo!
            k = age / ULT_IMPACT_AT
            p_a = oa.lerp(c, min(1.0, k * 1.25))
            p_b = ob.lerp(c, min(1.0, k * 1.25))
            w_beam = max(3, round(5 + 9 * k))
            pg.draw.line(ov, (ca.r, ca.g, ca.b, 210), oa, p_a, w_beam)
            pg.draw.line(ov, (255, 255, 255, 230), oa, p_a, max(2, w_beam // 3))
            pg.draw.line(ov, (cb.r, cb.g, cb.b, 210), ob, p_b, w_beam)
            pg.draw.line(ov, (255, 255, 255, 230), ob, p_b, max(2, w_beam // 3))
            # Esfera de condensação crescendo no ponto de encontro
            r_orb = round(14 + 42 * k)
            pg.draw.circle(ov, (ca.r, ca.g, ca.b, round(110 + 90 * k)), (round(c.x), round(c.y)), r_orb)
            pg.draw.circle(ov, (cb.r, cb.g, cb.b, round(150 + 80 * k)), (round(c.x), round(c.y)), round(r_orb * 0.65), 3)
            pg.draw.circle(ov, (255, 255, 255, 235), (round(c.x), round(c.y)), round(r_orb * 0.35))
        else:
            # Fase 2: Detonação Combinada estilizada!
            k = (age - ULT_IMPACT_AT) / max(0.05, ULT_DURATION - ULT_IMPACT_AT)
            fade = max(0.0, 1.0 - k)
            rad = round(42 + (ULT_RADIUS * 0.88) * (k ** 0.55))

            # Anéis de onda de choque duplos
            pg.draw.ellipse(ov, (ca.r, ca.g, ca.b, round(85 * fade)),
                            (round(c.x - rad), round(c.y - rad * 0.52), rad * 2, round(rad * 1.04)))
            pg.draw.ellipse(ov, (cb.r, cb.g, cb.b, round(225 * fade)),
                            (round(c.x - rad), round(c.y - rad * 0.52), rad * 2, round(rad * 1.04)), 4)
            inner = round(rad * 0.68)
            pg.draw.ellipse(ov, (255, 255, 255, round(210 * fade)),
                            (round(c.x - inner), round(c.y - inner * 0.52), inner * 2, round(inner * 1.04)), 2)

            # Detalhe visual por estilo de Ultimate
            style = fx.spec.style
            if style in ('storm', 'prism'):
                # Múltiplos raios/feixes rasgando do céu em volta do alvo
                for j in range(6):
                    ang = j * (pi / 3.0) + k * 2.1
                    tx = c.x + cos(ang) * rad * 0.72
                    ty = c.y + sin(ang) * rad * 0.38
                    top = V(tx + sin(j * 2.3) * 26, ty - 170)
                    mid = V((tx + top.x) * 0.5 + (14 if j % 2 else -14), (ty + top.y) * 0.5)
                    col = ca if j % 2 == 0 else cb
                    pg.draw.lines(ov, (col.r, col.g, col.b, round(235 * fade)), False, [top, mid, V(tx, ty)], 5)
                    pg.draw.lines(ov, (255, 255, 255, round(240 * fade)), False, [top, mid, V(tx, ty)], 2)
            elif style in ('vortex', 'rift'):
                # Espiral dupla girando em alta velocidade
                for arm in range(4):
                    pts = []
                    col = ca if arm % 2 == 0 else cb
                    for j in range(14):
                        u = j / 13.0
                        a = arm * (pi / 2) + k * 8.5 + u * 4.2
                        r = rad * u
                        pts.append((round(c.x + cos(a) * r), round(c.y + sin(a) * r * 0.55 - 12 * u)))
                    pg.draw.lines(ov, (col.r, col.g, col.b, round(230 * fade)), False, pts, 4)
            elif style == 'meteor':
                # Meteoros caindo em diagonal com rastro
                for j in range(5):
                    ang = j * 1.25 + 0.4
                    tx = c.x + cos(ang) * rad * 0.65
                    ty = c.y + sin(ang) * rad * 0.34
                    tail = V(tx - 70 * fade, ty - 110 * fade)
                    col = ca if j % 2 == 0 else cb
                    pg.draw.line(ov, (col.r, col.g, col.b, round(220 * fade)), tail, (tx, ty), 7)
                    pg.draw.circle(ov, (255, 245, 210, round(240 * fade)), (round(tx), round(ty)), round(12 * fade + 4))
            else:
                # Nova / Quake / Beam: raios radiais + núcleo brilhante
                for j in range(10):
                    ang = j * (2 * pi / 10) + k * 1.5
                    end = V(c.x + cos(ang) * rad * 0.95, c.y + sin(ang) * rad * 0.52)
                    col = ca if j % 2 == 0 else cb
                    pg.draw.line(ov, (col.r, col.g, col.b, round(225 * fade)), c, end, 4)
            # Flash claro no instante exato da detonação
            if k < 0.22:
                fa = round(95 * (1.0 - k / 0.22))
                ov.fill((ca.r, ca.g, ca.b, fa), special_flags=pg.BLEND_RGBA_ADD)

        surface.blit(ov, (0, 0))


# ---- HUD do Modo Dupla (1100 × 660 lógico) ----------------------------------

def panel_rect(g) -> pg.Rect:
    """Painel DUO SYNC no canto inferior esquerdo (abaixo do Registro, sem sobrepor a barra)."""
    from vale.ui import interface as ux
    n = ux.places(g)
    max_x = ux.mega_rect(n).x - 14
    w = min(214, max(128, max_x - 14))
    return pg.Rect(14, 580, w, 66)


def draw_hud(s, g):
    """Desenha o painel de Sincronia / Modo Dupla e o banner cinematográfico de Ultimate."""
    if getattr(g, 'legacy', False) or g.area or g.room or g.attempt or g.bag or g.hidden or not g.book_mode:
        return
    from vale import controls
    from vale.gameplay import party
    from vale.ui import interface as ux

    duo = g.duo
    r = panel_rect(g)
    over = r.collidepoint(g.cursor)
    key_lbl = controls.of('duo')
    ult = duo.current_ultimate(g)

    # 1. Banner cinematográfico no topo durante a execução do Ultimate Combinado!
    if duo.ult_fx is not None and g.t - duo.ult_fx.born < ULT_DURATION:
        fx = duo.ult_fx
        age = g.t - fx.born
        fade_in = min(1.0, age / 0.14)
        fade_out = min(1.0, max(0.0, (ULT_DURATION - age) / 0.28))
        k = fade_in * fade_out
        bw, bh = 460, 58
        bx, by = 550 - bw // 2, 128 if getattr(g, 'dz', None) is not None else 92
        bn = pg.Surface((bw, bh), pg.SRCALPHA)
        ca = pg.Color('#' + fx.spec.color_a)
        cb = pg.Color('#' + fx.spec.color_b)
        pg.draw.rect(bn, (10, 15, 24, round(232 * k)), (0, 0, bw, bh), border_radius=10)
        pg.draw.rect(bn, (ca.r, ca.g, ca.b, round(240 * k)), (0, 0, bw, bh), 2, border_radius=10)
        pg.draw.line(bn, (cb.r, cb.g, cb.b, round(220 * k)), (12, bh - 4), (bw - 12, bh - 4), 2)
        pa = party.portrait(fx.form_a, 'circle', 42, fx.shiny_a)
        pb = party.portrait(fx.form_b, 'circle', 42, fx.shiny_b)
        bn.blit(pa, (10, 8))
        bn.blit(pb, (bw - 52, 8))
        ux.label(bn, bw // 2, 19, 'ULTIMATE COMBINADO', 12, fx.spec.color_b, 'center', True)
        ux.label(bn, bw // 2, 39, fx.spec.name.upper(), 18, fx.spec.color_a, 'center', True)
        s.blit(bn, (bx, by))

    # 2. Painel compacto DUO SYNC no canto inferior esquerdo (estilo nativo ux.box)
    ready_sum = (not duo.active) and duo.gauge >= SUMMON_MIN and duo.pick_partner(g) is not None
    ready_ult = duo.active and duo.gauge >= ULT_COST and g.t >= duo.ult_ready_at
    border_col = ult.color_a if ready_ult else ux.GOLD if (duo.active or ready_sum or over) else ux.EDGE
    ux.box(s, r.x, r.y, r.w, r.h, 224 if (duo.active or over) else 200)
    if duo.active or ready_sum or over:
        pg.draw.rect(s, C(border_col), r, 2 if (duo.active or ready_sum) else 1)

    if duo.active and duo.partner_form:
        pic = party.portrait(duo.partner_form, 'circle', 34, duo.partner_shiny)
        s.blit(pic, (r.x + 6, r.y + 6))
        tx = r.x + 44
        hdr = ux.clip(f'Dupla • {duo.partner_name}', r.w - 50, 12, True)
        ux.label(s, tx, r.y + 13, hdr, 12, ux.GOLD, 'midleft', True)
        sub = f'{key_lbl} Ultimate!' if ready_ult else ux.clip(ult.name, r.w - 50, 11)
        ux.label(s, tx, r.y + 29, sub, 11, ult.color_a if ready_ult else ux.SOFT, 'midleft', ready_ult)
    else:
        ux.label(s, r.x + 8, r.y + 13, 'Duo Sync', 12, ux.GOLD if ready_sum else ux.PAPER, 'midleft', True)
        ux.label(s, r.right - 8, r.y + 13, f'{int(duo.gauge)}%', 12, ux.GOLD if ready_sum else ux.MUTED, 'midright', True)
        has_2nd = duo.pick_partner(g) is not None
        raw_sub = (f'{key_lbl} Invocar Dupla!' if ready_sum else f'50% • {ult.name}') if has_2nd else 'Requer 2+ Pokémon'
        ux.label(s, r.x + 8, r.y + 29, ux.clip(raw_sub, r.w - 16, 11), 11, ux.JADE if ready_sum else ux.MUTED, 'midleft', ready_sum)

    # Barra de Sincronia (0–100%) com marcador em 50%
    bx, by, bw, bh = r.x + 8, r.bottom - 15, r.w - 16, 8
    bar_col = ult.color_a if ready_ult else (ux.GOLD if duo.gauge >= SUMMON_MIN else ux.BLUE)
    ux.meter(s, bx, by, bw, bh, duo.gauge / MAX_GAUGE, bar_col)
    pg.draw.line(s, C(ux.INK), (bx + bw // 2, by), (bx + bw // 2, by + bh), 2)
