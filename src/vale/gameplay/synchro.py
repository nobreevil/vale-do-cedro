"""Modo Synchro (Link Direto): assuma o controle direto do seu Pokémon no estilo Action RPG.

- Atalho `Alt` (ou `F11`, ou botão no HUD) alterna livremente entre Treinador e Pokémon.
- WASD move o próprio Pokémon com velocidade baseada no atributo Speed real da espécie.
- `Espaço` ou clique direito executa Dash direcional com i-frames, rastro elemental e Stamina (até 3 cargas).
- Esquivar no timing de um ataque ou telegráfico ativa ESQUIVA PERFEITA (+Stamina, -CD).
- Mira direcional acompanha o cursor (ou direção do movimento) e trava automaticamente inimigos no cone.
- Kaio permanece protegido em Guarda de Link (e acompanha à distância segura fora de combate).
"""
from math import atan2, cos, pi, sin
import pygame as pg
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.engine.forest import C

MAX_STAMINA = 100.0
DASH_COST = 32.0
REGEN_RATE = 28.0
REGEN_DELAY = 0.35
SPRINT_DRAIN = 13.0
DASH_DURATION = 0.16
DASH_SPEED = 660.0
DASH_IFRAMES = 0.38
PERFECT_WINDOW = 0.36
PERFECT_STAMINA_GAIN = 25.0
PERFECT_CD_REDUCE = 1.2
BASIC_SHOT_CD = 0.42
KAIO_FOLLOW_DIST = 310.0
KAIO_SETTLE_DIST = 235.0
TETHER_MAX_DRAW = 420.0

ELEMENT_HEX = {
    'fire': 'ff7a3d',
    'water': '4fd2ff',
    'electric': 'ffe45c',
    'grass': '6cf07a',
    'ice': '8ef5ff',
    'psychic': 'f57aff',
    'ghost': 'b388ff',
    'dragon': '7e9eff',
    'fighting': 'ff9457',
    'rock': 'd9b87a',
    'ground': 'e0b065',
    'poison': 'c973ff',
    'flying': '9fe6ff',
    'bug': 'b2e858',
    'steel': 'b8d0e0',
    'fairy': 'ff9ee0',
    'dark': '9c88c4',
    'normal': '7ef3ff',
}


