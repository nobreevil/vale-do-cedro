"""Etapa 4: Acampamento Portátil, Cozinha de Campanha & Memória de Batalha (Traços Dinâmicos).

- Acampamento (`;` ou botão `Acampar`): fora de combate, monta uma fogueira viva no mapa e
  solta TODOS os até 6 Pokémon da equipe ao redor dela, passeando, brincando e curando HP.
- Cozinha de Campanha: 5 receitas usando Frutas e moedas que concedem buffs reais (Dano, XP,
  Captura, Velocidade, Carga Duo Sync e Drop de Pedras) exibidos em um chip no HUD.
- Memória de Batalha (Traços Dinâmicos): cada indivíduo registra feitos reais da jornada em
  `PokemonInstance.memories` e desbloqueia traços permanentes com bônus real em combate,
  visíveis na Ficha (`summary.py`).
"""
from dataclasses import dataclass, field
from math import cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.actors.actors import RIGS
from vale.engine.forest import C
from vale.engine.motion import Motion

CAMP_HEAL_RATE = 0.08  # 8% HP/s ao redor da fogueira


# ---- Memória de Batalha (Traços Dinâmicos por Indivíduo) --------------------

@dataclass(frozen=True)
class MemoryTrait:
    id: str
    stat_key: str
    threshold: int
    name: str
    color: str
    desc: str


MEMORY_TRAITS: tuple[MemoryTrait, ...] = (
    MemoryTrait('unyielding', 'close_calls', 3, 'Inabalável', 'ff9457',
                '15% chance de segurar 1 HP contra golpe letal'),
    MemoryTrait('boss_slayer', 'boss_wins', 2, 'Caçador de Chefes', 'ff6e6e',
                '+10% dano contra Alfas e Chefes Dimensionais'),
    MemoryTrait('elem_master', 'reactions', 3, 'Mestre Elemental', '66f6ff',
                '+8% dano elemental em golpes ativos'),
    MemoryTrait('quick_reflex', 'perfect_dodges', 2, 'Reflexo Relâmpago', 'ffe45c',
                '-8% tempo de recarga dos golpes'),
    MemoryTrait('valley_bond', 'camp_meals', 2, 'Vínculo do Vale', '6ef5a4',
                '+10% XP ganho nas batalhas'),
)
TRAITS_BY_ID = {t.id: t for t in MEMORY_TRAITS}


def record_memory(g, stat_key: str, amount: int = 1, uid: str | None = None) -> list[MemoryTrait]:
    """Registra um feito na Memória de Batalha do Pokémon e retorna traços recém-desbloqueados."""
    key = uid or g.progress.key
    inst = g.progress.instances.get(key)
    if inst is None:
        return []
    before = int(inst.memories.get(stat_key, 0))
    after = before + int(amount)
    inst.memories[stat_key] = after
    unlocked = []
    for tr in MEMORY_TRAITS:
        if tr.stat_key == stat_key and before < tr.threshold <= after:
            unlocked.append(tr)
            g.popup(g.pet + V(0, -g.companion.rig.tag - 36), f'TRAÇO: {tr.name.upper()}!', tr.color, 20, 1.5)
            g.msg(f'Memória de Batalha: {g.progress.name()} desbloqueou o traço [{tr.name}] ({tr.desc})!')
            g.audio('won')
    g.progress.save()
    return unlocked


def unlocked_traits(inst) -> list[MemoryTrait]:
    mem = getattr(inst, 'memories', None) or {}
    return [tr for tr in MEMORY_TRAITS if int(mem.get(tr.stat_key, 0)) >= tr.threshold]


def has_trait(inst, trait_id: str) -> bool:
    tr = TRAITS_BY_ID.get(trait_id)
    if tr is None:
        return False
    mem = getattr(inst, 'memories', None) or {}
    return int(mem.get(tr.stat_key, 0)) >= tr.threshold


# ---- Cozinha de Campanha (Receitas e Buffs Reais) ---------------------------

@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    color: str
    berries: int
    coins: int
    duration: float
    dmg_mult: float = 1.0
    xp_mult: float = 1.0
    catch_bonus: float = 0.0
    speed_mult: float = 1.0
    duo_mult: float = 1.0
    full_heal: bool = False
    desc: str = ''