class Synchro:
    """Controlador de Link Direto (Synchro) anexado à instância `Game`."""

    def __init__(self):
        self.active: bool = False
        self.since: float = 0.0
        self.stamina: float = MAX_STAMINA
        self.regen_at: float = 0.0
        self.dash_until: float = 0.0
        self.dash_dir: V = V(1, 0)
        self.next_ghost: float = 0.0
        self.perfect_until: float = 0.0
        self.perfect_cd: float = 0.0
        self.perfect_count: int = 0
        self.last_aim: V = V(1, 0)
        self.last_cursor: V = V(-1, -1)
        self.use_cursor_aim: bool = False
        self.shot_ready: float = 0.0
        self.pulse_until: float = 0.0

    # ---- utilitários de espécie e cor ---------------------------------------

    def element(self, g) -> str:
        body = get_catalog().body(g.body_form)
        types = body.get('types') or ('normal',)
        return types[0]

    def color_hex(self, g) -> str:
        return ELEMENT_HEX.get(self.element(g), '7ef3ff')

    def speed_mult(self, g) -> float:
        """Converte o atributo Speed do Pokémon em multiplicador de movimento tátil."""
        inst = g.progress.instance()
        stats = inst.stat_block(g.progress.level, g.body_form)
        spd = stats.get('speed', 65)
        # Escala suave: lento (~0.92x), médio (~1.12x), rápido como Pikachu (~1.36x)
        base = max(0.90, min(1.42, 0.78 + spd / 210.0))
        if getattr(g, 'sprint', False) and self.stamina > 4.0:
            base *= 1.22
        if g.tactical and g.statuses.has('pet', 'paralysis', g.t):
            base *= 0.58
        return base

    def dashes_ready(self) -> int:
        return int(self.stamina // DASH_COST)

    # ---- ativação e encerramento -------------------------------------------

    def can_enter(self, g) -> tuple[bool, str]:
        if getattr(g, 'legacy', False):
            return False, 'Synchro indisponível no modo clássico.'
        if g.area or g.room:
            return False, 'Synchro só funciona em áreas abertas.'
        if g.versus:
            return False, 'Synchro desativado em duelos PvP.'
        if g.attempt or g.paused or g.swapping or g.growing is not None or g.whiteout_age is not None:
            return False, 'Aguarde o fim da ação atual.'
        if g.field.busy or g.field.mode:
            return False, 'Desmonte antes de ativar o Link Synchro.'
        if g.life <= 0 or g.exposed:
            return False, 'Seu parceiro precisa estar de pé para o Link Synchro.'
        return True, ''

    def toggle(self, g) -> bool:
        if self.active:
            self.exit(g, 'Link Synchro encerrado.')
            return False
        ok, reason = self.can_enter(g)
        if not ok:
            g.msg(reason)
            g.audio('dismiss')
            return False
        self.active = True
        self.since = g.t
        self.pulse_until = g.t + 0.55
        self.dash_until = 0.0
        self.stamina = max(self.stamina, MAX_STAMINA * 0.65)
        g.goal = None
        g.posted = False
        g.charge = None
        if getattr(g, 'fishing', None) and g.fishing.active:
            g.fishing.cancel(g, 'Linha recolhida.')
        # Direção inicial voltada ao alvo ou para onde o parceiro olhava
        if (g.active or getattr(g, 'target_locked', False)) and g.hp > 0:
            vec = g.foe - g.pet
            if vec.length() > 1e-3:
                self.last_aim = vec.normalize()
        if g.effects:
            from vale.engine import juice
            elem = self.element(g)
            juice.on_cast(g, g.pet, elem)
            juice.on_cast(g, g.pos, 'psychic')
        g.popup(g.pet + V(0, -g.companion.rig.tag - 22), 'LINK SYNCHRO!', self.color_hex(g), 21, 1.15)
        g.msg(f'Link Synchro ativo • Controlando {g.progress.name()} (WASD mover • Espaço Dash • Alt sair)')
        g.audio('lock')
        return True

    def exit(self, g, reason: str = ''):
        if not self.active:
            return
        self.active = False
        self.dash_until = 0.0
        self.perfect_until = 0.0
        g.companion.walking = False
        if reason:
            g.msg(reason)
            g.audio('tick')

    # ---- mira direcional ----------------------------------------------------

    def aim_dir(self, g) -> V:
        """Retorna vetor unitário de mira do Pokémon (mouse se ativo, senão última direção/alvo)."""
        cur = V(getattr(g, 'cursor', V(-1, -1)))
        if cur != self.last_cursor and cur.x >= 0 and cur.y >= 0:
            self.last_cursor = cur.copy()
            self.use_cursor_aim = True
        if self.use_cursor_aim and cur.x >= 0 and cur.y >= 0:
            world_cur = g.cam + g.pointer
            delta = world_cur - (g.pet - V(0, g.companion.rig.tag * 0.35))
            if delta.length_squared() > 25.0:
                self.last_aim = delta.normalize()
                return self.last_aim
        if (g.active or getattr(g, 'target_locked', False)) and g.hp > 0:
            delta = g.foe - g.pet
            if delta.length_squared() > 16.0:
                self.last_aim = delta.normalize()
        return self.last_aim.normalize() if self.last_aim.length_squared() > 1e-4 else V(1, 0)

    def pick_aimed_target(self, g, max_range: float = 340.0, cone_cos: float = 0.72):
        """Encontra o melhor selvagem vivo dentro do cone de mira e trava nele automaticamente."""
        aim = self.aim_dir(g)
        best = None
        best_score = 1e9

        # Verifica spawns gerenciados (inclusive Chefes e Zonas Dimensionais)
        for sp in getattr(g.spawns, 'spawns', ()):
            if not sp.alive:
                continue
            vec = sp.pos - g.pet
            dist = vec.length()
            if dist < 1.0 or dist > max_range:
                continue
            align = vec.normalize().dot(aim)
            if align >= cone_cos:
                score = dist * (1.35 - align)
                if score < best_score:
                    best_score = score
                    best = sp

        if best is not None:
            if g.spawns.selected is not best:
                g.spawns.focus(g, best)
            g.target_locked = True
            return best

        # Fallback: alvo principal da área se estiver vivo e dentro do cone
        if g.hp > 0 and not g.caught:
            vec = g.foe - g.pet
            dist = vec.length()
            if 1.0 <= dist <= max_range and vec.normalize().dot(aim) >= cone_cos:
                g.target_locked = True
                return 'primary'
        return None

    # ---- dash direcional com i-frames & esquiva perfeita --------------------

    def dash(self, g, move_dir: V | None = None) -> bool:
        if not self.active or g.life <= 0 or g.whiteout_age is not None:
            return False
        from vale.gameplay import instinct
        if instinct.helpless(g):
            return False
        if self.stamina < DASH_COST:
            g.msg(f'Stamina insuficiente ({int(self.stamina)}/{int(DASH_COST)})')
            g.audio('dismiss')
            return False

        d = V(move_dir) if move_dir is not None and move_dir.length_squared() > 1e-4 else self.aim_dir(g)
        if d.length_squared() < 1e-4:
            d = V(1, 0)
        else:
            d = d.normalize()

        self.stamina = max(0.0, self.stamina - DASH_COST)
        self.regen_at = g.t + REGEN_DELAY
        self.dash_dir = d
        self.dash_until = g.t + DASH_DURATION
        self.next_ghost = g.t
        self.perfect_until = g.t + PERFECT_WINDOW
        g.dodge_invuln = max(g.dodge_invuln, g.t + DASH_IFRAMES)
        g.goal = None
        g.companion.look(d)
        self.last_aim = d.copy()
        if g.effects:
            from vale.engine import juice
            juice.on_cast(g, g.pet, self.element(g))
        g.audio('bubbles')
        return True

    def on_perfect_dodge(self, g) -> bool:
        """Recompensa quando o jogador desvia de um golpe/telegráfico dentro dos i-frames Synchro."""
        if not self.active or g.t > self.perfect_until or g.t < self.perfect_cd:
            return False
        self.perfect_cd = g.t + 0.65
        self.perfect_count += 1
        self.stamina = min(MAX_STAMINA, self.stamina + PERFECT_STAMINA_GAIN)
        if getattr(g, 'duo', None) is not None:
            g.duo.charge(g, 18.0)
        from vale.gameplay import camp as camp_mod
        camp_mod.record_memory(g, 'perfect_dodges', 1)
        # Reduz recarga de golpes ativos do parceiro!
        key = g.progress.key
        for (pk, mv), ready_t in list(g.cooldowns.items()):
            if pk == key and ready_t > g.t:
                g.cooldowns[(pk, mv)] = max(g.t, ready_t - PERFECT_CD_REDUCE)
        if g.effects:
            from vale.engine import juice
            g.hitstop = max(g.hitstop, 0.04)
            juice.on_impact(g, g.pet, 'electric', power=65, crit=True, strong=False)
        g.popup(g.pet + V(0, -g.companion.rig.tag - 36), 'ESQUIVA PERFEITA! +STAMINA', '66f6ff', 20, 1.25)
        g.audio('won')
        return True

    # ---- disparo básico direcional (clique esquerdo) ------------------------

    def fire_basic(self, g) -> bool:
        """Disparo elemental rápido na direção da mira (ou golpe livre se sem alvo no cone)."""
        if not self.active or g.life <= 0 or g.t < self.shot_ready:
            return False
        from vale.gameplay import instinct, rules, career, gear
        if instinct.helpless(g):
            return False

        aim = self.aim_dir(g)
        g.companion.look(aim)
        elem = self.element(g)
        col = self.color_hex(g)
        self.shot_ready = g.t + BASIC_SHOT_CD

        hit_target = self.pick_aimed_target(g, max_range=290.0, cone_cos=0.70)
        from vale.gameplay.tactics import AutoShot, compute_damage
        src = g.pet + V(0, -g.companion.rig.tag * 0.55)

        if hit_target is not None and g.hp > 0 and not g.caught:
            g.active = True
            af, al, ast = g._tactical_stats(True)
            df, _, dst = g._tactical_stats(False)
            res = compute_damage(
                rules.AUTO_POWER + 8, elem, 'special' if elem in ('water', 'electric', 'fire', 'psychic', 'ice', 'ghost') else 'physical',
                af, al, ast, df, dst,
                weather_rain=0 if getattr(g, 'sheltered', False) else g.weather.rain,
                rng=g.roll,
                held=gear.both(g.progress.instance()),
                boost=career.power(g.progress.journal, elem),
            )
            dst_pos = g.foe + V(0, -g.wild.rig.tag * 0.55)
            g.auto_shots.append(AutoShot(src, dst_pos, g.t, 0.22, col, res.amount, res, mark=g.spawns.selected))
            if g.effects:
                from vale.engine import juice
                juice.on_cast(g, g.pet, elem)
            g.audio('tick')
            return True

        # Disparo livre de skillshot (visual mesmo sem inimigo no cone)
        dst_pos = src + aim * 210.0
        g.auto_shots.append(AutoShot(src, dst_pos, g.t, 0.22, col, 0, None, mark=None))
        if g.effects:
            from vale.engine import juice
            juice.on_cast(g, g.pet, elem)
        g.audio('tick')
        return True

    # ---- simulação por quadro ----------------------------------------------

    def step(self, g, dt: float, move_dir: V, walkable_fn) -> bool:
        """Atualiza controle direto do Pokémon. Retorna True quando Synchro controla o passo."""
        if not self.active:
            # Regenera stamina suavemente mesmo fora do Synchro
            self.stamina = min(MAX_STAMINA, self.stamina + REGEN_RATE * 0.75 * dt)
            return False

        # Sai automaticamente se o contexto não permitir mais Synchro
        if (g.life <= 0 or g.exposed or g.area or g.room or g.swapping or g.attempt
                or g.growing is not None or g.whiteout_age is not None or g.field.busy or g.field.mode):
            self.exit(g)
            return False

        from vale.gameplay import instinct
        helpless = bool(instinct.helpless(g))

        # 1. Movimento do Pokémon: Dash tem prioridade sobre WASD
        if g.t < self.dash_until and not helpless:
            step_dist = DASH_SPEED * dt
            sub = max(1, int(step_dist // 6) + 1)
            for _ in range(sub):
                nxt = g.pet + self.dash_dir * (step_dist / sub)
                if walkable_fn(nxt):
                    g.pet = nxt
                else:
                    self.dash_until = g.t
                    break
            g.companion.walking = True
            g.companion.look(self.dash_dir)
            g.running = True
            # Gera rastro elemental durante o dash
            if g.effects and g.t >= self.next_ghost:
                from vale.engine import juice
                self.next_ghost = g.t + 0.038
                im, _ = g.companion.pose(g.t)
                juice.spawn_afterimage(g, im, g.pet, g.companion.rig.anchor, self.element(g), g.t)
            g.dodge_trail.append((g.pet.copy(), g.t + 0.28))
        else:
            d = V(move_dir)
            if helpless:
                d = V()
            if d.length_squared() > 1e-4:
                self.use_cursor_aim = False
                self.last_aim = d.normalize()
                if getattr(g, 'sprint', False) and self.stamina > 0:
                    self.stamina = max(0.0, self.stamina - SPRINT_DRAIN * dt)
                    self.regen_at = max(self.regen_at, g.t + 0.25)
                mult = self.speed_mult(g)
                g.running = g.companion.move(g.pet, d, dt * mult, walkable_fn)
            else:
                g.companion.walking = False
                g.running = False
                # Quando parado, olha para a mira (ou alvo em combate)
                aim = self.aim_dir(g)
                if aim.length_squared() > 1e-4:
                    g.companion.look(aim)

        # 2. Regeneração de Stamina após pequeno atraso pós-dash
        if g.t >= self.regen_at and g.t >= self.dash_until:
            self.stamina = min(MAX_STAMINA, self.stamina + REGEN_RATE * dt)

        # 3. Guarda de Link do Kaio: fica seguro em combate, acompanha à distância fora de combate
        to_pet = g.pet - g.pos
        dist = to_pet.length()
        if dist > 4.0:
            g.hero.look(to_pet)
        if not g.active and dist > KAIO_FOLLOW_DIST:
            rem = max(0.0, dist - KAIO_SETTLE_DIST)
            g.hero.move(g.pos, to_pet, dt * 1.15, walkable_fn, rem)
        else:
            g.hero.walking = False

        # Mantém histórico curto de passos do Kaio
        if not g.footsteps or g.footsteps[-1].distance_to(g.pos) > 12:
            g.footsteps.append(g.pos.copy())
            g.footsteps = g.footsteps[-110:]

        return True

    # ---- renderização no mundo ---------------------------------------------

    def draw_world(self, surface, g, cam: V, now: float):
        """Desenha elo luminoso Kaio↔Pokémon, anel de controle, i-frames e mira direcional no chão."""
        if not self.active or g.life <= 0:
            return

        pet_sc = g.pet - cam
        hero_sc = g.pos - cam
        col = pg.Color('#' + self.color_hex(g))
        invuln = now < g.dodge_invuln
        pulse = 0.5 + 0.5 * sin(now * 6.5)

        # 1. Anel de Guarda de Link sob o Kaio
        hrx, hry = 24, 9
        hs = pg.Surface((hrx * 2 + 12, hry * 2 + 12), pg.SRCALPHA)
        pg.draw.ellipse(hs, (115, 225, 255, round(55 + 30 * pulse)), (6, 6, hrx * 2, hry * 2), 2)
        surface.blit(hs, (round(hero_sc.x - hrx - 6), round(hero_sc.y - hry - 6)))

        # 2. Filamento curvo de energia ligando Kaio ao Pokémon (quando dentro do alcance visual)
        dist = hero_sc.distance_to(pet_sc)
        if 18.0 < dist < TETHER_MAX_DRAW:
            fade_k = max(0.0, min(1.0, 1.0 - (dist - 220.0) / max(1.0, TETHER_MAX_DRAW - 220.0)))
            p0 = hero_sc - V(0, 26)
            p2 = pet_sc - V(0, max(16.0, g.companion.rig.tag * 0.35))
            mid = (p0 + p2) * 0.5 + V(0, -16 - 5 * sin(now * 4.0))
            pts = []
            for j in range(13):
                u = j / 12.0
                q = p0 * ((1 - u) ** 2) + mid * (2 * (1 - u) * u) + p2 * (u ** 2)
                pts.append((round(q.x), round(q.y)))
            a_line = round((95 if invuln else 62) * fade_k)
            if a_line > 6:
                min_x = min(q[0] for q in pts) - 4
                min_y = min(q[1] for q in pts) - 4
                max_x = max(q[0] for q in pts) + 4
                max_y = max(q[1] for q in pts) + 4
                ls = pg.Surface((max(2, max_x - min_x), max(2, max_y - min_y)), pg.SRCALPHA)
                lpts = [(q[0] - min_x, q[1] - min_y) for q in pts]
                pg.draw.lines(ls, (col.r, col.g, col.b, a_line), False, lpts, 2)
                pg.draw.lines(ls, (220, 252, 255, round(a_line * 0.7)), False, lpts, 1)
                surface.blit(ls, (min_x, min_y))

        # 3. Anel ativo sob o Pokémon controlado + brilho extra durante Dash/i-frames
        rx = max(24, round(g.companion.rig.shadow[0] * 0.72))
        ry = max(10, round(rx * 0.38))
        pad = 16
        rs = pg.Surface((rx * 2 + pad * 2, ry * 2 + pad * 2), pg.SRCALPHA)
        rc = (180, 252, 255) if invuln else (col.r, col.g, col.b)
        pg.draw.ellipse(rs, (*rc, 68 if invuln else 36), (pad - 3, pad - 2, rx * 2 + 6, ry * 2 + 4))
        pg.draw.ellipse(rs, (*rc, 235 if invuln else round(170 + 55 * pulse)), (pad, pad, rx * 2, ry * 2), 3 if invuln else 2)
        surface.blit(rs, (round(pet_sc.x - rx - pad), round(pet_sc.y - ry - pad)))

        # 4. Retícula / seta de Mira Direcional no chão
        aim = self.aim_dir(g)
        ang = atan2(aim.y, aim.x)
        r_arc = rx + 20
        tip = pet_sc + V(cos(ang) * (r_arc + 13), sin(ang) * (r_arc + 13) * 0.62)
        side_l = pet_sc + V(cos(ang - 0.24) * (r_arc - 2), sin(ang - 0.24) * (r_arc - 2) * 0.62)
        side_r = pet_sc + V(cos(ang + 0.24) * (r_arc - 2), sin(ang + 0.24) * (r_arc - 2) * 0.62)
        arc_pts = []
        for j in range(9):
            a = ang - 0.55 + (1.10 * j / 8.0)
            arc_pts.append(pet_sc + V(cos(a) * r_arc, sin(a) * r_arc * 0.62))
        all_pts = arc_pts + [tip, side_l, side_r]
        min_x = round(min(q.x for q in all_pts)) - 4
        min_y = round(min(q.y for q in all_pts)) - 4
        max_x = round(max(q.x for q in all_pts)) + 4
        max_y = round(max(q.y for q in all_pts)) + 4
        ms = pg.Surface((max(2, max_x - min_x), max(2, max_y - min_y)), pg.SRCALPHA)
        off = V(min_x, min_y)
        pg.draw.lines(ms, (*rc, 195), False, [(round(q.x - off.x), round(q.y - off.y)) for q in arc_pts], 2)
        pg.draw.polygon(
            ms,
            (245, 254, 255, 235),
            [(round(tip.x - off.x), round(tip.y - off.y)),
             (round(side_l.x - off.x), round(side_l.y - off.y)),
             (round(side_r.x - off.x), round(side_r.y - off.y))],
        )
        surface.blit(ms, (min_x, min_y))


# ---- HUD do Modo Synchro (1100 × 660 lógico) --------------------------------

def button_rect(n: int = 10) -> pg.Rect:
    """Retângulo clicável do botão Link Synchro, centralizado entre Esquivar e Auto-ataque."""
    from vale.ui import interface as ux
    x0 = ux.dodge_rect(n).right + 4
    x1 = ux.auto_rect(n).left - 4
    avail = max(72, x1 - x0)
    w = min(134, avail)
    cx = (x0 + x1) // 2
    return pg.Rect(cx - w // 2, 576, w, 22)


def draw_hud(s, g):
    """Desenha o botão Synchro no HUD e, quando ativo, a barra de Stamina (3 cargas) + moldura."""
    if getattr(g, 'legacy', False) or g.area or g.room or g.attempt or g.bag or g.hidden or not g.book_mode:
        return
    from vale import controls
    from vale.ui import interface as ux

    syn = g.synchro
    r = button_rect(ux.places(g))
    over = r.collidepoint(g.cursor)
    key_lbl = controls.of('synchro')
    tight = r.w < 104

    # Botão compacto Synchro (sempre acessível para entrar/sair com clique ou tecla)
    if syn.active:
        bg_col = syn.color_hex(g)
        ux.card(s, r.x, r.y, r.w, r.h, '0f202c', 0, 230, bg_col)
        pg.draw.rect(s, C(bg_col), r, 2, border_radius=6)
        txt = 'SYN ON' if tight else f'{key_lbl}  SYNCHRO ON'
        ux.label(s, r.centerx, r.centery, txt, 12 if tight else 13, bg_col, 'center', True)
    else:
        ux.card(s, r.x, r.y, r.w, r.h, '141a24', 0, 205 if over else 175, ux.GOLD if over else ux.HAIR)
        txt = f'{key_lbl} SYN' if tight else f'{key_lbl}  Synchro'
        ux.label(s, r.centerx, r.centery, txt, 12 if tight else 13, ux.GOLD if over else ux.SOFT, 'center', True)

    if not syn.active:
        return

    # Borda sutil nos 4 cantos da tela indicando controle direto do Pokémon
    col = pg.Color('#' + syn.color_hex(g))
    glow = pg.Surface((1100, 660), pg.SRCALPHA)
    a = round(95 + 35 * sin(g.t * 5.0))
    edge = (col.r, col.g, col.b, a)
    arm = 34
    for (x0, y0, dx, dy) in ((8, 8, 1, 1), (1092, 8, -1, 1), (8, 652, 1, -1), (1092, 652, -1, -1)):
        pg.draw.line(glow, edge, (x0, y0), (x0 + arm * dx, y0), 3)
        pg.draw.line(glow, edge, (x0, y0), (x0, y0 + arm * dy), 3)
    s.blit(glow, (0, 0))

    # Painel de Stamina (3 cargas de Dash) + nome + contador de Esquiva Perfeita
    pw, ph = 304, 42
    px, py = 550 - pw // 2, 528
    ux.card(s, px, py, pw, ph, '0d1722', 0, 224, syn.color_hex(g))

    # Linha superior: nome + velocidade + esquivas perfeitas
    tag = f'SYNCHRO • {g.progress.name()}'
    ux.label(s, px + 10, py + 12, tag, 13, syn.color_hex(g), 'midleft', True)
    dashes = syn.dashes_ready()
    right_txt = f'Dash ×{dashes}' if syn.perfect_count == 0 else f'Dash ×{dashes} • Perf. {syn.perfect_count}'
    ux.label(s, px + pw - 10, py + 12, right_txt, 12, '66f6ff' if dashes > 0 else 'ffb35c', 'midright', True)

    # Barra de Stamina segmentada em 3 blocos de Dash (32 cada)
    bx, by, bw, bh = px + 10, py + 25, pw - 20, 10
    pg.draw.rect(s, C('1c2938'), (bx, by, bw, bh), border_radius=4)
    ratio = max(0.0, min(1.0, syn.stamina / MAX_STAMINA))
    fw = round(bw * ratio)
    if fw > 0:
        bar_col = '66f6ff' if dashes >= 1 else 'f5a642'
        pg.draw.rect(s, C(bar_col), (bx, by, fw, bh), border_radius=4)
    # Divisórias das 3 cargas de dash
    for k in (1, 2):
        mx = bx + round(bw * (k * DASH_COST / MAX_STAMINA))
        pg.draw.line(s, C('0d1722'), (mx, by), (mx, by + bh), 2)
    pg.draw.rect(s, C('3b526b'), (bx, by, bw, bh), 1, border_radius=4)