RECIPES: tuple[Recipe, ...] = (
    Recipe('berry_stew', 'Ensopado de Frutas', 'ff7a90', 1, 0, 300.0,
           xp_mult=1.25, speed_mult=1.15,
           desc='+25% XP e +15% velocidade por 5 min'),
    Recipe('angler_broth', 'Caldo do Pescador', '4fd2ff', 1, 80, 300.0,
           catch_bonus=0.20, xp_mult=1.15,
           desc='+20% captura e +15% XP por 5 min'),
    Recipe('flame_grill', 'Churrasco Flamejante', 'ff8c42', 2, 120, 300.0,
           dmg_mult=1.12, duo_mult=1.25,
           desc='+12% dano e +25% carga Duo Sync por 5 min'),
    Recipe('herb_soup', 'Sopa de Ervas & Cura', '6ef5a4', 1, 150, 300.0,
           dmg_mult=1.06, full_heal=True,
           desc='Cura 100% da equipe + 6% dano por 5 min'),
    Recipe('legend_feast', 'Banquete do Vale', 'ffe066', 3, 250, 360.0,
           dmg_mult=1.10, xp_mult=1.20, catch_bonus=0.15, full_heal=True,
           desc='Cura 100% + 10% dano + 15% cap. + 20% XP'),
)
RECIPES_BY_ID = {r.id: r for r in RECIPES}


@dataclass
class CampGuest:
    uid: str
    form: str
    name: str
    shiny: bool
    boost: int
    actor: Motion
    pos: V
    home: V
    dest: V
    next_hop: float = 0.0
    emote: str = ''
    emote_until: float = 0.0


@dataclass
class ActiveMeal:
    recipe: Recipe
    until: float


class CampSystem:
    """Controlador do Acampamento Portátil + Cozinha de Campanha."""

    def __init__(self):
        self.active: bool = False
        self.kitchen_open: bool = False
        self.fire_pos: V = V()
        self.started_at: float = 0.0
        self.guests: list[CampGuest] = []
        self.meal: ActiveMeal | None = None
        self.meals_cooked: int = 0
        self.pets_given: int = 0
        self._heal_accum: float = 0.0
        self._sparks: list[list[float]] = []

    # ---- buffs ativos da Cozinha -------------------------------------------

    def active_recipe(self, now: float) -> Recipe | None:
        if self.meal is not None and now < self.meal.until:
            return self.meal.recipe
        self.meal = None
        return None

    def dmg_mult(self, now: float) -> float:
        r = self.active_recipe(now)
        return r.dmg_mult if r else 1.0

    def xp_mult(self, now: float) -> float:
        r = self.active_recipe(now)
        return r.xp_mult if r else 1.0

    def catch_bonus(self, now: float) -> float:
        r = self.active_recipe(now)
        return r.catch_bonus if r else 0.0

    def speed_mult(self, now: float) -> float:
        r = self.active_recipe(now)
        return r.speed_mult if r else 1.0

    # ---- abrir / fechar Acampamento ----------------------------------------

    def can_camp(self, g) -> tuple[bool, str]:
        if getattr(g, 'legacy', False):
            return False, 'Acampamento indisponível no modo clássico.'
        if g.area or g.room:
            return False, 'Acampamento só funciona em áreas abertas.'
        if g.active or g.duel or g.dz is not None:
            return False, 'Saia do combate para montar acampamento.'
        if g.attempt or g.paused or g.swapping or g.field.busy or g.field.mode:
            return False, 'Aguarde o fim da ação atual.'
        return True, ''

    def toggle(self, g) -> bool:
        if self.active:
            self.pack_up(g, 'Acampamento recolhido. Equipe pronta!')
            return False
        ok, why = self.can_camp(g)
        if not ok:
            g.msg(why)
            g.audio('dismiss')
            return False

        from vale.game import walkable
        from vale.gameplay import party

        if getattr(g, 'synchro', None) and g.synchro.active:
            g.synchro.exit(g)
        if getattr(g, 'duo', None) and g.duo.active:
            g.duo.dismiss(g)
        if getattr(g, 'stealth', None) and g.stealth.crouching:
            g.stealth.crouching = False

        # Posiciona fogueira à frente do Kaio
        fire = g.pos + V(76, 12)
        if not walkable(fire):
            for ang in (0, 45, -45, 90, -90, 135, -135, 180):
                cand = g.pos + V(72, 0).rotate(ang)
                if walkable(cand):
                    fire = cand
                    break
            else:
                fire = g.pos + V(48, 0)

        self.active = True
        self.kitchen_open = False
        self.fire_pos = fire
        self.started_at = g.t
        self.guests = []
        self._sparks = []

        # Solta todos os até 6 Pokémon da equipe ao redor da fogueira!
        roster = party.roster(g)
        others = [u for u in roster if u != g.progress.key]
        for idx, uid in enumerate(others):
            prof, hp, _ = party.stats(g, uid)
            inst = g.progress.instance(uid)
            ang = (idx / max(1, len(others))) * 2 * pi + 0.45
            rad = 78.0 + (12.0 if idx % 2 else 0.0)
            spot = fire + V(cos(ang) * rad, sin(ang) * rad * 0.68)
            if not walkable(spot):
                spot = fire + V(cos(ang) * 46, sin(ang) * 32)
            act = Motion(RIGS[prof.form], 2, seed=91 + idx * 7)
            act.look(fire - spot)
            self.guests.append(CampGuest(
                uid=uid, form=prof.form, name=prof.name(), shiny=bool(inst.shiny),
                boost=int(getattr(inst, 'boost', 0)), actor=act,
                pos=spot.copy(), home=spot.copy(), dest=spot.copy(),
                next_hop=g.t + 1.0 + idx * 0.55,
                emote='FELIZ!', emote_until=g.t + 1.6,
            ))

        g.popup(fire + V(0, -48), f'ACAMPAMENTO! ({len(roster)} Pokémon)', 'ffb347', 21, 1.4)
        g.msg(f'Acampamento montado! Toda a equipe ({len(roster)}) saiu para descansar • Clique na Cozinha ou faça Carinho!')
        g.audio('won')
        return True

    def pack_up(self, g, reason: str = ''):
        if not self.active:
            return
        self.active = False
        self.kitchen_open = False
        self.guests.clear()
        if reason:
            g.msg(reason)
            g.audio('tick')

    # ---- carinho e cozinha -------------------------------------------------

    def pet_team(self, g) -> bool:
        if not self.active:
            return False
        self.pets_given += 1
        for guest in self.guests:
            guest.emote = 'FELIZ!'
            guest.emote_until = g.t + 1.8
        g.popup(g.pet + V(0, -g.companion.rig.tag - 22), 'FELIZ! +VÍNCULO', 'ff7a90', 19, 1.1)
        record_memory(g, 'camp_meals', 1)
        g.msg('Você fez carinho na equipe! O vínculo dos Pokémon aumentou.')
        g.audio('heal')
        return True

    def cook(self, g, recipe_id: str) -> tuple[bool, str]:
        rec = RECIPES_BY_ID.get(recipe_id)
        if rec is None:
            return False, 'Receita inválida.'
        from vale.gameplay import economy, party
        if g.progress.pack[economy.BERRY_IDX] < rec.berries:
            return False, f'Precisa de {rec.berries}× Fruta.'
        if economy.coins(g.progress) < rec.coins:
            return False, f'Precisa de {rec.coins} moedas.'

        g.progress.pack[economy.BERRY_IDX] -= rec.berries
        if rec.coins > 0:
            g.progress.pack[economy.COIN_IDX] -= rec.coins
        g.progress.save()

        self.meal = ActiveMeal(recipe=rec, until=g.t + rec.duration)
        self.meals_cooked += 1

        if rec.full_heal:
            g.life = g.progress.max_hp
            for uid in party.roster(g):
                if uid != g.progress.key:
                    prof, _, ready = party.stats(g, uid)
                    g.reserve[uid] = (prof.max_hp, ready)
            if rec.id == 'legend_feast':
                g.cooldowns.clear()

        # Todos os Pokémon da equipe comemoram e registram Memória de Vínculo!
        for uid in party.roster(g):
            record_memory(g, 'camp_meals', 1, uid=uid)
        for guest in self.guests:
            guest.emote = 'DELÍCIA!'
            guest.emote_until = g.t + 2.2

        g.popup(self.fire_pos + V(0, -54), f'{rec.name.upper()}!', rec.color, 21, 1.5)
        g.msg(f'Refeição pronta: {rec.name} ({rec.desc})!')
        g.audio('won')
        return True, f'{rec.name} preparada!'

    # ---- simulação por quadro ----------------------------------------------

    def step(self, g, dt: float, walkable_fn):
        if self.meal is not None and g.t >= self.meal.until:
            self.meal = None
        if not self.active:
            return

        # Recolhe automaticamente se entrar em combate ou se afastar demais da fogueira
        if g.active or g.area or g.room or g.duel or g.pos.distance_to(self.fire_pos) > 360.0:
            self.pack_up(g, 'Acampamento recolhido.')
            return

        # Cura gradual ao redor da fogueira
        self._heal_accum += dt
        if self._heal_accum >= 1.0:
            self._heal_accum -= 1.0
            gain = max(1, round(g.progress.max_hp * CAMP_HEAL_RATE))
            if g.life < g.progress.max_hp:
                g.life = min(g.progress.max_hp, g.life + gain)

        # Fagulhas subindo da fogueira
        if len(self._sparks) < 10 and g.roll.random() < dt * 9.0:
            self._sparks.append([
                self.fire_pos.x + g.roll.uniform(-10, 10),
                self.fire_pos.y - 8,
                g.roll.uniform(-12, 12),
                g.roll.uniform(-42, -24),
                0.0,
                g.roll.uniform(0.55, 0.95),
            ])
        alive_sp = []
        for sp in self._sparks:
            sp[0] += sp[2] * dt
            sp[1] += sp[3] * dt
            sp[4] += dt
            if sp[4] < sp[5]:
                alive_sp.append(sp)
        self._sparks = alive_sp

        # Movimento alegre dos Pokémon do acampamento ao redor da fogueira
        for idx, guest in enumerate(self.guests):
            if g.t >= guest.next_hop:
                guest.next_hop = g.t + g.roll.uniform(2.0, 3.8)
                ang = g.roll.uniform(0, 2 * pi)
                rad = g.roll.uniform(22, 42)
                cand = guest.home + V(cos(ang) * rad, sin(ang) * rad * 0.65)
                if walkable_fn(cand):
                    guest.dest = cand
                if g.roll.random() < 0.45:
                    guest.emote = g.roll.choice(('FELIZ!', 'ALEGRE!', 'BOM!'))
                    guest.emote_until = g.t + 1.4
            delta = guest.dest - guest.pos
            if delta.length() > 6.0:
                moved = guest.actor.move(guest.pos, delta, dt * 0.62, walkable_fn, delta.length())
                if not moved:
                    guest.dest = guest.pos.copy()
                    guest.actor.walking = False
            else:
                guest.actor.walking = False
                guest.actor.look(self.fire_pos - guest.pos)
            guest.actor.react(dt, False, 1.0)

    # ---- renderização no mundo ---------------------------------------------

    def render_entries(self, g, now: float) -> list:
        """Retorna lista de (pt, img, actor, shiny, boost) dos convidados do acampamento."""
        if not self.active:
            return []
        out = []
        for guest in self.guests:
            pt = guest.pos - g.cam
            im, _ = guest.actor.pose(now)
            if guest.shiny:
                from vale.engine import shiny as shiny_fx
                im = shiny_fx.recolor_shiny(im, guest.form)
            out.append((pt, im, guest.actor, guest.shiny, guest.boost))
        return out

    def draw_world_ground(self, surface, g, cam: V, now: float):
        """Desenha a fogueira acesa, lenha, brilho quente e panela de campanha."""
        if not self.active:
            return
        pt = self.fire_pos - cam
        flicker = 0.5 + 0.5 * sin(now * 11.0)

        # Halo quente no chão ao redor da fogueira
        rx, ry = 74, 34
        gs = pg.Surface((rx * 2 + 12, ry * 2 + 12), pg.SRCALPHA)
        pg.draw.ellipse(gs, (255, 165, 65, round(38 + 18 * flicker)), (6, 6, rx * 2, ry * 2))
        pg.draw.ellipse(gs, (255, 200, 95, round(62 + 22 * flicker)), (rx // 2 + 6, ry // 2 + 6, rx, ry))
        surface.blit(gs, (round(pt.x - rx - 6), round(pt.y - ry - 6)))

        # Pedras + lenha cruzada
        cx, cy = round(pt.x), round(pt.y)
        for j in range(6):
            a = j * (pi / 3.0)
            pg.draw.circle(surface, C('5d564e'), (round(cx + cos(a) * 16), round(cy + sin(a) * 8)), 4)
        pg.draw.line(surface, C('6b4226'), (cx - 12, cy + 3), (cx + 12, cy - 3), 4)
        pg.draw.line(surface, C('54321c'), (cx - 10, cy - 3), (cx + 10, cy + 4), 4)

        # Chamas animadas em camadas
        fh = round(16 + 5 * flicker)
        pg.draw.polygon(surface, C('ff6b2b'), [(cx - 10, cy), (cx + 10, cy), (cx + round(2 * sin(now * 9)), cy - fh)])
        pg.draw.polygon(surface, C('ffbe3b'), [(cx - 6, cy - 1), (cx + 6, cy - 1), (cx - round(2 * sin(now * 12)), cy - round(fh * 0.72))])
        pg.draw.circle(surface, C('fff4b8'), (cx, cy - 5), 4)

    def draw_world_over(self, surface, g, cam: V, now: float):
        """Desenha fagulhas da fogueira e emotes alegres (♥ / ♪ / ★) sobre os Pokémon."""
        if not self.active:
            return
        from vale.ui import interface as ux

        for sp in self._sparks:
            sc = V(sp[0], sp[1]) - cam
            k = 1.0 - sp[4] / max(0.05, sp[5])
            r = max(1, round(3 * k))
            pg.draw.circle(surface, C('ffd86b' if k > 0.45 else 'ff7a3d'), (round(sc.x), round(sc.y)), r)

        for guest in self.guests:
            if guest.emote and now < guest.emote_until:
                sc = guest.pos - cam
                bob = round(4 * sin(now * 7.0))
                col = 'ff7a90' if guest.emote == 'FELIZ!' else 'ffe066' if guest.emote == 'DELÍCIA!' else '7ef3ff'
                ux.label(surface, round(sc.x), round(sc.y - guest.actor.rig.tag - 18 + bob), guest.emote, 13, col, 'center', True)


# ---- HUD do Acampamento & Modal da Cozinha (1100 × 660 lógico) --------------

def camp_button_rect(g) -> pg.Rect:
    """Botão `Acampar` integrado na barra única de utilidades (y=552)."""
    from vale.gameplay import stealth as stealth_mod
    tr = stealth_mod.hud_rects(g)['track']
    return pg.Rect(tr.right + 4, tr.y, 64, 22)


def kitchen_modal_rect() -> pg.Rect:
    return pg.Rect(310, 126, 480, 396)


def recipe_row_rect(i: int) -> pg.Rect:
    mr = kitchen_modal_rect()
    return pg.Rect(mr.x + 18, mr.y + 74 + i * 56, mr.w - 36, 48)


def camp_action_rects() -> dict[str, pg.Rect]:
    """Botões rápidos quando o Acampamento está montado (Cozinha, Carinho, Recolher)."""
    return {
        'kitchen': pg.Rect(376, 476, 114, 30),
        'pet': pg.Rect(496, 476, 108, 30),
        'pack': pg.Rect(610, 476, 114, 30),
    }


def draw_hud(s, g):
    if getattr(g, 'legacy', False) or g.area or g.room or g.attempt or g.bag or g.hidden or not g.book_mode:
        return
    from vale.gameplay import economy
    from vale.ui import interface as ux

    camp = g.camp
    r = camp_button_rect(g)
    over = r.collidepoint(g.cursor)

    # 1. Botão `Acampar` integrado na barra única de utilidades
    ux.box(s, r.x, r.y, r.w, r.h, 218 if (camp.active or over) else 188)
    if camp.active or over:
        pg.draw.rect(s, C('ffb347' if camp.active else ux.GOLD), r, 1)
    ux.label(s, r.centerx, r.centery, 'Fogueira' if camp.active else 'Acampar', 11,
             'ffb347' if camp.active else ux.SOFT, 'center', camp.active)

    # 2. Chip de Buff da Refeição ativa (limpo acima do Registro, sem sobrepor botões)
    meal = camp.meal
    if meal is not None and g.t < meal.until:
        rem = int(meal.until - g.t)
        mins, secs = divmod(rem, 60)
        mr = pg.Rect(14, 388, 174, 22)
        ux.box(s, mr.x, mr.y, mr.w, mr.h, 215)
        pg.draw.rect(s, C(meal.recipe.color), mr, 1)
        txt = ux.clip(f'{meal.recipe.name} {mins}:{secs:02d}', mr.w - 12, 11)
        ux.label(s, mr.centerx, mr.centery, txt, 11, meal.recipe.color, 'center', True)

    # 3. Barra de ações do Acampamento (Cozinha / Carinho / Recolher)
    if camp.active and not camp.kitchen_open:
        ar = camp_action_rects()
        for key, lbl, c_hex in (('kitchen', 'Cozinha', 'ffb347'), ('pet', 'Carinho', 'ff7a90'), ('pack', 'Recolher', '9fb6c8')):
            br = ar[key]
            hov = br.collidepoint(g.cursor)
            ux.card(s, br.x, br.y, br.w, br.h, '141b26', 0, 232 if hov else 210, c_hex if hov else ux.HAIR)
            ux.label(s, br.centerx, br.centery, lbl, 13, c_hex, 'center', True)

    # 4. Modal da Cozinha de Campanha
    if camp.active and camp.kitchen_open:
        mr = kitchen_modal_rect()
        ux.card(s, mr.x, mr.y, mr.w, mr.h, '101622', 0, 242, 'ffb347')
        pg.draw.rect(s, C('ffb347'), mr, 2, border_radius=8)
        ux.label(s, mr.x + 20, mr.y + 26, 'COZINHA DE CAMPANHA', 19, 'ffb347', 'midleft', True)
        berries = g.progress.pack[economy.BERRY_IDX]
        coins = economy.coins(g.progress)
        ux.label(s, mr.right - 20, mr.y + 26, f'Frutas: {berries}  •  Moedas: {coins}', 13, ux.SOFT, 'midright', True)
        ux.label(s, mr.x + 20, mr.y + 50, 'Escolha uma receita (1–5 ou clique) • Esc fecha', 12, ux.MUTED, 'midleft')

        for i, rec in enumerate(RECIPES):
            rr = recipe_row_rect(i)
            can = berries >= rec.berries and coins >= rec.coins
            hov = rr.collidepoint(g.cursor)
            ux.card(s, rr.x, rr.y, rr.w, rr.h, '182233' if hov else '141c2a', 0, 230, rec.color if (hov and can) else ux.HAIR)
            ux.label(s, rr.x + 12, rr.y + 15, f'{i + 1}. {rec.name}', 15, rec.color if can else ux.MUTED, 'midleft', True)
            ux.label(s, rr.x + 12, rr.y + 34, rec.desc, 12, ux.SOFT if can else '667080', 'midleft')
            cost_parts = [f'{rec.berries} Fruta']
            if rec.coins > 0:
                cost_parts.append(f'{rec.coins}m')
            ux.label(s, rr.right - 12, rr.centery, ' + '.join(cost_parts), 13, '7aff92' if can else 'ff7a7a', 'midright', True)


def handle_click(g, q: V, button: int) -> bool:
    if button != 1 or getattr(g, 'legacy', False) or g.area or g.room or g.bag or g.hidden or not g.book_mode:
        return False
    camp = g.camp
    if camp.active and camp.kitchen_open:
        mr = kitchen_modal_rect()
        if not mr.collidepoint(q):
            camp.kitchen_open = False
            return True
        for i, rec in enumerate(RECIPES):
            if recipe_row_rect(i).collidepoint(q):
                ok, info = camp.cook(g, rec.id)
                if not ok:
                    g.msg(info)
                    g.audio('dismiss')
                else:
                    camp.kitchen_open = False
                return True
        return True

    if camp_button_rect(g).collidepoint(q):
        camp.toggle(g)
        return True

    if camp.active:
        ar = camp_action_rects()
        if ar['kitchen'].collidepoint(q):
            camp.kitchen_open = True
            g.audio('open')
            return True
        if ar['pet'].collidepoint(q):
            camp.pet_team(g)
            return True
        if ar['pack'].collidepoint(q):
            camp.pack_up(g, 'Acampamento recolhido.')
            return True
    return False


def handle_key(g, k: int) -> bool:
    camp = g.camp
    if not (camp.active and camp.kitchen_open):
        return False
    if k == pg.K_ESCAPE:
        camp.kitchen_open = False
        g.audio('dismiss')
        return True
    if pg.K_1 <= k <= pg.K_5:
        idx = k - pg.K_1
        ok, info = camp.cook(g, RECIPES[idx].id)
        if not ok:
            g.msg(info)
            g.audio('dismiss')
        else:
            camp.kitchen_open = False
        return True
    return True
